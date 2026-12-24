# -*- coding: utf-8 -*-
"""交换机只读命令采集与归档。

与"配置下发"完全独立：
  - 只在用户视图执行命令，绝不进入 config 模式
  - 命令受只读白名单约束（支持厂商缩写 dis / sh）
  - 回显按「设备名_命令_时间.txt」写入 data/show/，并维护 data/show/_index.json
"""
import json
import os
import re
import threading
from datetime import datetime
from pathlib import Path

import netmiko

from core.sha1_kex_patch import enable_sha1_kex
from db import get_settings, log, resolve_path
from db.base import BASE_DIR

# 老设备（华为/H3C/锐捷）只支持 SHA1 算法，必须在建连前补丁
enable_sha1_kex()

INDEX_FILE = "_index.json"
INDEX_VERSION = 1
INDEX_LOCK = threading.Lock()

# 完整命令白名单（除 display/show 家族外的只读命令）
_EXACT_ALLOWED = {"dir", "more", "ping", "ping6", "tracert", "traceroute"}
# 会破坏"一条命令"语义的字符，直接拦截（防止拼接多条命令）
_ILLEGAL_CHARS = ("\n", "\r", ";", "&")

_BAD_NAME_CHARS = re.compile(r'[\\/:*?"<>|\s]+')
_RESERVED_NAMES = ({"CON", "PRN", "AUX", "NUL"}
                   | {f"COM{i}" for i in range(1, 10)}
                   | {f"LPT{i}" for i in range(1, 10)})
_STAMP_RE = re.compile(r"_(\d{8}_\d{6})(?:-\d+)?\.txt$", re.IGNORECASE)
# 文件名里的命令段从这些词开始（用于重建索引时切分设备名与命令）
_CMD_HEAD_RE = re.compile(r"_(display|dis|show|sh|dir|more|ping6|ping|tracert|traceroute)(?=_|$)",
                          re.IGNORECASE)


# ==================== 只读命令校验 ====================

def check_command(command):
    """校验是否为只读命令，返回 (是否允许, 拒绝原因)。

    缩写规则（只判第一个词）：
      - 是 "display" 的前缀且长度 >= 3  -> dis / disp / displa ...
      - 是 "show" 的前缀且长度 >= 2     -> sh / sho ...
    方向是"用户输入是否为 show 的前缀"，因此 shutdown 之类不会被 sh 放行。
    """
    cmd = (command or "").strip()
    if not cmd:
        return False, "命令为空"
    for ch in _ILLEGAL_CHARS:
        if ch in cmd:
            return False, "命令包含换行、分号或 &，已拦截（防止拼接多条命令）"
    head = cmd.split()[0].lower()
    if head in _EXACT_ALLOWED:
        return True, ""
    if len(head) >= 3 and "display".startswith(head):
        return True, ""
    if len(head) >= 2 and "show".startswith(head):
        return True, ""
    return False, (f"只允许只读命令：display/dis、show/sh、dir、more、ping、tracert，"
                   f"已拒绝「{head}」")


# ==================== 设备连接与命令执行 ====================

def _driver_for(vendor):
    v = str(vendor or "").lower()
    if "huawei" in v or "华为" in v:
        return "huawei"
    if "cisco" in v or "思科" in v:
        return "cisco_ios"
    return "hp_comware"


def _conn_params(device):
    return {
        "device_type": _driver_for(device.get("vendor")),
        "host": device.get("host", ""),
        "username": device.get("username", ""),
        "password": device.get("password", ""),
        "port": int(device.get("port") or 22),
        "timeout": 30,
        "conn_timeout": 15,
        "read_timeout_override": 120,
        "fast_cli": False,
        "global_delay_factor": 2,
    }


def run_command(device, command, read_timeout=60):
    """在用户视图执行一条只读命令，返回 (是否成功, 回显或错误信息)。

    不调用 enable() / config_mode()：Comware、VRP 在用户视图即可执行 display 类命令，
    少一步登录动作也少一层"误入配置模式"的风险。
    """
    conn = None
    try:
        conn = netmiko.ConnectHandler(**_conn_params(device))
        out = conn.send_command(command, read_timeout=read_timeout,
                                cmd_verify=False, strip_prompt=True, strip_command=True)
        text = (out or "").replace("\r\n", "\n").replace("\r", "\n")
        return True, text
    except netmiko.NetmikoAuthenticationException:
        return False, "认证失败（用户名或密码错误）"
    except netmiko.NetmikoTimeoutException as e:
        return False, f"连接或读取超时：{e}"
    except Exception as e:
        return False, f"执行异常：{type(e).__name__}: {e}"
    finally:
        try:
            if conn:
                conn.disconnect()
        except Exception:
            pass


# ==================== 归档写盘 ====================

def store_dir():
    return resolve_path(get_settings().get("show_store_dir") or "data/show")


def _safe_part(raw, limit):
    """把设备名/命令清洗成合法的 Windows 文件名片段"""
    s = _BAD_NAME_CHARS.sub("_", str(raw or "")).strip("._ ")
    if not s:
        s = "unknown"
    if s.upper() in _RESERVED_NAMES:
        s = "_" + s
    if len(s) > limit:
        s = s[:limit]
    return s


def build_filename(device_name, command, stamp):
    return f"{_safe_part(device_name, 60)}_{_safe_part(command, 48)}_{stamp}.txt"


