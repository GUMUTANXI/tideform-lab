# 工作台 HTTP 接口与数据契约

本页描述 [HTTP 服务](../server.py)对浏览器提供的接口。模块内调用会附加已核验的字段，有些与 HTTP 请求不同。金额字段以人民币分为整数，重量以外的几何尺寸用毫米，含水率用百分数，日期时间使用 UTC。每个写入请求独立提交或回滚。

## 一次可执行的初判

在全新默认配置下启动服务。在装有 curl 的 POSIX shell 中执行以下命令。第一条读取本机短期会话，第二条在演练库写入一份评估。结束时只移除本段创建的临时文件。

```sh
origin=http://127.0.0.1:8126
jar=$(mktemp)
curl -fsS -c "$jar" -o /dev/null "$origin/"
curl -fsS -b "$jar" -H "Origin: $origin" -H "X-Tide-Action: lab-v1" \
  -H "Content-Type: application/json" \
  --data '{"design_id":"D0001","factory_id":"J1","params":{"length_mm":32,"wall_mm":1.2,"prong_mm":0.48,"stone_mm":3,"line_mm":0.4,"depth_mm":0.2}}' \
  "$origin/api/forge/assess"
rm -f "$jar"
```

预期 `assessment.result` 为 `fail`，`issues[0].id` 为 `MJ13`，`suggested_params.prong_mm` 为 0.5，并列出可保留原尺寸的 J2。复用相同请求改为 0.50 或改选 J2，产生一份新记录，状态为 `pass` 和 `pending`。

## 传输约定

所有 `/api/组名/操作` 用 POST，正文为 UTF-8 JSON 对象。空对象写作 `{}`。提交须包含同源 Origin 及 `X-Tide-Action: lab-v1`，并使用 `application/json`。不接受多重同名 JSON 字段、非有限数、分块请求或任意扩展字段。正文上限 2,860,000 字节。工作台首页授予 `tf_local` 同站会话 Cookie，服务重启后刷新首页。产品页的 `harbor/inquire` 无需此 Cookie。该约束只支持单人演示，不能提供跨用户权限隔离。

成功返回 200 和 JSON。错误形如 `{"error":"没有这种预览"}`。常见状态有 400 格式错误、403 本机来源或会话不符、404 未知路径、413 过大、415 类型不符、422 业务校验失败、503 本地库暂不可用。写入超时先回查现有记录，仅在支持重试标识的接口以相同标识和内容重试。

| GET 或 HEAD | 结果 |
|---|---|
| `/health` | `{"status":"ok"}` |
| `/` | 工作台，页面路由为 `#/studio`、`#/library`、`#/check`、`#/orders`、`#/rules`、`#/enterprise`、`#/site`、`#/film`、`#/festival` |
| `/art/R01.png` | 会话内有效参考图。以实际素材号替换 R01 |
| `/design/D0001/thumb` | 设计缩略图。末段可用 `product` 材质 JPG、`flat` 平面 PNG 或 `svg` 下载 |
| `/export/wood/en` | 英文木作打样页。行业和语言可换，追加 `/quote` 或 `/custom` 可看另两个主题。打样也接受 `/sample` |
| `/story/bay-lanterns.mp4` | 60 秒视频，支持单段 `Range: bytes=0-31`，返回 206 |
| `/story/subtitles.zh.srt`、`/story/subtitles.en.srt` | 中文字幕和英文字幕 |
| `/manual/README.md`、`/manual/docs/ACCEPTANCE.md` | 会话内文档，返回 UTF-8 纯文本 |

## 创作与素材

前缀 `/api/studio/`。

| 操作 | 请求 | 响应要点 |
|---|---|---|
| `overview` | 可选 `limit` 1 至 120，默认 30。`offset` 从 0 起 | `assets`、`designs`、`count`、`palettes`、`themes`、`permissions` |
| `add` | `title` 1–48 字，`source` 2–160 字，`review` 4–180 字，`confirmed` 为 true，`scope` 数组与 `image` | `item` 登记号、范围、来源、摘要 |
| `search` | 可选 `q`、`asset_id`、`kind` | `items` 含匹配分值，选图时附相似度 |
| `generate` | `kind`、`author`、`palette`、`seed`。可选 `prompt`、`asset_id`、`ratio`、`theme`、`base`、`title` | `designs` 三款，含 `id`、`recipe`、`params`、`assets`、`parent`、`scope` |
| `retire` | `asset_id` 为本地新增的 U 号，`reason` 4–160 字 | `closed`，禁止相关后续使用，保留记录 |
| `contest` | `entry_id` 为 J01 或 W01，`approve` 为 true | `item` 和 `replayed`，重复登记返回原记录 |

