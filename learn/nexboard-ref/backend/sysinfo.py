"""读本机状态：全部来自 Linux 的 /proc（磁盘除外），不依赖 FastAPI。

返回的都是原始单位：字节、秒、百分比。换算成 MiB / GB、拼成「3 天 4 小时」是前端的事。
"""

import os
import shutil
import time

# ---------------------------------------------------------------------------
# 单行文件：读出来 split 一下就行
# ---------------------------------------------------------------------------

def read_uptime_s() -> float:
    """/proc/uptime：'273840.52 270001.13'，第一个数 = 开机秒数。"""
    with open("/proc/uptime") as f:
        return float(f.read().split()[0])


def read_load_1m() -> float:
    """/proc/loadavg：'0.08 0.03 0.01 1/123 4567'，第一个数 = 1 分钟平均负载。"""
    with open("/proc/loadavg") as f:
        return float(f.read().split()[0])


# ---------------------------------------------------------------------------
# CPU：/proc/stat 里是「开机以来」的累计时间，要采两次做差
# ---------------------------------------------------------------------------

def _cpu_times() -> tuple[int, int]:
    """返回 (总时间, 空闲时间)，单位是 jiffies（通常 1/100 秒）。

    /proc/stat 第一行：
        cpu  user nice system idle iowait irq softirq steal guest guest_nice
    空闲 = idle + iowait；总 = 前 8 项之和（guest 已经算在 user 里，不能再加）。
    """
    with open("/proc/stat") as f:
        fields = f.readline().split()
    values = [int(x) for x in fields[1:9]]
    idle = values[3] + values[4]
    return sum(values), idle


def cpu_percent(sample_s: float) -> float:
    """两次采样之间，CPU 不空闲的时间占百分之几。
    像用自由运行的定时器测占空比：计数器本身没意义，差值才有意义。"""
    total1, idle1 = _cpu_times()
    time.sleep(sample_s)
    total2, idle2 = _cpu_times()
    d_total = total2 - total1
    if d_total <= 0:
        return 0.0
    return round((1 - (idle2 - idle1) / d_total) * 100, 1)


def cpu_cores() -> int:
    return os.cpu_count() or 1


# ---------------------------------------------------------------------------
# 内存：/proc/meminfo 是「名字: 数值 kB」一行一个
# ---------------------------------------------------------------------------

def _meminfo() -> dict[str, int]:
    """把 /proc/meminfo 读成 {名字: 字节数}。

        MemTotal:         574848 kB
        MemAvailable:     143220 kB
        HugePages_Total:       0        ← 少数几行没有 kB
    """
    info = {}
    with open("/proc/meminfo") as f:
        for line in f:
            name, rest = line.split(":", 1)
            parts = rest.split()
            value = int(parts[0])
            if len(parts) > 1 and parts[1] == "kB":
                value *= 1024
            info[name] = value
    return info


def memory() -> dict:
    """已用 = 总量 - 可用（MemAvailable）。

    不用 MemFree：Linux 会拿空闲内存做文件缓存，MemFree 很小但缓存随时能还回来；
    MemAvailable 才是「新程序还能拿到多少」，free 命令的 available 列也是它。
    """
    m = _meminfo()
    total = m["MemTotal"]
    available = m["MemAvailable"]
    used = total - available
    return {
        "total": total,
        "used": used,
        "available": available,
        "percent": round(used / total * 100, 1),
        "swap_total": m["SwapTotal"],
        "swap_used": m["SwapTotal"] - m["SwapFree"],
    }


# ---------------------------------------------------------------------------
# 磁盘：不在 /proc 里，用标准库（底层是 statvfs 系统调用，和 df 一样）
# ---------------------------------------------------------------------------

def disk(path: str = "/") -> dict:
    usage = shutil.disk_usage(path)
    return {
        "path": path,
        "total": usage.total,
        "used": usage.used,
        "free": usage.free,
        "percent": round(usage.used / usage.total * 100, 1),
    }


# ---------------------------------------------------------------------------
# 网卡：/proc/net/dev 是一张表，前两行是表头
# ---------------------------------------------------------------------------

def net_counters() -> list[dict]:
    """每张网卡开机以来收（rx）发（tx）的字节数。

        Inter-|   Receive                            |  Transmit
         face |bytes    packets errs drop ...        |bytes    packets ...
            lo: 28634502532 1869054 0 0 0 0 0 0 28634502532 1869054 ...
          eth0: 1004827331  4633133 0 0 0 0 0 0 29289779647 7707176 ...

    冒号前是网卡名；冒号后第 1 列 = 收字节数，第 9 列 = 发字节数。
    注意 'eth0:1004827331' 这种数字很长时冒号后面可能没有空格，所以先按冒号切。
    """
    result = []
    with open("/proc/net/dev") as f:
        lines = f.readlines()[2:]
    for line in lines:
        name, rest = line.split(":", 1)
        cols = rest.split()
        result.append({
            "iface": name.strip(),
            "rx_bytes": int(cols[0]),
            "tx_bytes": int(cols[8]),
        })
    return result


def default_iface() -> str | None:
    """走默认路由的网卡 = 连外网的那张（nexs 上是 ens4，WSL 里是 eth0）。

    /proc/net/route 每行一条路由，Destination 是 00000000 的就是默认路由（0.0.0.0/0）。
    没有默认路由时退回第一张不是 lo 的网卡。
    """
    with open("/proc/net/route") as f:
        for line in f.readlines()[1:]:
            cols = line.split()
            if cols[1] == "00000000":
                return cols[0]
    for n in net_counters():
        if n["iface"] != "lo":
            return n["iface"]
    return None
