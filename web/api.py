from fastapi import APIRouter, HTTPException, UploadFile, File, Body
from fastapi.responses import FileResponse, PlainTextResponse, StreamingResponse
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import io
import threading
import uuid
import time

# pandas / openpyxl 延迟加载：这俩巨头只在 Excel 模板/导入时才用，
# 放模块顶层会让 PyInstaller 打包后的启动时间被 Win Defender 扫描拖到分钟级

from db import get_settings, update_settings, log, db_session, get_logs, resolve_path
from db import firewall, switch, linux
from core.worker import trigger_switch, trigger_linux, trigger_manual_pull
from core.ftp_server import reload_ftp_server
from core.sftp_server import reload_sftp_server
from core.receiver import ingest_once
from core.deployer import deploy_config

router = APIRouter()
deploy_tasks = {}


class DeviceIn(BaseModel):
    id: Optional[int] = None
    name: str
    host: Optional[str] = ""
    port: int = 22
    username: Optional[str] = ""
    password: Optional[str] = ""
    command: Optional[str] = ""
    vendor: Optional[str] = ""
    protocol: str = "ftp"
    schedule_mode: str = "scheduled"
    enabled: bool = True


class DeployIn(BaseModel):
    device_ids: List[int]
    config_text: str


# ==================== 看板与配置 ====================
@router.get("/api/dashboard/{dev_type}")
def api_dashboard(dev_type: str):
    if dev_type == "firewall": return firewall.get_dashboard_data()
    if dev_type == "switch": return switch.get_dashboard_data()
    if dev_type == "linux": return linux.get_dashboard_data()
    return []


@router.get("/api/configs/{dev_type}/{config_id}/content")
def api_config_content(dev_type: str, config_id: int):
    with db_session() as c:
        row = c.execute(f"SELECT stored_path FROM {dev_type}_configs WHERE id=?", (config_id,)).fetchone()
    if not row: raise HTTPException(404, "配置不存在")
    p = resolve_path(row["stored_path"])
    if not p.exists(): raise HTTPException(404, "文件丢失")

    if p.suffix.lower() in ('.zip', '.enc', '.tar', '.gz', '.rar'):
        return PlainTextResponse(
            f'<a href="/api/configs/{dev_type}/{config_id}/download" style="display:inline-block;padding:10px 20px;background:#2563eb;color:#fff;text-decoration:none;border-radius:6px;">点击下载压缩包 ({p.name})</a>')
    return PlainTextResponse(p.read_text(encoding="utf-8", errors="replace"))


@router.get("/api/configs/{dev_type}/{config_id}/download")
def api_config_download(dev_type: str, config_id: int):
    with db_session() as c:
        row = c.execute(f"SELECT stored_path FROM {dev_type}_configs WHERE id=?", (config_id,)).fetchone()
    p = resolve_path(row["stored_path"]) if row else None
    if not p or not p.exists(): raise HTTPException(404, "文件丢失")
    return FileResponse(p, filename=p.name)


# ==================== 资产清单 ====================
@router.get("/api/devices/{dev_type}")
def api_list_devices(dev_type: str):
    if dev_type == "firewall": return firewall.list_devices()
    if dev_type == "switch": return switch.list_devices()
    if dev_type == "linux": return linux.list_devices()
    raise HTTPException(400, "未知设备类型")


@router.post("/api/devices/{dev_type}")
def api_create_device(dev_type: str, d: DeviceIn):
    try:
        if dev_type == "firewall":
            did = firewall.create_device(d.model_dump())
        elif dev_type == "switch":
            did = switch.create_device(d.model_dump())
        elif dev_type == "linux":
            did = linux.create_device(d.model_dump())
        else:
            raise HTTPException(400, "未知设备类型")
        return {"id": did}
    except Exception as e:
        raise HTTPException(400, str(e))


