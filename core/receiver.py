import time
from db import get_settings, log, firewall, resolve_path

# 内存缓存，记录已经处理过的 FTP 文件及其修改时间
_processed_ftp_files = set()


def ingest_once():
    s = get_settings()
    inc = resolve_path(s.get("ftp_root_dir", "data/ftp_upload"))
    inc.mkdir(parents=True, exist_ok=True)
    min_age = int(s.get("min_age_sec") or 3)
    target_dir = s.get("fw_store_dir", "data/configs/firewall")

    fw_devices = firewall.list_devices()
    # 按设备名长度倒序，防止误判
    sorted_devices = sorted(fw_devices, key=lambda x: len(x["name"]), reverse=True)
    count = 0

    for p in inc.iterdir():
        if not p.is_file() or p.name.startswith("."): continue
        try:
            stat = p.stat()
            if time.time() - stat.st_mtime < min_age: continue
        except FileNotFoundError:
            continue

        file_key = (p.name, stat.st_mtime)
        if file_key in _processed_ftp_files: continue

        dev = None
        # 匹配逻辑：只要文件名里包含资产名就算匹配
        for d in sorted_devices:
            if d["name"] in p.stem:
                dev = d
                break

        if not dev:
            log(f"[ingest] 未知设备文件 {p.name}，未匹配到资产清单中的任何设备", channel="xfer", level="warn")
            _processed_ftp_files.add(file_key)
            continue

        # 读取文件内容并入库
        file_bytes = p.read_bytes()
        res = firewall.save_config(dev["id"], file_bytes, "push", target_dir)

        if res and res.get("changed"):
            log(f"[ingest] {dev['name']} 新增配置 v{res['version']} (文件: {p.name})", channel="xfer")
            count += 1
        elif res:
            log(f"[ingest] {dev['name']} 配置无变化，仍为 v{res['version']} (文件: {p.name})", channel="xfer")

        # 新增或判定无变化都清理原文件（阅后即焚），避免接收目录堆积
        if res:
            try:
                p.unlink()
                log(f"[ingest] 已清理原始文件: {p.name}", channel="xfer")
            except OSError as e:
                log(f"[ingest] 删除原文件失败: {e}", channel="xfer", level="error")

        _processed_ftp_files.add(file_key)

    return count