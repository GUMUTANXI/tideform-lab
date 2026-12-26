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
  pairs,
  headline,
  note,
  opt,
  list,
  blank,
  band,
  badge,
  stamp,
  nav,
  data,
  segments,
  link,
  illustration,
} from "./ui.js";
const cache = {
  db: null,
  answer: null,
  lid: 0,
  tab: "crm",
  language: "en",
  focus: "sample",
  offset: 0,
  filter: "",
};
function industry(s, c) {
  return `<div class="industries">${c.industries.map((d) => `<button type="button" aria-pressed="${s.industry === d.id}" data-do="industry" data-value="${d.id}">${illustration(d.id, d.product)}<span>${E(d.name.split("（")[0])}</span></button>`).join("")}</div>`;
}
function charts(c) {
  const m = c.metrics;
  return `<div class="two">
  <div class="card stack"><h2>目的市场</h2>${c.markets
    .map((t) => {
      const n = m.by_market[t.id],
        v = (100 * n) / Math.max(1, m.leads);
      return `<div class="barrow"><b>${E(t.name)}</b><div><i style="width:${v}%"></i></div><span>${n} 笔</span></div>`;
    })
    .join(
      "",
    )}${note("成交率以当前行业已成交笔数除以全部询盘。初始样例也计入，未记录任何实际收入。")}</div>
  <div class="card stack"><h2>阶段与渠道</h2>
  ${pairs(Object.entries({ new: "待跟进", followed: "跟进中", quoted: "已报价", won: "成交", lost: "失单" }).map(([k, v]) => [v, m.by_stage[k] + " 笔"]))}
  ${pairs(c.channels.map((t) => [t.name, m.by_channel[t.id] + " 笔"]))}</div></div>`;
}
function assistant(c) {
  const a = cache.answer;
  return `<div class="two">
 <div class="card stack">
  <h2>企业知识助手</h2><p>检索当前行业已核对的资料。可用中英文提问，越界时会拒答。</p>
  <div class="chips">${c.questions.map((q) => btn("askSample", q, "chip", q)).join("")}</div>
  <form class="stack" data-form="ask"><label>问题<textarea rows="2" maxlength="200" name="question" required placeholder="输入打样或质检问题">${E(a?.q || "")}</textarea></label>
  <button class="btn solid">查找依据</button></form>
  ${
    a
      ? `<div class="answer">${badge(a.status === "answered" ? "已找到出处" : "转交人工", a.status === "answered" ? "" : "pending")}
   <p>${E(a.answer)}</p>
   ${a.citations.map((t) => `<blockquote><b>${E(t.title)}</b><p>${E(t.quote)}</p><small>${E(t.source + " · " + t.id + " · v" + t.version)}</small></blockquote>`).join("")}
   <small>${E(a.steps.join(" → "))}</small></div>`
      : ""
  }
 </div>
 <div class="card stack"><h2>样册资料库</h2>
 ${c.docs.map((t) => `<details><summary>${E(t.title)}</summary><p>${E(t.text)}</p><small>${E(t.source + " · " + t.id + " / v" + t.version)}</small></details>`).join("")}
 ${note("仅基于当前样册匹配词项和原文。员工核实后再使用。健康行业仅展示普通收纳用品。")}
 </div></div>`;
}
function box(l, c) {
  return `<div class="card stack">
  <div class="band"><div><span class="code">${E(l.customer + " · " + l.receipt)} / ${l.seed ? "合成样例" : "本地新增"}</span>
  <h2>${E(l.product)}</h2></div>${badge(l.stage_label)}</div>
  ${pairs([
    ["渠道", l.channel_label],
    ["市场", l.market_label],
    ["主题", l.topic_label],
    ["数量", l.quantity + " " + l.unit],
    ["分派岗位", l.role],
    ["优先级", l.priority],
    ["记录时间", stamp(l.created_at)],
    ["跟进期限", stamp(l.due_at)],
  ])}
  ${l.task ? note(l.task + (l.overdue ? " · 已超时" : ""), l.overdue ? "warn" : "") : ""}
  ${l.draft ? `<div class="advice"><div class="band"><b>跟进草稿</b>${badge("仅本机 · 未发送", "muted")}</div><p>${E(l.draft)}</p><small>依据 ${E((l.doc_id || "流程跟进模板") + " · v" + l.version)}</small></div>` : ""}
  <div class="actions">${l.actions.map((t) => btn("leadMove", t.label, t.id === "lose" ? "btn risk" : "btn solid", t.id)).join("")}${btn("leadHistory", "过程记录", "btn line", l.id, "clock")}</div>
  <details><summary>工作流 · ${E(c.workflow.name)}</summary>
  <p>${E(c.workflow.summary)}</p>${list(c.workflow.steps)}</details>
 </div>`;
}
function crm(s, c) {
  const records = [...c.leads].sort((a, b) => b.id - a.id);
  const l = records.find((r) => r.id === cache.lid) || records[0];
  cache.lid = l?.id || 0;
  return `<div class="two queue">
 <div class="card stack">
 ${band("客户记录", tool("leadReset", "刷新客户记录", "refresh"))}
 <form class="inline" data-form="searchClient"><input type="search" name="q" aria-label="回执号或客户编号" placeholder="检索回执号或客户编号" value="${E(cache.filter)}" maxlength="12"><button aria-label="查找" type="submit" class="tool">${icon("find")}</button></form>
 <div class="items">${records
   .map(
     (
       t,
     ) => `<button type="button" class="record" data-do="lead" aria-pressed="${t.id === l.id}" data-value="${t.id}">
 <span><b>${E(t.customer)}</b>${badge(t.stage_label, t.overdue ? "bad" : t.actions.length ? "pending" : "")}</span>
 <span>${E(t.market_label + " · " + t.topic_label)}<small>${E(t.quantity + " " + t.unit)}</small></span></button>`,
   )
   .join("")}</div>
 <div class="actions">${cache.offset ? btn("prev", "上一页", "minor") : ""}${!cache.filter && cache.offset + c.leads.length < c.metrics.leads ? btn("next", "下一页", "minor") : ""}</div></div>
 ${l ? box(l, c) : blank("当前行业暂无匹配", "可清空检索词或打开样册走一笔模拟询盘。", nav("site", "出海站点"))}</div>`;
}
function enterprise(s, c) {
  const m = c.metrics;
  return `${headline("企业服务", "切换行业配置，查看各自的样册、跟进时限与询盘记录。", nav("site", "打开出海站点", "btn line"))}
 ${industry(s, c)}
 <div class="metrics">${metric("询盘总数", m.leads + " 笔")}${metric("待跟进", m.pending + " 笔", "其中 " + m.overdue + " 笔超时")}${metric("模拟成交", m.won + " 笔")}${metric("模拟成交率", m.conversion + "%")}</div>
 <div class="row"><div>${segments({ crm: "询盘跟进", docs: "知识问答", stats: "经营分析" }, cache.tab, "tab")}</div>
 <div class="links">${link("/manual/harbor/FDE.md", "驻企手册")}${link("/manual/harbor/PROFILE.md", "一企一档")}</div></div>
 ${cache.tab === "crm" ? crm(s, c) : cache.tab === "docs" ? assistant(c) : charts(c)}`;
}
function site(s, c, page) {
  const route = `/export/${s.industry}/${cache.language}${cache.focus === "sample" ? "" : "/" + cache.focus}`;
  return `${headline("出海站点", "依据行业样册生成中英文产品页，询盘自动进入本机客户记录。", btn("crm", "回看询盘", "btn line", "", "enterprise"))}
 ${industry(s, c)}
 <div class="two sitegrid"><div class="card stack">
  ${band("生成设置", badge("站点预览"))}
  <label>展示语言<select data-on="language">${opt(cache.language, "zh", "简体中文")}${opt(cache.language, "en", "English")}</select></label>
  <label>主文案方向<select data-on="focus">${c.topics.map((a) => opt(cache.focus, a.id, a.name)).join("")}</select></label>
  <div class="seo">
    <span class="code">SEO / META</span><h3>${E(page.title)} · Tideform</h3>
    <small>${E(route)}</small>
    <p>${E(page.description)}</p>
    <div class="badges">${page.keywords.map((k) => badge(k, "muted")).join("")}</div>
  </div>
  <a id="siteopen" class="btn solid fill" href="${route}" rel="noopener" target="_blank">打开完整样册并试填 ${icon("jump")}</a>
  <small>静态文案由本地配置配对生成。演练不发布到公网，不需要输入联系方式。</small>
 </div>
 <div class="previewcard">
 ${illustration(s.industry, page.product)}
 <div><span class="code">TIDEFORM / ${E(cache.language.toUpperCase())}</span><h2>${E(page.product)}</h2><p>${E(page.scene)}</p>
 <h3>${E(page.headline)}</h3><p>${E(page.summary)}</p></div></div></div>`;
}

