import {
  $,
  all,
  E,
  api,
  icon,
  btn,
  band,
  tool,
  pop,
  dismiss,
  toast,
  headline,
  note,
  link,
  data,
  pairs,
  badge,
  opt,
  art,
  kindName,
  segments,
  blank,
} from "./ui.js";

const m = {
  display: "product",
  role: "maker",
  draft: null,
  last: null,
  filters: { q: "", asset_id: "", kind: "" },
  found: null,
};
const item = (s) => s.lib.designs.find((d) => d.id === s.designId);
const reference = (s) => s.lib.assets.find((d) => d.id === m.draft?.asset_id && !d.closed);
const src = (a) => "/art/" + encodeURIComponent(a.id) + ".png";
const scope = (s, x) => x.scope.map((k) => s.lib.permissions[k]).join(" · ");
const can = (d) => !d.inactive && d.scope.includes(d.kind);
const surface = (d, type) =>
  type === "product" && ["D0001", "D0002"].includes(d.id)
    ? "/web/img/" + d.kind + ".jpg"
    : art(d, type);
function pick(s, key, change = true) {
  s.designId = key;
  const d = item(s);
  m.last = key;
  m.draft = {
    prompt: d.prompt,
    kind: d.kind,
    palette: d.palette,
    theme: "",
    title: "",
    seed: Math.min(99999997, d.seed + 3),
    ratio: 50,
    asset_id: "",
    base: change || m.role === "client" ? d.id : "",
  };
  if (change) m.display = "product";
}
function save() {
  const el = $("#compose");
  if (el) {
    const input = data(el);
    m.draft = {
      ...m.draft,
      ...input,
      seed: parseInt(input.seed, 10),
      ratio: Number(input.ratio ?? m.draft.ratio),
    };
  }
}
function board(s) {
  const d = item(s);
  if (!m.draft || m.last !== d.id) pick(s, d.id, false);
  const a = reference(s);
  if (!a) m.draft.asset_id = "";
  const values = m.draft;
  const base = s.lib.designs.find((q) => q.id === values.base && !q.inactive);
  const colors = Object.entries(s.lib.palettes)
    .map(
      ([k, [title, colors]]) =>
        `<button type="button" class="swatch" style="--a:${colors[0]};--b:${colors[1]};--c:${colors[2]}" title="${E(title)}" aria-label="${E(title)}" aria-pressed="${values.palette === k}" data-do="palette" data-value="${k}"></button>`,
    )
    .join("");
  let order = [...s.lib.designs]
    .filter((p) => !p.inactive)
    .sort((a, b) => (a.id.slice(1) <= 6 && b.id.slice(1) <= 6 ? a.id.localeCompare(b.id) : 0));
  const gallery = order
    .map(
      (q) =>
        `<button type="button" class="variant" title="${E(q.title)}" aria-pressed="${q.id === d.id}" data-do="variant" data-value="${q.id}"><img loading="lazy" width="68" height="68" src="${art(q)}" alt=""><span>${E(q.title)}</span></button>`,
    )
    .join("");
  return `${headline("创意工作台", "从一段描述或一张纹样出发，试做一组新款。", btn("assets", "挑选纹样", "btn line", "", "library"))}
 <section class="make-grid">
  <div class="designcol">
   <div class="displaybox ${m.display}">
    <img class="mainrender" alt="${E(d.title + " · " + kindName[d.kind])}" src="${surface(d, m.display)}">
    <div class="image-tools">${segments({ product: "材质预览", flat: "纹样原图" }, m.display, "display", "glass")}
      <div class="actions">${tool("enlarge", "放大设计", "expand")}<a class="tool" title="下载概念 SVG" download href="${art(d, "svg")}" aria-label="下载概念 SVG">${icon("save")}</a></div>
    </div>
    <button class="infochip" type="button" data-do="detail"><i></i>${d.id} · ${E(kindName[d.kind])}　＋</button>
   </div>
   <div class="piece"><div><h2>${E(d.title)}</h2><small>${E(s.lib.themes[d.recipe.theme])} / ${E(s.lib.palettes[d.palette][0])}　·　${d.assets.length} 项参考　·　${can(d) ? "可试制" : "仅限设计"}</small></div>
    ${can(d) ? btn("assess", "工艺评估", "btn line", "", "check") : btn("detail", "核对范围", "btn line", "", "shield")}</div>
   <div class="thumbs">${gallery}</div>
  </div>
  <form id="compose" class="card controls" data-form="make">
   <div class="band"><h2>共创参数</h2>${segments({ maker: "设计师", client: "消费者" }, m.role, "role")}</div>
   ${base ? `<div class="base">${icon("pin", 16)} 改款基于 ${E(base.id + " · " + base.title)} ${m.role === "maker" ? btn("unbase", "脱离原款新作", "minor") : ""}</div>` : ""}
   <div class="field"><div class="band"><label for="prompt">创意描述</label>${btn("ideas", "换个灵感", "minor", "", "refresh")}</div>
   <textarea id="prompt" name="prompt" maxlength="250" placeholder="如，月亮升起，海浪轻轻翻卷，点缀碎金" rows="3">${E(values.prompt)}</textarea>
   <div class="chips">${["细线", "繁复", "留白", "旋转", "金边"].map((x) => btn("addword", "+ " + x, "chip", x)).join("")}</div></div>
   <div class="field"><label>参考与风格</label>
   ${
     a
       ? `<div class="chosen"><img alt="" width="45" height="45" src="${src(a)}"><div><b>${E(a.title)}</b><small>${E(a.id)} · 参考强度 <output id="strength">${values.ratio}%</output></small></div>
     ${tool("assets", "换参考图", "refresh")}${tool("clearref", "移除参考图", "close")}</div><input type="range" name="ratio" min="0" max="100" aria-label="参考强度" value="${values.ratio}">`
       : `<button type="button" class="drop" data-do="assets">${icon("plus", 16)} 从已授权图库选取或上传</button>`
   }
   </div>
   <div class="field"><label>打样类型</label><div class="choice">${Object.entries(kindName)
     .map(
       ([k, v]) =>
         `<button type="button" data-do="kind" data-value="${k}" aria-pressed="${k === values.kind}">${icon(k, 20)}${v}</button>`,
     )
     .join("")}</div></div>
   <div class="field"><div class="band"><label>系列配色</label><span class="muted" id="chosen-palette">${E(s.lib.palettes[values.palette][0])}</span></div>
     <div class="swatches">${colors}</div>
   </div>
   <details class="options" ${m.advanced ? "open" : ""}>
    <summary>更多设置 <small>款名、系列与随机种子</small></summary>
    <label>系列名<input name="title" maxlength="28" placeholder="按纹样和配色命名" value="${E(values.title)}"></label>
    <div class="split"><label>纹样系列<select name="theme">${opt(values.theme, "", "自动识别")}${Object.entries(
      s.lib.themes,
    )
      .map(([k, v]) => opt(values.theme, k, v))
      .join("")}</select></label>
    <label>种子<input type="number" min="0" max="99999997" required name="seed" value="${values.seed}"></label></div>
   </details>
   <button class="btn solid fill" type="submit">${icon("studio", 20)}生成系列 · 3 款</button>
   <small class="center">本地合成参数模型　·　素材不离开本机</small>
  </form>
 </section>`;
}
export function after(s) {
  const bar = $(".thumbs");
  if (bar) {
    const target = $("[aria-pressed=true]", bar);
    if (target) bar.scrollLeft = Math.max(0, target.offsetLeft - 15);
  }
  const ratio = $('input[name="ratio"]');
  if (ratio) ratio.oninput = () => ($("#strength").textContent = ratio.value + "%");
  const adv = $(".options");
  if (adv)
    adv.ontoggle = () => {
      m.advanced = adv.open;
    };
}
function detail(s) {
  const d = item(s);
  const source = d.assets.map((id) => s.lib.assets.find((a) => a.id === id));
  pop(
    d.id + " · " + d.title,
    `
   <div class="split inspect"><img alt="平面纹样" src="${art(d, "flat")}"><img alt="材质预览" src="${surface(d, "product")}"></div>
   ${pairs([
     ["制作身份", s.lib.roles[d.author]],
     ["设计词", d.prompt || "纯参考图"],
     ["原款", d.parent || "独立起稿"],
     ["生成器", d.recipe.version],
     [
       "构图权重",
       Object.entries(d.recipe.blend)
         .map(([k, v]) => s.lib.themes[k] + " " + (100 * v).toFixed(1) + "%")
         .join(" · "),
     ],
     ["随机种子", d.seed],
     ["授权范围", scope(s, d)],
   ])}
   <h3>素材谱系</h3>${source.length ? source.map((a) => `<p>${E(a.id + " · " + a.title + " / " + a.source)}</p>`).join("") : "<p>文字起稿，未关联外部素材。</p>"}
   ${note("仅供概念交流。尺寸取自设定的参数映射，不是对实物的测量。不能将 SVG 直接作为刀路或生产图。")}
   <div class="actions">${btn("extend", "沿用此款继续改", "btn solid", "", "studio")}${can(d) ? btn("assess", "去工艺评估", "btn line") : ""}</div>`,
  );
}
function refGrid(s) {
  pop(
    "选择参考纹样",
    `<p>只展示可在工作台内参考的素材。配色强度和造型特征会随滑块变化。</p>
 <div class="refgrid">${s.lib.assets
   .filter((a) => !a.closed)
   .sort((a, b) => a.id.localeCompare(b.id))
   .map(
     (a) =>
       `<button type="button" data-do="use" data-value="${a.id}"><img alt="" src="${src(a)}"><b>${E(a.title)}</b><small>${
         a.scope.length === 1
           ? "仅限设计"
           : a.scope
               .filter((t) => t !== "design")
               .map((t) => kindName[t])
               .join(" / ")
       }</small></button>`,
   )
   .join("")}</div>
 <div class="actions">${btn("upload", "登记新素材", "btn line", "", "plus")}${btn("close", "取消", "plain")}</div>`,
  );
}
function grant(s) {
  pop(
    "登记授权素材",
    `<form class="stack" data-form="upload">
 ${note("仅用自制或有明确许可的非个人样图。文件在本机核验，移除元数据并缩小到 512 像素以内。")}
 <label>图像文件<input type="file" name="image" required accept="image/jpeg,image/png"><small>PNG / JPEG，单帧，不超过 2 MiB，短边至少 48 px。</small></label>
 <label>素材标题<input name="title" maxlength="48" required placeholder="例如，海湾小样第七版"></label>
 <label>授权来源与凭据编号<input name="source" required minlength="2" maxlength="160" placeholder="填可核对的来源、协议号或自制底稿编号"></label>
 <fieldset><legend>允许使用范围</legend>${Object.entries(s.lib.permissions)
   .map(
     ([k, t]) =>
       `<label class="tick"><input type="checkbox" name="scope" value="${k}" ${k === "design" ? "required checked" : ""}>${E(t)}</label>`,
   )
   .join("")}</fieldset>
 <label>内容审核说明<textarea name="review" required rows="2" minlength="4" maxlength="180" placeholder="注明创作工具、虚构标识、权利核对结果。不要使用真实人物和机构。"></textarea></label>
 <label class="tick"><input type="checkbox" name="confirmed" required>已确认来源、使用范围和审核记录，仅作本地模拟。</label>
 <button type="submit" class="btn solid">核验并入库</button></form>`,
  );
}
function record(s, id) {
  const a = s.lib.assets.find((x) => x.id === id);
  pop(
    a.title,
    `<div class="art-record">${a.closed ? "" : `<img alt="参考纹样" src="${src(a)}">`}
 ${pairs([
   ["编号", a.id],
   ["来源", a.source],
   ["许可", scope(s, a)],
   ["内容复核", a.review],
   ["录入时间", a.added],
   ["图像摘要", a.sha256],
 ])}</div>
 ${a.closed ? note(a.closed.reason, "bad") : `<div class="actions">${btn("use", "用它起稿", "btn solid", id, "studio")}${a.id.startsWith("U") ? btn("retire", "停用素材", "btn risk", id) : ""}</div>`}`,
  );
}
function gallery(s) {
  const f = m.filters;
  const a = m.found || s.lib.assets;
  return `${headline("纹样与授权", "将来源、内容审核和使用边界与每一版设计关联。", btn("upload", "登记素材", "btn solid", "", "plus"))}
 <form class="filters" data-form="search">
 <label>关键词<input type="search" name="q" value="${E(f.q)}" placeholder="如，海浪"></label>
 <label>以图检索<select name="asset_id">${opt(f.asset_id, "", "选择一张已授权的图")}${s.lib.assets
   .filter((a) => !a.closed)
   .map((a) => opt(f.asset_id, a.id, a.id + " · " + a.title))
   .join("")}</select></label>
 <label>打样用途<select name="kind">${opt(f.kind, "", "全部用途")}${Object.entries(kindName)
   .map(([k, v]) => opt(f.kind, k, v))
   .join("")}</select></label>
 <button type="submit" class="btn line">${icon("find")}检索</button>${btn("all", "清空", "plain")}</form>
 <div class="band"><p>共 ${a.length} 条　${f.asset_id ? "按局部明暗、边缘及色阶相似度结合文字排序" : "点击图案核对来源与使用范围"}</p></div>
 <div class="libgrid">${a
   .map(
     (t) => `<section class="card artcard">
 <button type="button" data-do="record" data-value="${t.id}" class="artbutton">${t.closed ? "<span>已停用</span>" : `<img src="${src(t)}" loading="lazy" alt="${E(t.title)}">`}</button>
 <div class="bodytext"><span class="code">${t.id}　·　${E(t.origin)}${t.similarity != null ? " / 相似 " + t.similarity + "%" : ""}</span>
 <h3>${E(t.title)}</h3><div class="badges">${t.closed ? badge("停用", "bad") : t.scope.map((k) => badge(k === "design" ? "参考" : kindName[k], k === "design" ? "muted" : "")).join("")}</div>
 <div class="actions spaced">${btn("record", "查看授权", "minor", t.id)}${!t.closed ? btn("use", "用它起稿 ↗", "minor", t.id) : ""}</div></div></section>`,
   )
   .join("")}</div>
 ${a.length ? "" : blank("没有符合条件的素材", "可去掉打样用途，或换成更短的检索词。", btn("all", "显示全部", "btn line"))}
 <p class="fineprint">${E(s.lib.boundary)}</p>`;
}