图片是纯 Base64 字符串，不带 Data URL 前缀。仅限静态 PNG、JPEG，解码后文件 ≤2 MiB，短边 ≥48，长边 ≤4,096，总像素 ≤4,194,304。`scope` 必含 `design`，可另含 `jewelry` 和 `wood`，不得重复。先验授权，后解析像素。来源不接受空值或“未知”等占位内容。

设计品类为 `jewelry` 或 `wood`，身份为 `maker` 或 `client`。至少给文字、原款或参考图中的一种。消费者须带原款或图。`base` 为 D 号。`seed` 是 0 至 99,999,997 的整数。`ratio` 为 0 至 1 的参考强度，无参考图用 0，仅用图时须大于 0。其余选项从概览读取。例如以下正文产生三款木作改绘。

```json
{"kind":"wood","author":"client","palette":"sand","seed":207,"base":"D0001","prompt":"花瓣 水波 细线","asset_id":"R02","ratio":0.8}
```

## 工艺和订单

前缀 `/api/forge/`。每项只接收表内输入。**工艺评估由服务器读取名称、品类和授权**，调用者不应提交 `design_title` 或 `kind`。

| 操作 | 输入 | 回读 |
|---|---|---|
| `overview` | 空对象 | `revision`、`kinds`、`machines`、`rules`、`samples`、`assessments`、`orders`、`stats`、`changes` |
| `benchmark` | 空对象 | 初始化时的 `passed`、`total`、`rows`。与当前阈值分开 |
| `assess` | `design_id`、`factory_id`、`params` | `assessment` 内含各项数值和判据、原因、修复参数、可选工坊、类案及版本 |
| `review` | `assessment_id`、`decision` 为 `approve` 或 `reject`、`reviewer`、`note` | 更新后的 `assessment`，一份记录只签一次 |
| `order` | `assessment_id`、`mode`、`request_id`，定制必填 `note` | `order`、`replayed` |
| `step` | `order_id`、`op`、`request_id`、按操作补充 `note` | `order`、`replayed` |
| `edit` | `target` 为 `machine` 或 `rule`，`id`、`value`、`revision`、`note` | 新 `revision`、`parameter`，并行更新冲突须重新读版本 |

两类评估的六项数值分别见[字段表](../forge/data/fields.csv)。订单 `mode` 为 `custom`、`presale` 或 `limited`。当前 `actions` 给出操作、显示名及备注要求，`hold_reason` 说明暂不能推进的原因。具体状态转移及退款规则见[工艺手册](../forge/README.md)。订单或状态操作每次使用新的 `request_id`，1–96 个 ASCII 字母、数字或 `._:-`，首位只用字母数字。同一请求重试必须沿用编号及内容。

## 企业服务和外贸

前缀 `/api/harbor/`。活动行业取自 `overview.industries`，演示集为 `jewelry`、`wood`、`apparel`、`wellness`、`carving`、`heritage`。除概览首次读取可省略外，请求都要有 `industry`。语言 `zh` 或 `en`，主题 `quote`、`sample` 或 `custom`。

| 操作 | 其余字段 | 回读 |
|---|---|---|
| `overview` | 可选 `limit` 1–100、`offset`、`record` | `docs`、`questions`、`workflow`、`leads`、`metrics`。回执 R 号、客户 C 号或数字部分可在当前行业精确查找 |
| `site` | 可选 `lang`、`focus` | `title`、`keywords`、`description`、正文及表单选项 |
| `ask` | `question`，可选 `lang` | `status`、`answer`、`citations`、`steps`、`suggestions`。无依据返回 `refused` |
| `inquire` | `lang`、`market`、`topic`、`quantity`、`consent`、`request_id` | `receipt`、数值 `lead_id`、`message`。服务器固定渠道为 `site` |
| `advance` | 数值 `lead_id`、`action` | `lead`、`metrics`。依次 `follow`、`quote`、`win`，未关闭时可 `lose` |
| `history` | 数值 `lead_id` | `lead`、`events` |

市场 `EU`、`NA`、`APAC` 或 `OTHER`。数量为 1–100,000 的整数，同意标志须为 true。询盘提交编号由 8–64 个 ASCII 字母、数字、下划线或短横线组成，同一行业内原样重试返回原回执。HTTP 请求禁止客户端传入 `channel`、邮箱和电话。工作流只生成本地草稿。

```json
{"industry":"wood","lang":"en","market":"EU","topic":"sample","quantity":60,"consent":true,"request_id":"demo-wood-60"}
```

## 赛事

`POST /api/festival/overview` 使用空对象，返回评审结果、候选、获选编号、`permits` 及 `registrations`。进入素材库用 `studio/contest`。接口不创建真实赛事、接收公众报名或支付奖金。
