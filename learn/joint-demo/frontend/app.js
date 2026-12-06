// 例子 S2 前端（AI 写，不用学）：每 2 秒向后端要一次数据，填进页面。
// 想看它发了什么请求、后端回了什么：F12 → Network → 选 Fetch/XHR。

const API = "/api/v1";
const REFRESH_MS = 2000;

const $ = (id) => document.getElementById(id);

function fmtUptime(s) {
  const d = Math.floor(s / 86400);
  const h = Math.floor((s % 86400) / 3600);
  const m = Math.floor((s % 3600) / 60);
  return d > 0 ? `${d} 天 ${h} 小时` : `${h} 小时 ${m} 分`;
}

function fmtTime(iso) {
  return new Date(iso).toLocaleTimeString("zh-CN", { hour: "2-digit", minute: "2-digit", second: "2-digit" });
}

function esc(s) {
  return String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
}

async function getJSON(path) {
  const res = await fetch(API + path);
  if (!res.ok) throw new Error(`${path} → ${res.status}`);
  return res.json();
}

function renderArm(arm) {
  $("arm-name").textContent = arm.name;
  const state = $("arm-state");
  state.textContent = { running: "运行中", stopped: "已停止", fault: "故障" }[arm.state] ?? arm.state;
  state.classList.remove("badge--off");
  $("ctl-host").textContent = arm.controller.hostname;
  $("ctl-uptime").textContent = fmtUptime(arm.controller.uptime_s);
  $("ctl-load").textContent = arm.controller.load_1m.toFixed(2);
  $("updated").textContent = fmtTime(arm.time);
}

function renderJoints(joints) {
  $("joints").innerHTML = joints.map((j) => {
    const pos = ((j.angle_deg - j.min_deg) / (j.max_deg - j.min_deg)) * 100;
    return `
      <article class="joint${j.hot ? " joint--hot" : ""}">
        <header class="joint__head">
          <h2 class="joint__name">${esc(j.name)}</h2>
          <span class="joint__temp">${j.temp_c.toFixed(1)} ℃</span>
        </header>
        <p class="joint__angle">${j.angle_deg.toFixed(1)}<small>°</small></p>
        <div class="range"><span class="range__mark" style="--pos: ${pos.toFixed(1)}%"></span></div>
        <div class="range__ends"><span>${j.min_deg}°</span><span>${j.max_deg}°</span></div>
        <dl class="stats">
          <div><dt>电流</dt><dd>${j.current_a.toFixed(2)} A</dd></div>
          <div><dt>速度</dt><dd>${j.speed_dps.toFixed(0)} °/s</dd></div>
        </dl>
      </article>`;
  }).join("");

  const max = Math.max(...joints.map((j) => j.load_pct));
  $("loads").innerHTML = joints.map((j) => `
    <li class="hbars__row${j.load_pct === max ? " hbars__row--max" : ""}">
      <span class="hbars__label">J${j.id}</span>
      <div class="hbars__track"><div class="hbars__fill" style="--v: ${j.load_pct}%"></div></div>
      <span class="hbars__value">${j.load_pct.toFixed(0)}%</span>
    </li>`).join("");
}

function renderEvents(events) {
  $("events").innerHTML = events.map((e) => `
    <li class="event${e.level === "warn" ? " event--warn" : ""}">
      <time>${fmtTime(e.time)}</time><span>${esc(e.text)}</span>
    </li>`).join("");
}

function renderOffline(err) {
  const state = $("arm-state");
  state.textContent = "连不上后端";
  state.classList.add("badge--off");
  console.error(err);
}

async function refresh() {
  try {
    const [arm, joints, events] = await Promise.all([
      getJSON("/arm"),
      getJSON("/joints"),
      getJSON("/events?limit=8"),
    ]);
    renderArm(arm);
    renderJoints(joints);
    renderEvents(events);
  } catch (err) {
    renderOffline(err);
  }
}

// 表单：POST /api/v1/events。422 时把后端返回的 detail 显示出来
$("event-form").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const form = ev.target;
  const body = { level: form.level.value, text: form.text.value };
  const res = await fetch(API + "/events", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const errBox = $("form-error");
  if (res.status === 201) {
    form.text.value = "";
    errBox.hidden = true;
    refresh();
  } else {
    const data = await res.json();
    errBox.textContent = `${res.status}：` + (Array.isArray(data.detail)
      ? data.detail.map((d) => `${d.loc.join(".")} ${d.msg}`).join("；")
      : data.detail);
    errBox.hidden = false;
  }
});

refresh();
setInterval(refresh, REFRESH_MS);
