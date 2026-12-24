import errno
import os
import socket
import threading
import time
from pathlib import Path

import paramiko

from db import get_settings, log, resolve_path

HOST_KEY_FILE = "data/sftp_host_key"

_server_socket = None
_stop_event = threading.Event()


class _AuthServer(paramiko.ServerInterface):
    """只允许密码登录，账号密码取自设置"""

    def __init__(self, username, password):
        self.username = username
        self.password = password

    def check_auth_password(self, username, password):
        if username == self.username and password == self.password:
            return paramiko.AUTH_SUCCESSFUL
        return paramiko.AUTH_FAILED

    def get_allowed_auths(self, username):
        return "password"

    def check_channel_request(self, kind, chanid):
        if kind == "session":
            return paramiko.OPEN_SUCCEEDED
        return paramiko.OPEN_FAILED_ADMINISTRATIVELY_PROHIBITED


class _SFTPHandle(paramiko.SFTPHandle):
    def stat(self):
        try:
            return paramiko.SFTPAttributes.from_stat(os.stat(self.filename))
        except OSError as e:
            return paramiko.SFTPServer.convert_errno(e.errno)


class _SFTPInterface(paramiko.SFTPServerInterface):
    """把客户端限制在接收目录内，支持上传/下载/改名/删除/建目录"""

    def __init__(self, server, root):
        super().__init__(server)
        self.root = Path(root).resolve()

    def _p(self, path):
        p = (self.root / str(path).lstrip("/\\")).resolve()
        if p != self.root and self.root not in p.parents:
            raise OSError(errno.EACCES, "Access denied")
        return p

    @staticmethod
    def _err(e):
        return paramiko.SFTPServer.convert_errno(getattr(e, "errno", None) or errno.EFAULT)

    def list_folder(self, path):
        try:
            folder = self._p(path)
            result = []
            for name in os.listdir(folder):
                try:
                    attr = paramiko.SFTPAttributes.from_stat(os.lstat(folder / name))
                except OSError:
                    continue
                attr.filename = name
                result.append(attr)
            return result
        except OSError as e:
            return self._err(e)

    def stat(self, path):
        try:
            return paramiko.SFTPAttributes.from_stat(os.stat(self._p(path)))
        except OSError as e:
            return self._err(e)

    def lstat(self, path):
        try:
            return paramiko.SFTPAttributes.from_stat(os.lstat(self._p(path)))
        except OSError as e:
            return self._err(e)

    def open(self, path, flags, attr):
        try:
            target = self._p(path)
            if flags & os.O_WRONLY:
                mode = "ab" if flags & os.O_APPEND else "wb"
            elif flags & os.O_RDWR:
                mode = "a+b" if flags & os.O_APPEND else "r+b"
            else:
                mode = "rb"
            f = open(target, mode)
        except OSError as e:
            return self._err(e)

        handle = _SFTPHandle(flags)
        handle.filename = str(target)
        if "r" in mode or "+" in mode:
            handle.readfile = f
        if "w" in mode or "a" in mode or "+" in mode:
            handle.writefile = f
        return handle

    def remove(self, path):
        try:
            self._p(path).unlink()
            return paramiko.SFTP_OK
        except OSError as e:
            return self._err(e)

    def rename(self, oldpath, newpath):
        try:
            os.replace(self._p(oldpath), self._p(newpath))
            return paramiko.SFTP_OK
        except OSError as e:
            return self._err(e)

    def mkdir(self, path, attr):
        try:
            self._p(path).mkdir()
            return paramiko.SFTP_OK
        except OSError as e:
            return self._err(e)

    def rmdir(self, path):
        try:
            self._p(path).rmdir()
            return paramiko.SFTP_OK
        except OSError as e:
            return self._err(e)

    def chattr(self, path, attr):
        try:
            paramiko.SFTPServer.set_file_attr(str(self._p(path)), attr)
            return paramiko.SFTP_OK
        except OSError as e:
            return self._err(e)


def _load_host_key():
    key_path = resolve_path(HOST_KEY_FILE)
    key_path.parent.mkdir(parents=True, exist_ok=True)
    if key_path.exists():
        try:
            return paramiko.RSAKey(filename=str(key_path))
        except Exception as e:
            log(f"[sftp] 主机密钥读取失败，重新生成: {e}", channel="xfer", level="warn")
    key = paramiko.RSAKey.generate(2048)
    key.write_private_key_file(str(key_path))
    return key


def _serve_client(client, host_key, username, password, root):
    transport = None
    try:
        transport = paramiko.Transport(client)
        transport.add_server_key(host_key)
        transport.set_subsystem_handler("sftp", paramiko.SFTPServer, _SFTPInterface, str(root))
        transport.start_server(server=_AuthServer(username, password))
        while transport.is_active():
            time.sleep(1)
    except Exception as e:
        log(f"[sftp] 连接异常: {type(e).__name__}: {e}", channel="xfer", level="warn")
    finally:
        try:
            if transport:
                transport.close()
            else:
                client.close()
        except Exception:
            pass


def run_sftp_server():
    global _server_socket
    while True:
        _stop_event.clear()
        try:
            s = get_settings()
            if s.get("sftp_enabled") != "1":
                time.sleep(5)
                continue

            port = int(s.get("sftp_port") or 2222)
            username = s.get("sftp_user") or "atc"
            password = s.get("sftp_pass") or ""
            root = resolve_path(s.get("ftp_root_dir") or "data/ftp_upload")
            root.mkdir(parents=True, exist_ok=True)
            host_key = _load_host_key()

            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind(("0.0.0.0", port))
            sock.listen(50)
            sock.settimeout(2)
            _server_socket = sock
            log(f"[sftp] SFTP 服务启动，端口: {port}, 目录: {root}", channel="xfer")

            while not _stop_event.is_set():
                try:
                    client, _ = sock.accept()
                except socket.timeout:
                    continue
                threading.Thread(target=_serve_client,
                                 args=(client, host_key, username, password, root),
                                 daemon=True).start()
        except Exception as e:
            if not _stop_event.is_set():
                log(f"[sftp] 启动失败: {e}", channel="xfer", level="error")
                time.sleep(10)
        finally:
            if _server_socket:
                try:
                    _server_socket.close()
                except OSError:
                    pass
                _server_socket = None


def start_sftp_thread():
    threading.Thread(target=run_sftp_server, daemon=True).start()


def reload_sftp_server():
    global _server_socket
    _stop_event.set()
    if _server_socket:
        log("[sftp] 配置变更，重启 SFTP...", channel="xfer")
        try:
            _server_socket.close()
        except OSError:
            pass
