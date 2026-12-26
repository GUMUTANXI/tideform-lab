export const $ = (s, root = document) => root.querySelector(s);
export const all = (s, root = document) => [...root.querySelectorAll(s)];
export const E = (v) =>
  String(v ?? "").replace(
    /[&<>"']/g,
    (k) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[k],
  );
export const money = (v) =>
  "¥" + (v / 100).toLocaleString("zh-CN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
export const stamp = (v) => (v ? String(v).slice(0, 16).replace("T", " ") + " UTC" : "—");
export const pick = (a, b) => (a === b ? " selected" : "");
export const opt = (v, key, label) => `<option value="${E(key)}"${pick(v, key)}>${E(label)}</option>`;
export const requestId = () => crypto.randomUUID();
export const art = (d, type = "thumb") => "/design/" + encodeURIComponent(d.id) + "/" + type;
export const kindName = { jewelry: "珠宝吊坠", wood: "硬木面板" };
export const outIcon = "↗";
export const illustration = (type, text) =>
  `<img class="product-cover" alt="${E(text)}" width="760" height="760" src="/web/img/${E(type)}.jpg">`;
export const metric = (title, value, small = "") =>
  `<div class="metric"><small>${E(title)}</small><strong>${E(value)}</strong>${small ? `<span>${E(small)}</span>` : ""}</div>`;
export const badge = (s, kind = "") => `<span class="badge ${kind}">${E(s)}</span>`;
export const link = (to, title) =>
  `<a class="text-link" target="_blank" rel="noopener" href="${E(to)}">${E(title)} ↗</a>`;
export const note = (txt, kind = "") => `<div class="info ${kind}">${E(txt)}</div>`;
export const list = (items) =>
  `<ul class="bullets">${items.map((s) => `<li>${E(s)}</li>`).join("")}</ul>`;
export const pairs = (items) =>
  `<dl class="pairs">${items.map(([k, v]) => `<div><dt>${E(k)}</dt><dd>${E(v)}</dd></div>`).join("")}</dl>`;
export const headline = (title, hint, extra = "") =>
  `<div class="headline"><div><h1>${E(title)}</h1><p>${E(hint)}</p></div><div class="actions">${extra}</div></div>`;
export const band = (title, right = "") => `<div class="band"><h2>${E(title)}</h2>${right}</div>`;
export const blank = (title, hint, action = "") =>
  `<div class="blank"><img alt="" width="54" height="54" src="/web/img/sail.svg"><h2>${E(title)}</h2><p>${E(hint)}</p>${action}</div>`;
export const nav = (id, label, style = "btn") => `<a class="${style}" href="#/${id}">${E(label)}</a>`;
export const iconPaths = {
  studio:
    "M12 2l1.3 5a5.5 5.5 0 0 0 3.9 3.9L22 12l-4.8 1.1a5.5 5.5 0 0 0-3.9 3.9L12 22l-1.3-5a5.5 5.5 0 0 0-3.9-3.9L2 12l4.8-1.1A5.5 5.5 0 0 0 10.7 7L12 2ZM4 2v5M1.5 4.5h5",
  library: "M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 17.5a3.5 3.5 0 1 1 7 0a3.5 3.5 0 1 1-7 0",
  check: "M3 17L17 3l4 4L7 21zM14 6l2.4 2.4M10 10l2.4 2.4M6 14l2.4 2.4",
  orders: "M5 6h14v15H5zM9 8V5a3 3 0 0 1 6 0v3M8 13h8M8 17h5",
  enterprise: "M4 21V5l10-3v19M14 8h6v13M2 21h20M8 8h2M8 12h2M8 16h2",
  site: "M2 12a10 10 0 1 0 20 0a10 10 0 1 0-20 0ZM2 12h20M12 2C6 8 6 16 12 22C18 16 18 8 12 2",
  film: "M3 6h13v13H3zM16 10l5-3v11l-5-3Z",
  festival: "M6 3h12v6a6 6 0 0 1-12 0ZM6 6H2q0 7 6 6M18 6h4q0 7-6 6M12 15v6M8 21h8",
  rules: "M3 6h6M13 6h8M3 12h11M18 12h3M3 18h4M11 18h10M9 4h4v4H9zM14 10h4v4h-4zM7 16h4v4H7z",
  book: "M12 6C8 4 6 4 2 5v14c4-1 6-1 10 1 4-2 6-2 10-1V5c-4-1-6-1-10 1ZM12 6v14",
  jump: "M6 18 18 6M7 6h11v11",
  forward: "M4 12h15m-6-6 6 6-6 6",
  expand: "M3 9V3h6m6 0h6v6M3 15v6h6m6 0h6v-6",
  save: "M12 3v12M7 10l5 5 5-5M3 15v6h18v-6",
  close: "M6 6l12 12M18 6 6 18",
  menu: "M3 6h18M3 12h18M3 18h18",
  plus: "M12 4v16M4 12h16",
  find: "M3 10.5a7.5 7.5 0 1 1 15 0 7.5 7.5 0 1 1-15 0ZM16 16l5 5",
  back: "M20 12H4m6-6-6 6 6 6",
  clock: "M2 12a10 10 0 1 0 20 0a10 10 0 1 0-20 0ZM12 6v6l4 3",
  confirm: "M4 12l5 5 11-11",
  shield: "M12 2l8 3v6c0 6-5 9-8 11-3-2-8-5-8-11V5ZM8 11l3 3 5-5",
  refresh: "M4 5v5h5M20 19v-5h-5M4 10a8.4 8.4 0 0 1 15-3M20 14a8.4 8.4 0 0 1-15 3",
  jewelry: "M9 4V3a3 3 0 0 1 6 0v3M4 14a8 8 0 1 0 16 0 8 8 0 1 0-16 0ZM12 10l3 4-3 4-3-4Z",
  wood: "M4 3h16v18H4zM8 7h8v10H8zM6 5l2 2M16 7l2-2M6 19l2-2M16 17l2 2",
  left: "M15 6l-6 6 6 6",
  right: "M9 6l6 6-6 6",
  pause: "M8 4v16M16 4v16",
  pin: "M19 9c0 6-7 12-7 12S5 15 5 9a7 7 0 1 1 14 0ZM12 7a2 2 0 1 0 0 4 2 2 0 1 0 0-4",
  play: "M6 3l15 9L6 21Z",
};
export function icon(key, size = 18) {
  return `<svg class="ico" aria-hidden="true" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="${iconPaths[key]}"/></svg>`;
}
export function btn(action, label, cls = "btn", value = "", glyph = "") {
  return `<button class="${cls}" type="button" data-do="${action}" data-value="${E(value)}">${glyph ? icon(glyph) : ""}${E(label)}</button>`;
}
export function tool(action, label, glyph, value = "") {
  return `<button class="tool" type="button" data-do="${action}" data-value="${E(value)}" title="${E(label)}" aria-label="${E(label)}">${icon(glyph)}</button>`;
}
export function segments(choices, v, action, cls = "") {
  return `<div class="segments ${cls}">${Object.entries(choices)
    .map(
      ([k, x]) =>
        `<button type="button" aria-pressed="${v === k}" data-do="${action}" data-value="${E(k)}">${E(x)}</button>`,
    )
    .join("")}</div>`;
}
export async function api(key, data = {}) {
  const res = await fetch("/api/" + key, {
    method: "POST",
    body: JSON.stringify(data),
    headers: { "Content-Type": "application/json", "X-Tide-Action": "lab-v1" },
  });
  const result = await res.json();
  if (!res.ok) throw new Error(result.error || "暂时无法保存");
  return result;
}
let timer;
export function toast(message, bad = false) {
  clearTimeout(timer);
  const el = $("#toast");
  el.textContent = message;
  el.className = bad ? "on warning" : "on";
  timer = setTimeout(
    () => {
      el.className = "";
    },
    bad ? 6000 : 3100,
  );
}
export function pop(title, body, wide = false) {
  const box = $("#dialog");
  box.className = wide ? "wide" : "";
  box.innerHTML = `<div class="dialogbar"><h2 id="pop-title">${E(title)}</h2>${tool("close", "关闭", "close")}</div><div class="dialogbody">${body}</div>`;
  if (!box.open) box.showModal();
  box.scrollTop = 0;
}
export function dismiss() {
  $("#dialog").close();
}
export const show = (html) => {
  $("#workarea").innerHTML = html;
};
export const data = (form) => Object.fromEntries(new FormData(form));
export const noteField = (title = "说明", name = "note", hint = "", required = true) =>
  `<label>${E(title)}<textarea name="${name}" rows="2" maxlength="320" placeholder="${E(hint)}" ${required ? "required" : ""}></textarea></label>`;
