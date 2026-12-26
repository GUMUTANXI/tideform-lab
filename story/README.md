# 湾灯记 · 缺一瓣的光

[观看 60 秒样片](bay-lanterns.mp4) · [人物与道具手册](character-bible.md) · [逐镜对白](storyboard.md) · [授权合同草案](rights/license.md) · [四类衍生品规范](rights/products.md)

![海湾里，照湾与听洄把一片耳坠嵌入镜环](assets/poster.jpg)

送灯船正驶向礁石。海鸟照湾看见了船，海獭听洄听出了木梆的节拍。第三盏湾灯熄灭，镜环恰好缺一瓣。

样片是原创虚构故事，采用英文合成对白、中文画内字幕和可选英文字幕。若本地播放器自动显示英文字幕并遮住中文，可关闭英文字幕轨。配有海湾环境声、木梆和金属拟音，无配乐。未使用真实人物、真人声音样本、真实场所或现实地图。AI 辅助创作和镜心图案生成，传统守护原型与宗教场所名称不主张独占。仅供公开仓库审阅、演示和样片复跑。

## 先检查交付

下列命令均从项目根目录运行。前三条只需 Python 3.10 或更高版本。第四条另需 FFmpeg 中的 ffprobe。

```bash
python3 story/render.py check
python3 story/test_story.py -v
python3 story/render.py qc
python3 story/render.py check --final
```

- 剧本检查读取 [episode.json](episode.json)，核对 19 个镜头、9 个对白窗口、1,440 帧、13 份来源文件与 15 份视觉导出。比对[中文字幕](subtitles.zh.srt)、[英语字幕](subtitles.en.srt)和分镜脚本。中文第十段是片尾说明。
- 离线测试覆盖镜头切点、跨镜对白、缺失来源、非法用途、版本漂移、无外链的透明素材和测量边界。
- 四种衍生品共八组测试值，每类各含一条待人工复核和一条应拦截的样品。所有记录均禁止自动授权生产。
- 成片检查另读 [混音轨](mix.m4a)和 [样片](bay-lanterns.mp4)，核对流类型、时长、帧率、尺寸与采样率。增加 `--decode` 可用 FFmpeg 核对内嵌英语字幕、解码全部帧并报告相邻灰度图重复数。验收方法见[验证记录](verification.md)。

## 从剧本重建

从本机渲染时，推荐使用小端架构的 Debian 12 或兼容环境。需要 Python、Pillow、NumPy、Cairo、librsvg、GObject、Noto CJK 常规及粗体字库、FFmpeg 和 ffprobe。系统包对应 `python3 python3-pil python3-numpy libcairo2 librsvg2-2 libglib2.0-0 fonts-noto-cjk ffmpeg`。有些发行版把 GLib 运行包命名为 `libglib2.0-0t64`。若 Python 位于单独虚拟环境，在该环境安装 Pillow 9.1 以上和 NumPy 1.23 以上。字体目录不在系统默认位置时设置 `TIDE_FONT_DIR` 指向含 CJK 字体合集的目录。

流程不需要账号、网络服务或密钥。时间取当前帧编号除以 24，首帧为零。固定种子控制纸张纤维、浮尘与浪花。复跑时请输出到独立目录，避免把调试画面写回已审核的素材目录。

```bash
python3 story/render.py script --output build/story
python3 story/render.py assets --output build/story
python3 story/render.py frame --at 37.17 --width 960 --output build/story/clasp.png
python3 story/render.py film --output build/story/silent.mp4
python3 -m scripts.finish --input build/story/silent.mp4 --out build/story/review.mp4
```

| 步骤 | 实际输入与输出 |
|---|---|
| 剧本与分镜 | `editorial.py` 校验对白顺序、镜头起点、动作提示、片尾标识和关键叩击。输出分镜 Markdown 与中文字幕。镜头区间含起点，不含终点。 |
| 角色与道具 | `cast.py` 定义两套关节，`motifs.py` 共用镜环与耳坠。`plates.py` 输出 11 个透明 SVG、两张设定卡、一张横海报与一张静帧总图。 |
| AI 辅助画面 | 主工作站以合成参数训练的 `tide-mlp-1` 配合可控曲线生成镜心。样片读取已登记的 [1024 像素透明图](assets/inlay.png)，镜环特写与 SVG 同源。角色与其余景物来自程序绘制，逐帧演算关节、光线、波峰和船体航向。 |
| 时间与表演 | `theatre.py` 将镜头代号映射至动作。第 3、5、8、10、13、18 镜在前一段对白尚未结束时切换画面。口型以对白时间窗和停顿驱动，未做逐音素同步。 |
| 静音母版 | `render.py film` 内嵌中文字幕，每帧直接通过管道送给编码器，在临时文件通过校验后才写入目标路径。输出 1920 × 1080、24 fps、60 秒的 H.264 画面。 |
| 混音与字幕 | 最后一条命令使用项目内的 60 秒立体声混音和英语字幕。重建沿用现成混音，无需再次合成声音。不附原始音频生成文件。 |
| 内容复核 | 按[内容审核表](rights/review.md)核验现实指涉、身份授权、AI 说明、事实主张、译名、声画和交付范围。命令只检查可验证的技术项目。 |

若只需小尺寸预演，可在 `film` 后增加 `--preview --width 640`。本集将输出 12 fps 的等长预演文件。最终混音使用完整的 24 fps 母版。

## 替换镜心

第十一镜展示缺瓣，第十四镜展示六瓣合拢。以下两条命令可对照同一帧的模型纹样与备用手绘潮线。

```bash
python3 story/render.py frame --at 28.4 --width 640 --output build/story/model.png
python3 story/render.py frame --at 28.4 --width 640 --drawn --output build/story/line.png
```

贴花推荐透明正方形 PNG、1024 × 1024 像素。图案集中于离中心 42% 边长的半径内，44% 外裁圆，衬底为 `#0C4553`。默认读取已登记图，缺图时渲染会明确提示并使用手绘备选。主工作站的 `studio.motifs.inlay()` 返回这张贴花使用的图像对象。重建模型纹样时应另存新副本，核对生成参数、来源与文件摘要后再接入。正式交付校验仍会报告已登记素材缺失。自备图须将 `--inlay 文件` 与 `--inlay-rights 来源记录` 一起传给 `assets`、`frame` 或 `film`。参见[镜心记录示例](rights/inlay-example.json)。示例的摘要和权限仅对应本包的那张图，不可挪用于其他素材。

## 续集工作流

1. 复制剧本作为独立草案，填写集名、角色、镜头、对白、动作提示和片尾。先记录第一集交接状态，再编排新的冲突与道具移动。使用 `script --episode 草案路径 --output 输出目录` 生成分镜文本和中文字幕。
2. 美术与编剧共同挑选可复用的镜头动作。现有 19 组动作针对本集编排。新增动作应在 `theatre.py` 中实现并注册到 `SCENES`，同步修改与绝对时间绑定的关键帧、叩击提示、转场和口型。仅替换文字无法自动演出新剧情。
3. 权利负责人审阅新角色、图案、字幕和声音。下一集在独立版本中替换 `episode.json` 及对应的混音和译文，核对各语言时间，更新[来源台账](rights/catalog.json)与[视觉导出记录](rights/exports.json)。必要文件与新故事的动作断言由维护者同步更新。
4. 复跑脚本、资产、目视检查、整片、声音封装及测试。混音脚本以本集时长和帧数为检查条件。新集改变片长时须同步调整混音、成片和检查条件。任何外部发行或生产都需要另行的权利核验和书面许可。

![完整分镜静帧](assets/board.jpg)
