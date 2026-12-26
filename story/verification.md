# 《湾灯记》验证记录

下列命令从项目根目录运行。输入均为仓库内可审阅的样片数据或由其生成的临时副本。无需连接真实客户、工厂或素材服务。

## 交付物与负例

| 命令或测试输入 | 期望 | 实测 |
|---|---|---|
| `python3 story/render.py check` | 校验剧本、字幕、分镜与素材版本 | 19 镜、9 句、1,440 帧、13 个源文件、15 份视觉导出，退出 0 |
| `python3 story/render.py check --use repo_review` | 允许公开仓库审阅 | 退出 0 |
| `python3 story/render.py check --use rebuild` | 允许样片复跑 | 退出 0 |
| `python3 story/render.py check --use commercial` | 拦截超用途请求 | 退出 2，报告样片授权范围不含请求用途 |
| `python3 story/test_story.py -v` | 时间轴、来源、授权、临界值和禁止外链均按预期 | 12 项测试全部通过 |
| `python3 story/render.py qc` | 每类一组正例与反例 | 8/8，四组 REVIEW，四组 HOLD，均未批准生产 |
| `python3 story/render.py qc --sample story/rights/pendant-example.json` | 0.20 mm 边界可进入复核 | REVIEW，退出 0 |
| 将该样品复制到临时目录，令 `sharp_edges` 为 1，使用相同命令读取副本 | 拦截且给出处理方向 | HOLD，退出 2，建议隔离并复查边缘与倒角 |
| 在内存副本中移除来源、清空范围、替换文件摘要或把真人声明改为真 | 一律拦截 | 单测各负例均触发异常 |
| 把第 2 句提前到 7.79 秒，或把花瓣入槽移动到 38.24 秒 | 拦截对白重叠或镜头错位 | 单测均触发异常 |

## 画面复建

```bash
python3 story/render.py script --episode story/episode.json --output build/story
python3 story/render.py assets --output build/story
python3 story/render.py frame --at 28.4 --width 640 --output build/story/model.png
python3 story/render.py frame --at 28.4 --width 640 --drawn --output build/story/line.png
python3 story/render.py frame --at 37.17 --width 960 --output build/story/clasp.png
```

- 分镜表与中文字幕按 UTF-8 重新生成，和交付文件逐字节一致。英语字幕的 9 个窗口与中文对白完全对应，片尾说明单列在中文版本。
- 同一环境重绘 11 份透明 SVG、两张设定卡、一张海报与一张分镜网格，15 份文件的 SHA-256 都与登记版本一致。不同渲染库、字体或编码器版本可能改变图像字节。跨环境验收应复核时间、内容、几何和画面质量。
- 在 640 × 360 分辨率的 28.4 秒画面中，模型版与手绘版的像素差异包围框为 `(271, 115, 374, 217)`，只落在镜心。37.17 秒已显示第六瓣和中心浪花。
- 把原镜心复制成独立文件，按[示例记录](rights/inlay-example.json)提交，重建画面字节与模型版一致。省略来源记录时拒绝且不产出目标图。

```bash
cp story/assets/inlay.png build/story/authorized.png
python3 story/render.py frame --at 28.4 --width 640 --inlay build/story/authorized.png --inlay-rights story/rights/inlay-example.json --output build/story/repeat.png
python3 story/render.py frame --at 28.4 --width 640 --inlay build/story/authorized.png --output build/story/blocked.png
```

以上最后一条是故意触发的反例，预期退出 2。不要为其他文件沿用示例中的确认记录。

## 全片复跑

```bash
python3 story/render.py film --output build/story/silent.mp4
python3 -m scripts.finish --input build/story/silent.mp4 --out build/story/review.mp4
python3 story/render.py check --final
```

第一条从零绘制所有帧，同时内嵌中文台词。第二条读取仓库中的混音与英文字幕，在独立目录重建带声音的样片。最后一条验证随仓库交付的正式样片与混音文件。脚本核对通过不代表已取得商业许可，人工审查项目见[审核与版本交接](rights/review.md)。


本次在 Linux 小端环境运行，软件版本为 Python 3.12.14、Pillow 13.0、NumPy 2.3.5、librsvg 2.60、Cairo 1.18 与 FFmpeg 7.1。完整静音母版约用 656 秒，处理速度取决于设备与并行负载。成片重建不需要重新调用配音服务。

人工抽看了 20 张解码画面，其中 12.875 秒、51.583 秒仍显示台词，13.125 秒、51.792 秒已收起相应字幕。36.875 秒第六瓣合拢，41 秒第三灯复明，58.583 秒虚构、辅助制作和非独占说明均可见。母版逐帧解码共计 1,440 帧。


### 交付版检验

```bash
python3 story/render.py check --final --decode
```

实测退出 0。成片为 1920 × 1080、24 fps、60.000 秒、H.264 yuv420p。英文音轨为 48 kHz、双声道 AAC，长 60.000 秒。可切换的英文字幕采用 mov_text，截止 51.650 秒。提取后与独立英语字幕的 9 句文本及时间码一致。片尾说明已绘制在画面中。

全片解码 1,440 帧，逐张缩成 128 × 72 灰度图，完全相同的相邻帧数为 0。平均亮度最高的是从零计数的第 912 帧，位于 38.000 秒的叠光转场。重复数与亮度仅用于定位疑似静止或闪断，不能取代观看与内容审批。