@router.put("/api/devices/{dev_type}/{dev_id}")
def api_update_device(dev_type: str, dev_id: int, d: DeviceIn):
    try:
        if dev_type not in ("firewall", "switch", "linux"):
            raise HTTPException(400, "未知设备类型")
        # 更新前先确认记录存在，避免“更新到不存在的记录也返回成功”的假保存
        with db_session() as c:
            if not c.execute(f"SELECT 1 FROM {dev_type}_devices WHERE id=?", (dev_id,)).fetchone():
                raise HTTPException(400, f"设备 ID {dev_id} 不存在，请清空 ID 后重新保存")
        if dev_type == "firewall":
            firewall.update_device(dev_id, d.model_dump())
        elif dev_type == "switch":
            switch.update_device(dev_id, d.model_dump())
        else:
            linux.update_device(dev_id, d.model_dump())
        return {"ok": True}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(400, str(e))


@router.delete("/api/devices/{dev_type}/{dev_id}")
def api_delete_device(dev_type: str, dev_id: int):
    if dev_type == "firewall":
        firewall.delete_device(dev_id)
    elif dev_type == "switch":
        switch.delete_device(dev_id)
    elif dev_type == "linux":
        linux.delete_device(dev_id)
    return {"ok": True}


@router.post("/api/devices/{dev_type}/delete_batch")
def api_delete_batch(dev_type: str, ids: List[int] = Body(...)):
    try:
        for did in ids:
            if dev_type == "firewall":
                firewall.delete_device(did)
            elif dev_type == "switch":
                switch.delete_device(did)
            elif dev_type == "linux":
                linux.delete_device(did)
        return {"ok": True, "count": len(ids)}
    except Exception as e:
        raise HTTPException(400, str(e))


# ==================== 动作与拉取 ====================
@router.post("/api/actions/ingest")
def api_ingest(): return {"count": ingest_once()}


@router.post("/api/actions/pull/{dev_type}")
def api_pull(dev_type: str):
    if dev_type == "switch":
        trigger_switch.set()
    elif dev_type == "linux":
        trigger_linux.set()
    else:
        raise HTTPException(400, "不支持的类型")
    return {"ok": True}


@router.post("/api/actions/pull_single/{dev_type}/{dev_id}")
def api_pull_single(dev_type: str, dev_id: int):
    trigger_manual_pull(dev_type, dev_id)
    return {"ok": True}


class PullSelectedBody(BaseModel):
    ids: List[int] = []


@router.post("/api/actions/pull_selected/{dev_type}")
def api_pull_selected(dev_type: str, body: PullSelectedBody):
    """按勾选的设备逐台入队拉取，不区分启用状态与计划模式"""
    if dev_type not in ("switch", "linux"):
        raise HTTPException(400, "不支持的类型")
    if not body.ids:
        raise HTTPException(400, "请先勾选要拉取的设备")
    for dev_id in body.ids:
        trigger_manual_pull(dev_type, dev_id)
    log(f"[批量拉取] 已提交 {len(body.ids)} 台{'交换机' if dev_type == 'switch' else 'Linux'}", channel="system")
    return {"ok": True, "count": len(body.ids)}


# ==================== 配置下发 ====================
def _background_deploy(task_id, device_ids, config_text):
    for did in device_ids:
        dev = next((d for d in switch.list_devices() if d["id"] == did), None)
        if not dev:
            deploy_tasks[task_id]["results"].append(
                {"name": f"未知ID {did}", "ip": "", "status": "error", "msg": "设备不存在"})
            continue
        res = {"name": dev["name"], "ip": dev["host"], "status": "running", "msg": "正在连接并下发..."}
        deploy_tasks[task_id]["results"].append(res)
        success, msg = deploy_config(dev, config_text)
        res["status"] = "success" if success else "error"
        res["msg"] = msg
        log(f"[deploy] {dev['name']} ({dev['host']}): {'✅成功' if success else '❌失败 - ' + msg}",
            channel="deploy", level="info" if success else "error")
    deploy_tasks[task_id]["status"] = "completed"


@router.post("/api/switch/deploy")
def api_deploy_switch(data: DeployIn):
    if not data.device_ids or not data.config_text.strip():
        raise HTTPException(400, "请选择设备并输入配置内容")
    task_id = str(uuid.uuid4())
    deploy_tasks[task_id] = {"status": "running", "results": []}
    threading.Thread(target=_background_deploy, args=(task_id, data.device_ids, data.config_text),
                     daemon=True).start()
    return {"task_id": task_id}


