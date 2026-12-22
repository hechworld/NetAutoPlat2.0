import sqlite3
import logging
import sys
import hashlib
import threading
from pathlib import Path
from logging.handlers import TimedRotatingFileHandler
from contextlib import contextmanager
from datetime import datetime
from collections import deque

# 兼容打包后的路径
if getattr(sys, 'frozen', False):
    BASE_DIR = Path(sys.executable).parent
else:
    BASE_DIR = Path(__file__).parent.parent

DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "netcfg.db"
LOGS_DIR = DATA_DIR / "logs"

PATH_KEYS = ("fw_incoming_dir", "fw_store_dir", "sw_store_dir", "linux_store_dir", "backup_dir", "ftp_root_dir", "show_store_dir")


def resolve_path(p):
    """相对路径按 BASE_DIR 解析，绝对路径原样返回，保证程序可整体迁移到任意盘符"""
    path = Path(p)
    return path if path.is_absolute() else (BASE_DIR / path)


def _as_relative(p):
    """把位于某安装目录 data/ 下的绝对路径转成相对路径；其余自定义绝对路径保持不变"""
    path = Path(p)
    if not path.is_absolute():
        return str(path)
    parts = path.parts
    for i, part in enumerate(parts):
        if part.lower() == "data":
            return "/".join(parts[i:])
    return str(path)


DEFAULT_SETTINGS = {
    "pull_enabled": "1", "pull_interval": "24", "pull_concurrency": "1",
    "ingest_enabled": "1", "min_age_sec": "3",
    "fw_incoming_dir": "data/incoming",
    "fw_store_dir": "data/configs/firewall",
    "sw_store_dir": "data/configs/switch",
    "linux_store_dir": "data/configs/linux",
    "show_store_dir": "data/show",
    "backup_dir": "data/backups/system", # 系统备份目录
    "linux_default_paths": "/etc/fstab\n/etc/hosts\n/etc/resolv.conf",
    "ftp_enabled": "1", "ftp_port": "21",
    "ftp_user": "FTPadmin", "ftp_pass": "CETC28-atc10",
    "ftp_root_dir": "data/ftp_upload",
    "sftp_enabled": "1", "sftp_port": "2222",
    "sftp_user": "FTPadmin", "sftp_pass": "CETC28-atc10"
}

_logs = deque(maxlen=500)
_pull_logs = deque(maxlen=500)
_deploy_logs = deque(maxlen=500)
_system_logs = deque(maxlen=500)
# 全局自增序号：多通道合并时按序号排序，保证同一秒内的先后顺序不乱
_seq = 0
_log_lock = threading.Lock()
_init_lock = threading.Lock()
_file_logger = None

def init_logging():
    global _file_logger
    # 多线程（worker / ftp）会同时首次调用 log()，必须加锁避免重复创建 Handler
    with _init_lock:
        if _file_logger: return
        LOGS_DIR.mkdir(parents=True, exist_ok=True)
        log_file = LOGS_DIR / "NetAutoPlat.log"
        _file_logger = logging.getLogger("NetAutoPlat")
        _file_logger.setLevel(logging.INFO)
        if not _file_logger.handlers:
            handler = TimedRotatingFileHandler(log_file, when="midnight", interval=1, backupCount=30, encoding="utf-8")
            handler.setFormatter(logging.Formatter('%(asctime)s - %(message)s', datefmt='%Y-%m-%d %H:%M:%S'))
            _file_logger.addHandler(handler)

def log(msg: str, channel: str = "pull"):
    """channel: pull=拉取/接收, deploy=配置下发, system=服务自身运行信息"""
    global _seq
    init_logging()
    ts = datetime.now().strftime("%H:%M:%S")
    line = f"{ts} {msg}"
    with _log_lock:
        _seq += 1
        item = (_seq, line)
        _logs.append(item)  # 全量日志
        if channel == "deploy":
            _deploy_logs.append(item)
        elif channel == "system":
            _system_logs.append(item)
        else:
            _pull_logs.append(item)
    print(line)
    if _file_logger:
        _file_logger.info(msg) # 存入文件


def _flat(items):
    return [line for _, line in items]


def get_logs(channel: str = "all"):
    with _log_lock:
        if channel == "deploy":
            return _flat(_deploy_logs)
        if channel == "pull":
            # 拉取日志附带 FTP/SFTP 等接收侧的服务信息；
            # 按写入序号合并，不能用字符串 sorted（同秒内会把“开始”排到“完成”后面）
            merged = sorted(list(_pull_logs) + list(_system_logs), key=lambda x: x[0])
            return _flat(merged)
        return _flat(_logs)

def get_db():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

@contextmanager
def db_session():
    conn = get_db()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()

