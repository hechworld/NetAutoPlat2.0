import threading
import time
import queue
from concurrent.futures import ThreadPoolExecutor, as_completed
from db import get_settings, update_settings, log, switch, linux
from .puller import pull_switch, pull_linux

trigger_switch = threading.Event()
trigger_linux = threading.Event()

manual_queue = queue.Queue()
queued_ids = set()
queue_lock = threading.Lock()


def _do_pull_device(dev_type, dev):
    try:
        s = get_settings()
        target_dir = s.get(f"{dev_type}_store_dir", f"data/configs/{dev_type}")

        if dev_type == "switch":
            content = pull_switch(dev)
            res = switch.save_config(dev["id"], content, "pull", target_dir)
        else:
            content, err = pull_linux(dev)
            if not content.strip():
                return dev["name"], "empty", f"拉取内容为空{f'（{err[:120]}）' if err else ''}"
            res = linux.save_config(dev["id"], content, "pull", target_dir)

        if res and res.get("changed"):
            return dev["name"], "changed", f"检测到配置变化，已保存为 v{res['version']}"
        ver = res.get("version") if res else ""
        return dev["name"], "unchanged", f"配置无变化，仍为 v{ver}"
    except Exception as e:
        return dev["name"], "error", f"失败：{type(e).__name__}: {str(e)}"[:200]


def _concurrency():
    try:
        return max(1, int(float(get_settings().get("pull_concurrency") or 1)))
    except (TypeError, ValueError):
        return 1


def _lv(status):
    """拉取结果状态 → 日志级别"""
    return "error" if status == "error" else ("warn" if status == "empty" else "info")


def pull_all_scheduled():
    sw_devs = [d for d in switch.list_devices() if d["enabled"] and d["schedule_mode"] == "scheduled"]
    lx_devs = [d for d in linux.list_devices() if d["enabled"] and d["schedule_mode"] == "scheduled"]
    if not sw_devs and not lx_devs: return

    with ThreadPoolExecutor(max_workers=_concurrency()) as ex:
        futures = [ex.submit(_do_pull_device, "switch", d) for d in sw_devs]
        futures += [ex.submit(_do_pull_device, "linux", d) for d in lx_devs]
        for fut in as_completed(futures):
            name, status, msg = fut.result()
            log(f"[定时拉取] {name}：{msg}", level=_lv(status))


def pull_all_force(dev_type):
    if dev_type == "switch":
        devs = [d for d in switch.list_devices() if d["enabled"]]
    else:
        devs = [d for d in linux.list_devices() if d["enabled"]]
    if not devs: return

    with ThreadPoolExecutor(max_workers=_concurrency()) as ex:
        for fut in as_completed([ex.submit(_do_pull_device, dev_type, d) for d in devs]):
            name, status, msg = fut.result()
            log(f"[全量拉取] {name}：{msg}", level=_lv(status))


def trigger_manual_pull(dev_type, dev_id):
    with queue_lock:
        key = f"{dev_type}_{dev_id}"
        if key not in queued_ids:
            manual_queue.put((dev_type, dev_id))
            queued_ids.add(key)
            log(f"[任务队列] 已将 {dev_type} ID {dev_id} 加入手动拉取队列")


_manual_pool = None
_manual_pool_size = None


def _pull_single(dev_type, dev_id):
    try:
        if dev_type == "switch":
            dev = next((d for d in switch.list_devices() if d["id"] == dev_id), None)
        else:
            dev = next((d for d in linux.list_devices() if d["id"] == dev_id), None)
        if dev:
            log(f"[手动拉取] 开始处理 {dev['name']}…")
            name, status, msg = _do_pull_device(dev_type, dev)
            log(f"[手动拉取] {name}：{msg}", level=_lv(status))
    except Exception as e:
        log(f"[任务队列] 异常：{e}", level="error")
    finally:
        with queue_lock:
            queued_ids.discard(f"{dev_type}_{dev_id}")
        manual_queue.task_done()


def manual_pull_worker():
    global _manual_pool, _manual_pool_size
    while True:
        dev_type, dev_id = manual_queue.get()
        # 并发数变化时重建线程池，保证设置即时生效
        size = _concurrency()
        if _manual_pool is None or _manual_pool_size != size:
            if _manual_pool:
                _manual_pool.shutdown(wait=False)
            _manual_pool = ThreadPoolExecutor(max_workers=size)
            _manual_pool_size = size
        _manual_pool.submit(_pull_single, dev_type, dev_id)


def start_worker():
    # 从 settings 恢复上次自动拉取时间，避免每次重启都立刻全量拉取一遍
    last_pull = float(get_settings().get("last_pull_ts") or 0)
    while True:
        s = get_settings()
        now = time.time()
        try:
            if trigger_switch.is_set():
                log("[worker] 收到前端指令：强制拉取所有交换机")
                pull_all_force("switch")
                trigger_switch.clear()
                continue
            if trigger_linux.is_set():
                log("[worker] 收到前端指令：强制拉取所有 Linux")
                pull_all_force("linux")
                trigger_linux.clear()
                continue

            # 【修改点】：删除了自动扫描接收目录的代码，现在只保留定时拉取

            interval_hours = float(s.get("pull_interval") or 24)
            interval_seconds = max(60, interval_hours * 3600)

            if s.get("pull_enabled") == "1" and now - last_pull >= interval_seconds:
                log(f"[worker] 触发定时自动拉取 (间隔: {interval_hours} 小时)")
                pull_all_scheduled()
                last_pull = now
                update_settings({"last_pull_ts": str(int(now))})
        except Exception as e:
            log(f"[worker] 异常: {e}", level="error")
        time.sleep(2)