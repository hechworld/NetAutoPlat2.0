from .base import db_session, get_next_available_id, save_history_record

TABLE_DEV = "switch_devices"
TABLE_CFG = "switch_configs"

def list_devices():
    with db_session() as c:
        return [dict(r) for r in c.execute(f"SELECT * FROM {TABLE_DEV} ORDER BY id").fetchall()]

def create_device(d: dict):
    with db_session() as c:
        dev_id = d.get("id") or get_next_available_id(c, TABLE_DEV)
        c.execute(f"INSERT INTO {TABLE_DEV}(id, name, host, port, username, password, command, vendor, schedule_mode, enabled) VALUES (?,?,?,?,?,?,?,?,?,?)",
                  (dev_id, d["name"], d.get("host", ""), d.get("port", 22), d.get("username", ""), d.get("password", ""), d.get("command", "flash:/startup.cfg"), d.get("vendor", ""), d.get("schedule_mode", "scheduled"), 1 if d.get("enabled", True) else 0))
        return dev_id

def update_device(device_id: int, d: dict):
    with db_session() as c:
        c.execute(f"UPDATE {TABLE_DEV} SET name=?, host=?, port=?, username=?, password=?, command=?, vendor=?, schedule_mode=?, enabled=? WHERE id=?",
                  (d["name"], d.get("host", ""), d.get("port", 22), d.get("username", ""), d.get("password", ""), d.get("command", ""), d.get("vendor", ""), d.get("schedule_mode", "scheduled"), 1 if d.get("enabled", True) else 0, device_id))

def delete_device(device_id: int):
    with db_session() as c:
        c.execute(f"DELETE FROM {TABLE_DEV} WHERE id=?", (device_id,))
        c.execute(f"DELETE FROM {TABLE_CFG} WHERE device_id=?", (device_id,))

def set_password(ids: list, password: str):
    """批量更新资产清单中的密码记录，返回实际更新台数"""
    updated = 0
    with db_session() as c:
        for dev_id in ids:
            cur = c.execute(f"UPDATE {TABLE_DEV} SET password=? WHERE id=?", (password, dev_id))
            updated += cur.rowcount
    return updated

def save_config(device_id: int, content: str, source: str, target_dir: str):
    with db_session() as c:
        dev = c.execute(f"SELECT name, host FROM {TABLE_DEV} WHERE id=?", (device_id,)).fetchone()
        prefix = f"{dev['name']}_{dev['host'] or 'noip'}".replace('/', '-')
        return save_history_record(c, TABLE_CFG, device_id, content, source, target_dir, prefix)

def get_dashboard_data():
    with db_session() as c:
        devices = [dict(r) for r in c.execute(f"SELECT * FROM {TABLE_DEV} ORDER BY id").fetchall()]
        for dev in devices:
            configs = [dict(r) for r in c.execute(f"SELECT id, version, source, created_at FROM {TABLE_CFG} WHERE device_id=? ORDER BY version DESC", (dev["id"],)).fetchall()]
            dev["recent_configs"] = configs
            dev["last_backup"] = configs[0]["created_at"] if configs else "暂无备份"
    return devices