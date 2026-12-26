# 依赖、费用与素材说明

## 运行

| 组件 | 用途 | 来源与许可参考 |
|---|---|---|
| Python 3.12、标准库 | HTTP、SQLite 调用、业务规则、测试 | [Python 许可](https://docs.python.org/3/license.html) |
| SQLite | 单机工作库 | [SQLite 官方说明](https://www.sqlite.org/copyright.html) |
| NumPy 2.3.5 | 模型训练、推理、图像和材质计算 | [NumPy 许可](https://numpy.org/doc/stable/license.html) |
| Pillow 13.0.0 | 图像解码、栅格化与编码 | [Pillow 许可](https://pillow.readthedocs.io/en/stable/about.html#license) |
| Docker Python slim-bookworm | 隔离运行用基础镜像 | [镜像与组件说明](https://hub.docker.com/_/python) |
| Playwright 与 Chromium | 可选界面复测 | [Playwright](https://github.com/microsoft/playwright) · [Chromium](https://www.chromium.org/) |

Python 包按 [requirements.txt](../requirements.txt) 校验安装包摘要。源码没有随附虚拟环境、浏览器、字体文件、基础镜像或系统发行版。基础镜像为 3.12 系列浮动补丁版本。若分发容器镜像、带浏览器的整包或新的成片，请另核实对应二进制、字体及编解码器的许可与再分发要求。

## 内容与使用范围

- 六份工作台参考图由项目绘图代码和随包权重生成。样品图可在单独的工作副本中用 `python -m scripts.library` 重画首饰和木作，用 `python -m scripts.industry_art` 重画其余四张。这两个命令会更新对应 JPG。应用图标、前端图形与工作流文案为本演示制作。
- 模型训练使用项目定义的合成目标，不下载外部模型权重。测试、设备和行业示例为虚构数据。行业名、工艺名、传统原型和公共文化元素不主张专有权。审阅者自行引入的图像须先核对来源和法律范围。
- [剧集来源记录](../story/rights/catalog.json)和[视觉导出记录](../story/rights/exports.json)覆盖短剧素材。片中有 AI 生成纹样、合成角色声音和拟音，混音中不含音乐。随包提供已完成的混音轨，重新合成新对白、使用未列入的素材或制作下一集需另行审核。制作环境用到 FFmpeg、Cairo、librsvg、GObject 和 Noto CJK 等，依据[制作手册](../story/README.md)安装。
- 当前版本可供仓库审阅、本机演示和验证复跑。公开展示供审阅并未授予任意商业发行、实际量产、训练、仿声、转售或转授权权利。内容合同为待审草案。真实素材、保密信息和对接资料不应写入公开版本。

## 成本口径

在已装好依赖的机器上，生成三款、检索、评估、运行订单、生成样册、跟进以及播放随包影片均使用本地 CPU 与磁盘，**每次外部推理 API 调用次数为 0**。没有内置云账号、订阅激活、托管费用或支付扣款。样片已有英语混音，新做语音、翻译审校、渲染、真实部署、域名、存储、工时、电力等不属于零调用费用。所有台账均以模拟人民币分计量，与软件报价和实际收款分开。
