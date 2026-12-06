# HTML Presentation Studio · 卷卷姐的 HTML 创作工作台

<p align="center"><strong>从稿件制作 HTML 演示，用 HyperFrames 渲染成片</strong></p>

<p align="center">
  <a href="https://juanjuanjie.github.io/html-presentation/">在线使用</a> ·
  <a href="https://www.bilibili.com/video/BV1HToiBCEwg">项目教程</a> ·
  <a href="https://www.bilibili.com/video/BV1g5j46iE5C">为什么用 HTML 替代 PPT</a>
</p>

点击「从稿件开始」准备 AI 提示词。「HyperFrames 本地视频渲染」里可以预览 42 秒的示例成片，下载对应的 HTML、SRT 和配音，也可以在本地工作台用这三份素材生成 MP4。

- **演讲 HTML**：从逐字稿提炼观点，按内容组织页面，适合课程、分享和手动演示。
- **导演 HTML**：严格按照导演稿一镜一页生成，保留逐镜口播、画面与动效要求。
- **模板提示词**：在浏览器内读取稿件。
- **视频友好**：模板采用 16:9 画布，可批量导出 1920×1080 PNG 分镜。

## 在线页面

项目根目录的 [`index.html`](./index.html) 是 GitHub Pages 入口。

- **工作台**：准备稿件，或进入 HyperFrames 本地视频渲染。
- **模板**：浏览 3 套模板与配色，展开编辑面板实时微调颜色和字体。
- **UI 素材库**：查看适合导演稿的可复用组件。
- **视频教程**：观看 HTML 创作系列教程。
- **README**：直接在站内阅读本说明。

本站不接入模型密钥，也不会自动调用 AI。生成提示词后，请复制到你使用的 AI Agent，并逐页检查内容、溢出与可读性。

## 当前模板

| 模板 | 页面 | 视觉特点 | 配色 |
|---|---:|---|---|
| **Doodle Cream** | 15 | 白纸暖黄、圆形卷卷姐头像、不规则流程、系列转变页 | 白纸暖黄 |
| **BlockFrame** | 13 | 粗黑边框、糖果色块、新粗野主义 | 糖果亮色、复古纸感、暗黑糖果 |
| **Professional** | 15 | 克制留白、科技感排版、报告型信息结构 | 奶油钴蓝、紫金暗色、黑绿专业 |

模板卡片、编辑面板和生成器共享同一套模板数据。编辑配色只通过 URL 参数覆盖 CSS 变量，不会修改模板源文件。

## 效果预览

以下图片均直接从当前模板 HTML 截取，统一为 1920×1080。每套模板展示 3 个代表页面，避免封面图尺寸不一致。

### Doodle Cream

<table>
  <tr>
    <td width="33.33%"><img src="assets/readme-previews/doodle-cream-01.png" alt="Doodle Cream 封面" width="100%"></td>
    <td width="33.33%"><img src="assets/readme-previews/doodle-cream-02.png" alt="Doodle Cream 平台介绍页" width="100%"></td>
    <td width="33.33%"><img src="assets/readme-previews/doodle-cream-03.png" alt="Doodle Cream 流程页" width="100%"></td>
  </tr>
</table>

### BlockFrame

<table>
  <tr>
    <td width="33.33%"><img src="assets/readme-previews/blockframe-01.png" alt="BlockFrame 封面" width="100%"></td>
    <td width="33.33%"><img src="assets/readme-previews/blockframe-02.png" alt="BlockFrame 特性页" width="100%"></td>
    <td width="33.33%"><img src="assets/readme-previews/blockframe-03.png" alt="BlockFrame 时间线页" width="100%"></td>
  </tr>
</table>

### Professional

<table>
  <tr>
    <td width="33.33%"><img src="assets/readme-previews/professional-01.png" alt="Professional 封面" width="100%"></td>
    <td width="33.33%"><img src="assets/readme-previews/professional-02.png" alt="Professional 分析页" width="100%"></td>
    <td width="33.33%"><img src="assets/readme-previews/professional-03.png" alt="Professional 流程页" width="100%"></td>
  </tr>
</table>

## 快速开始

### 1. 在线使用

静态网页可以直接使用 HTML 模板和提示词工具。HyperFrames 视频渲染需要下面的本地服务。

### 2. 启动本地工作台

**使用 Windows 安装包**

