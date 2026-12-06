"""nexs 看板后端（答案 S2）。

运行（在 backend/ 目录里）：
    uvicorn main:app --reload --port 8000
    http://localhost:8000        看板（FastAPI 托管 ../frontend）
    http://localhost:8000/docs   接口文档

文件分工：
    sysinfo.py  读 /proc 和磁盘，返回 dict（不知道 HTTP）
    main.py     接口约定：模型 + 路径（这个文件）
"""

import socket
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import sysinfo

# ===========================================================================
# 1. 模型 = 接口约定里的返回格式。所有大小都是字节，时间是秒
# ===========================================================================

class Cpu(BaseModel):
    percent: float
    cores: int


class Memory(BaseModel):
    total: int
    used: int
    available: int
    percent: float
    swap_total: int
    swap_used: int


class Disk(BaseModel):
    path: str
    total: int
    used: int
    free: int
    percent: float


class NetIface(BaseModel):
    iface: str
    rx_bytes: int
    tx_bytes: int


class SystemNow(BaseModel):
    hostname: str
    time: datetime
    uptime_s: float
    load_1m: float
    cpu: Cpu
    memory: Memory
    disk: Disk
    net: NetIface | None      # 默认路由那张网卡；找不到时是 null


# ===========================================================================
# 2. 接口
# ===========================================================================

api = APIRouter(prefix="/api/v1")


def _find_iface(name: str) -> dict | None:
    for n in sysinfo.net_counters():
        if n["iface"] == name:
            return n
    return None


@api.get("/system/now")
def system_now(cpu_ms: int = Query(default=200, ge=50, le=2000)) -> SystemNow:
    """本机此刻的状态。cpu_ms = CPU 采样窗口（毫秒），超出 50～2000 回 422。"""
    iface = sysinfo.default_iface()
    return SystemNow(
        hostname=socket.gethostname(),
        time=datetime.now().astimezone(),
        uptime_s=sysinfo.read_uptime_s(),
        load_1m=sysinfo.read_load_1m(),
        cpu=Cpu(percent=sysinfo.cpu_percent(cpu_ms / 1000), cores=sysinfo.cpu_cores()),
        memory=Memory(**sysinfo.memory()),
        disk=Disk(**sysinfo.disk("/")),
        net=_find_iface(iface) if iface else None,
    )


@api.get("/system/net")
def system_net() -> list[NetIface]:
    """所有网卡的累计收发字节数（包括 lo）。"""
    return sysinfo.net_counters()


@api.get("/system/net/{iface}")
def system_net_one(iface: str) -> NetIface:
    """一张网卡。没有这张网卡回 404。"""
    found = _find_iface(iface)
    if found is None:
        raise HTTPException(status_code=404, detail=f"没有网卡 {iface}")
    return found


# ===========================================================================
# 3. 组装：先接口，最后挂前端（挂在 / 的静态文件会接住所有路径，必须放最后）
# ===========================================================================

app = FastAPI(title="nexs 看板 API", version="s2")
app.include_router(api)

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