def write_echo(device, command, content, stamp):
    """把一次回显写入归档目录，返回 (相对 BASE_DIR 的路径 或 None, 错误信息)"""
    try:
        target = store_dir()
        target.mkdir(parents=True, exist_ok=True)
        base = build_filename(device.get("name"), command, stamp)
        path = target / base
        # 同一秒内重复执行不覆盖已有记录，追加 -1、-2
        seq = 1
        while path.exists():
            path = target / f"{Path(base).stem}-{seq}.txt"
            seq += 1
        path.write_text(content if content else "", encoding="utf-8", errors="replace")
        try:
            rel = path.relative_to(BASE_DIR).as_posix()
        except ValueError:
            rel = path.as_posix()
        return rel, ""
    except Exception as e:
        return None, f"{type(e).__name__}: {e}"


# ==================== 索引维护 ====================

def index_path():
    return store_dir() / INDEX_FILE


def load_index():
    p = index_path()
    if not p.exists():
        return {"version": INDEX_VERSION, "tasks": []}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or not isinstance(data.get("tasks"), list):
            raise ValueError("结构异常")
        return data
    except Exception as e:
        log(f"[查看] 索引损坏，按空索引继续：{e}", channel="system", level="warn")
        return {"version": INDEX_VERSION, "tasks": []}


def _save_index(data):
    """先写临时文件再原子替换，避免进程中断留下半截 JSON"""
    target = store_dir()
    target.mkdir(parents=True, exist_ok=True)
    tmp = target / (INDEX_FILE + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, index_path())


def append_task(record):
    with INDEX_LOCK:
        data = load_index()
        data["tasks"].append(record)
        _save_index(data)
    return record


def mark_missing(task):
    """索引里记录的文件若被手工删除，标记出来而不是报错"""
    for dev in task.get("devices", []):
        f = dev.get("file")
        dev["missing"] = bool(f) and not resolve_path(f).exists()
    return task


def delete_task(task_id):
    """删除一批采集记录及其归档文件，返回删除的批次数"""
    with INDEX_LOCK:
        data = load_index()
        keep, removed = [], []
        for t in data.get("tasks", []):
            (removed if t.get("task_id") == task_id else keep).append(t)
        if not removed:
            return 0
        for t in removed:
            for dev in t.get("devices", []):
                f = dev.get("file")
                if not f:
                    continue
                p = resolve_path(f)
                try:
                    if p.exists():
                        p.unlink()
                except Exception as e:
                    log(f"[查看] 删除归档文件失败 {p}：{e}", channel="system", level="error")
        data["tasks"] = keep
        _save_index(data)
        return len(removed)


def _known_device_names():
    """重建索引时用于从文件名反推设备名（比按 _ 切分准确）"""
    try:
        from db import switch
        return {_safe_part(d["name"], 60): d for d in switch.list_devices()}
    except Exception:
        return {}


def _split_stem(stem, known):
    """从文件名反推 (设备名, 命令)：优先匹配现存设备名，退化为按命令首词切分"""
    for safe_name in sorted(known, key=len, reverse=True):
        if stem.startswith(safe_name + "_"):
            return known[safe_name]["name"], stem[len(safe_name) + 1:]
    m = _CMD_HEAD_RE.search(stem)
    if m:
        return stem[:m.start()], stem[m.start() + 1:]
    parts = stem.split("_", 1)
    return parts[0], (parts[1] if len(parts) > 1 else "")


def rebuild_index():
    """按归档目录里的 .txt 文件重建索引（手工删改文件后的自愈手段）"""
    known = _known_device_names()
    groups = {}
    with INDEX_LOCK:
        target = store_dir()
        if target.exists():
            for p in target.iterdir():
                if not (p.is_file() and p.suffix.lower() == ".txt"):
                    continue
                m = _STAMP_RE.search(p.name)
                stamp = m.group(1) if m else "unknown"
                groups.setdefault(stamp, []).append(p)

        tasks = []
        for stamp, files in groups.items():
            try:
                started = datetime.strptime(stamp, "%Y%m%d_%H%M%S").strftime("%Y-%m-%d %H:%M:%S")
            except ValueError:
                started = ""
            devices, commands = [], set()
            for p in files:
                # 重建出来的记录没有真实设备 ID，用负数占位，保证前端仍可按 id 取回显
                synth_id = -(len(devices) + 1)
                stem = p.name[:-4]
                stem = re.sub(r"_\d{8}_\d{6}(-\d+)?$", "", stem)
                name, command = _split_stem(stem, known)
                if command:
                    commands.add(command)
                try:
                    rel = p.relative_to(BASE_DIR).as_posix()
                except ValueError:
                    rel = p.as_posix()
                devices.append({
                    "id": synth_id, "name": name, "host": "", "ok": True,
                    "file": rel, "size": p.stat().st_size,
                })
            tasks.append({
                "task_id": f"rebuild_{stamp}",
                "command": " / ".join(sorted(commands)) if commands else "",
                "started_at": started,
                "finished_at": "",
                "total": len(devices),
                "ok": len(devices),
                "devices": devices,
                "rebuilt": True,
            })
        tasks.sort(key=lambda t: t.get("started_at") or "")
        _save_index({"version": INDEX_VERSION, "tasks": tasks})
        return len(tasks)