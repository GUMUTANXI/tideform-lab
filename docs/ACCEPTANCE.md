# 分段验收与复跑

验收环境为 Linux x86_64、Python 3.12、Pillow 13.0.0、NumPy 2.3.5。以下记录使用随包的合成配置和全新演练库。演练中产生的日期、实际耗时、流水编号可变化。判定、金额、范围和状态应一致。

## 一次运行

从根目录执行 `sh verify.sh`。验证各自使用临时目录或内存数据库，不会向当前业务库下单。容器精简版核对成片摘要、结构化素材及视频分段读取。完整解码、浏览器交互和重新制作视频是分开的可选步骤。

| 套件 | 通过数 | 主要内容 |
|---|---:|---|
| 工作台与真实 HTTP 路由 | 24 | 授权校验、检索、改绘、撤回、工艺门槛、接口示例、样片及跨行业询盘 |
| 工艺与交易 | 38 | 规则、设备、三类订单、并发、退回、争议、尾分及冲回 |
| 企业服务 | 17 | 语料引用、无依据拒答、语言、页面、配置、跟进及事务 |
| 赛事运营 | 11 | 评审、纠错、签样、限量与授权 |
| 剧集 | 12 | 角色、素材核验、字幕、镜头与衍生品 |
| 合计 | **102** | 最后显示 `PASS all · local synthetic checks` |

## 四次单独验收

每一阶段都有自己的操作入口和独立命令。公共的工作台与 HTTP 集成测试在每阶段执行。工艺配置在初始基准和可修改业务库之间隔离。以下使用已启动的 app 容器，源码环境可直接运行从 `python` 开始的部分。

| 阶段 | 命令 | 交给验收人的内容 |
|---|---|---|
| M1 设计与规则 | `docker compose exec -T app python -m scripts.verify --stage M1` | 工作台、授权概览、[数据契约](API.md)、[模型口径](DESIGN.md)、工艺对照样例和重训结果 |
| M2 交易与试制 | `docker compose exec -T app python -m scripts.verify --stage M2` | 可操作的定制、预售和联名流程，[账目与基准](../forge/verification.md)、规则调整和回退 |
| M3 企业与出海 | `docker compose exec -T app python -m scripts.verify --stage M3` | 六份配置、双语站点、客户记录、[驻企手册](../harbor/FDE.md)与[示例档案](../harbor/PROFILE.md) |
| M4 内容与赛事 | `docker compose exec -T app python -m scripts.verify --stage M4` | [60 秒样片](../story/bay-lanterns.mp4)、[分镜](../story/storyboard.md)、[角色手册](../story/character-bible.md)、[运营表单](../designkit/FORMS.md)和使用边界 |

每行结束应出现对应的 `PASS M1` 至 `PASS M4`。阶段记录可附版本号、演练日期、配置修订、命令退出码、未达项、责任岗位及复核结果。正式签收、真实授权和实物签样由相应负责人另作记录。

## 逐项对照