def init_db():
    with db_session() as c:
        # 1. 设置表
        c.execute("CREATE TABLE IF NOT EXISTS settings (k TEXT PRIMARY KEY, v TEXT)")
        for k, v in DEFAULT_SETTINGS.items():
            c.execute("INSERT OR IGNORE INTO settings(k, v) VALUES (?, ?)", (k, v))

        # 2. 三张独立资产表
        for dev_type in ["firewall", "switch", "linux"]:
            c.execute(f"""
                CREATE TABLE IF NOT EXISTS {dev_type}_devices (
                    id INTEGER PRIMARY KEY,
                    name TEXT UNIQUE NOT NULL, host TEXT, port INTEGER DEFAULT 22,
                    username TEXT, password TEXT, command TEXT, vendor TEXT,
                    schedule_mode TEXT DEFAULT 'scheduled', enabled INTEGER DEFAULT 1
                )
            """)
            # 3. 三张独立配置表
            c.execute(f"""
                CREATE TABLE IF NOT EXISTS {dev_type}_configs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    device_id INTEGER NOT NULL,
                    version INTEGER NOT NULL,
                    sha256 TEXT NOT NULL,
                    stored_path TEXT NOT NULL,
                    source TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(device_id) REFERENCES {dev_type}_devices(id) ON DELETE CASCADE
                )
            """)
            # 【核心补丁】：自动为老表添加 version 字段
            try:
                c.execute(f"ALTER TABLE {dev_type}_configs ADD COLUMN version INTEGER DEFAULT 1")
            except sqlite3.OperationalError:
                pass # 字段已存在，忽略

        # 防火墙资产增加传输方式（ftp / sftp）
        try:
            c.execute("ALTER TABLE firewall_devices ADD COLUMN protocol TEXT DEFAULT 'ftp'")
        except sqlite3.OperationalError:
            pass # 字段已存在，忽略

        # 4. 路径迁移：把历史版本写入的绝对路径改为相对路径，换盘/换机器后不再依赖旧盘符
        for k in PATH_KEYS:
            row = c.execute("SELECT v FROM settings WHERE k=?", (k,)).fetchone()
            if row:
                rel = _as_relative(row["v"])
                if rel != row["v"]:
                    c.execute("UPDATE settings SET v=? WHERE k=?", (rel, k))
        for dev_type in ["firewall", "switch", "linux"]:
            rows = c.execute(f"SELECT id, stored_path FROM {dev_type}_configs").fetchall()
            for r in rows:
                rel = _as_relative(r["stored_path"])
                if rel != r["stored_path"]:
                    c.execute(f"UPDATE {dev_type}_configs SET stored_path=? WHERE id=?", (rel, r["id"]))

# --- 核心通用算法 ---

def get_next_available_id(cursor, table_name):
    rows = cursor.execute(f"SELECT id FROM {table_name} ORDER BY id").fetchall()
    existing = {r["id"] for r in rows}
    next_id = 1
    while next_id in existing:
        next_id += 1
    return next_id

def save_history_record(cursor, table_name, device_id, content, source, target_dir, prefix_name):
    sha = hashlib.sha256(content if isinstance(content, bytes) else content.encode('utf-8')).hexdigest()

    last = cursor.execute(f"SELECT sha256, version FROM {table_name} WHERE device_id=? ORDER BY version DESC LIMIT 1",
                          (device_id,)).fetchone()

    if last and last["sha256"] == sha:
        # 内容与上一版完全一致：不落盘、不新增记录，避免版本号虚增和重复文件
        return {"id": None, "version": last["version"], "changed": False}

    current_version = (last["version"] + 1) if last else 1

    dev_dir = resolve_path(target_dir)
    dev_dir.mkdir(parents=True, exist_ok=True)

    ts = datetime.now().strftime("%Y%m%d%H%M%S")
    ext = ".cfg" if isinstance(content, str) else ".zip"
    filename = f"{prefix_name}_v{current_version}_{ts}{ext}"
    path = dev_dir / filename

    if isinstance(content, str):
        path.write_text(content, encoding="utf-8", errors="replace")
    else:
        path.write_bytes(content)

    # 位于程序目录内的文件存相对路径，保证换盘后仍可访问
    try:
        stored_path = path.relative_to(BASE_DIR).as_posix()
    except ValueError:
        stored_path = str(path)

    cur = cursor.execute(
        f"INSERT INTO {table_name}(device_id, version, sha256, stored_path, source, created_at) VALUES (?,?,?,?,?,?)",
        (device_id, current_version, sha, stored_path, source, datetime.now().isoformat(timespec="seconds"))
    )

    all_records = cursor.execute(f"SELECT id, stored_path FROM {table_name} WHERE device_id=? ORDER BY version DESC",
                                 (device_id,)).fetchall()
    if len(all_records) > 5:
        for old in all_records[5:]:
            old_p = resolve_path(old["stored_path"])
            if old_p.exists(): old_p.unlink()
            cursor.execute(f"DELETE FROM {table_name} WHERE id=?", (old["id"],))

    return {"id": cur.lastrowid, "version": current_version, "changed": True}

def get_settings():
    with db_session() as c:
        return {r["k"]: r["v"] for r in c.execute("SELECT k, v FROM settings").fetchall()}

def update_settings(d: dict):
    with db_session() as c:
        for k, v in d.items():
            c.execute("INSERT INTO settings(k, v) VALUES (?, ?) ON CONFLICT(k) DO UPDATE SET v=excluded.v", (k, str(v)))