import sys
import os
import threading
import time
import socket
import traceback
from pathlib import Path


# ---------- windowed 模式下 stdout/stderr 重定向到文件 ----------
# PyInstaller console=False 时 sys.stdout/stderr 是 None，print 直接炸
# 所以：只有 PyInstaller frozen + 真没 stderr 才重定向。开发态不管 PyCharm 怎么注入都走 console。
import io as _io
_FROZEN = getattr(sys, 'frozen', False)
_PYTHONW = sys.executable.lower().endswith(('pythonw.exe', 'pythonw'))
_HAS_REAL_STDERR = sys.stderr is not None and getattr(sys.stderr, 'name', None) not in ('<NULL>', 'NUL')
_IS_WINDOWED = (_FROZEN or _PYTHONW) and not _HAS_REAL_STDERR

# 全局 crash handler：任何未捕获异常都落盘（开发态也生效，方便排查）
def _global_crash_handler(etype, value, tb):
    try:
        _dir = Path(sys.executable).parent if _FROZEN else Path(__file__).parent
        _dir = _dir / "data" / "logs"
        _dir.mkdir(parents=True, exist_ok=True)
        with open(_dir / "crash.log", "a", encoding="utf-8") as f:
            f.write("\n" + "=" * 60 + "\n")
            f.write(time.strftime("%Y-%m-%d %H:%M:%S") + "\n")
            traceback.print_exception(etype, value, tb, file=f)
    except Exception:
        pass
sys.excepthook = _global_crash_handler

if _IS_WINDOWED:
    # windowed 模式：重定向到 data/logs/app.log
    try:
        _app_dir = Path(sys.executable).parent
        _log_dir = _app_dir / "data" / "logs"
        _log_dir.mkdir(parents=True, exist_ok=True)
        _log_file = open(_log_dir / "app.log", "a", encoding="utf-8")
        sys.stdout = _log_file
        sys.stderr = _log_file
    except Exception:
        sys.stdout = _io.StringIO()
        sys.stderr = _io.StringIO()
else:
    # 控制台模式（开发态或 PyInstaller console=True）：GBK 降级
    for _stream in (sys.stdout, sys.stderr):
        try:
            if _stream is not None:
                _stream.reconfigure(errors="replace")
        except Exception:
            pass


_startup_t0 = time.perf_counter()

def _log_startup(phase):
    print(f"[boot] +{time.perf_counter()-_startup_t0:6.2f}s  {phase}", flush=True)


_log_startup("Python 就绪")

import uvicorn
_log_startup("uvicorn import 完成")

from db import init_db
_log_startup("db import 完成")

from core.worker import start_worker, manual_pull_worker
_log_startup("worker import 完成")

from core.ftp_server import start_ftp_thread
_log_startup("ftp_server import 完成")

from core.sftp_server import start_sftp_thread
_log_startup("sftp_server import 完成")

from web.app import app
_log_startup("web.app import 完成")

from web import api
_log_startup("web.api import 完成（pandas/openpyxl 延迟加载未触发）")

from web import show_api
_log_startup("web.show_api import 完成（配置查看模块）")

from web import ping_api
_log_startup("web.ping_api import 完成（连通性检测）")

from web import batchpwd_api
_log_startup("web.batchpwd_api import 完成（批量改密）")

app.include_router(api.router)
app.include_router(show_api.router)
app.include_router(ping_api.router)
app.include_router(batchpwd_api.router)


HOST = "127.0.0.1"   # 仅本机可访问
PORT = 49756


def main():
    # 1. 初始化数据库
    _log_startup("init_db() 开始")
    init_db()
    _log_startup("init_db() 完成")

    # 2. 启动后台线程
    threading.Thread(target=start_worker, daemon=True).start()
    threading.Thread(target=manual_pull_worker, daemon=True).start()
    start_ftp_thread()
    start_sftp_thread()

    # 3. 系统托盘（windowed 模式才需要；console 模式有窗口，托盘照样开也无妨）
    try:
        from core.tray import start_tray
        threading.Thread(target=start_tray, daemon=True).start()
        _log_startup("tray 已启动")
    except Exception as e:
        _log_startup(f"tray 跳过（pystray 可能未装）: {e}")

    # 4. 打印访问地址
    _log_startup("URL 探测开始")
    local_ips = ["127.0.0.1"]
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        lip = s.getsockname()[0]
        s.close()
        if lip not in local_ips:
            local_ips.append(lip)
    except Exception:
        pass

    print(f"\n{'='*55}", flush=True)
    print(f"  NetAutoPlat 启动完毕，总耗时 {time.perf_counter()-_startup_t0:.1f}s", flush=True)
    print(f"  访问地址:", flush=True)
    for ip in local_ips:
        print(f"    http://{ip}:{PORT}", flush=True)
    if _IS_WINDOWED:
        print(f"  (无窗口模式，托盘图标右键可打开界面/退出)", flush=True)
    print(f"{'='*55}\n", flush=True)

    # 5. 启动 Web 服务（uvicorn.run 会阻塞在这里直到 Ctrl+C 或进程退出）
    uvicorn.run(app, host=HOST, port=PORT)


if __name__ == "__main__":
    main()
