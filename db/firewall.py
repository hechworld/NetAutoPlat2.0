from .base import db_session, get_next_available_id, save_history_record

TABLE_DEV = "firewall_devices"
TABLE_CFG = "firewall_configs"


def list_devices():
    with db_session() as c:
        rows = c.execute(f"SELECT * FROM {TABLE_DEV} ORDER BY id").fetchall()
        return [dict(r) for r in rows]


def create_device(d: dict):
    with db_session() as c:
        dev_id = d.get("id")
        if not dev_id:
            dev_id = get_next_available_id(c, TABLE_DEV)
        else:
            if c.execute(f"SELECT id FROM {TABLE_DEV} WHERE id=?", (dev_id,)).fetchone():
                raise Exception(f"设备 ID {dev_id} 已被占用")

        c.execute(f"INSERT INTO {TABLE_DEV}(id, name, host, vendor, protocol, enabled) VALUES (?,?,?,?,?,?)",
                  (dev_id, d["name"], d.get("host", ""), d.get("vendor", ""), d.get("protocol") or "ftp",
                   1 if d.get("enabled", True) else 0))
        return dev_id


def update_device(device_id: int, d: dict):
    with db_session() as c:
        c.execute(f"UPDATE {TABLE_DEV} SET name=?, host=?, vendor=?, protocol=?, enabled=? WHERE id=?",
                  (d["name"], d.get("host", ""), d.get("vendor", ""), d.get("protocol") or "ftp",
                   1 if d.get("enabled", True) else 0, device_id))


def delete_device(device_id: int):
    with db_session() as c:
        c.execute(f"DELETE FROM {TABLE_DEV} WHERE id=?", (device_id,))
        c.execute(f"DELETE FROM {TABLE_CFG} WHERE device_id=?", (device_id,))


def save_config(device_id: int, content, source: str, target_dir: str):
    with db_session() as c:
        dev = c.execute(f"SELECT name, host FROM {TABLE_DEV} WHERE id=?", (device_id,)).fetchone()
        if not dev: raise Exception("设备不存在")
        prefix = f"{dev['name']}_{dev['host'] or 'noip'}".replace('/', '-')
        return save_history_record(c, TABLE_CFG, device_id, content, source, target_dir, prefix)


def get_dashboard_data():
    with db_session() as c:
        devices = [dict(r) for r in c.execute(f"SELECT * FROM {TABLE_DEV} ORDER BY id").fetchall()]
        for dev in devices:
            configs = [dict(r) for r in c.execute(
                f"SELECT id, version, source, created_at FROM {TABLE_CFG} WHERE device_id=? ORDER BY version DESC",
                (dev["id"],)).fetchall()]
            dev["recent_configs"] = configs
            dev["last_backup"] = configs[0]["created_at"] if configs else "暂无备份"
    return devices