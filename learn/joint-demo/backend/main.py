"""关节监控台后端（例子 S2）。

运行（在 backend/ 目录里）：
    uvicorn main:app --reload --port 8001
然后打开：
    http://localhost:8001          页面（FastAPI 托管 ../frontend）
    http://localhost:8001/docs     自动生成的接口文档，能直接点着调接口

文件分工：
    arm.py   拿数据（读 /proc、模拟关节、事件列表），不知道 HTTP 的存在
    main.py  定接口：路径、方法、参数、返回格式（这个文件）
"""

from datetime import datetime
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import arm

# ===========================================================================
# 1. 数据模型（Pydantic）= 接口约定里的「帧格式」
#    返回时：按模型挑字段、检查类型，再转成 JSON
#    接收时：按模型检查请求体，不合格 FastAPI 自动回 422，函数根本不会被调用
# ===========================================================================

class Controller(BaseModel):
    hostname: str
    uptime_s: float = Field(description="开机以来的秒数，来自 /proc/uptime")
    load_1m: float = Field(description="1 分钟平均负载，来自 /proc/loadavg")


class Arm(BaseModel):
    name: str
    state: Literal["running", "stopped", "fault"]
    cycle_hz: int
    time: datetime                 # 转 JSON 时自动变成 "2026-12-06T14:32:05+08:00"
    controller: Controller         # 模型可以嵌套，JSON 里就是嵌套的对象


class Joint(BaseModel):
    id: int
    name: str
    angle_deg: float
    min_deg: float
    max_deg: float
    speed_dps: float
    current_a: float
    temp_c: float
    load_pct: float
    hot: bool


class EventIn(BaseModel):
    """POST 进来的请求体：只有调用方能填的字段。"""
    level: Literal["info", "warn"] = "info"
    text: str = Field(min_length=1, max_length=100)


class Event(EventIn):
    """返回出去的事件：在 EventIn 基础上多了服务器生成的 id 和 time。"""
    id: int
    time: datetime


# ===========================================================================
# 2. 接口：所有接口都挂在 /api/v1 下面
#    函数上方的装饰器 = 「这个方法 + 这个路径」来了就调用这个函数（像中断向量表）
#    返回值类型（-> Arm）= 响应模型：FastAPI 按它检查和过滤返回的数据，也用它生成 /docs
# ===========================================================================

api = APIRouter(prefix="/api/v1")


@api.get("/arm")
def get_arm() -> Arm:
    """整台臂的概况。没有参数。"""
    return Arm(
        name="六轴臂 A1",
        state="running",
        cycle_hz=1000,
        time=datetime.now().astimezone(),
        controller=Controller(**arm.controller_info()),
    )


@api.get("/joints")
def get_joints(hot_only: bool = False) -> list[Joint]:
    """全部关节。

    hot_only 是**查询参数**：写在 ? 后面，比如 /api/v1/joints?hot_only=true。
    函数参数里有、路径里没有的，FastAPI 就当查询参数；有默认值 = 可以不传。
    类型写 bool，FastAPI 会把字符串 "true"/"1"/"yes" 转成 True，"abc" 转不了就回 422。
    """
    joints = arm.all_joints()
    if hot_only:
        joints = [j for j in joints if j["hot"]]
    return joints


@api.get("/joints/{joint_id}")
def get_joint(joint_id: int) -> Joint:
    """一个关节。

    joint_id 是**路径参数**：写在路径里的 {joint_id}。
    类型写 int：/joints/abc 转不成整数 → FastAPI 自动回 422；
    /joints/9 是整数但没有这个关节 → 我们自己抛 404。
    """
    joint = arm.find_joint(joint_id)
    if joint is None:
        raise HTTPException(status_code=404, detail=f"没有关节 {joint_id}")
    return joint


@api.get("/events")
def get_events(limit: int = Query(default=10, ge=1, le=50)) -> list[Event]:
    """最近的事件，最新的在前。

    Query(...) 给查询参数加限制：ge = 大于等于，le = 小于等于。
    ?limit=0 或 ?limit=100 → 422，错误信息里会写清楚哪个参数、为什么不行。
    """
    return arm.list_events(limit)


@api.post("/events", status_code=201)
def create_event(body: EventIn) -> Event:
    """新增一条事件。

    参数类型是 BaseModel 子类 → FastAPI 从**请求体**（JSON）里读。
    成功回 201 Created（新建了东西），不是默认的 200。
    """
    return arm.add_event(level=body.level, text=body.text)


# ===========================================================================
# 3. 组装：先挂接口，最后挂前端静态文件
#    顺序很重要：挂在 "/" 的静态文件会接住所有路径，放前面的话 /api/... 就被它抢走了
# ===========================================================================

app = FastAPI(title="关节监控台 API", version="s2")
app.include_router(api)

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
# html=True：访问 / 时自动返回 index.html
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
