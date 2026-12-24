# -*- coding: utf-8 -*-
"""交换机配置查看（只读命令采集）接口，与配置下发接口互不影响。"""
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from typing import List

from fastapi import APIRouter, HTTPException
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel

from core import shower
from db import get_settings, log, resolve_path, switch

router = APIRouter()

# 任务结果只放内存：重启后历史仍可从 data/show/_index.json 回看
show_tasks = {}


class ShowIn(BaseModel):
    device_ids: List[int]
    command: str


def _workers(total):
    try:
        n = int(float(get_settings().get("pull_concurrency") or 1))
    except (TypeError, ValueError):
        n = 1
    return max(1, min(8, n, total))


@router.get("/api/show/devices")
def api_show_devices():
    """勾选列表用的交换机清单（不下发密码等敏感字段）"""
    return [{"id": d["id"], "name": d["name"], "host": d.get("host") or "",
             "vendor": d.get("vendor") or ""}
            for d in switch.list_devices()]


def _collect_one(results, idx, device, command, stamp):
    entry = results[idx]
    entry["msg"] = "正在连接并执行…"
    start = time.time()
    ok, output = shower.run_command(device, command)
    cost_ms = int((time.time() - start) * 1000)

    if not ok:
        entry.update({"status": "error", "msg": output, "cost_ms": cost_ms})
        log(f"[查看] {device['name']} ({device.get('host', '')}): ❌ {output}", channel="system", level="error")
        return

    rel, err = shower.write_echo(device, command, output, stamp)
    entry.update({
        "status": "success",
        "cost_ms": cost_ms,
        "size": len(output.encode("utf-8")),
        "file": rel,
        # 归档失败时把回显留在内存里，至少本次会话还能看
        "text": None if rel else output,
        "msg": f"已归档 {rel.split('/')[-1]}" if rel else f"回显已获取，但归档失败：{err}",
    })
    if rel:
        log(f"[查看] {device['name']} ({device.get('host', '')}): ✅ 已归档 {rel.split('/')[-1]}",
            channel="system")
    else:
        log(f"[查看] {device['name']} ({device.get('host', '')}): ⚠️ 归档失败 - {err}",
            channel="system", level="warn")


def _finish_task(task_id, command):
    task = show_tasks.get(task_id)
    if not task:
        return
    records = []
    for entry in task["results"]:
        item = {"id": entry["id"], "name": entry["name"], "host": entry.get("host") or "",
                "ok": entry["status"] == "success"}
        if entry.get("file"):
            item["file"] = entry["file"]
            item["size"] = entry.get("size", 0)
        if entry.get("cost_ms") is not None:
            item["cost_ms"] = entry["cost_ms"]
        if not item["ok"]:
            item["error"] = entry.get("msg") or "执行失败"
        records.append(item)

    record = {
        "task_id": task_id,
        "command": command,
        "started_at": task["started_at"],
        "finished_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "total": len(records),
        "ok": sum(1 for r in records if r["ok"]),
        "devices": records,
    }
    try:
        shower.append_task(record)
        task["archived"] = True
    except Exception as e:
        task["archived"] = False
        task["archive_error"] = str(e)
        log(f"[查看] 索引写入失败：{e}", channel="system", level="error")
    task["status"] = "completed"


def _background_show(task_id, devices, command, stamp):
    task = show_tasks[task_id]
    results = task["results"]
    positions = {d["id"]: i for i, d in enumerate(devices)}
    try:
        with ThreadPoolExecutor(max_workers=_workers(len(devices))) as ex:
            futures = [ex.submit(_collect_one, results, positions[d["id"]], d, command, stamp)
                       for d in devices]
            for fut in as_completed(futures):
                fut.result()
    except Exception as e:
        log(f"[查看] 任务异常 {task_id}：{e}", channel="system", level="error")
    finally:
        _finish_task(task_id, command)


@router.post("/api/show/run")
def api_show_run(data: ShowIn):
    command = (data.command or "").strip()
    if not data.device_ids:
        raise HTTPException(400, "请先勾选需要查看的交换机")
    ok, reason = shower.check_command(command)
    if not ok:
        raise HTTPException(400, reason)

    wanted = set(data.device_ids)
    devices = [d for d in switch.list_devices() if d["id"] in wanted]
    if not devices:
        raise HTTPException(400, "所选交换机不存在")

    task_id = str(uuid.uuid4())
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    show_tasks[task_id] = {
        "task_id": task_id,
        "status": "running",
        "command": command,
        "started_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "results": [{"id": d["id"], "name": d["name"], "host": d.get("host") or "",
                     "status": "running", "msg": "等待执行"} for d in devices],
    }
    threading.Thread(target=_background_show, args=(task_id, devices, command, stamp),
                     daemon=True).start()
    return {"task_id": task_id}


@router.get("/api/show/status/{task_id}")
def api_show_status(task_id: str):
    task = show_tasks.get(task_id)
    if not task:
        raise HTTPException(404, "任务不存在")
    return {
        "task_id": task_id,
        "status": task["status"],
        "command": task["command"],
        "started_at": task["started_at"],
        "archived": task.get("archived"),
        # 回显体积大，轮询时不返回，改用 /api/show/text 单台拉取
        "results": [{k: v for k, v in r.items() if k != "text"} for r in task["results"]],
    }


def _read_archived(rel_path):
    root = shower.store_dir().resolve()
    p = resolve_path(rel_path).resolve()
    # 只允许读归档目录内的文件，防止路径穿越
    if p != root and root not in p.parents:
        raise HTTPException(403, "非法文件路径")
    if not p.exists():
        raise HTTPException(404, "归档文件已被删除")
    return p.read_text(encoding="utf-8", errors="replace")


@router.get("/api/show/text")
def api_show_text(task_id: str, device_id: int):
    task = show_tasks.get(task_id)
    if task:
        for entry in task["results"]:
            if entry["id"] == device_id:
                if entry.get("text"):
                    return PlainTextResponse(entry["text"])
                if entry.get("file"):
                    return PlainTextResponse(_read_archived(entry["file"]))
                raise HTTPException(404, entry.get("msg") or "该设备没有回显")
        raise HTTPException(404, "该设备不在本次任务中")

    for t in shower.load_index().get("tasks", []):
        if t.get("task_id") != task_id:
            continue
        for dev in t.get("devices", []):
            if dev.get("id") == device_id and dev.get("file"):
                return PlainTextResponse(_read_archived(dev["file"]))
        raise HTTPException(404, "归档记录不存在")
    raise HTTPException(404, "任务不存在")


@router.get("/api/show/history")
def api_show_history(limit: int = 50):
    tasks = shower.load_index().get("tasks", [])
    limit = max(1, min(limit, 200))
    return [shower.mark_missing(t) for t in list(reversed(tasks))[:limit]]


@router.delete("/api/show/task/{task_id}")
def api_show_delete(task_id: str):
    count = shower.delete_task(task_id)
    if not count:
        raise HTTPException(404, "记录不存在")
    show_tasks.pop(task_id, None)
    return {"ok": True, "deleted": count}


@router.post("/api/show/index/rebuild")
def api_show_rebuild():
    try:
        return {"count": shower.rebuild_index()}
    except Exception as e:
        raise HTTPException(500, f"重建失败：{e}")