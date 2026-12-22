# -*- coding: utf-8 -*-
"""资产连通性检测（ICMP ping）。

用系统 ping 命令而不是原始套接字：Windows 下无需管理员权限，也不会被杀软拦。
注意：Windows 的 ping.exe 在收到"无法访问目标主机"时返回码同样是 0，
所以成功判定不能看返回码，必须看回显里是否真的有 TTL（真实应答才会带 TTL）。
"""
import os
import re
import subprocess

# 只允许 IP / 主机名 / IPv6 这类安全字符，命令以参数列表传入，不经过 shell
_HOST_RE = re.compile(r"^[A-Za-z0-9_.:\-\[\]]{1,253}$")
_TTL_RE = re.compile(r"\bttl\s*[=＝]\s*\d+", re.IGNORECASE)
_MS_RE = re.compile(r"(?:时间|time)\s*([<=＝])\s*(\d+)\s*ms", re.IGNORECASE)


def ping(host, timeout_ms=1200):
    """检测一台设备是否可达，返回 (是否可达, 毫秒 or None, 说明)"""
    host = (host or "").strip()
    if not host:
        return False, None, "未填写 IP 地址"
    if not _HOST_RE.match(host):
        return False, None, f"地址格式异常：{host}"

    cmd = ["ping", "-n", "1", "-w", str(int(timeout_ms)), host]
    kwargs = {"capture_output": True, "timeout": timeout_ms / 1000 + 4}
    if os.name == "nt":
        # 不弹黑框
        kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        proc = subprocess.run(cmd, **kwargs)
    except subprocess.TimeoutExpired:
        return False, None, "检测超时"
    except FileNotFoundError:
        return False, None, "系统未提供 ping 命令"
    except Exception as e:
        return False, None, f"检测异常：{type(e).__name__}: {e}"

    raw = (proc.stdout or b"") + (proc.stderr or b"")
    try:
        out = raw.decode("mbcs" if os.name == "nt" else "utf-8", errors="replace")
    except LookupError:
        out = raw.decode("utf-8", errors="replace")

    if not _TTL_RE.search(out):
        # 区分"能解析但主机不可达"和普通超时，方便排查
        if "无法访问" in out or "unreachable" in out.lower():
            return False, None, "网络不可达（网关返回主机不可达）"
        if "找不到主机" in out or "could not find host" in out.lower():
            return False, None, "无法解析主机名"
        return False, None, "请求超时"

    m = _MS_RE.search(out)
    if not m:
        return True, None, "可达"
    if m.group(1) in "<＝":
        # "<1ms" 统一用 0 表示，前端据此显示 <1ms
        return True, 0, "可达（<1ms）"
    ms = int(m.group(2))
    return True, ms, f"可达（{ms}ms）"