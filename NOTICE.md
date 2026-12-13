# 致谢与来源声明

本项目 (`html-presentation`) 在 Zara Zhang 开源项目的基础上改编了演示模板和制作流程。

## 原作者与原始项目

- **Zara Zhang**
  - [frontend-slides](https://github.com/zarazhangrui/frontend-slides) — Claude Code 插件/Skill，提供 Slide Engine、动画模式与模板选择框架。
  - [beautiful-html-templates](https://github.com/zarazhangrui/beautiful-html-templates) — 可复用的 HTML 幻灯片模板库。

## 本项目的修改

在原始项目的基础上，本项目进行了以下主要修改：

- 对基础模板进行**视频友好化改造**：放大字号、降低信息密度、增加左右留白、提升对比度、删除噪点纹理。
- 整合 Doodle Cream、BlockFrame、Professional 等模板，加入稿件导入、分镜提示词、项目文件夹和本机视频合成。
- 删除冗余文件（`.git/`、`__pycache__/`、生成日志、截图缓存、具体项目输出等）。
- 改进截图脚本，自动隐藏更多模板自带控件。
- 重写 README、SKILL.md 等文档，突出视频演示场景。

## 许可证

模板改编部分保留上游 MIT 许可及版权声明，全文见 [LICENSE](./LICENSE)。

- [frontend-slides](https://github.com/zarazhangrui/frontend-slides/blob/main/LICENSE) · Copyright (c) 2025 Zara Zhang
- [beautiful-html-templates](https://github.com/zarazhangrui/beautiful-html-templates/blob/main/LICENSE) · Copyright (c) 2026 Zara Zhang

## 桌面版与网页依赖

本仓库的 MIT 许可仅适用于按该许可提供的代码。第三方程序、字体、图标、商标和用户导入的素材各自保留原有权利。详见 [README 的鸣谢表](./README.md#作者与开源项目鸣谢)。

- Windows 包含 CPython 3.12.13 及 Python 软件包。安装目录中的 `runtime/LICENSE.txt`、`pkgs/*.dist-info` 和各组件目录保留随附许可。主要依赖见 [server.py](./local-render/server.py)。
- [imageio-ffmpeg 0.6.0](https://github.com/imageio/imageio-ffmpeg/tree/v0.6.0) 提供独立运行的 FFmpeg 7.1 Windows x64 Essentials 可执行程序，来自 [Gyan 构建](https://www.gyan.dev/ffmpeg/builds/)。Copyright (c) 2000–2024 the FFmpeg developers。该构建启用了 GPL 和 version3，许可为 [GPL v3 或更高版本](./docs/COPYING.GPLv3.txt)。[FFmpeg 7.1 上游源码](https://github.com/FFmpeg/FFmpeg/tree/n7.1)及[许可说明](https://ffmpeg.org/legal.html)可供查阅。
- 分发维护者应核对所发二进制对应的完整源代码、编译选项、构建脚本和所含第三方库，并提供符合相应许可的源码获取方式。上游标签仅用于定位版本，不能替代完整的对应源码。
- 网页文档阅读器按需使用 Marked 12.0.0 和 highlight.js 11.9.0。外部视频、平台图标和教程链接归各自权利人所有。使用示例制作自己的视频时，请替换头像、品牌标志和配音，并确认素材使用权限。

## MIT 许可摘录

原始 MIT License 文本（摘要）：

> Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:
>
> The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

完整许可证文本见项目根目录 `LICENSE` 文件（如存在）或原始仓库。