@router.get("/api/switch/deploy/status/{task_id}")
def api_deploy_status(task_id: str):
    if task_id not in deploy_tasks: raise HTTPException(404, "任务不存在")
    return deploy_tasks[task_id]


# ==================== 系统设置与日志 ====================
@router.get("/api/settings")
def api_get_settings():
    try:
        return get_settings()
    except Exception as e:
        log(f"[api] 获取设置报错: {e}", level="error")
        raise HTTPException(500, str(e))


@router.post("/api/settings")
def api_set_settings(body: dict):
    update_settings(body)
    reload_ftp_server()
    reload_sftp_server()
    return {"ok": True}


@router.get("/api/logs")
def api_logs(channel: str = "all"):
    return get_logs(channel)


# ==================== FTP 接收文件 ====================
@router.get("/api/ftp_files")
def api_ftp_files():
    s = get_settings()
    root = resolve_path(s.get("ftp_root_dir", "data/ftp_upload"))
    if not root.exists(): return []
    files = []
    for p in root.iterdir():
        if p.is_file() and not p.name.startswith("."):
            stat = p.stat()
            files.append({"name": p.name, "size": stat.st_size,
                          "mtime": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S")})
    files.sort(key=lambda x: x["mtime"], reverse=True)
    return files


@router.get("/api/ftp_files/download")
def api_ftp_download(name: str):
    s = get_settings()
    root = resolve_path(s.get("ftp_root_dir", "data/ftp_upload"))
    file_path = root / name
    if not file_path.exists() or not file_path.is_file(): raise HTTPException(404, "文件不存在")
    return FileResponse(file_path, filename=name)


# ==================== Excel 导入导出 ====================
@router.get("/api/template/{dev_type}")
def api_download_template(dev_type: str):
    # 依赖缺失时给出明确提示，而不是抛出裸 500 让前端只看到 "Internal Server Error"
    try:
        import pandas as pd                              # 延迟加载
        from openpyxl.utils import get_column_letter      # 延迟加载
        from openpyxl.worksheet.datavalidation import DataValidation  # 延迟加载
    except Exception as e:
        import traceback as _tb
        log(f"[template] 依赖加载失败: {e}\n{_tb.format_exc()}", channel="system", level="error")
        raise HTTPException(500, f"服务端缺少依赖（pandas/openpyxl）：{e}")
    scp_col = "SCP路径（华三 flash:/startup.cfg；华为 flash:/vrpcfg.zip）"
    if dev_type == "firewall":
        df = pd.DataFrame(
            [{"设备ID(可留空)": "", "设备名称": "sangfor_fw01", "IP地址": "10.0.0.1", "厂商": "深信服",
              "传输方式（FTP/SFTP）": "FTP", "启用（1=启用, 0=停用）": 1}])
    elif dev_type == "switch":
        df = pd.DataFrame(
            [{"设备ID(可留空)": "", "设备名称": "h3c_core", "IP地址": "10.0.0.2", "厂商": "H3C", "端口": 22,
              "用户名": "admin", "密码": "password", scp_col: "flash:/startup.cfg",
              "计划（定时/手工）": "定时", "启用（1=启用, 0=停用）": 1}])
    else:
        df = pd.DataFrame(
            [{"设备ID(可留空)": "", "设备名称": "app_server", "IP地址": "10.0.0.50", "端口": 22, "用户名": "root",
              "密码": "password", "计划（定时/手工）": "定时", "启用（1=启用, 0=停用）": 1}])
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name="资产清单")
        if dev_type == "firewall":
            pd.DataFrame({"推荐品牌": ["深信服", "奇安信", "山石网科"]}).to_excel(
                writer, index=False, sheet_name="推荐品牌")
        elif dev_type == "switch":
            pd.DataFrame([
                {"厂商": "华为", "常用路径": "flash:/vrpcfg.zip",
                 "查看当前配置路径的命令": "display startup（看“下一次启动配置文件”）  或  dir flash:"},
                {"厂商": "华为", "常用路径": "cfcard:/vrpcfg.zip",
                 "查看当前配置路径的命令": "display startup  或  dir cfcard:"},
                {"厂商": "华三", "常用路径": "flash:/startup.cfg",
                 "查看当前配置路径的命令": "display startup  或  dir flash:"},
                {"厂商": "说明", "常用路径": "以上仅为常见默认值，不等于绝对路径",
                 "查看当前配置路径的命令": "请以设备 display startup 的实际输出为准"},
            ]).to_excel(writer, index=False, sheet_name="路径参考")

            # SCP 路径列加下拉可选，同时允许手工输入其他路径
            ws = writer.sheets["资产清单"]
            col = get_column_letter(list(df.columns).index(scp_col) + 1)
            dv = DataValidation(
                type="list",
                formula1='"flash:/vrpcfg.zip,cfcard:/vrpcfg.zip,flash:/startup.cfg"',
                allow_blank=True, showErrorMessage=False)
            ws.add_data_validation(dv)
            dv.add(f"{col}2:{col}200")
    output.seek(0)
    return StreamingResponse(output, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                             headers={"Content-Disposition": f"attachment; filename={dev_type}_template.xlsx"})


def _norm_headers(row):
    """把“计划（定时/手工）”这类带备注的表头还原为基础字段名，兼容新旧模板"""
    out = {}
    for k, v in row.items():
        base = str(k).split("(")[0].split("（")[0].strip()
        out[base] = v
    return out


def _parse_schedule_mode(v):
    return "manual" if str(v).strip().lower() in ("手工", "手动", "manual") else "scheduled"


def _parse_port(v, default=22):
    """端口列留空或填了非数字时都回退默认值，避免整个导入因一行数据失败"""
    try:
        if v is None or str(v).strip() in ("", "nan", "None"):
            return default
        return int(float(v))
    except (TypeError, ValueError):
        return default


def _parse_enabled(v):
    import pandas as pd  # 延迟加载
    if isinstance(v, str):
        return v.strip().lower() not in ("0", "否", "停用", "false", "no", "")
    return bool(v) if pd.notna(v) else True


@router.post("/api/import/{dev_type}")
async def api_import_devices(dev_type: str, file: UploadFile = File(...)):
    try:
        import pandas as pd  # 延迟加载（放进 try 内，缺失时也能返回明确错误）
        contents = await file.read()
        df = pd.read_excel(io.BytesIO(contents))
        count = 0
        for _, raw in df.iterrows():
            row = _norm_headers(raw)
            name = str(row.get("设备名称", "")).strip()
            if not name or name == 'nan': continue
            # _norm_headers 会把“设备ID(可留空)”还原成“设备ID”，这里必须用基础名
            dev_id = row.get("设备ID")
            try:
                dev_id = int(dev_id) if pd.notna(dev_id) and str(dev_id).strip() != "" else None
            except (TypeError, ValueError):
                dev_id = None
            d = {
                "id": dev_id, "name": name, "host": str(row.get("IP地址", "")),
                "port": _parse_port(row.get("端口")),
                "username": str(row.get("用户名", "")), "password": str(row.get("密码", "")),
                "command": str(row.get("SCP路径", "")), "vendor": str(row.get("厂商", "")),
                "protocol": (str(row.get("传输方式", "ftp")).strip().lower() or "ftp"),
                "schedule_mode": _parse_schedule_mode(row.get("计划", "scheduled")),
                "enabled": _parse_enabled(row.get("启用", 1))
            }
            for k, v in d.items():
                if v == 'nan': d[k] = ""
            try:
                if dev_type == "firewall":
                    firewall.create_device(d)
                elif dev_type == "switch":
                    switch.create_device(d)
                elif dev_type == "linux":
                    linux.create_device(d)
                count += 1
            except Exception:
                if dev_type == "firewall":
                    firewall.update_device(dev_id, d)
                elif dev_type == "switch":
                    switch.update_device(dev_id, d)
                elif dev_type == "linux":
                    linux.update_device(dev_id, d)
        return {"count": count}
    except Exception as e:
        import traceback as _tb
        log(f"[import] {dev_type} 导入失败: {e}\n{_tb.format_exc()}", channel="system", level="error")
        raise HTTPException(400, f"解析失败: {e}")