import {
  $,
  E,
  api,
  show,
  icon,
  btn,
  tool,
  pop,
  dismiss,
  toast,
  blank,
  nav,
  link,
  band,
} from "./ui.js";
import * as make from "./make.js";
import * as craft from "./craft.js";
import * as sales from "./sales.js";
import * as stories from "./stories.js";
const sections = {
  studio: ["创意工作台", "共创", make],
  library: ["纹样与授权", "共创", make],
  check: ["工艺评估", "试制", craft],
  orders: ["订单与品控", "试制", craft],
  rules: ["工坊与设备", "试制", craft],
  enterprise: ["企业服务", "经营", sales],
  site: ["出海站点", "经营", sales],
  film: ["湾灯剧场", "内容", stories],
  festival: ["共创赛事", "内容", stories],
};
const state = {
  page: "studio",
  designId: "D0001",
  industry: undefined,
  read: loadDesigns,
  change: go,
  repaint: render,
};
let revision = 0;
async function loadDesigns(fresh = false) {
  if (!fresh && state.lib) return;
  const a = await api("studio/overview", { limit: 120 });
  const extra = a.count;
  for (let offset = 120; offset < extra; offset += 120) {
    const part = await api("studio/overview", { limit: 120, offset });
    a.designs.push(...part.designs);
  }
  const known = new Set();
  a.designs = a.designs.filter((d) => !known.has(d.id) && known.add(d.id));
  state.lib = a;
  if (!a.designs.some((d) => d.id === state.designId && !d.inactive)) state.designId = "D0001";
}
function go(page) {
  dismiss();
  if (page === state.page) return render(false);
  location.hash = "#/" + page;
}
function rail() {
  let before = "";
  const markup = Object.entries(sections)
    .map(([route, [name, group]]) => {
      const groupStart = before !== group;
      before = group;
      return (
        (groupStart ? `<small class="group">${group}</small>` : "") +
        `<a href="#/${route}" ${state.page === route ? 'aria-current="page"' : ""}>${icon(route, 18)}${name}</a>`
      );
    })
    .join("");
  $("#rail").innerHTML =
    `<a class="brand" href="#/studio"><img alt="" width="42" height="42" src="/web/img/sail.svg"><b>潮作<small>TIDEFORM</small></b></a>
    <nav>${markup}</nav>
    <div class="railbottom"><span class="signal"><i></i>本地演练</span><small>合成数据 · 不产生支付</small></div>`;
  const [name, group] = sections[state.page];
  $("#line").innerHTML =
    `<div class="crumb">${tool("menu", "展开主导航", "menu")}<span>潮作</span><em>/</em><span>${group}</span><em>/</em><b>${name}</b></div>
    <div class="actions">${tool("refresh", "重新读取当前页面", "refresh")}${btn("help", "操作指南", "plain", "", "book")}<span class="avatar" aria-label="本地演练">TF</span></div>`;
  document.title = name + " · 潮作 Tideform";
}
function help() {
  pop(
    "上手指南",
    `<p class="intro">本机单人演练，按角色体验不同流程。所有签样、质检、销售与分账均为模拟记录。</p>
 <div class="walk">
  <h3>01　从概念到打样</h3>
  <p>在创意工作台使用「湾灯 · 潮声」或输入提示词。选择材质与配色，生成系列后点击任一款，再去评估。初判数值可按纸样修改，不能代替实测。</p>
  <h3>02　试一次被退回的设计</h3>
  <p>在珠宝工艺评估中调入 GJ03，运行初判。J1 的镶爪下限为 0.50 mm。采用建议后复测，或换至 J2 保留 0.48 mm。成功后由工艺师演练核签。</p>
  <h3>03　让分账可追溯</h3>
  <p>选择定制，记录要求。开工艺单、派单、质检、发货、结算，查看台账。先下单也可以，未复核不能派单。预售须同一评估两笔成团，联名按设计限量。</p>
  <h3>04　从咨询到成交</h3>
  <p>进入出海站点，从新标签打开英文样册并记录模拟需求。返回企业服务，刷新后台，按客户编号记录跟进、报价、归档。换行业可比较分派时限。</p>
  <h3>05　复核内容与使用范围</h3>
  <p>播放《湾灯记》，对照角色手册和授权范围。在赛事页导入一份演示作品，再试着将改款送往打样，观察权限限制。</p>
 </div><div class="links">${link("/manual/README.md", "快速启动")}${link("/manual/docs/ACCEPTANCE.md", "验收指南")}${link("/manual/docs/API.md", "接口表")}</div>`,
  );
}
async function render(fresh = true) {
  const route = location.hash.startsWith("#/") ? location.hash.slice(2) : state.page;
  document.body.classList.remove("menuopen");
  state.page = Object.hasOwn(sections, route) ? route : "studio";
  const id = ++revision;
  rail();
  if (fresh) show('<div class="loading">正在读取本机资料…</div>');
  try {
    const section = sections[state.page][2];
    const markup = await section.view(state, fresh);
    if (id !== revision) return;
    show(markup);
    if (section.after) section.after(state);
    if (fresh) {
      window.scrollTo(0, 0);
      $("#workarea").focus({ preventScroll: true });
    }
  } catch (e) {
    if (id === revision) show(blank("无法显示本页", e.message, btn("refresh", "再试一次")));
  }
}
let pending = false;
async function act(element, kind, event) {
  const k = element.dataset.do || element.dataset.form || element.dataset.on;
  if (k === "menu") {
    document.body.classList.toggle("menuopen");
    return;
  }
  if (k === "help") {
    help();
    return;
  }
  if (k === "close") {
    dismiss();
    return;
  }
  if (k === "refresh") {
    await render();
    return;
  }
  if (pending) return;
  pending = true;
  const source = event.submitter || (element.tagName === "BUTTON" ? element : null);
  if (source) source.disabled = true;
  const mod = sections[state.page][2];
  const activeDialog = $("#dialog");
  const prior = $(".dialog-error", activeDialog);
  if (prior) prior.remove();
  try {
    await mod.act(state, k, element.dataset.value ?? element.value, element, kind, event);
  } catch (err) {
    if (activeDialog.open) {
      const block = document.createElement("p");
      block.className = "dialog-error info bad";
      block.setAttribute("role", "alert");
      block.textContent = err.message;
      $(".dialogbody", activeDialog).prepend(block);
      activeDialog.scrollTop = 0;
    } else toast(err.message, true);
  } finally {
    if (source) source.disabled = false;
    pending = false;
  }
}
document.addEventListener("click", (event) => {
  if (event.target.closest('#dialog a[href^="#/"]')) dismiss();
  const el = event.target.closest("[data-do]");
  if (el) {
    event.preventDefault();
    act(el, "button", event);
  }
  if (document.body.classList.contains("menuopen") && !event.target.closest("#rail,[data-do=menu]"))
    document.body.classList.remove("menuopen");
  if (event.target.closest("#rail a")) document.body.classList.remove("menuopen");
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") document.body.classList.remove("menuopen");
});
document.addEventListener("submit", (event) => {
  const el = event.target.closest("form[data-form]");
  if (el) {
    event.preventDefault();
    act(el, "form", event);
  }
});
document.addEventListener("change", (ev) => {
  if (ev.target.dataset.on) act(ev.target, "change", ev);
});
window.addEventListener("hashchange", () => {
  if (location.hash !== "#workarea") {
    dismiss();
    render();
  }
});
render();
