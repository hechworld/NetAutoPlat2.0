import threading
import time
from pyftpdlib.authorizers import DummyAuthorizer
from pyftpdlib.handlers import FTPHandler
from pyftpdlib.servers import FTPServer
from db import get_settings, log, resolve_path

_ftp_server = None

def run_ftp_server():
    global _ftp_server
    while True:
        try:
            s = get_settings()
            if s.get("ftp_enabled") != "1":
                time.sleep(5)
                continue

            port = int(s.get("ftp_port") or 21)
            user = s.get("ftp_user") or "admin"
            pwd = s.get("ftp_pass") or "CETC28-atc10"
            root = resolve_path(s.get("ftp_root_dir") or "data/ftp_upload")
            root.mkdir(parents=True, exist_ok=True)

            authorizer = DummyAuthorizer()
            authorizer.add_user(user, pwd, str(root), perm="elradfmwMT")

            handler = FTPHandler
            handler.authorizer = authorizer
            handler.banner = "NetAutoPlat FTP Server Ready."
            handler.passive_ports = range(60000, 60010) # 固定数据端口

            _ftp_server = FTPServer(("0.0.0.0", port), handler)
            log(f"[ftp] FTP 服务启动，端口: {port}, 目录: {root}", channel="system")
            _ftp_server.serve_forever()
        except Exception as e:
            log(f"[ftp] 启动失败: {e}", channel="system")
            time.sleep(10)
        finally:
            _ftp_server = None

def start_ftp_thread():
    threading.Thread(target=run_ftp_server, daemon=True).start()

def reload_ftp_server():
    global _ftp_server
    if _ftp_server:
        log("[ftp] 配置变更，重启 FTP...", channel="system")
        _ftp_server.close_all()