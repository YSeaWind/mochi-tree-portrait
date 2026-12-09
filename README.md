# MochiTree 人像挂件版

用一张照片给原版 MochiTree 换角色。原脸和发型来自照片，Q 版身体使用绗缝冬装版型。外套、袖子和下装按照片服装取色，配上绒边、围巾、雪地靴和星星胸针。

## 在本机运行

使用 Python 3.12。以下命令在项目目录执行，安装会放在本项目的虚拟环境里。

macOS 或 Linux

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python portrait_local.py serve
```

Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe portrait_local.py serve
```

打开 [本机预览](http://127.0.0.1:8765/)，点击左上角「上传人像」并选择照片，预览后点击「挂到树上」。首次处理时会下载约 16 MB 的 [MediaPipe 模型](https://developers.google.com/edge/mediapipe/solutions/vision/image_segmenter)。照片仅发给 `127.0.0.1` 上的本机程序，处理完保留在当前预览页面。刷新页面后可重新选择。

## 给豆包电脑版「工作」对话

使用「本地电脑」工作任务，将仓库地址发给豆包，并授权它在你的项目目录操作。仓库准备好后可以把下面这段一起发给它。

> 克隆这个仓库到我授权的目录，按 README 的「在本机运行」创建 Python 3.12 虚拟环境，安装依赖，并启动 `portrait_local.py serve`。用 `http://127.0.0.1:8765/api/health` 验证服务，再在工作台网页预览里打开 `http://127.0.0.1:8765/`。如果当前预览访问不了本机端口，按 README 的静态预览方式继续。请使用指定的本机脚本按照片提取头部和衣服配色。

静态预览保留 `index.html`、`portrait.js`、`portrait.css` 和 `vendor/` 的相对位置。让豆包在本机运行同一个处理器，把用户选择的照片输出成 `.portrait.json`，再用页面里的「导入处理结果」打开。macOS/Linux 示例（Windows 将 Python 路径换成上面的 `python.exe`）。

```bash
.venv/bin/python portrait_local.py process /path/to/photo.jpg /path/to/my-ornament.portrait.json
```

处理结果包含用于显示的脸部图像，应和原照片一样留在个人设备上。静态预览依赖宿主允许加载页面脚本和 WebGL。如果工作台屏蔽本机端口和静态页面功能，可以打开本机浏览器里的预览继续。

---

# MochiTree

一棵挂着 64 只麻薯青蛙的 3D 装置艺术页。单文件 HTML，打开就是极光穹顶、镜面湖与星光夜庭。

[![GitHub stars](https://img.shields.io/github/stars/xjsbx8/mochi-tree?style=flat-square&labelColor=0b0b0d&color=e6cfa3)](https://github.com/xjsbx8/mochi-tree/stargazers)
[![License](https://img.shields.io/badge/license-MIT-e6cfa3?style=flat-square&labelColor=0b0b0d)](LICENSE)

![MochiTree](docs/cover.jpg)

## 亮点

- **三段开幕**：蜡封贺卡启封 → 雾镜祝福（点任意处融雾入林）→ 星光树展开，全程可重播。
- **64 只麻薯青蛙**：9 帧 360° 转台贴图 + 流变着色器，每只都有独立的呼吸、挤压与回弹。
- **空间装置**：three.js 实时渲染极光穹顶、黑曜镜面湖、祖母绿星光树与满树玻璃彩球，12 座炉边座椅环绕。
- **可玩**：挤料出麻薯、多米诺人浪、派对模式；射线拾取可直接戳肚子、拎起、拖拽。
- **配色坞与铭牌**：左侧色板实时换装，左下角镌刻当前釉色与摆动幅度，一键自动演奏。
- **中英切换**：右上角 EN / 中 一键切换，铭牌、提示、贺卡文案整站跟随。
- **近乎无字**：全站靠光影、图标与 Web Audio 合成的拟音和钢片琴说话。
- **可选手势**：接 MediaPipe Hands 用摄像头挥手控制（需 HTTPS 或 localhost）。

## 从抖音来的朋友

- 直接用电脑浏览器打开 **https://xjsbx8.github.io/mochi-tree/**（或本地打开 `index.html`）就能玩，不用注册、不装任何东西。
- 开场先点蜡封启封贺卡，看到「Merry Christmas」那一屏后点任意处融雾入林，才进入主场景。
- 拖动画面转视角，滚轮缩放，点麻薯肚子会陷下去，按住可以拎起来。
- 手机端 3D 负载较重，建议用电脑看全效果。
- 喜欢的话，点一下右上角的猫头图标（GitHub Star），或仓库右上角的 **Star**——这棵树能不能长到更多人的时间线里，就靠这一下。

如果它让你多停了两秒，欢迎顺手 [点个 Star](https://github.com/xjsbx8/mochi-tree/stargazers)。

## 运行

```bash
python3 -m http.server 8080   # 打开 http://localhost:8080
```

本版自带 Three.js 和彩纸动画库。可选的摄像头手势功能通过 CDN 加载 MediaPipe Hands。

## 技术

three.js r128 · Canvas 2D 转台图集 · 自定义 GLSL · Web Audio · MediaPipe Hands

## 致谢

这个项目在抖音被许多博主自发录屏、讲解、转发，才从一个人的深夜练习变成这么多人看到的一棵树。谢谢每一位愿意花几十秒把它拍下来、配上一句「这也太好看了」的人——你们的自来水，比任何投放都管用。

也谢谢每一个点进来、戳了麻薯肚子、又把链接丢给朋友的人。

如果你在抖音、小红书或 B 站发过相关内容，欢迎开个 Issue 留下链接，我会把致谢名单补到这里。

## License

MIT
