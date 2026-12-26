import {
  $,
  E,
  api,
  icon,
  btn,
  tool,
  pop,
  dismiss,
  toast,
  metric,
  art,
  kindName,
  pairs,
  headline,
  note,
  opt,
  list,
  blank,
  band,
  badge,
  money,
  stamp,
  nav,
  data,
  requestId,
  segments,
  link,
  noteField,
} from "./ui.js";

const info = {
  kind: "jewelry",
  target: "rule",
  oid: "",
  aid: "",
  form: null,
  filter: "all",
  history: "",
  catalog: null,
};
const marks = {
  pass: "通过",
  fail: "未通过",
  pending: "待复核",
  approved: "已核准",
  rejected: "退回",
  blocked: "需调整",
};
const status = (a) =>
  badge(
    marks[a.review_status],
    a.review_status === "approved" ? "" : a.review_status === "pending" ? "pending" : "bad",
  );
const sizes = (a, c) =>
  Object.fromEntries(c.kinds[a.kind].fields.map((q) => [q.label, a.params[q.key] + " " + q.unit]));
function tab(labels, rows) {
  return `<div class="tablebox"><table><thead><tr>${labels.map((t) => `<th>${E(t)}</th>`).join("")}</tr></thead><tbody>${rows.map((r) => `<tr>${r.map((t) => `<td>${t}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
}
function params(a, c) {
  return pairs(Object.entries(sizes(a, c)));
}
function chain(c, idx) {
  return `<div class="steptrack">${["设计参数", "工艺初判", "工艺师复核", "模拟下单"].map((label, j) => `<span class="${j === idx ? "active" : j < idx ? "done" : ""}"><i>${j < idx ? icon("confirm", 13) : j + 1}</i>${label}</span>`).join("")}</div>`;
}
function criteria(checks) {
  return tab(
    ["工序 / 编号", "校验项目", "要求", "输入", "结果"],
    checks.map((z) => [
      E(z.process + " · " + z.id),
      E(z.label) + (z.device ? `<small>${E(z.device)}</small>` : ""),
      E(z.op + " " + z.limit + " " + z.unit),
      E(z.actual),
      z.passed ? badge("通过") : badge("超限", "bad"),
    ]),
  );
}
function getCase(k) {
  return info.catalog.assessments.find((r) => r.id === k);
}
function getOrder(k) {
  return info.catalog.orders.find((r) => r.id === k);
}
function load(s, k, a = null) {
  const d = s.lib.designs.find((x) => x.id === k && !x.inactive);
  if (!d || !d.scope.includes(d.kind)) throw Error("该方案未开放打样");
  info.form = {
    design_id: d.id,
    params: { ...(a || d).params },
    factory_id: a?.factory_id || info.catalog.kinds[d.kind].factories[0].id,
  };
  info.aid = a?.id || "";
}
function evalForm(s, d, c) {
  const f = info.form,
    group = c.kinds[d.kind];
  const select = (d) => !d.inactive && d.scope.includes(d.kind);
  const cases = c.samples.filter((a) => a.kind === d.kind);
  const sample = cases.find((a) => a.id === f.sample);
  return `<form class="card stack" data-form="evaluate">
 ${band("试制参数", btn("designReset", "按概念回填", "minor", "", "refresh"))}
 <div id="edit-notice" role="status" hidden></div>
 <div class="input-image"><img alt="选定的图样" width="66" height="66" src="${art(d)}">
   <label for="design-select">设计 / 品类<select id="design-select" name="design_id" data-on="pickDesign">${s.lib.designs
     .filter(select)
     .map((x) => opt(d.id, x.id, x.id + " · " + x.title + " / " + kindName[x.kind]))
     .join("")}</select></label></div>
 <label>拟派工坊<select id="factory" name="factory_id" data-on="factory">${group.factories.map((a) => opt(f.factory_id, a.id, `${a.id} · ${a.name} / ${a.lead_days} 天`)).join("")}</select></label>
 <label>调入同品类样例<select data-on="sample">${opt(f.sample || "", "", "当前概念尺寸")}${cases.map((z) => opt(f.sample, z.id, z.id + " · " + z.title + " / " + marks[z.expected])).join("")}</select></label>
 ${sample ? note("合成样例尺寸 · " + sample.reason, "faint") : ""}
 <div class="split">${group.fields
   .map(
     (q) => `<label>${E(q.label)} <small>${E(q.unit)}</small>
 <input type="number" name="${q.key}" value="${f.params[q.key]}" min="${q.min}" max="${q.max}" step="${q.step}" required></label>`,
   )
   .join("")}</div>
 <small>只用概念尺寸试算。打样前按实测值复核，同一版图案可多次评估。</small>
 <button class="btn solid fill" type="submit">${icon("check")}运行工艺初判</button></form>`;
}
function result(a, c, standalone = false) {
  const active = a.result === "pass";
  return `<div class="result stack">
 ${standalone ? "" : '<div id="old-result" role="status" hidden></div>'}
 <div class="verdict ${active ? "" : "red"}">
 <div class="band"><span class="code">${E(a.id)} / 规则 v${a.revision}</span>${status(a)}</div>
 <h2>${active ? "通过工艺与设备初判" : "先调整，再试制"}</h2><p>${E(a.summary)}</p>
 <span>${E(a.design_title)} · ${E(a.factory_name)} · 共 ${a.checks.length} 条核验</span>
 </div>
 ${a.hold_reason && active ? note(a.hold_reason, "bad") : ""}
 ${a.issues.map((t) => `<article class="fault"><b>${E(t.id + "　" + t.process + " / " + t.label)}</b><p>${E(t.reason)}</p><strong>建议　${E(t.fix)}</strong></article>`).join("")}
 ${!standalone && !active ? `<div class="actions">${btn("fix", "按建议回填", "btn solid", a.id)}${a.alternatives.map((t) => btn("alt", "改选 " + t.name, "btn line", t.id)).join("")}</div>` : ""}
 <div class="advice"><div class="band"><b>类案提示 · ${E(a.model.focus)}</b>${badge("3 个近邻", "muted")}</div>
 <p>${E(a.model.advice)}</p><small>${a.model.neighbors.map((z) => E(z.id + "　" + z.distance.toFixed(3))).join(" / ")} · 距离越小越接近</small>
 ${a.model.outside_fields.length ? `<p>以下参数超过类案范围　${a.model.outside_fields.map(E).join(" / ")}</p>` : ""}</div>
 <details><summary>尺寸快照与判据 · ${a.checks.length} 条</summary>${params(a, c)}${criteria(a.checks)}</details>
 ${a.review_note ? `<div class="advice"><b>${E(a.reviewer)}　·　${E(marks[a.review_status])}</b><p>${E(a.review_note)}</p><small>${E(stamp(a.reviewed_at))}</small></div>` : ""}
 ${a.orderable ? `<div class="actions">${a.review_status === "pending" ? btn("review", "工艺师复核", "btn solid", a.id, "shield") : ""}${btn("newOrder", "模拟下单", a.review_status === "approved" ? "btn solid" : "btn line", a.id, "orders")}</div>` : ""}
 </div>`;
}
function assessment(s, c) {
  const ok = s.lib.designs.filter((d) => !d.inactive && d.scope.includes(d.kind));
  if (s.testDesign) {
    load(s, s.testDesign);
    s.testDesign = "";
  }
  if (!info.form || !ok.some((d) => d.id === info.form.design_id)) {
    const d = ok.find((q) => q.id === s.designId) || ok[0];
    if (!d) return blank("没有可评估的设计", "请先使用获准素材创作。", nav("studio", "回到工作台"));
    load(s, d.id);
  }
  const d = ok.find((q) => q.id === info.form.design_id);
  const a = getCase(info.aid);
  const earlier = c.assessments;
  return `${headline("工艺评估", "核对最小线宽、余量与设备限制，判断能否打样。", btn("benchmark", "复跑基准", "btn line", "", "play"))}
 ${chain(c, a ? (a.review_status === "approved" ? 3 : a.orderable ? 2 : 1) : 0)}
 <div class="two checks">
 ${evalForm(s, d, c)}
 <div class="card"><div class="band"><h2>初判记录</h2>${earlier.length ? btn("history", "全部 " + earlier.length + " 份", "minor", "", "clock") : ""}</div>
 ${
   a
     ? result(a, c)
     : `<div class="sample-focus">
  <img alt="材质参考" src="${["D0001", "D0002"].includes(d.id) ? "/web/img/" + d.kind + ".jpg" : art(d, "product")}"><h2>${E(d.title)}</h2><p>可调整参数后运行初判，或先载入 ${d.kind === "jewelry" ? "GJ03" : "GW03"} 比较工坊差异。</p>
  <div class="actions">${btn("useExample", "调入不合格样例", "btn line", d.kind === "jewelry" ? "GJ03" : "GW03")}</div></div>`
 }
 </div></div>
 ${note("上次初判保留原参数快照。更换参数后须重新运行初判。近邻提示不能覆盖硬性工艺限制，派单前必须完成工艺师复核。")}`;
}
function review(a, c) {
  pop(
    "工艺师复核 · " + a.id,
    `<form data-form="confirmReview" class="stack">
 <input type="hidden" name="assessment_id" value="${a.id}">
 <h3>${E(a.design_title)}　/　${E(a.factory_name)}</h3>
 ${params(a, c)}
 <details><summary>核对全部判据</summary>${criteria(a.checks)}</details>
 ${note(a.model.advice)}
 <div class="split"><label>复核岗位代号<input name="reviewer" required maxlength="32" placeholder="例，工艺甲"></label>
 <label>复核结论<select name="decision" required>${opt("", "", "请选择")}${opt("", "approve", "同意按本次尺寸打样")}${opt("", "reject", "退回修改")}</select></label></div>
 ${noteField("意见", "note", "记录已核对的尺寸、夹具和余量")}
 <label class="tick"><input type="checkbox" required>已核对上述资料，仅模拟复核，不作实际生产签署。</label>
 <button class="btn solid">记录本次复核</button></form>`,
  );
}
function orderDialog(a, c) {
  const kind = c.kinds[a.kind];
  const f = kind.factories.find((t) => t.id === a.factory_id);
  pop(
    "选择共创模式",
    `<form data-form="placeOrder" class="stack">
 <input type="hidden" name="assessment_id" value="${a.id}"><input type="hidden" name="request_id" value="${requestId()}">
 <p>${E(a.design_title)} / ${E(f.name)} / ${f.lead_days} 天　${status(a)}</p>
 <div class="advice"><b>按初判 ${E(a.id)} 的尺寸下单</b><p>${E(
   Object.entries(sizes(a, c))
     .map(([label, value]) => label + " " + value)
     .join(" · "),
 )}</p></div>
 ${c.modes.map((t) => `<label class="mode"><input type="radio" name="mode" value="${t.id}" ${t.id === "custom" ? "checked" : ""}><div><b>${E(t.label)}</b><small>${E(t.description)}</small></div><strong>${money(kind.prices[t.id])}</strong></label>`).join("")}
 ${noteField("订单备注（定制必填）", "note", "例如，保留正面潮线，背面不要刻字", false)}
 <details><summary>质量约定与退款路径</summary>${list(kind.quality)}<p>${E(c.refund_policy)}</p></details>
 ${note("每次模拟一件。不收款，不发货。预售成团后重算交期。")}
 <button class="btn solid">确认模拟下单</button></form>`,
  );
}
function orderMark(a) {
  const hue = ["settled", "shipped"].includes(a.status)
    ? ""
    : ["disputed", "qc_failed", "refunded"].includes(a.status)
      ? "bad"
      : "pending";
  return badge(a.status_label, hue);
}
function deliveryForm(o, act) {
  const decision = o.actions.find((z) => z.id === act);
  if (!decision) throw Error("操作已变化，请刷新订单");
  const important = {
    dispatch: "以已复核工艺单派至" + o.factory_name + "，仅作本地演练。",
    release: "本批所有有效预售会一起开启，交期将从成团日重新计算。",
    refund: "本单将全额退回。已完成的模拟分账会逐笔冲回。联名编号一经注销将不再复用。",
    settle: "确认模拟收货并执行三方分成。后续退款必须先发起争议。",
    ship: "演示运单只记录编号，不传输姓名、地址或物流信息。",
    dispute: "将暂停后续流转，待双方演练协商后恢复或全额退款。",
  };
  const checks = act === "qc_pass";
  pop(
    decision.label + " · " + o.id,
    `<form class="stack" data-form="next">
 <input name="request_id" type="hidden" value="${requestId()}">
 <input name="order_id" type="hidden" value="${o.id}"><input name="op" type="hidden" value="${act}">
 <p>${E(o.design_title)}　/　${money(o.amount_cents)}　/　${E(o.factory_name)}</p>
 ${important[act] ? note(important[act]) : ""}
 ${checks ? o.quality.map((text) => `<label class="tick"><input type="checkbox" required>${E(text)}</label>`).join("") : ""}
 ${act === "settle" ? splitTable(o) : ""}
 ${noteField("操作说明" + (decision.note_required ? "（必填）" : "（选填）"), "note", checks ? "核对样件与量具结果" : "仅填写合成记录，勿填真实身份或编号", decision.note_required)}
 <div class="actions"><button type="submit" class="btn solid">确认${E(decision.label)}</button>${btn("close", "返回", "plain")}</div></form>`,
  );
}
function splitTable(o) {
  return tab(
    ["分成方", "比例", "计划分成"],
    o.splits.map((a) => [E(a.party), a.bps / 100 + "%", money(a.amount_cents)]),
  );
}
function orderDetail(o, c) {
  const a = getCase(o.assessment_id);
  const p = o.presale;
  const ed = o.edition;
  return `<div class="card stack">
   <div class="band"><div><span class="code">${o.id} · ${E(o.mode_label)}</span><h2>${E(o.design_title)}</h2></div>${orderMark(o)}</div>
   <div class="statusline">${pairs([
     ["模拟收款", money(o.paid_cents)],
     ["工坊", o.factory_name],
     ["交期", o.due_date + " / " + o.lead_days + " 天"],
     ["工艺复核", marks[o.review_status]],
     ["工艺单", o.sheet?.id || "未生成"],
     ["派工号", o.dispatch?.id || "未派单"],
     ["运单", o.tracking_code || "未发货"],
     ["定制要求", o.note || "无"],
   ])}</div>
   ${p ? `<div class="band"><b>预售 ${p.count} / ${p.target} 件　${p.opened ? "已成团" : "待成团"}</b>${a.orderable && !p.opened && o.status === "presale" ? btn("another", "同批再预售一件", "btn line", o.id) : ""}</div>` : ""}
   ${
     ed
       ? `<div class="edition"><span>联名限量　${E(ed.status)}</span><strong>${String(ed.number).padStart(2, "0")} / ${ed.total}</strong><small>${E(ed.code)}</small>
   ${
     ed.archive
       ? `<details><summary>收藏档案 · 模拟</summary>${pairs([
           ["联名", ed.archive.creator_role + " × " + ed.archive.factory_name],
           ["核签岗位", ed.archive.reviewer],
           ["开档", stamp(ed.issued_at)],
           ["注销", stamp(ed.revoked_at)],
           ["工艺单", ed.archive.sheet_id],
         ])}</details>`
       : ""
   }</div>`
       : ""
   }
   ${o.hold_reason ? note(o.hold_reason, "warn") : ""}
   <div class="actions">
    ${o.review_status === "pending" && a.orderable && o.status !== "refunded" ? btn("review", "工艺师复核", "btn line", a.id, "shield") : ""}
    ${o.actions.map((t) => btn("step", t.label, ["refund", "dispute", "qc_fail"].includes(t.id) ? "btn risk" : "btn solid", t.id)).join("")}
   </div>
   <details><summary>尺寸、质检与退款约定</summary>${params(a, c)}${list(o.quality)}${note(o.refund_policy)}
      ${o.sheet ? `<h3>工艺单 ${E(o.sheet.id)}</h3>${criteria(o.sheet.operations.flatMap((t) => t.criteria.map((k) => ({ ...k, process: t.process, passed: true }))))}` : ""}</details>
   <div><h3>模拟资金台账</h3>
    ${tab(
      ["时间", "动作", "账务方", "托管变动"],
      o.ledger.map((e) => [E(stamp(e.at)), E(e.label), E(e.party), money(e.amount_cents)]),
    )}
    <p class="balance">收款 ${money(o.paid_cents)} = 分成净额 ${money(o.settled_cents)} + 退款 ${money(o.refunded_cents)} + 托管 ${money(o.escrow_cents)}</p>
    <details><summary>三方分配计划</summary>${splitTable(o)}<small>以分为单位计算。先向下取整，尾分按余数由大到小补齐。</small></details>
   </div>
   <div><h3>订单轨迹</h3><ol class="timeline">${[...o.events]
     .reverse()
     .map(
       (e) =>
         `<li><strong>${E(e.label)}</strong> <small>${E(stamp(e.at))}</small><p>${E(e.note)}</p></li>`,
     )
     .join("")}</ol></div>
  </div>`;
}
function orders(s, c) {
  const stats = c.stats;
  let o = getOrder(info.oid) || c.orders[0];
  const viewOrders = c.orders.filter((a) => info.filter === "all" || info.filter === a.mode);
  if (!viewOrders.includes(o)) o = viewOrders[0];
  info.oid = o?.id || "";
  return `${headline("订单与品控", "模拟订单仅保存在本机。所有金额为人民币演示值。", nav("check", "发起工艺评估", "btn line"))}
  <div class="metrics">${metric("订单", stats.orders + " 笔")}${metric("模拟托管余额", money(stats.escrow_cents))}${metric("模拟分成净额", money(stats.settled_cents))}${metric("累计退款", money(stats.refunded_cents))}</div>
  <div class="two queue">
   <div class="card stack">
   ${band("当前订单", `<select data-on="filter" aria-label="模式">${opt(info.filter, "all", "全部模式")}${c.modes.map((v) => opt(info.filter, v.id, v.label)).join("")}</select>`)}
   <div class="items">${viewOrders.map((t) => `<button type="button" class="record" data-do="showOrder" aria-pressed="${t.id === info.oid}" data-value="${t.id}"><span><small>${E(t.id)} · ${E(t.mode_label)}</small>${orderMark(t)}</span><b>${E(t.design_title)}</b><span>${money(t.paid_cents)} <small>${E(t.due_date)} 交付</small></span></button>`).join("") || "<p>此模式暂无订单。</p>"}</div></div>
   ${o ? orderDetail(o, c) : blank("从一份初判记录开始", "通过初判后，即可模拟下单。", btn("history", "查看初判记录", "btn line"))}
  </div>`;
}
function rules(s, c) {
  const rows = c[info.target + "s"].filter((q) => q.kind === info.kind);
  return `${headline("工坊与设备", "校准前先记录依据。变更保留旧版本，并在派单前复验。", btn("benchmark", "复跑 24 个样例", "btn line", "", "play"))}
 <div class="card stack">
 <div class="band">${segments(kindName, info.kind, "kind")}${segments({ rule: "通用工艺", machine: "设备能力" }, info.target, "target")}</div>
 <div class="workshops">${c.kinds[info.kind].factories.map((f) => `<div>${icon(info.kind, 26)}<b>${E(f.id + " · " + f.name)}</b><small>约 ${f.lead_days} 天</small></div>`).join("")}</div>
 ${band("当前阈值", badge("v" + c.revision))}
 ${tab(
   ["编号", "工序 / 设备", "判定项", "限制", "风险", "操作"],
   rows.map((z) => [
     E(z.id),
     E(z.process) + (z.device ? `<small>${E(z.factory_id + " · " + z.device)}</small>` : ""),
     E(z.label),
     E(z.op + " " + z.value + " " + z.unit),
     E(z.risk),
     btn("edit", "调整", "minor", z.id),
   ]),
 )}
 <details ${c.changes.length ? "open" : ""}><summary>变更记录 · ${c.changes.length} 次</summary>
 ${
   c.changes.length
     ? tab(
         ["版本", "参数", "调整前", "调整后", "依据", "时间"],
         c.changes.map((r) => [
           "v" + r.revision,
           E(r.id),
           E(r.old_value),
           E(r.new_value),
           E(r.note),
           E(stamp(r.at)),
         ]),
       )
     : "<p>尚未修改规则。</p>"
 }</details>
 ${link("/manual/forge/README.md", "数据表维护与工艺说明")}
 </div>`;
}
function history(c) {
  pop(
    "初判记录",
    c.assessments.length
      ? tab(
          ["评估号", "设计 / 工坊", "初判", "复核", ""],
          c.assessments.map((a) => [
            E(a.id),
            E(a.design_title) + `<small>${E(a.factory_name)}</small>`,
            E(marks[a.result]),
            status(a),
            btn("inspect", "查看", "minor", a.id),
          ]),
        )
      : blank(
          "还没有初判记录",
          "先选设计，并填写一组试制参数。",
          nav("check", "评估首款", "btn line"),
        ),
    true,
  );
}
export async function view(s, fresh) {
  if (fresh || !info.catalog) {
    const [c] = await Promise.all([api("forge/overview"), s.read(fresh)]);
    info.catalog = c;
  }
  return { check: assessment, orders, rules }[s.page](s, info.catalog);
}
export function after(s) {
  if (s.page !== "check" || !info.aid) return;
  const a = getCase(info.aid);
  const form = $("form[data-form=evaluate]");
  if (!a || !form || !$("#old-result")) return;
  const verify = () => {
    const changed = Object.entries(a.params).some(([key, value]) => {
      const input = form.elements.namedItem(key);
      return !input || !input.value || Number(input.value) !== value;
    });
    for (const id of ["#edit-notice", "#old-result"]) {
      const region = $(id);
      region.hidden = !changed;
      region.innerHTML = changed
        ? note("尺寸已修改，" + a.id + " 仍为原记录。请重新运行工艺初判。", "bad")
        : "";
    }
    for (const btn of document.querySelectorAll("#workarea .result button[data-do]")) {
      if (["fix", "alt", "review", "newOrder"].includes(btn.dataset.do)) btn.disabled = changed;
    }
  };
  form.addEventListener("input", verify);
  verify();
}
export async function act(s, k, v, el) {
  const c = info.catalog;
  const current = getCase(info.aid);
  const f = info.form;
  const show = () => s.repaint(false);
  async function reload(message) {
    dismiss();
    info.catalog = await api("forge/overview");
    toast(message);
    await show();
  }
  const nums = (form) => {
    const { design_id, factory_id, ...params } = data(form);
    return {
      design_id,
      factory_id,
      params: Object.fromEntries(Object.entries(params).map(([k, n]) => [k, Number(n)])),
    };
  };
  switch (k) {
    case "sample":
    case "useExample": {
      const q = c.samples.find((q) => q.id === v);
      if (q) {
        info.form = {
          design_id: f.design_id,
          factory_id: q.factory_id,
          sample: q.id,
          params: { ...q.params },
        };
        info.aid = "";
      } else load(s, f.design_id);
      return show();
    }
    case "factory":
      info.form = nums($("form[data-form=evaluate]"));
      info.aid = "";
      return show();
    case "pickDesign":
    case "designReset":
      load(s, k === "pickDesign" ? v : f.design_id);
      return show();
    case "evaluate": {
      const p = nums(el);
      const { assessment } = await api("forge/assess", p);
      info.form = p;
      info.aid = assessment.id;
      await reload("评估已记录为 " + assessment.id);
      if (innerWidth < 901) $(".result").scrollIntoView({ block: "start" });
      return;
    }
    case "fix":
      info.form = {
        design_id: f.design_id,
        factory_id: current.factory_id,
        params: { ...current.suggested_params },
      };
      info.aid = "";
      toast("已回填建议，请重新运行初判");
      await show();
      $("form[data-form=evaluate]").scrollIntoView({ block: "nearest" });
      return;
    case "alt":
      info.form = { design_id: f.design_id, factory_id: v, params: { ...current.params } };
      info.aid = "";
      toast("保留原尺寸，请再次运行初判");
      return show();
    case "history":
      return history(c);
    case "inspect":
      return pop(v + " · 初判记录", result(getCase(v), c, true));
    case "review":
      return review(getCase(v), c);
    case "newOrder":
      return orderDialog(getCase(v), c);
    case "confirmReview":
      await api("forge/review", data(el));
      return reload("已保存岗位复核记录");
    case "placeOrder": {
      const r = await api("forge/order", data(el));
      info.oid = r.order.id;
      info.filter = "all";
      dismiss();
      toast((r.replayed ? "已恢复订单 " : "已记录模拟订单 ") + info.oid);
      if (s.page !== "orders") return s.change("orders");
      return s.repaint();
    }
    case "step":
      return deliveryForm(getOrder(info.oid), v);
    case "next":
      await api("forge/step", data(el));
      return reload("模拟订单已更新");
    case "another": {
      const o = getOrder(v);
      orderDialog(getCase(o.assessment_id), c);
      $("#dialog [value=presale]").checked = true;
      return;
    }
    case "filter":
      info.filter = v;
      return show();
    case "showOrder":
      info.oid = v;
      return show();
    case "kind":
    case "target":
      info[k] = v;
      return show();
    case "edit": {
      const q = c[info.target + "s"].find((q) => q.id === v);
      return pop(
        "修改阈值 " + q.id,
        `<form class="stack" data-form="change">
      <input type="hidden" name="target" value="${info.target}"><input type="hidden" name="id" value="${q.id}"><input type="hidden" name="revision" value="${c.revision}">
      <p>${E(q.process + " / " + (q.device || "通则") + " · " + q.label + " " + q.op + " " + q.value + " " + q.unit)}</p>
      ${note(q.risk)}
      <label>新阈值（${E(q.unit)}）<input type="number" name="value" min="${q.min}" max="${q.max}" step="${q.step}" value="${q.value}" required></label>
      ${noteField("调整依据", "note", "例如，演练样件 07 更换夹具，量规验证通过")}
      <button class="btn solid">保存并校验可行性</button></form>`,
      );
    }
    case "change": {
      const q = data(el);
      q.revision = Number(q.revision);
      q.value = Number(q.value);
      const a = await api("forge/edit", q);
      return reload("已保存阈值版本 v" + a.revision);
    }
    case "benchmark": {
      const report = await api("forge/benchmark");
      return pop(
        "工艺基准　" + report.passed + " / " + report.total,
        `<p>对照首次建库的规则快照与人工预期。实时阈值调整不会覆盖基准。</p>
    ${tab(
      ["样例", "工坊", "预期", "结果", "阻断项", "判据"],
      report.rows.map((a) => [
        E(a.id + " · " + a.title),
        E(a.factory_id),
        E(marks[a.expected]),
        badge(marks[a.actual], a.matched ? "" : "bad"),
        E(a.actual_failed_ids.join("、") || "—"),
        E(a.reason),
      ]),
    )}`,
        true,
      );
    }
    default:
      throw Error("找不到工艺操作");
  }
}