export async function view(s, fresh) {
  if (!cache.db || cache.db.industry !== s.industry || fresh) {
    cache.db = await api("harbor/overview", {
      industry: s.industry,
      limit: 50,
      offset: cache.offset,
      record: cache.filter,
    });
    s.industry = cache.db.industry;
  }
  if (s.page === "site") {
    const p = await api("harbor/site", {
      industry: s.industry,
      lang: cache.language,
      focus: cache.focus,
    });
    return site(s, cache.db, p);
  }
  return enterprise(s, cache.db);
}
export async function act(s, k, v, el) {
  const refresh = () => {
    cache.db = null;
    return s.repaint(false);
  };
  const c = cache.db;
  const l = c.leads.find((r) => r.id === cache.lid);
  switch (k) {
    case "tab":
      cache.tab = v;
      break;
    case "industry":
      s.industry = v;
      cache.offset = 0;
      cache.answer = null;
      cache.filter = "";
      cache.lid = 0;
      return refresh();
    case "prev":
      cache.offset = Math.max(0, cache.offset - 50);
      return refresh();
    case "next":
      cache.offset += 50;
      return refresh();
    case "searchClient":
      if (data(el).q.trim() && !/^[RC]?[0-9]{1,11}$/i.test(data(el).q.trim()))
        throw Error("输入回执号或客户编号，可省略字母");
      cache.offset = 0;
      cache.lid = 0;
      cache.filter = data(el).q.trim();
      return refresh();
    case "leadReset":
      cache.filter = "";
      cache.lid = 0;
      cache.offset = 0;
      return refresh();
    case "language":
    case "focus":
      cache[k] = v;
      break;
    case "crm":
      cache.tab = "crm";
      cache.offset = 0;
      cache.lid = 0;
      cache.filter = "";
      return s.change("enterprise");
    case "lead":
      cache.lid = Number(v);
      break;
    case "leadMove": {
      const action = l.actions.find((z) => z.id === v);
      return pop(
        action.label + " · " + l.customer,
        `<p>在当前客户记录上执行「${E(action.label)}」，并生成下一步跟进记录。不会发送邮件或真实报价。</p>
    <div class="actions">${btn("confirmMove", "确认记录", "btn solid", v)}${btn("close", "取消", "plain")}</div>`,
      );
    }
    case "confirmMove":
      await api("harbor/advance", { industry: s.industry, lead_id: l.id, action: v });
      dismiss();
      toast("模拟跟进已记录");
      return refresh();
    case "leadHistory": {
      const r = await api("harbor/history", { industry: s.industry, lead_id: l.id });
      return pop(
        l.customer + " · 过程记录",
        `<ol class="timeline">${r.events.map((e) => `<li><strong>${E(e.actor)} · ${E(e.to_stage)}</strong><p>${E(e.task)}</p><small>${E(stamp(e.at))}</small>${e.draft ? `<p>${E(e.draft)}</p>` : ""}</li>`).join("")}</ol>`,
      );
    }
    case "ask":
    case "askSample": {
      const q = k === "ask" ? data(el).question : v;
      cache.answer = { q, ...(await api("harbor/ask", { industry: s.industry, question: q })) };
      break;
    }
    default:
      throw Error("未定义的客户操作");
  }
  return s.repaint(false);
}
