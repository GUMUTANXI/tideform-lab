# 潮作 Tideform

**同一枚镶爪，换一家工坊能做吗？** 0.48 mm 的镶爪满足通用规则，但第一家工坊的合爪夹具至少需要 0.50 mm。打开工作台，可以把爪厚改到 0.50 mm，也可以保留设计，改选第二家工坊。两条路径都要重新评估和人工复核。

A self-contained design and production lab for a fictional coastal district. Create a motif, test it against two workshops, review the order ledger, try a bilingual inquiry and watch the original short. All records and production decisions are simulated. No service key is needed.

[验收路线](docs/ACCEPTANCE.md) · [部署](docs/DEPLOY.md) · [接口](docs/API.md) · [架构与模型](docs/DESIGN.md) · [实机图集](docs/SCREENS.md) · [原创样片](story/bay-lanterns.mp4)

![潮作工作台，湾灯吊坠与原款系列](docs/evidence/studio.jpg)

## 一键启动和复核

安装带 Compose v2 和 BuildKit 的 Docker，解压或克隆后进入包含 `compose.yaml` 的根目录。需要 Linux 容器，首次构建联网拉取 Python 基础镜像和两项带摘要锁定的依赖。

```sh
sh verify.sh
```

脚本构建、启动、等候健康检查并运行全套离线验证。看到 `PASS all · local synthetic checks` 后打开 [http://127.0.0.1:8126/](http://127.0.0.1:8126/)。无需登录、填密钥或连接真实设备。浏览器请使用同一个主机名。没有 shell 时执行以下两行。

```sh
docker compose up -d --build --wait --wait-timeout 180
docker compose exec -T app python -m scripts.verify
```

只运行首行即可使用工作台。结束时执行 `docker compose down`，演练数据保留在命名卷。纯 Python 路线、环境要求、故障排查及隔离演练见[部署说明](docs/DEPLOY.md)。

## 先试这四步

1. **创作。** 在创意工作台输入「月亮升起，细线的浪花，留一点金边」，生成三款。选中缩略图改绘，再试消费者身份。图库的 R05 仅授权参考与改绘，基于它的设计无法派往试制。点开图案编号可查来源。
2. **初判。** 选 D0001 打开工艺评估，调入不合格样例 GJ03 并运行初判。展开尺寸快照，查看 MJ13 的原因。采用修改建议或换工坊，再运行初判。另有 [24 份人工判据](forge/data/samples.csv)和[逐项复测表](forge/verification.md)。
3. **下单。** 通过初判后选择参与式定制，写下模拟要求，开工艺单。此时未签批不能派单。用模拟工艺师代号和复核说明核准，派单，记录一次质检退回，返工、复检、发货、分成。查看三方台账，再试争议和退款。
4. **出海。** 在出海站点选择木作，打开英文页，提交 60 件模拟需求。复制回执号，回到企业服务刷新并查号，记录跟进、报价和成交。切换珠宝，比较同数量询盘的分配时限。

## 按模块查看

| 模块 | 可运行内容 | 资料 |
|---|---|---|
| A 共创与制造 | 文字或授权参考图、风格与配色、概念 SVG、材质预览、工艺判定、原创建单预售、定制、限量联名 | [模型与数据边界](docs/DESIGN.md) · [工艺师手册](forge/README.md) |
| B 企业服务 | 六份独立配置共用检索、问答、样册和跟进流程。每个行业各有两种语言、三个页面主题 | [企业服务](harbor/README.md) · [驻企手册](harbor/FDE.md) · [已填档案](harbor/PROFILE.md) |
| C 文化内容 | 原创双角色短剧《湾灯记》，19 镜、9 段英文合成对白、中文字幕，含角色及道具素材 | [工作流](story/README.md) · [角色](story/character-bible.md) · [许可草案](story/rights/license.md) · [衍生品规范](story/rights/products.md) |
| D 共创赛事 | 8 份合成参赛记录、评审、工艺筛选、签样与限量化演练。导入工作台只给设计演示范围 | [运营手册](designkit/OPERATIONS.md) · [交接](designkit/HANDOFF.md) |

![原创六行业产品样例](docs/evidence/industries.jpg)

## 数据与适用范围

软件只在本机单人演练，岗位可切换。内置客户、工坊、素材登记、工艺约束与金额均为合成数据。使用本机 CPU 和随包权重，每次运行的外部推理、短信、支付及托管服务费用均为零。设备、电力、存储、人工审阅和下一集制作成本需另计。

概念图不能作为生产图。初估根据生成参数推算，精确尺寸需人工标注和实测。企业问答提取已审语料，内容草稿待人工确认。系统未接真实交易、物流、医疗、邮件或现场生产。切勿输入个人资料、真实订单、患者信息或未获准素材，勿将本地端口开放到公网。

角色、图案和示例内容仅供本仓库审阅、演示和复跑。传统原型、工艺、地名与宗教场所名称不主张独占。生产、发行、商业使用或转授权前另行核验。详见[依赖及内容说明](docs/NOTICE.md)。
