// nexs 看板前端 S2（AI 写，不用学）：每 10 秒向后端要一次数据，填进页面。
// 只依赖接口约定：GET /api/v1/system/now、GET /api/v1/system/net。
// 排查：F12 → Network → Fetch/XHR，看请求的状态码和返回的 JSON。

const API = "/api/v1";
const REFRESH_MS = 10000;
const WARN_PCT = 80;     // 超过就把卡片标黄

const $ = (id) => document.getElementById(id);

const MiB = 1024 ** 2;
const GB = 1e9;

function fmtBytes(n) {
  if (n >= 1e12) return (n / 1e12).toFixed(2) + " TB";
  if (n >= GB) return (n / GB).toFixed(2) + " GB";
  if (n >= 1e6) return (n / 1e6).toFixed(1) + " MB";
  return (n / 1e3).toFixed(0) + " KB";
}

function fmtUptime(s) {
  const d = Math.floor(s / 86400);
  const h = Math.floor((s % 86400) / 3600);
  const m = Math.floor((s % 3600) / 60);
  return d > 0 ? `${d} 天 ${h} 小时` : `${h} 小时 ${m} 分`;
}

function fmtClock(iso) {
  return new Date(iso).toLocaleTimeString("zh-CN", { hour: "2-digit", minute: "2-digit", second: "2-digit" });
}

async function getJSON(path) {
  const res = await fetch(API + path);
  if (!res.ok) throw new Error(`${path} → ${res.status}`);
  return res.json();
}

// 填一张卡：大数字（可带小字单位）、进度条百分比、说明
function setCard(id, { value, unit, pct, note }) {
  const card = $(id);
  card.querySelector('[data-field="value"]').innerHTML = `${value} <small>${unit}</small>`;
  card.querySelector(".bar__fill").style.width = `${Math.min(100, pct ?? 0)}%`;
  card.querySelector('[data-field="note"]').textContent = note;
  card.classList.toggle("card--warn", (pct ?? 0) >= WARN_PCT);
}

function renderNow(s) {
  $("hostname").textContent = s.hostname;
  $("status-dot").className = "dot dot--ok";
  $("meta").innerHTML = `已运行 <strong>${fmtUptime(s.uptime_s)}</strong> · 负载 ${s.load_1m.toFixed(2)} · 更新于 ${fmtClock(s.time)}`;

  if (s.net) {
    setCard("card-net", {
      value: (s.net.tx_bytes / GB).toFixed(2), unit: "GB", pct: 0,
      note: `${s.net.iface} · 入站 ${fmtBytes(s.net.rx_bytes)}`,
    });
  } else {
    setCard("card-net", { value: "—", unit: "", pct: 0, note: "没有找到默认网卡" });
  }

  setCard("card-cpu", {
    value: s.cpu.percent.toFixed(0), unit: "%", pct: s.cpu.percent,
    note: `${s.cpu.cores} 核 · 负载 ${s.load_1m.toFixed(2)}`,
  });

  const m = s.memory;
  setCard("card-mem", {
    value: Math.round(m.used / MiB), unit: `/ ${Math.round(m.total / MiB)} MiB`, pct: m.percent,
    note: `${m.percent.toFixed(0)}% · swap 已用 ${Math.round(m.swap_used / MiB)} MiB`,
  });

  const d = s.disk;
  setCard("card-disk", {
    value: (d.used / GB).toFixed(1), unit: `/ ${(d.total / GB).toFixed(1)} GB`, pct: d.percent,
    note: `${d.percent.toFixed(0)}% · ${d.path}`,
  });
}

function renderNet(list, defaultIface) {
  $("net-rows").innerHTML = list.map((n) => `
    <tr${n.iface === defaultIface ? ' class="is-default"' : ""}>
      <td>${n.iface}</td><td>${fmtBytes(n.rx_bytes)}</td><td>${fmtBytes(n.tx_bytes)}</td>
    </tr>`).join("");
}

function renderOffline(err) {
  $("status-dot").className = "dot dot--off";
  $("meta").textContent = `连不上后端：${err.message}`;
  console.error(err);
}

async function refresh() {
  try {
    const [now, net] = await Promise.all([getJSON("/system/now"), getJSON("/system/net")]);
    renderNow(now);
    renderNet(net, now.net?.iface);
  } catch (err) {
    renderOffline(err);
  }
}

refresh();
setInterval(refresh, REFRESH_MS);