1. 在 Windows 10/11（64 位，已装 Edge 或 Chrome）解压项目 ZIP，双击 `downloads/HTML-Studio-Setup.exe`。也可以从[网站的本地渲染入口](https://juanjuanjie.github.io/html-presentation/#hyperframes)单独下载安装包。
2. 浏览器会打开本机的「HTML 创作工作台」，默认选中「HTML 演示」。可从稿件开始创作，进入模板库、UI 素材库，或打开视频教程。观看在线视频需要联网。
3. 点击首页的「HyperFrames 本地视频渲染」。演示 HTML、SRT 和配音三个文件栏默认填好示例，点击各栏即可替换，移除配音可生成静音视频。点击「开始渲染」时，如果仍有示例文件，可以返回上传自己的素材，或确认使用当前文件生成 MP4。使用期间保留启动窗口，下载成片后即可关闭。下次可从 Windows 开始菜单打开「HTML 创作工作台」。

离线包随静态站点发布。维护者更新工作台页面、模板、素材或渲染器后，在装有 uv 的 Windows x64 环境运行 `python local-render/build.py` 重新打包。构建时由 uv 准备 Python 和依赖。

如果已有完整剪辑工作台源码环境，在其根目录运行 `双击启动.bat`，即可直接打开[本地 Studio 渲染页](http://127.0.0.1:9966/html-presentation/#hyperframes)。素材提交到本机服务，视频由本机计算生成。

单独克隆此仓库时，可以在仓库目录中启动静态预览：

```bash
python -m http.server 8000
```

浏览器访问 `http://127.0.0.1:8000/`。

### 3. 直接制作模板

复制任意模板作为起点：

```bash
cp themes/doodle-cream/template.html my-presentation.html
```

每个页面使用 `.slide` 元素，当前页使用 `.active` class。模板为单文件 HTML，便于复制、版本控制和交给 AI 修改。

## 导演稿最小格式

导演 HTML 会检查从“镜 01”开始的连续编号，不自动补镜、合并镜头或添加额外封面。每个镜头建议包含布局、画面、花字、图示、动效、转场与口播。

```md
## 镜 01｜开场提问

- 布局：居中大字，画面留白
- 画面：问题从模糊逐渐变清晰
- 花字：学编程还值得吗？
- 图示：抽象代码符号与一个问号
- 动效：花字淡入，问号轻微放大
- 转场：问题向左退出，衔接下一镜
- 口播：如果 AI 一秒钟就能写出你练三个月的代码，那你辛苦学的编程，还值钱吗？
```

详细规则见 [`docs/generation-modes.md`](./docs/generation-modes.md)。

## 导出 PNG 分镜

安装依赖与 Chromium：

```bash
pip install -r requirements.txt
playwright install chromium
```

导出模板全部页面：

```bash
python scripts/screenshot_html_slides.py themes/doodle-cream/template.html -o slides_out
```

输出文件为 `slides_out/page_01.png`、`page_02.png`……，默认画幅为 1920×1080。完整参数见 [`scripts/README.md`](./scripts/README.md)。

## 项目结构

```text
html-presentation/
├── index.html                       # 工作台、模板和视频渲染入口
├── README.md                        # 项目说明
├── SKILL.md                         # 视频友好设计规范
├── NOTICE.md                        # 致谢与来源声明
├── assets/
│   ├── generator.css                # 生成器与模板编辑面板样式
│   ├── generator.js                 # 双模式校验与提示词组装
│   ├── navigation.js                # 首页 / 模板 / 动效 / README 路由
│   ├── previews/                    # 模板卡片预览图
│   └── readme-previews/             # README 的 3×3 统一预览图
├── scripts/
│   ├── screenshot_html_slides.py    # 批量导出幻灯片 PNG
│   ├── generate_variant_previews.py # 更新配色变体预览
│   └── test_generator.py            # 页面与生成器冒烟测试
├── themes/
│   ├── doodle-cream/
│   ├── blockframe/
│   ├── blockframe-dark/             # BlockFrame 暗色变体
│   └── purple-gold-presentation/    # Professional 模板与配色变体
└── .github/workflows/pages.yml      # GitHub Pages 自动部署
```

## 设计原则

1. **单页单点**：每页只承担一个明确任务，标题尽量直接表达结论。
2. **字号够大**：保证录屏、视频压缩和移动端观看时仍然清楚。
3. **留白充足**：避免信息贴边，也为字幕、头像和平台控件预留空间。
4. **结构优先**：先完成故事规划和页面蓝图，再把内容放入模板。
5. **逐页自检**：发布前检查逻辑、溢出、对比度和翻页节奏。

## 部署

仓库已配置 GitHub Actions（`.github/workflows/pages.yml`）。在仓库 **Settings → Pages** 中选择 **GitHub Actions** 作为部署来源，推送到 `main` 后会自动更新 GitHub Pages。

## 作者与致谢

由 [卷卷姐 juan](https://space.bilibili.com/229150291) 制作并维护。

项目基于 [Zara Zhang](https://github.com/zarazhangrui) 的 [frontend-slides](https://github.com/zarazhangrui/frontend-slides) 与 [beautiful-html-templates](https://github.com/zarazhangrui/beautiful-html-templates) 改编。详细声明见 [`NOTICE.md`](./NOTICE.md)。

## License

[MIT](./LICENSE)
