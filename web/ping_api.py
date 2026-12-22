# -*- coding: utf-8 -*-
"""资产清单连通性检测接口，独立于配置下发与配置查看。"""
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from core import pingcheck
from db import firewall, linux, switch

router = APIRouter()

_TABLES = {"firewall": firewall, "switch": switch, "linux": linux}


class PingIn(BaseModel):
    dev_type: str
    ids: Optional[List[int]] = None


# 不能挂在 /api/devices/ 下：会被原有 /api/devices/{dev_type} 先匹配走
@router.post("/api/actions/ping")
def api_ping_devices(data: PingIn):
    table = _TABLES.get(data.dev_type)
    if table is None:
        raise HTTPException(400, "未知设备类型")

    devices = table.list_devices()
    if data.ids:
        wanted = set(data.ids)
        devices = [d for d in devices if d["id"] in wanted]
    if not devices:
        raise HTTPException(400, "没有可检测的设备")

    results = []
    with ThreadPoolExecutor(max_workers=min(16, len(devices))) as ex:
        futures = {ex.submit(pingcheck.ping, d.get("host")): d for d in devices}
        for fut in as_completed(futures):
            dev = futures[fut]
            try:
                ok, ms, msg = fut.result()
            except Exception as e:
                ok, ms, msg = False, None, f"检测异常：{e}"
            results.append({"id": dev["id"], "name": dev["name"],
                            "host": dev.get("host") or "", "ok": ok, "ms": ms, "msg": msg})

    results.sort(key=lambda r: r["id"])
    return {"results": results}