export async function view(s, fresh) {
  await s.read(fresh);
  if (s.page === "library") {
    if (fresh) m.found = (await api("studio/search", m.filters)).items;
    return gallery(s);
  }
  return board(s);
}
let nextIdea = 0;
function reader(file) {
  if (!(file instanceof File) || file.size > 2097152 || !file.size)
    throw Error("请上传不超过 2 MiB 的 PNG 或 JPEG");
  return new Promise((resolve, reject) => {
    const r = new FileReader();
    r.onload = () => resolve(r.result.split(",")[1]);
    r.onerror = () => reject(Error("未能读取图片"));
    r.readAsDataURL(file);
  });
}
export async function act(s, k, v, el) {
  save();
  const d = item(s);
  switch (k) {
    case "detail":
      return detail(s);
    case "assets":
      return refGrid(s);
    case "enlarge":
      return pop(
        d.title,
        `<img class="zoom" src="${surface(d, m.display)}" alt="${E(d.title)}">`,
        true,
      );
    case "record":
      return record(s, v);
    case "upload":
      if (el.tagName === "BUTTON") return grant(s);
      break;
    case "assess":
      if (!can(d)) throw Error("此款没有该产品的打样授权");
      s.testDesign = d.id;
      return s.change("check");
    case "display":
      m.display = v;
      break;
    case "variant":
      pick(s, v);
      break;
    case "clearref":
      m.draft.asset_id = "";
      break;
    case "role":
      m.role = v;
      if (v === "client" && !m.draft.base) m.draft.base = d.id;
      break;
    case "extend":
      dismiss();
      m.draft.base = d.id;
      break;
    case "unbase":
      m.draft.base = "";
      m.draft.prompt = "";
      m.draft.title = "";
      m.draft.theme = "";
      toast("已清空原款描述。另选的参考图仍按登记范围使用");
      break;
    case "kind":
    case "palette":
      m.draft[k] = v;
      for (const b of all('[data-do="' + k + '"]'))
        b.setAttribute("aria-pressed", String(b.dataset.value === v));
      if (k === "palette") $("#chosen-palette").textContent = s.lib.palettes[v][0];
      return;
    case "ideas":
      m.draft.prompt = $("#prompt").value = [
        "新月升上海面，浪尖缀几颗水珠，金线细腻",
        "贝壳像折扇展开，边缘疏朗，明暗有层次",
        "晚霞中的山谷与远岫，留白多一些",
        "旋转盛开的玉兰花瓣，细线描金，留一圈星点",
        "罗盘上铺开细长星芒，金边，繁复",
        "拱桥下平缓水波，落日余晖",
      ][nextIdea++ % 6];
      $("#prompt").focus();
      return;
    case "addword":
      m.draft.prompt = $("#prompt").value = [m.draft.prompt, v]
        .filter(Boolean)
        .join("，")
        .slice(0, 250);
      return;
    case "use":
      dismiss();
      if (!m.draft || m.last !== d.id) pick(s, d.id, false);
      m.draft.asset_id = v;
      m.draft.ratio = 65;
      if (s.page === "library") m.draft.prompt = "";
      toast("已加入参考图，可调整风格强度");
      return s.change("studio");
    case "make": {
      const p = { ...m.draft, author: m.role, ratio: m.draft.asset_id ? m.draft.ratio / 100 : 0 };
      if (!p.asset_id && !p.base && !p.prompt.trim()) throw Error("先输入创意，或从库中选择参考图");
      const r = await api("studio/generate", p);
      await s.read(true);
      const ids = r.designs.map((d) => d.id);
      pick(s, ids[0]);
      m.draft = { ...m.draft, ...p, ratio: p.ratio * 100, seed: Math.min(99999995, p.seed + 3) };
      toast("已生成 3 款，点击缩略图比较造型");
      break;
    }
    case "search":
    case "all":
      m.filters = k === "search" ? data(el) : { q: "", kind: "", asset_id: "" };
      m.found = (await api("studio/search", m.filters)).items;
      break;
    case "retire":
      return pop(
        "确认停用本地素材",
        `<form class="stack" data-form="retireAsset">
    ${note("停用后关联设计不可继续使用，未完工订单只能进入争议或退款。已有操作记录仍会保留。", "bad")}
    <input type="hidden" name="asset_id" value="${E(v)}">
    <label>说明<input name="reason" required minlength="4" maxlength="150" placeholder="注明演练中撤回许可的原因"></label>
    <div class="actions"><button type="submit" class="btn risk">确认停用</button>${btn("close", "取消", "plain")}</div></form>`,
      );
    case "retireAsset":
      await api("studio/retire", data(el));
      dismiss();
      m.filters = { q: "", kind: "", asset_id: "" };
      toast("已停止此素材及关联设计的后续使用");
      return s.repaint();
    default:
      throw Error("未识别该操作");
  }
  if (k === "upload") {
    const payload = data(el);
    payload.scope = new FormData(el).getAll("scope");
    payload.confirmed = el.elements.confirmed.checked;
    payload.image = await reader(payload.image);
    const { item: a } = await api("studio/add", payload);
    dismiss();
    await s.read(true);
    m.filters = { q: "", kind: "", asset_id: "" };
    m.found = null;
    if (s.page === "studio") {
      m.draft.asset_id = a.id;
      m.draft.ratio = 60;
    }
    toast("已登记 " + a.id + "，授权范围随改款保留");
  }
  return s.repaint(false);
}
