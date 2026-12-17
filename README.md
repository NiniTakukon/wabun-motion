# wabun-motion

**简体中文** · [English](README.en.md) · [日本語](README.ja.md)

**让每一笔都能独立上场。** 一个面向日文歌词 MV、PV 和片头标题的 Agent Skill：从读歌词、找重拍、排分镜，到拆解笔画、编译矢量、检查接缝，再到输出 After Effects 可编辑形状图层的构建脚本。

[下载 3.1.3 预览版](../../releases/download/v3.1.3-preview/wabun-motion-3.1.3-universal-licensed.zip) · [观看演示](../../releases/download/v3.1.2-preview/wabun-motion-demo.mp4) · [查看图文介绍 PDF](../../releases/download/v3.1.2-preview/wabun-motion-overview.pdf)

![独立撇捺交叉成叉的演示画面](docs/images/stroke-cross.jpg)

演示使用 AI 生成音效。PDF 用于查看设计与案例；其中的版本和安装路径是旧版，安装以 3.1.3 安装包内的 README 为准。完整对应源码也在这份 ZIP 中；GitHub 自动生成的「Source code」压缩包不是安装包。

## 它能做什么

- **按笔画做动画，而不是切矩形。** 内置 AnimCJK 日文数据，包含 7,555 条字形记录（含一个空白记录）。每笔都有可单独运动的轮廓，可交叉、拆散、拉伸，再拼回完整文字。
- **先卡拍，再定字形。** 给入场重音、稳定阅读区和离场分别留时间。内置 KAGE 明朝和黑体生成，另支持圆体、斜切、像素、双线空心等风格。
- **尽量保留已有字体的样子。** 本地字体可以自动拆成连通墨迹块；交叉处若要还原为独立笔画，仍需对应字体、对应字符的映射表。不要把一个墨迹块称作一笔。
- **先看样张，再进 AE。** 本地生成 Skia 预览、几何检查报告与 `Build.jsx`。几何报告和墨色对照能提示接触、越界、缺墨等问题，不能替代观看成片。

**整曲用字。** 正文保留连贯的笔风，逐句通过构图、字距和节奏做变化。对唱、注音或剧情转折都可以换用其他字体，搭配数量按作品需要决定。不要因某个字容易拆笔就临时换掉它的轮廓。见[字体搭配与动效](skills/wabun-motion/references/faces.md)。

**向 Agent 提需求时先说清字风与变形尺度。** 如果不指定字体，Agent 往往会默认选用内置逐笔覆盖最全的**楷书**（AnimCJK）。开始制作前，建议先告诉 Agent 你希望采用的**字体或字风**（例如离线明朝、黑体、楷书，或指定某款本地字体），以及**期望的变形程度和动效风格**（例如克制的逐笔入场、局部长横拉伸与偏旁分离，或更强风格化的笔画拆散、斜切、像素、双线空心等）。

## 四个实片案例

| 案例 | 看点 |
| --- | --- |
| **笔画交锋与重组** | 演示先让「文」的撇捺在画面中交叉，再让独立笔画散开、拼回「和文」。见上方首图。 |
| **极细明朝拉伸** | ![两边明朝长横往中央伸展](docs/images/stretch-mincho.jpg) 同一笔的横画伸长，衬线和竖画不跟着整字一起拉变形。 |
| **同一组字，四种造型** | ![四宫格字形对照](docs/images/four-faces.jpg) 斜切、圆体、像素和双线空心复用同一组字和时间结构，改变的是轮廓与节奏观感。 |
| **本地字体还原** | ![真与实以红色提示部分独立笔画](docs/images/font-reconstruction.jpg) Kaisei Decol 样例把「真実」的 6 个墨迹块按节点映射重建为 18 笔；这是经逐字验证的案例，不代表任意字体都能自动拆笔。 |

## 快速试跑

优先用 skills CLI 安装；命令会引导你选择 Agent。它只安装 Skill，不会替你安装下文的 Python/Node 依赖或 After Effects。

```sh
npx skills add NiniTakukon/wabun-motion --skill wabun-motion
```

如果你想固定在 3.1.2 预览版、离线安装，或直接运行下文样例，请使用上面的 Release ZIP。

1. 下载并解压上面的预览 ZIP。按需运行内附安装脚本，或复制其中的 `wabun-motion/` 到 Agent 的技能目录。Codex 使用 `~/.agents/skills/` 或项目里的 `.agents/skills/`。
2. Python 3.10+ 即可查字。完整预览需额外安装 NumPy、fontTools、skia-python、Shapely 2+ 等依赖；KAGE 分支需要 Node 18+。装好依赖后，本地字库和引擎可离线使用。
3. 在解压根目录先验表，再运行安装包自带样例：

```sh
python -B wabun-motion/scripts/doctor.py --mode lookup
python -B wabun-motion/scripts/animcjk.py --verify
python -B wabun-motion/scripts/letter.py wabun-motion/references/moonlight.json ./moon-preview
```

Windows 与 Linux 已有实测，macOS 尚未实测。没有 After Effects 也能生成样张和检查报告；生成 `Build.jsx` 不等于已在 AE 中导入或渲染。

## 许可证

原创代码、Skill 指令、模板和文档采用 [GPL-3.0-only](LICENSE)。第三方字库、引擎与字体各沿用原许可，见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。宣传 PDF、案例截图与演示视频不纳入本仓库的 GPL 授权。
