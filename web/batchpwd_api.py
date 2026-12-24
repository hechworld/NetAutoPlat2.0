from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from db import switch, linux, log

router = APIRouter()

# 仅开放交换机与 Linux 两类资产，防火墙走设备主动推送，不在本模块范围
MODULES = {"switch": switch, "linux": linux}
LABELS = {"switch": "交换机", "linux": "Linux"}


class BatchPasswordBody(BaseModel):
    dev_type: str
    ids: list[int]
    password: str


def _module(dev_type: str):
    mod = MODULES.get(dev_type)
    if not mod:
        raise HTTPException(status_code=400, detail="仅支持 switch 和 linux 两类资产")
    return mod


@router.get("/api/batch/password/devices")
def list_batch_devices(dev_type: str):
    """供批量改密页面使用的精简设备列表（不含密码）"""
    mod = _module(dev_type)
    return [{"id": d["id"], "name": d["name"], "host": d.get("host", ""), "username": d.get("username", "")}
            for d in mod.list_devices()]


@router.post("/api/batch/password")
def batch_password(body: BatchPasswordBody):
    mod = _module(body.dev_type)
    if not body.ids:
        raise HTTPException(status_code=400, detail="请至少勾选一台设备")
    password = body.password
    if not password:
        raise HTTPException(status_code=400, detail="新密码不能为空")

    updated = mod.set_password(body.ids, password)
    log(f"[批量改密] {LABELS[body.dev_type]} 已更新 {updated} 台资产的密码记录", channel="system")
    return {"ok": True, "updated": updated}