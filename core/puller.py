import os
import socket
import uuid
import tempfile
import paramiko
import scp
from db import get_settings, log
from core.sha1_kex_patch import enable_sha1_kex

# 必须在任何 paramiko 连接创建之前注入 SHA1 KEX 支持
enable_sha1_kex()


def _connect(device, timeout=15):
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

    connect_kwargs = {
        "hostname": device["host"], "port": int(device.get("port") or 22),
        "username": device["username"], "password": device["password"],
        "look_for_keys": False, "allow_agent": False,
        "timeout": timeout, "banner_timeout": timeout, "auth_timeout": timeout,
    }

    try:
        client.connect(**connect_kwargs)
    except paramiko.AuthenticationException:
        client.close()
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        try:
            sock = socket.create_connection((device["host"], int(device.get("port") or 22)), timeout)
            transport = paramiko.Transport(sock)
            transport.start_client(timeout=timeout)

            def handler(title, instructions, prompt_list):
                return [device["password"]] * len(prompt_list)

            transport.auth_interactive(device["username"], handler)
            client._transport = transport
        except Exception as e:
            raise Exception(f"认证失败: {str(e)}")

    return client


BINARY_EXTS = {".zip", ".bin", ".tar", ".gz", ".rar", ".enc"}


def _download(client, remote_path, local_path):
    """优先走 SCP，失败后回退 SFTP（华为部分版本只启用了 SFTP 子系统）"""
    try:
        with scp.SCPClient(client.get_transport()) as scp_client:
            scp_client.get(remote_path, local_path)
    except Exception as scp_err:
        try:
            sftp = paramiko.SFTPClient.from_transport(client.get_transport())
            try:
                sftp.get(remote_path, local_path)
            finally:
                sftp.close()
        except Exception as sftp_err:
            raise Exception(f"SCP 失败({scp_err})；SFTP 回退失败({sftp_err})")


def pull_switch(device, timeout=30):
    client = _connect(device, timeout)
    try:
        remote_path = device.get("command", "").strip()
        if not remote_path:
            raise ValueError("SCP 模式必须填入文件路径")

        ext = os.path.splitext(remote_path)[1] or ".tmp"
        local_path = os.path.join(tempfile.gettempdir(), f"switch_{uuid.uuid4().hex}{ext}")

        try:
            _download(client, remote_path, local_path)
            with open(local_path, "rb") as f:
                raw = f.read()
            # 华为 vrpcfg.zip 等是二进制压缩包，直接返回字节；文本配置才解码
            if ext.lower() in BINARY_EXTS:
                return raw
            return raw.decode("utf-8", errors="replace")
        finally:
            if os.path.exists(local_path):
                try:
                    os.remove(local_path)
                except OSError:
                    pass
    finally:
        client.close()


def pull_linux(device, timeout=30):
    client = _connect(device, timeout)
    try:
        settings = get_settings()
        cmds_str = settings.get("linux_default_paths", "")
        lines = [p.strip() for p in cmds_str.splitlines() if p.strip()]

        if not lines:
            raise ValueError("接收参数中未配置 Linux 抓取路径或命令")

        full_output = ""
        for line in lines:
            # 1. 打印用户输入的命令作为分隔
            full_output += f"{line}\n"

            # 2. 执行命令
            _, stdout, stderr = client.exec_command(line, timeout=timeout)
            out = stdout.read().decode("utf-8", errors="replace")
            err = stderr.read().decode("utf-8", errors="replace")

            # 3. 拼接输出结果
            if out:
                full_output += out
                if not out.endswith("\n"):
                    full_output += "\n"
            if err:
                full_output += f"[Error: {err.strip()}]\n"

            # 4. 两条命令之间空一行
            full_output += "\n"

        return full_output, ""
    finally:
        client.close()