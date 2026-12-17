# 和文モーション（`wabun-motion`）使用说明

[English](README.en.md) ・ [日本語](README.ja.md)

**和文モーション（`wabun-motion`）** 是遵循开放 [Agent Skills（`SKILL.md`）规范](https://agentskills.io/) 的跨 Agent 技能，面向日文歌词 MV、PV、动态艺术字幕与单字标题的动态排版。它内置完整的离线日文笔画数据与矢量引擎，按真实笔顺驱动每一笔闭合轮廓独立运动，支持任意本地字体的结构分解与笔画迁移，输出 After Effects 可编辑形状图层、透明字层或代码渲染，并附逐帧几何与墨色审计。中文与汉字字形实验同样适用。普通听写、翻译和静态字幕转码不需要此技能。

适用于 Antigravity、Claude Code、Codex、Cursor、Gemini CLI、GitHub Copilot、Windsurf、OpenCode 等支持 `SKILL.md` 的 AI Agent。技能入口为 `wabun-motion/SKILL.md`，本文记该目录为 `$S`。

## 环境要求

| 用途 | 需要 |
|---|---|
| 设计分析与分镜评审 | 无需额外环境 |
| 查字与验表 | Python 3.10+，仅标准库 |
| 矢量生成与预览 | Python 3.10+ 加 numpy、fontTools、skia-python、shapely>=2 |
| 笔顺迁移与墨色审计 | 上述包再加 scipy、Pillow |
| KAGE 参数字形 | Node 18+，引擎已内置 |
| 成片输出 | After Effects 与 ffmpeg，可选 |

字形数据与 KAGE 引擎全部随包内置，调用无需联网。Python 几何库需在本机准备。

```bash
python -m pip install numpy fonttools skia-python "shapely>=2" scipy pillow
```

项目已有虚拟环境或本地依赖目录时，先激活环境或设置 `PYTHONPATH`。执行脚本前建议运行自检。

```bash
python -B "$S/scripts/doctor.py"
python -B "$S/scripts/doctor.py" --mode lookup
```

`doctor.py` 只用标准库，核对 Python 3.10+、Shapely 2+、Node 18+ 的版本下限、依赖包、内置资产的哈希与 KAGE 实际加载。`--mode` 取 lookup、fonts、transfer、inkcheck、kage、all，按用途只检查所需项，lookup 模式缺几何库也返回 0。加 `--json` 得机器可读报告。

## 内置资产

- AnimCJK 日文全库 `assets/animcjk/`，7,368 条汉字与部件加 187 条假名，共 7,555 条，其中 7,554 条含闭合笔画与中线，合计 88,122 条路径，按 char 懒加载。
- `assets/animcjk/contour-edits.json`，101 字共 102 处经几何复核的轮廓修复。读取时按笔画 SHA-256 匹配后应用，上游数据表保持原样，`--verify` 核对每处生效。
- KAGE Engine 0.7.0 `assets/kage-engine/`，附对应完整源码 `kage-engine-0.7.0-source.zip`，满足 GPLv3 再分发要求。
- 四款 OFL 字体 `assets/fonts/`，Dela Gothic One、Kaisei Decol、Yuji Syuku、Zen Maru Gothic Bold，各附许可。
- 「月光」试排参数与「真実」节点映射表在 `references/`，校验元数据在 `assets/animcjk/manifest.json`。

## 安装

### 直接复制

解压后把 `wabun-motion/` 文件夹放进目标 Agent 的技能目录。

| Agent | 全局目录 | 项目级目录 |
|---|---|---|
| Antigravity | `~/.gemini/config/skills/` | `.agents/skills/` |
| Claude Code | `~/.claude/skills/` | `.claude/skills/` |
| OpenAI Codex | `~/.agents/skills/` | `.agents/skills/` |
| Cursor | `~/.cursor/skills/` | `.cursor/skills/` |
| Gemini CLI | `~/.gemini/skills/` | `.gemini/skills/` |
| Copilot / Windsurf / OpenCode | `~/.agents/skills/` | `.agents/skills/` |

Codex 的旧目录 `~/.codex/skills/` 仍兼容。两处出现同名技能时会被同时加载，只保留一处。

### 安装脚本

Windows（PowerShell）：

```powershell
.\install.ps1 -Target codex
.\install.ps1 -Target antigravity,claude,codex -Link
.\install.ps1 -Target project -ProjectRoot "E:\path\to\project"
.\install.ps1 -Target all,project -ProjectRoot "E:\path\to\project" -DryRun
.\install.ps1 -Target codex -Upgrade
```

macOS / Linux：

```bash
bash ./install.sh --target codex
bash ./install.sh --target antigravity,claude,codex --link
bash ./install.sh --target project --project-root /path/to/project
bash ./install.sh --target all,project --project-root /path/to/project --dry-run
bash ./install.sh --target codex --upgrade
```

两个入口共用 `install.py`，需要 Python 3.10+。不带参数时默认目标为 antigravity。行为约定如下。

- 目标已存在时默认拒绝，不做任何删除或覆盖。
- 显式 `-Upgrade` / `--upgrade` 时先把旧版备份到 `~/.wabun-motion/backups/`，该位置在所有技能发现范围之外。新副本在临时目录验证后再切换，失败自动回滚。确认新版可用后可自行清理备份。
- 链接模式（`-Link` / `--link`）指向解压目录，该目录需长期保留在原位置，移动或删除会使已装技能失效。
- codex、agents、copilot、windsurf、opencode 五个目标都指向共享的 `~/.agents/skills`，同一真实目录只写一份。`all` 覆盖全部全局目标，可与 `project` 组合。
- 安装器不调用 cmd、Remove-Item 或 rm -rf，Windows 联接用原生接口单独处理，绝不递归进入联接目标。

## 制作流程

1. 确认交付范围，区分设计分析、单词实验与整曲交付。已有批准稿时先提炼要保留的特点。
2. 读原词、人声、重音、镜头运动与画面留白，逐句定入场、稳定阅读区、衔接与退场。重复句交代与上一声的关系。
3. 先定正文和其他文字各用什么笔风，再从 AnimCJK 内置库、KAGE 数据、本地字体或外部 SVG 选取相应轮廓。
4. 用 `letter.py --segments` 检查笔画分组，再生成预览，只给需要动作的笔设关键帧。
5. 跑几何检查与墨色审计，导出实帧目视复核后交付。

### 整曲怎么搭配字体

先把主歌、副歌和含注音的代表句并排看。用户有指定字体或批准稿时沿用。正文保留容易辨认的笔形和重心，构图、疏密、字号和停顿可以逐句变化。

字体数量没有固定上限。对唱可以让两个声部各有自己的字体，剧情转折也可以只换一个关键词。试着把它换回正文样式，若因此丢掉了声部区别或转折的力度，就有理由保留这次变化。多字体试排供选择，成片无需把所有候选都用上。

普通歌词里的「世界」宜保持两字笔风连贯，注音「ほし」可以用更适合小字的字体。不要为方便拆笔而在词中临时拼入异风格轮廓。字体缺字时找相容的补字，缺笔画映射时保留原字形并按需补映射。更多例子见[字体搭配与动效](skills/wabun-motion/references/faces.md)。

## 查字与验表

```bash
python -B "$S/scripts/animcjk.py" "真実音パー"
python -B "$S/scripts/animcjk.py" --verify
python -B "$S/scripts/animcjk.py" --stats
```

第一条查询字符笔数与来源，`--verify` 校验全库哈希、结构与全部轮廓修正，`--stats` 给出统计。收录外的字报错，不会自动联网下载。需要外部字形时先确认出处、地区字形与许可，再作为本地 SVG 引用。

## 写 plan.json

```json
{
  "size": [1920, 1080],
  "fps": 30,
  "frames": 90,
  "settle": 70,
  "proof": [10, 22, 38, 52, 64],
  "background": [0.067, 0.094, 0.161],
  "glyphs": [
    {"char": "真", "animcjk": true, "box": [200, 190, 700, 700], "count": 10}
  ],
  "checks": [{"pair": ["1.1", "1.2"], "max": 0, "range": [13, 90]}]
}
```

顶层字段。`size` 为宽高，`fps` 为正数，`frames` 为总帧数，`settle` 是完整读字的单个帧号，`proof` 为额外截图帧数组，`background` 是 0–1 的 RGB 数组，缺省为深底 #111829。帧号从 0 起，时间区间左闭右开。每个计划覆盖一个词组或一个连续镜头。

glyph 条目按来源四选一。

- KAGE。顶层 `db` 指向 GlyphWiki JSON，条目可加 `id`、`font`、`edit`、`groups`。`font` 传引擎数值参数，`edit` 以从 1 起的原始段号为键给出该段全部坐标，在合并前生效。
- AnimCJK。写 `"animcjk": true` 或 `"svg": "animcjk"`，`count` 设为该字笔数，省略本地路径。
- 本地 SVG。`svg` 指向文件。读取时校验文件名码点、字形 ID、笔号顺序与中线完整性，字符不符直接报错。有意借用其它字的参考 SVG 时写 `svg_char` 显式声明。文件缺失时按 char 回退内置库，来源与警告写入 `segments.json` 的 `requested_source`、`actual_source`、`warnings`、`fallback`。
- 本地字体。`file` 指向 TTF/OTF/TTC，可只写内置字体文件名，自动回退 `assets/fonts/`。详见下节。

通用可选字段。`box` 为 [左, 上, 宽, 高]，对应源字面。`count` 独立核对。`face` 选造型。`groups` 是二维数组，完整且无重复地覆盖各原段。`replace` 以合并后笔号为键覆盖人工修形的闭合路径 `d`，坐标沿用来源字面。

`strokes` 以从 1 起的合并后笔号为键，可设 `name`、`pivot`（画面绝对坐标）、`color`（0–1 的 RGB）、`curve`（out、in、linear、smooth、hold）、`end`（排除该帧）。`keys` 每项为七元组 `[帧, 水平位移, 垂直位移, 横向倍率, 纵向倍率, 旋转角度, 不透明度百分比]`。首键前不显示，末键后保持，未设置的笔默认静止。工具按帧计算轮廓并写路径关键帧，避免 AE 默认插值改变离散采样点。

`checks` 的 `pair` 用「字序.笔序」ID，从 1 起，`min` 与 `max` 为轮廓间距像素阈值。`inside` 用 `stroke` 与 `point` 指定固定画面点。`joins` 用 `tip`、`body`、`vertex` 与可选 `loop` 检查活动笔的指定顶点是否藏在承接笔内，顶点和子路径从 0 起。`margin` 为向内余量。各项可设 `range` [起帧, 出帧]，缺省只查 settle。

```bash
python -B "$S/scripts/letter.py" ./plan.json ./inspect-v1 --segments
python -B "$S/scripts/letter.py" ./plan.json ./shot-v1
```

第一条输出 `segments.json`，含原始 `rows` 与建议分组 `proposed`。只有已知连接类型才自动合并，笔数一致仍要检查归属，必要时以 `groups` 覆盖。第二条输出 `check.json`、按帧号命名的 proof PNG 与内嵌数据的 `Build.jsx`。`check.json` 的 `review` 提示自交、越界、读字帧缺笔、运动接触与约束失败，它不判断字形正误、可读性与书法质量。文件生成成功不代表没有警报。

## 本地字体与笔画迁移

```bash
python -B "$S/scripts/fonts.py" "真実" ./scan.csv ./fonts
python -B "$S/scripts/fonts.py" "真実" ./nodes.txt ./fonts --nodes
```

`fonts.py` 清点字体家族、可变轴与缺字，`--nodes` 写出轮廓端点编号与全部 on-curve 节点，坐标归一到 420×420 设计框。TTC/OTC 的非首字面加 `--index`。

两种粒度。结构模式不设 `recipe`，保留连通墨迹与内孔，`count` 等于实际结构块数，适合整体飞入与部件拼贴。笔画模式加 `recipe`，从同一字体轮廓重建每笔闭合区域。连通墨迹不等于笔画，交叉处被覆盖的部分需要重建。

`recipe` 是按书写顺序排列的字符串数组，每项一条笔画，内部用 | 连接子路径形成带内孔的复合轮廓。记号 `a` 或 `a~b` 沿节点切片，波浪号反向。`x,y` 插入 on-curve 点。`x1,y1,x2,y2` 插入二次曲线控制点与终点。`@k` 复制整条第 k 条原始轮廓，从 0 起。

笔顺迁移。`transfer` 写 `animcjk`、`true` 或本地 SVG 路径。`recipe` 存在而 `transfer` 省略时 `autotransfer` 默认开启，关闭写 `transfer: false` 或 `autotransfer: false`。脚本按包围盒归一化位置做匈牙利匹配输出 `suggested`，字形差异大时人工设 `map`（从 1 起的源笔序排列）。`guides` 是吸附到目标笔画内部的中线点列，可作入场锚点或手写轨迹。目标轮廓始终来自该字体和 recipe，参考库只提供笔顺与中线。

`bleed` 用很小的设计单位把每笔在原字形内部略微扩展并与原轮廓相交，消除拆笔动画的抗锯齿细缝，不增加原字之外的墨。扩展量过大或字形很细时复查笔端。

修改字体或替换版本后重新核对 SHA-256 与节点编号，不复用旧表。CFF/OTF 没有 glyf 节点时不能直接用锚点表，应转换字体或改用 SVG 轮廓。

## 墨色审计

```bash
python -B "$S/scripts/inkcheck.py" ./plan.json ./shot-v1/AE.png
```

在原始尺寸静态 PNG 上对照原字体与实际渲染，报告 `iou`、`missing`、`extra`、`weak`、`min_ink`。透明 PNG 先按计划 `background` 合成再比较，斜体按与 `letter.py` 一致的画面坐标剪切处理，审计范围自动覆盖斜体边缘，`--region` 可裁剪。它只查约定墨迹框内的定格画面，不验证运动接触、遮挡、笔顺与审美。成片有标题或底纹时用纯字卡或透明层做此检查，再查整片。

## 字形风格

`face` 取值如下。

| face | 造型 |
|---|---|
| mincho | KAGE 明朝体，长横与衬线变形 |
| gothic | KAGE 黑体 |
| round | 笔画内缩后以圆轮廓回扩 |
| bevel | 每笔外角斜切 |
| pixel | 笔画对齐网格 |
| inline | 笔画内抽空成双线 |
| svg | AnimCJK 或本地 SVG 轮廓原样 |

KAGE 尺寸以 200 单位字面为基准。round、bevel、pixel、inline 也可作用于 SVG 轮廓，细笔画注意是否消失或崩坏。

## After Effects 交付

`Build.jsx` 必须在空白、未保存、没有素材的 AE 工程中运行。它拒绝输出目录已存在 `Lettering.aep`，每次生成用新目录。生成 01 预览合成（纯色底加字层）与 02 透明笔画合成，全部为可编辑的闭合填充形状图层。

执行方式。Windows 在已运行的 AE 中用 `AfterFX.com -s "$.evalFile(new File('绝对路径/Build.jsx'))"`，或菜单 File → Scripts → Run Script File。macOS 用菜单或 `osascript` 调用。无界面批处理用 `AfterFX.com -noui -r` 与 `aerender.exe`。

### 自动化常见问题排查

命令行脚本通道与本地 AE MCP 服务器共用同一条通道，同一时间只跑一个调用，MCP 请求未返回时不要再手动发 `-s`。

| 现象 | 原因 | 处理 |
|---|---|---|
| `-s` 调用返回了但什么都没发生，无日志无合成 | 路径含中文等非 ASCII 字符时经命令行编码可能损坏，脚本被静默丢弃 | 把 JSX 与输出目录放到纯 ASCII 路径再执行，用日志文件或合成数变化确认执行，退出码 0 不代表脚本跑过 |
| MCP 建的形状层渲染成细线框 | 部分 AE MCP 的路径工具只支持描边，没有闭合填充选项 | 闭合填充一律用 `Build.jsx` 生成，MCP 只用于回读、预览与保存 |
| MCP 全部调用超时，提示检查模态窗口 | AE 弹出另存为、缺字体等模态对话框，脚本通道被阻塞 | 切到 AE 手动关闭对话框再重试，被卡住的调用先取消，不要连续重发 |
| 手动 `-s` 与 MCP 互相干扰、对话框反复出现 | 两者并发使用同一脚本通道 | 串行执行，先完成 MCP 调用或先完成手动脚本 |
| `Build.jsx` 报空项目错误 | 工程里已有合成或已保存，包括 MCP 先建的内容 | 新开空白工程再运行，或换新的输出目录 |

执行后写一个日志文件作为凭证，例如在 JSX 末尾把 `app.project.items.length` 写入文本文件。验证流程如下。

1. 回读合成数、图层数与关键帧数，与计划核对。有 MCP 时用 inspect 类工具，没有时看日志。
2. 在 settle 时刻导出 PNG，与离线 proof 图对照。
3. 对导出帧跑 `inkcheck.py`。
4. 用 `export.jsx` 输出 frames 与 alpha 两套 PNG，等文件数量、完整性与最后一帧都通过再编码。

`export.jsx` 复制到 `Lettering.aep` 旁并在该工程运行。30 fps 编码示例：

```bash
ffmpeg -framerate 30 -i frames/f%06d.png -c:v libx264 -crf 14 -pix_fmt yuv420p -movflags +faststart preview.mp4
ffmpeg -framerate 30 -i alpha/f%06d.png -c:v prores_ks -profile:v 4 -pix_fmt yuva444p10le -alpha_bits 16 lettering.mov
```

无 AE 环境仍可完整生成 Skia 预览、`check.json` 与 `Build.jsx`。交付时说明哪些来自自动拆分、哪些逐字调整、是否实际运行过 AE、测试了什么、还有哪些限制。只交 JSX 时明确它是生成脚本，没有运行过的工程不能说已验证。

## 整曲时间线

```bash
python -B "$S/scripts/cues.py" ./lyrics.csv ./review.csv --fps 30
```

输入 UTF-8 CSV，列 `text,start,end`，秒数制，可加 `read,release,design`。也支持工作区的「原词、入画、退净、可读、形变、演出」或「原词、起秒、出秒、设计」。帧率可写 24000/1001。输出为检查表，不能代替实际看片。按组接回原项目时以整曲时间线统一量化，避免分段四舍五入累计误差。

## 出片前检查

1. 对照原文与最终音轨查缺字、错序、重复与注音，以成片可见帧为准。
2. 查完整阅读帧、最长横画、转折、叠字与跨句衔接的连续帧。只看静帧得不出停留时长、缓动与卡拍结论。
3. 独立检查三类几何关系，该接上的、该分开的、相接但端头不能露出的。重点部位放大看，也缩到观看尺寸看。
4. 对照相邻句、同声部复现和缺字补位，确认换字体的理由在画面中能看出来。
5. 自动检测负责提示，最终以渲染帧目视为准。
6. 交付说明自动与手工部分、AE 实际运行情况、验证范围与剩余限制。

## 已知边界

- 内置全库为日文字形。中文与其它地区字形需自备本地字体、KAGE 数据或外部 SVG。
- 收录外的字报错，不自动联网下载。
- 任意字体的交叉笔画无法全自动复原。结构分解自动，笔画模式的 recipe 需每字体每字复核。
- 自动笔顺对应与中线是起点，字形差异、地区差与接合部必须人工确认。
- inkcheck 只查静态定格，不判断运动接触、遮挡与审美。
- 在 AE 实际加载、导出并目视确认之前不算完成片。

## 许可与出处

再分发时完整保留对应许可文件。

- AnimCJK 数据表遵循 Arphic Public License，上游对部分 SVG 另提供 LGPL 3.0 选项，文本在 `assets/animcjk/licenses/`。旧样例 `svgsJa/` 中「动、效、笔、词」来自上游简体中文（zh-Hans）字形集，其余为日文字形。
- KAGE Engine 0.7.0 遵循 GNU GPLv3，`assets/kage-engine/COPYING` 与对应源码 zip 随包。
- GlyphWiki 样例取自公开归档 glyphwiki.org/dump.tar.gz，「月光」用 u6708-j、u5149-jn 及别名，「真実」片段同源，遵循站点数据使用条款。
- 四款字体各附 SIL OFL 1.1 许可。

原创代码、Skill 指令、脚本模板和文档采用 **GPL-3.0-only**，完整条款见 [LICENSE](LICENSE)。允许修改和商用；分发修改版须遵循 GPLv3，包括提供对应源码。第三方组件与输出的许可边界见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

## 包内结构

```text
├── README.md / README.en.md / README.ja.md
├── install.ps1 / install.sh / install.py
└── wabun-motion/
    ├── SKILL.md
    ├── references/
    ├── scripts/
    ├── assets/
    └── agents/openai.yaml
```

当前版本 3.1.2-universal。