| 编号 | 复跑动作或输入 | 预期与实测 |
|---|---|---|
| 0–1 | 由根目录启动。点创意工作台、纹样与授权、工艺评估、订单与品控 | 可在本地生成、检索、下单、复核后派单。另有[桌面与手机实机图](SCREENS.md) |
| 2 | `python -m unittest tests.test_rights`。依次缺省来源、范围、审核及确认，另提供合法的自制测试图 | 非法输入拒绝写入。合规输入得到 U 号，文件元数据未进入预览。仅设计素材改绘后仍不开放打样。撤回后保留争议和退款 |
| 3 | `python -m scripts.concepts`。读取[24 份判据](../forge/data/samples.csv)并创建真实设计号，使用 22 张不同的合成图样 | 结论和违规项集合 24/24 一致。8 份通过，16 份需改。逐份按建议修订再评估，16/16 转为待复核 |
| 4 | `python -m forge.verify`。GJ03 由 0.48 改到 0.50 mm，复测后定制、开工艺单、复核、派单、质检退回、返工、复检、发货、分账、争议及退款 | 89,999 分拆成 65,699、16,650 和 7,650 分。退款冲回后净分成与托管均为 0。预售两件成团，联名首件归档为 1/12 |
| 5–6 | `python -m harbor`。两行业各 60 个单位，先输入已审问题，再输入库外问题。`python -m unittest tests.test_http.InquiryMatrix` 进一步提交全组合 | 木作优先 12 小时，珠宝常规 24 小时。问答给出处或拒答。六行业 × 两语言 × 三主题各一笔，原样重试不增单。36 笔归档，144 条事件 |
| 7 | `python story/render.py check` 与 `python story/render.py qc`，打开湾灯剧场 | 19 镜、9 句对白、1,440 帧、13 项来源和 15 份视觉导出。四类产品共 8 个例子符合预期，均没有量产许可 |
| 8–9 | `python -m scripts.verify`。契约测试读取 20 份界面手册并执行其中的工艺、改绘和询盘请求例 | 全部套件通过，GJ03 返回 MJ13。工作台 API 从设计号读取权属与品类 |
| 10 | 复查[授权说明](NOTICE.md)、[内容审查](../story/rights/review.md)与[许可模板](../story/rights/license.md) | 仅有虚构样例。虚构与合成标识、传统原型的非独占范围、生产前另核权利均保留 |
| 加项 | `python -m designkit`，从共创赛事核准演练登记，再选择导入项生成改款 | 两赛道共 8 件，仅 J01、W01 通过演示许可筛选。重复确认沿用素材号，试制权限未扩大 |

## 初估与标注分开看

两组用完全相同的图与尺寸，仅变更工坊。GJ03 在 J1 未通过 MJ13，GJ04 在 J2 通过。GW04 在 W1 未通过 MW13，GW05 在 W2 通过。每个反例必须同时指出具体规则、数值和调整方向。程序对替代工坊按未改尺寸再运行判定。

直接用模型给出的初估尺寸时，24 次运行中有 2 次被标出风险。初估没有实物真值，**不参与** 24 份人工预期的匹配率。人工判据表的尺寸、结论和未通过条目按配置预先写定。业务调用只提交设计号、工坊和数值，之后由测试比较预期与实际。人工预期是合成基准，未经真实工厂校准。

如需逐条查看，可在已安装依赖的源码环境运行以下命令。第一份为结构化明细，第二份可在本机浏览器离线打开，含逐项尺寸、规则、修改建议与八张项目图。指纹对应生成的预览字节。

```sh
python -m scripts.concepts --out build/records.json
python -m scripts.concepts --out build/Tideform.html
```

## 可选浏览器与视频检查

[浏览器测试](../scripts/browser_review.py)使用独立临时库、真实回环 HTTP 和 Chromium，不接入任何个人浏览器资料。运行记录使用 Playwright 1.62.0 和 Chromium 156。若环境已有可用 Chromium，可在独立验收虚拟环境中运行下列命令，按需替换可执行文件路径。也可通过 Playwright 安装 Chromium 后省略 `--chromium`。

```sh
python -m pip install playwright==1.62.0
python -m scripts.browser_review --chromium /usr/bin/chromium --out build/replay --widths 1366 390 320
```

各宽度均跑通 GJ03、修改尺寸后锁定原动作、人工签批、返工和退款、MJ13 变更、纯图起稿及沿用授权、跨角色改款、英文样册询盘、按回执号查单、跟进及引用问答、片段跳转和赛事范围核对。基准依据初始化时的配置，演练中调整设备后仍应显示 24/24。

准备 FFmpeg、ffprobe 后，在根目录执行 `python story/render.py check --final --decode`。整片 1,440 帧解码通过，英文嵌入字幕与文件相符，相邻 128 × 72 灰度缩略图无完全重复。具体局限与复跑方法见[视频复核记录](../story/verification.md)。成片共 58,044,101 字节，SHA-256 为 `168701d34a0276ac8049a9f10d6916b9e67c674dfb6a6188b9df61e435b630ea`。
