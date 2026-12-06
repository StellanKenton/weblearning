"""关节臂的数据来源：和 FastAPI 无关，只负责「拿到数据」。

- 关节数据是模拟的：用时间算出正弦波，每次请求都不一样（以后换成真控制器，只改这个文件）。
- 控制器的在线时间、负载是真的：从 Linux 的 /proc 里读。
- 事件列表放在内存里，重启后端就清空（S4 才有数据库）。

这里返回普通的 dict / list，不依赖 FastAPI；main.py 负责把它们变成接口。
"""

import math
import socket
import time
from datetime import datetime

# ---------------------------------------------------------------------------
# 1. 读 /proc：内核把状态做成「文件」，读文件 = 读状态寄存器
# ---------------------------------------------------------------------------

def read_uptime_s() -> float:
    """/proc/uptime 只有一行：'273840.52 270001.13'
    第一个数 = 开机以来的秒数，第二个数 = 所有 CPU 空闲的秒数之和（这里不用）。"""
    with open("/proc/uptime") as f:
        first = f.read().split()[0]
    return float(first)


def read_load_1m() -> float:
    """/proc/loadavg 只有一行：'0.08 0.03 0.01 1/123 4567'
    前三个数 = 1 / 5 / 15 分钟的平均负载（排队等 CPU + 正在跑的进程数）。"""
    with open("/proc/loadavg") as f:
        fields = f.read().split()
    return float(fields[0])


def controller_info() -> dict:
    return {
        "hostname": socket.gethostname(),
        "uptime_s": read_uptime_s(),
        "load_1m": read_load_1m(),
    }


# ---------------------------------------------------------------------------
# 2. 模拟的六个关节：参数表 + 用时间算出当前值
# ---------------------------------------------------------------------------

# (id, 名字, 最小角, 最大角, 摆动中心, 摆动幅度, 周期秒, 基础温度)
JOINT_TABLE = [
    (1, "J1 底座", -170, 170, -30, 40, 20, 42),
    (2, "J2 肩", -90, 130, 70, 20, 15, 55),
    (3, "J3 肘", -135, 60, -100, 25, 12, 67),  # 温度会在 70 ℃ 上下晃，有时过热
    (4, "J4 前臂", -180, 180, 10, 90, 8, 38),
    (5, "J5 腕摆", -120, 120, 0, 30, 6, 36),
    (6, "J6 腕转", -360, 360, 90, 180, 10, 34),
]

HOT_LIMIT_C = 70.0


def _joint_now(row: tuple, t: float) -> dict:
    jid, name, lo, hi, center, amp, period, base_temp = row
    w = 2 * math.pi / period
    angle = center + amp * math.sin(w * t + jid)
    speed = amp * w * math.cos(w * t + jid)  # 角度对时间求导，单位 °/s
    temp = base_temp + 4 * math.sin(t / 30 + jid)
    load = min(100.0, abs(angle - center) / amp * 60 + jid * 3)
    return {
        "id": jid,
        "name": name,
        "angle_deg": round(angle, 1),
        "min_deg": lo,
        "max_deg": hi,
        "speed_dps": round(speed, 1),
        "current_a": round(0.3 + load / 20, 2),
        "temp_c": round(temp, 1),
        "load_pct": round(load, 1),
        "hot": temp > HOT_LIMIT_C,
    }


def all_joints() -> list[dict]:
    t = time.time()
    return [_joint_now(row, t) for row in JOINT_TABLE]


def find_joint(joint_id: int) -> dict | None:
    """找不到返回 None，由接口层决定回 404。"""
    for j in all_joints():
        if j["id"] == joint_id:
            return j
    return None


# ---------------------------------------------------------------------------
# 3. 事件：内存里的列表，最新的在最前面
# ---------------------------------------------------------------------------

_events: list[dict] = [
    {"id": 2, "time": datetime.now().astimezone(), "level": "info", "text": "回零完成"},
    {"id": 1, "time": datetime.now().astimezone(), "level": "info", "text": "上电，自检通过"},
]


def list_events(limit: int) -> list[dict]:
    return _events[:limit]


def add_event(level: str, text: str) -> dict:
    new_id = (_events[0]["id"] + 1) if _events else 1
    event = {"id": new_id, "time": datetime.now().astimezone(), "level": level, "text": text}
    _events.insert(0, event)
    return event
