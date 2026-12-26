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
  headline,
  segments,
  link,
  note,
  band,
  pairs,
  badge,
  nav,
} from "./ui.js";
let episode,
  tab = "screen",
  group = "all",
  contest;
const assets = [
  ["sight", "照湾 · 中立", "zhaowan.svg"],
  ["sight", "照湾 · 警觉", "zhaowan-signal.svg"],
  ["sight", "照湾 · 递镜", "zhaowan-reach.svg"],
  ["sound", "听洄 · 中立", "tinghui.svg"],
  ["sound", "听洄 · 示意", "tinghui-signal.svg"],
  ["sound", "听洄 · 抬爪", "tinghui-reach.svg"],
  ["objects", "缺瓣镜环", "open-ring.svg"],
  ["objects", "完整镜环", "tide-lock.svg"],
  ["objects", "耳坠", "ear-petal.svg"],
  ["objects", "湾灯", "lantern.svg"],
  ["objects", "送灯船", "packet.svg"],
  ["objects", "工作台生成镜心", "inlay.png"],
  ["art", "照湾设定卡", "zhaowan-guide.jpg"],
  ["art", "听洄设定卡", "tinghui-guide.jpg"],
  ["art", "短片海报", "poster.jpg"],
  ["art", "19 镜图册", "board.jpg"],
];
const doc = (file, t) => link("/manual/story/" + file + ".md", t);
function preview() {
  return `<div class="screenroom">
  <div class="screen">
   <video id="episode" controls preload="metadata" playsinline aria-label="湾灯记，缺一瓣的光" poster="/story/assets/poster.jpg" src="/story/bay-lanterns.mp4">本机播放器无法播放，可下载成片后查看。</video>
   <div class="row"><div><h2>${E(episode.title)}</h2><small>${E(episode.title_en)} · 60 秒 · 1080p / 24 fps</small></div>
   <a class="btn line" href="/story/bay-lanterns.mp4" download>${icon("save")}成片</a></div>
   <p>听洄从船舷传来的两短一长中认出小船，照湾发现它正冲向暗礁。两人要用最后一瓣点亮熄灭的湾灯。</p>
   <div class="links">${doc("storyboard", "分镜台本")}${link("/story/subtitles.zh.srt", "中文字幕")}${link("/story/subtitles.en.srt", "English SRT")}${doc("verification", "制作核验")}</div>
   ${note("原创虚构 · AI 辅助制作。合成英文对白，中文硬字幕。部分播放器会默认打开额外的英文字轨，重叠时可关闭。")}
  </div>
  <div class="card">
    ${band("分镜时间轴", badge(episode.shots.length + " 镜", "muted"))}
    <div class="shots">${episode.shots
      .map(
        (
          a,
          j,
        ) => `<button type="button" aria-label="跳至第 ${j + 1} 镜" data-do="cue" data-value="${j}"><span>${String(j + 1).padStart(2, "0")}</span>
      <div><b>${E(a.lens)}</b><small>${E(a.action)}</small></div><time>${a.at.toFixed(2)}s</time></button>`,
      )
      .join("")}</div></div>
 </div>`;
}
function characters() {
  return `<div class="row">${segments({ all: "全部", sight: "照湾", sound: "听洄", objects: "道具", art: "图册" }, group, "group")}
  ${doc("character-bible", "角色设定手册")}</div>
  <div class="libgrid">${assets
    .filter((a) => group === "all" || a[0] === group)
    .map(
      ([g, title, file]) => `<section class="card artcard">
  <button class="artbutton prop" data-do="inspect" type="button" data-value="${file}"><img loading="lazy" alt="${E(title)}" src="/story/assets/${file}"></button>
  <div class="bodytext"><div class="band"><b>${E(title)}</b><a class="tool" aria-label="下载${E(title)}" download href="/story/assets/${file}">${icon("save")}</a></div>
  <span class="code">${file.split(".").pop().toUpperCase()}　/　演示素材</span></div></section>`,
    )
    .join("")}</div>`;
}
function license() {
  return `<div class="two">
 <div class="card stack">
 ${band("从剧本到样片", badge("审阅版"))}
 <ol class="timeline">
  <li><b>剧本与镜头</b><p>先定位三次亮灭和两组叩击，再给九句对白保留停顿。</p>${doc("storyboard", "对照时间轴")}</li>
  <li><b>角色与工艺</b><p>使用原创矢量道具和角色。镜心来自工作台 D0001 的潮汐主题与 2026 号种子。</p>${doc("character-bible", "核对角色连续性")}</li>
  <li><b>动画与声音</b><p>按每秒 24 帧生成镜头，再对齐合成对白和拟音。成片保留中文，另附英文字幕。</p>${doc("README", "复跑样片")}</li>
  <li><b>放行前检查</b><p>记录素材来源、版本和审核人。涉及真人、历史、传统技艺与宗教场所时另作授权、事实核验与标识。</p>${doc("rights/review", "审核单")}</li>
 </ol></div>
 <div class="card stack">
  ${band("衍生品边界", badge("待正式授权", "pending"))}
  <img alt="镜环示意" src="/story/assets/tide-lock.svg" class="crest">
  <p>本次只开放仓库审阅、样片展示与复跑。不得据此生产、销售或主张传统文化原型和宗教场所名称的独占权。</p>
  <p>珠宝吊饰、鞋服联名、木雕收藏和文创礼赠分别设有样品核对、缺陷留样、整改与召回条件。</p>
  <div class="links">${doc("rights/license", "授权合同草案")}${doc("rights/products", "四类衍生品规范")}</div>
 </div></div>`;
}
function film() {
  return `${headline(episode.series, "一枚镜环，两个守望海湾的伙伴。", segments({ screen: "短片", assets: "视觉资产", license: "制作与授权" }, tab, "filmTab"))}
 ${tab === "screen" ? preview() : tab === "assets" ? characters() : license()}`;
}
function festival(t) {
  return `${headline("共创赛事", "演练双盲评审、申诉纠错和有限授权入库。", link("/manual/designkit/OPERATIONS.md", "运营手册"))}
 <div class="two">${t.tracks
   .map(
     (g, j) => `<div class="card track">
  <img alt="赛道示意图" src="/web/img/${g.id}.jpg">
  <div><span class="code">TRACK　0${j + 1}</span><h2>${E(g.name)}</h2><p>${E(g.brief)}</p></div></div>`,
   )
   .join("")}</div>
 <section class="card stack">${band("评审结果演练", badge("模拟数据", "pending"))}
 <div class="badges">${t.criteria.map((g) => badge(g.name + " " + g.weight + "%", "muted")).join("")}</div>
 <div class="tablebox"><table><thead><tr><th>作品</th><th>赛道</th><th>评分</th><th>裁定</th><th>依据</th><th>授权</th></tr></thead>
 <tbody>${t.entries
   .map(
     (
       a,
     ) => `<tr><td><strong>${E(a.title)}</strong><small>${E(a.id + " · " + a.revision)}</small></td><td>${E(a.track_name)}</td>
 <td>${a.original_score !== a.score && a.score !== null ? `<s>${E(a.original_score)}</s> ` : ""}${a.score ?? "待审"}</td>
 <td>${badge(a.status, a.eligible ? "" : "pending")}</td><td>${E(a.reason)}</td>
 <td>${t.registrations[a.id] ? nav("library", "已登记 " + t.registrations[a.id], "minor") : t.winners.includes(a.id) ? btn("permit", "审核入库", "minor", a.id) : "—"}</td></tr>`,
   )
   .join("")}</tbody></table></div>
 ${note(t.notice)}
 <div class="links">${link("/manual/designkit/README.md", "评审复跑")}${link("/manual/designkit/HANDOFF.md", "授权入库流程")}${link("/manual/designkit/FORMS.md", "赛事表单模板")}</div>
 </section>`;
}
export async function view(s, fresh) {
  if (s.page === "film") {
    if (!episode) episode = await (await fetch("/story/episode.json")).json();
    return film();
  }
  if (!contest || fresh) contest = await api("festival/overview");
  return festival(contest);
}
export function after() {
  const v = $("#episode");
  if (!v) return;
  let last = -1;
  v.ontimeupdate = () => {
    const n = episode.shots.filter((q) => q.at <= v.currentTime).length - 1;
    const shots = $(".shots");
    if (!shots || last === n) return;
    const selected = shots.children[n];
    if (last >= 0) shots.children[last]?.removeAttribute("aria-current");
    selected.setAttribute("aria-current", "true");
    if (!v.paused && !shots.matches(":hover"))
      shots.scrollTop = Math.max(0, selected.offsetTop - shots.offsetTop - 78);
    last = n;
  };
}
export async function act(s, k, v) {
  if (k === "cue") {
    const movie = $("#episode");
    movie.currentTime = episode.shots[Number(v)].at;
    await movie.play();
    return;
  }
  if (k === "filmTab") tab = v;
  if (k === "group") group = v;
  if (k === "inspect") {
    const [, title, file] = assets.find((a) => a[2] === v);
    return pop(title, `<img class="zoom prop" src="/story/assets/${file}" alt="${E(title)}">`, true);
  }
  if (k === "permit") {
    const p = contest.permits[v],
      entry = contest.entries.find((a) => a.id === v);
    return pop(
      "核对模拟授权 · " + v,
      `${pairs([
        ["作品", p.title],
        ["来源", p.source],
        ["审核说明", p.review],
        ["号位演练", entry.edition + " 个（未发行）"],
      ])}
   ${note("仅用于设计预览。入库的是按合成概念重绘的示意图，不会自动授予打样、预售或商业权限。")}
   <div class="actions">${btn("enter", "确认演示入库", "btn solid", v)}${btn("close", "暂不入库", "plain")}</div>`,
    );
  }
  if (k === "enter") {
    const a = await api("studio/contest", { entry_id: v, approve: true });
    dismiss();
    toast("已登记 " + a.item.id + " · 仅供设计参考");
    contest = null;
    s.lib = null;
  }
  return s.repaint(false);
}
