# MochiTree 人像挂件版

这是 **xjsbx8 的 MochiTree 的衍生版本**。原项目是一棵挂着 64 只麻薯青蛙的互动 3D 圣诞树。这版沿用原来的场景和玩法，让用户用一张真人照片把挂件替换成自己的角色。[原项目](https://github.com/xjsbx8/mochi-tree) · [原版演示](https://xjsbx8.github.io/mochi-tree/) · [改造所基于的上游版本 `80f500f`](https://github.com/xjsbx8/mochi-tree/commit/80f500fb708fc9fc01c8eb762cc1ae3ac89c5053)

## 与原项目的区别

| | MochiTree 原版 | 人像挂件版 |
| --- | --- | --- |
| 角色 | 使用 9 帧多角度贴图的麻薯青蛙 | 上传照片或导入处理结果，预览后可把贺卡开场、树上挂件和挤料机里的角色一起替换，也可以恢复原角色 |
| 外观 | 内置的青蛙造型和釉色 | 脸和发型保留照片里的实拍外观。Q 版身体采用预制绗缝冬装，上衣、袖子和下装按照片取色，并配有围巾、绒边、雪地靴和星星胸针 |
| 角色动画 | 随视角切换青蛙的多角度贴图，支持挤压和回弹 | 人像朝向镜头，脸部保持原照片比例。身体保留挤压、回弹和摆动 |
| 运行方式 | 单文件 HTML 场景 | 页面负责展示，照片由本机 Python 处理。纯静态页面也可以导入本机生成的 `.portrait.json` |

蜡封贺卡、雾镜、极光、星光树、镜面湖，以及拖拽、挤料、多米诺和场景切换等交互沿用原版。

## 在本机运行

使用 Python 3.12，在项目目录执行以下命令。

**macOS 或 Linux**

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python portrait_local.py serve
```

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe portrait_local.py serve
```

打开[本机预览](http://127.0.0.1:8765/)，点击左上角「上传人像」，选择照片，确认预览后点击「挂到树上」。进入场景后，可以通过右上角的人像图标换照片或恢复原角色。

首次处理需要联网下载约 16 MB 的人像分割模型。原照片只发送给 `127.0.0.1` 上的本机程序，处理结果保留在当前页面。刷新后可以重新选择照片。[MediaPipe Image Segmenter](https://developers.google.com/edge/mediapipe/solutions/vision/image_segmenter)

## 在豆包电脑版「工作」里预览

选择「本地电脑」工作任务并授权项目目录。可以把仓库地址和下面这段发给豆包。

> 克隆这个仓库到我授权的目录，按 README 的「在本机运行」安装依赖并启动 `portrait_local.py serve`。访问 `http://127.0.0.1:8765/api/health` 验证服务，再在工作台里打开 `http://127.0.0.1:8765/`。如果工作台无法访问本机端口，请使用 README 的「静态预览」方式。

### 静态预览

保留 `index.html`、`portrait.js`、`portrait.css` 和 `vendor/` 的相对位置。本机运行下方命令生成 `.portrait.json`，再用页面里的「导入处理结果」打开。Windows 上将命令开头的 Python 路径替换为 `.\.venv\Scripts\python.exe`。

```bash
.venv/bin/python portrait_local.py process /path/to/photo.jpg /path/to/my-ornament.portrait.json
```

处理结果包含用于显示的人像。静态预览需要支持页面脚本和 WebGL。如果工作台无法显示，可以用系统浏览器打开本机预览。

## 致谢与许可

感谢 **xjsbx8** 开源 MochiTree。圣诞树场景、贺卡开场、原版角色和互动设计均来自上游。上游封面保留在 `docs/cover.jpg`，展示的是原版效果。[MochiTree 原仓库](https://github.com/xjsbx8/mochi-tree)

仓库保留了上游的 MIT 许可和版权声明。随仓库提供的 Three.js 和 canvas-confetti 的许可文本位于 `vendor/`。[项目许可证](LICENSE) · [第三方许可证](vendor/)
