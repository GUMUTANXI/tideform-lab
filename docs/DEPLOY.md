# 部署与维护

## 运行条件

推荐使用能运行 Linux 容器的 Docker，启用 BuildKit 和支持 `up --wait` 的 Compose v2。已在 Linux x86_64 复核。建议预留 2 个 CPU、2 GB 内存和 3 GB 磁盘给演示与构建，渲染新视频另留空间。首次下载需要访问 Python 官方镜像及 PyPI。准备好镜像后，应用运行不联网。

在仓库根目录执行 `sh verify.sh`。容器以用户 10001 运行，根目录只读，临时空间在 `/tmp`。仅 `/data` 使用命名卷。默认端口只映射到 `127.0.0.1:8126`。在本机打开 `http://127.0.0.1:8126/`，新浏览器会话以工作台首页为起点。

```sh
docker compose ps
docker compose logs --tail 30 app
docker compose exec -T app python -m scripts.verify --stage M2
docker compose down
```

`ps` 应显示 app 健康，日志包含服务启动信息。M2 在独立临时库验证授权和制造协同，不清空工作台。`down` 停止并移除演示容器和网络，保留数据卷。再次使用 `docker compose up -d --wait`。

如企业网络需要额外信任链，仅在核验组织批准的 PEM 包之后，向 `TIDE_CA_BUNDLE` 提供该文件的绝对路径，再执行 `sh verify.sh`。可选的 `compose.ca.yaml` 只将该文件作为构建密钥短暂提供给 pip。它不写入镜像，应用运行也无需该文件。

## 不使用 Docker

需要 Python 3.12、venv、pip 与对应平台的 NumPy 及 Pillow 二进制安装包。以下命令适用于 POSIX shell，使用 8127 避开容器端口。第一条命令新建虚拟环境。

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install --only-binary=:all: --require-hashes -r requirements.txt
.venv/bin/python -m pip check
.venv/bin/python -m scripts.verify
.venv/bin/python server.py --port 8127 --db local/review.sqlite3
```

浏览器访问 `http://127.0.0.1:8127/`，用 Ctrl+C 结束服务。Windows 可使用 `py -3.12 -m venv .venv` 和 `.venv\Scripts\python.exe`。后续文档中的 `python` 指已装好依赖的解释器。不要在主机上使用 `--container`。维护浏览器演练时一次只运行一个实例，避免本机同一主机名下多个端口共用同名 Cookie。

## 更换样例与保留记录

- 默认卷 `tideform_samples` 中的 `lab.sqlite3` 保存本次演练。工艺配置和内置纹样在新库初始化时导入，已有工艺调整以数据库版本为准。日常调整优先用工坊与设备页面。企业资料从 JSON 随服务启动加载。
- 要隔离下一轮，先停止当前容器，再以独立项目名执行 `docker compose -p tideform-review up -d --wait`。这会使用单独的卷。复核完执行 `docker compose -p tideform-review down`。不删除原始卷。源码模式可以直接换用新的数据库文件名。
- 留档时停止写入，备份数据库及同一版本的配置文件。只在隔离副本恢复，并检查规则版本、订单余额和素材停用状态。不要向公共仓库提交数据库、私人记录或真实原图。样本库没有生产级加密、租户或工厂账号隔离。
- 主程序读写 SQLite，写入使用短事务。不要把命名卷作为多机共享数据库。不包含登录系统、外部定时任务、正式消息发送或密钥管理。

## 排查

| 现象 | 检查 |
|---|---|
| 首次拉取失败 | 核对镜像及 PyPI 连通性、系统时间、证书和可用空间，保留依赖摘要校验 |
| 端口被占用 | 停止本机已有演示或走新的源码端口。不要把监听地址改为公网 |
| 接口 403 | 刷新首页，固定使用一个本机主机名，允许同站 Cookie。服务重启会使旧会话失效 |
| 旧规则仍生效 | 先确认是在已有库还是新库内，比较初始基准和当前修订号 |
| MP4 无法播放 | 使用支持 H.264 和 AAC 的播放器直接打开 [样片](../story/bay-lanterns.mp4)。可关闭自动开启的英文字幕轨 |
| 重建视频需要字体或 FFmpeg | 按[视频工作流](../story/README.md)单独准备制作环境。精简容器只负责播放、结构检查和核心测试 |
