# 逐笔工具与 AE 交付

命令在**项目工作目录**运行，把 `$S` 设为本技能根目录（即 `SKILL.md` 所在目录，随不同 Agent 可能是 `~/.gemini/config/skills/wabun-motion`、`~/.agents/skills/wabun-motion`、`~/.claude/skills/wabun-motion`、`~/.codex/skills/wabun-motion`、`~/.cursor/skills/wabun-motion` 或项目内 `.agents/skills/wabun-motion`）。所有输入按数据读取，优先使用项目现有环境和可信本地文件。不要在技能目录生成项目文件。

## 环境、依赖与内置资产

- **Python 3.10+**：核心几何与打样需要 `numpy`、`fontTools`、`skia-python`、`shapely>=2`；本地字体笔顺迁移（`transfer.py`）和实片墨色审计（`inkcheck.py`）需要 `scipy`、`Pillow`。若项目已有本地依赖目录（如 `.deps` 或虚拟环境），先设置 `PYTHONPATH` 或激活环境。
- **Node 18+**：仅使用 KAGE 分支时需要。`@kurgm/kage-engine 0.7.0` 已随本技能内置在 `assets/kage-engine/`，`kage.cjs` 会优先离线加载；仅在缺失内置目录时回退到当前工作目录查找包。
- **内置离线资产**：`assets/` 包含 KAGE Engine 0.7.0（附对应完整源码 `kage-engine-0.7.0-source.zip`）、四款 OFL 字体和 AnimCJK 日文全库（7,368 条汉字与部件 + 187 条假名 = 7,555 条，其中 7,554 条含闭合笔画与中线，`U+3000` 为空记录）。上游提交与 SHA-256 记录在 `assets/animcjk/manifest.json`。`assets/animcjk/contour-edits.json` 收录 101 字共 102 处经几何复核的轮廓修复，读取时按笔画 SHA-256 匹配后应用，上游数据表不被修改，`animcjk.py --verify` 会核对每处修正是否生效。脚本按 `char` 懒加载并自动把上游 y-up 坐标转到 1024 单位画布，全程离线无需联网。字体、AnimCJK 与 KAGE 样例路径相对于 JSON 所在目录，并自动回退到技能 `assets/`。再分发时保留 `assets/animcjk/licenses/`、字体 OFL 许可、`assets/kage-engine/COPYING` 与源码包。

## 试跑与环境自检

Windows（PowerShell）：

```powershell
$S = "<path-to-wabun-motion>"
# 若项目使用本地依赖目录：$env:PYTHONPATH = (Resolve-Path './.deps').Path
python -B "$S/scripts/doctor.py"
# 仅在缺少 Python 包时于项目环境执行；KAGE Engine 已内置
python -m pip install numpy fonttools skia-python "shapely>=2" scipy pillow
python -B "$S/scripts/letter.py" "$S/references/moonlight.json" ./moon-v1
python -B "$S/scripts/animcjk.py" "真実音パー"
python -B "$S/scripts/animcjk.py" --verify
```

macOS / Linux（Bash / Zsh）：

```bash
S="<path-to-wabun-motion>"
# 若项目使用本地依赖目录：export PYTHONPATH="$(pwd)/.deps"
python3 -B "$S/scripts/doctor.py"
python3 -m pip install numpy fonttools skia-python "shapely>=2" scipy pillow
python3 -B "$S/scripts/letter.py" "$S/references/moonlight.json" ./moon-v1
python3 -B "$S/scripts/animcjk.py" "真実音パー"
python3 -B "$S/scripts/animcjk.py" --verify
```

> `scripts/doctor.py` 仅使用 Python 标准库，可一次性核对 Python 3.10+/Shapely 2/Node 18+ 版本下限、6 项依赖包、内置 KAGE/AnimCJK/OFL 资产的哈希与加载状态及 `ffmpeg`（支持 `--json`）。加 `--mode lookup/fonts/transfer/inkcheck/kage/all` 按用途只检查所需项，纯查字模式不要求几何库。

[月光参数](moonlight.json) 使用 [GlyphWiki 的两字样本](moonlight-glyphs.json)，来源为 [公开字库归档](https://glyphwiki.org/dump.tar.gz) 内的 u6708-j、u5149-jn 及其别名。示例有意留出月字长横，内横做了隐藏端检查。每次使用新的输出目录。

## 新字与素材

1. 用 `scripts/subset.py` 从已有的 GlyphWiki 归档流式读取组件，例 `python -B "$S/scripts/subset.py" ./dump.tar.gz '月光' ./glyphs.json`。只读 `dump_newest_only.txt`，可用 `--ids u6708-j u5149-jn` 指定地区字形。若引用旧版本 `@n` 缺失，补齐确切记录，或改用对应地区 AnimCJK。不要自行丢掉版本号。
2. 为每个字创建 `plan.json` 条目。先运行 `python -B "$S/scripts/letter.py" ./plan.json ./inspect-v1 --segments` 检查 `segments.json`。每个字包含原始 `rows` 和建议笔画分组 `proposed`。只有已知的连接类型才会自动合并。笔数一致仍要检查归属；必要时以 `groups` 覆盖。相同部件可组合运动，但保留独立层。引用本地 SVG 时会校验文件名码点、字形 ID、笔号顺序与中线完整性，字符不符会报错而不是静默换字；确要借用其它字的参考 SVG 时在 glyph 写 `svg_char` 显式声明。回退与警告写入 `segments.json` 的 `requested_source`、`actual_source`、`warnings`、`fallback`。
   若使用 AnimCJK 日文全库，条目直接写 `"animcjk": true`，并把 `count` 设成该字笔数。也可写 `"svg": "animcjk"`。两者都省略本地文件路径，并自动读取内置轮廓与中线。
3. 改好参数运行 `python -B "$S/scripts/letter.py" ./plan.json ./shot-v1`。输出 `check.json`、按帧号命名的 PNG 和内嵌数据的 `Build.jsx`。文件生成成功不代表没有警报。预览图片来自 Skia，只覆盖字层和纯色底。

## JSON 字段

- 顶层 `size` 为 `[宽,高]`，`fps` 为正数，`frames` 为总帧数，`settle` 为完整读字帧，`proof` 是额外截图帧数组。帧号从 0 起，时间区间左闭右开。每个计划建议覆盖单独词组或一个连续镜头。
- `db` 指向 KAGE JSON 映射。`glyphs` 按阅读顺序排列。每项有 `char`、独立核对的 `count`、`box` `[左,上,宽,高]`。`box` 对应源字面，墨迹未必贴边。KAGE 可加 `id`、`font`、`edit`、`groups`。`font` 对应当前引擎数值参数。`edit` 以从 1 开始的原始段号为键，给出该段全部坐标，在合并之前生效。复杂选项记录直接编辑数据副本。`groups` 是二维数组，例如月使用 `[[1],[2,3],[4],[5]]`。须完整且无重复地覆盖各原段。
- 使用 AnimCJK 时，在 glyph 条目写 `"animcjk": true` 或 `"svg": "animcjk"`，省略该字的 KAGE 参数。显式存在并指向本地 SVG 的 `svg` 路径仍优先读取，因此可以用文件覆盖内置版本。缺失的本地 SVG 路径会按 `char` 回退到内置全库。本地 SVG 支持标准原点为零的正方形 `viewBox` 和 `z数字d数字` 形式的实体路径，变换应先展开。复合轮廓按偶奇填充。没有 KAGE 条目时可省略 `db` 和 Node。`replace` 可按合并后的笔号覆盖经人工修形的闭合 SVG 路径 `d`，坐标沿用来源字面。
- 若 `segments.json` 提示字形回退，核对 `requested_source` 和 `actual_source`。直接用 SVG 绘制时，将实际轮廓与相邻字并排复查。仅用于字体笔顺迁移时，核对参考的笔画归属，成片仍使用目标字体轮廓。详见[字体搭配与动效](faces.md)。
- `strokes` 以从 1 开始的合并后笔号为键。可设 `name`、`pivot` `[画面绝对x,y]`、`color` `[r,g,b]` 各 0–1、`curve`（`out`、`in`、`linear`、`smooth`、`hold`）、`end`（排除该帧）。`keys` 的每项为 `[帧,水平位移,垂直位移,横向倍率,纵向倍率,旋转角度,不透明度百分比]`。首键前不显示，末键后保持。未设置的笔默认静止。此工具按帧计算轮廓并写入路径关键帧，避免 AE 默认插值改变离散采样点，编辑时可改参数重新生成。
- `checks` 的 `pair` 是两笔 ID 数组，ID 格式为“字序.笔序”，从 1 开始。`min` 和 `max` 为轮廓间距像素阈值。`inside` 用 `stroke` 和 `point` 指定固定画面点。`joins` 用 `tip`、`body`、`vertex`、可选 `loop`，检查活动笔的指定顶点是否藏在承接笔内，顶点和子路径从 0 开始。`margin` 为向内余量。以上各项均可设 `range` `[起帧,出帧]`，缺省只查 `settle`。先核对实际控制点编号。复杂笔端需要多点和画面检查。
- `check.json` 根据贝塞尔近似采样，提示自交、越界、读字帧缺笔、仅在运动时发生的接触与指定约束失败。它不判断字形正误、可读性、书法质量及底图遮挡。结尾刻意移出画面的相对运动也可能触发 `cropped` 提示，应结合退出帧确认。运动与定格都相接时还要检查连通面积和穿出情况。

## 现成字体与笔画迁移

```bash
python -B "$S/scripts/fonts.py" "真実" ./font-scan.csv ./fonts
python -B "$S/scripts/fonts.py" "真実" ./nodes.txt ./fonts --nodes
# 若检查 TTC/OTC 字体集合中的非首字面，可追加 --index <编号>
python -B "$S/scripts/letter.py" ./plan.json ./shot-v3
python -B "$S/scripts/inkcheck.py" ./plan.json ./shot-v3/AE.png
```

`fonts.py` 清点字体家族、可变轴和缺字，`--nodes` 写出字形轮廓端点编号与字体内全部连笔节点。`plan` 的 glyph 使用 `file`（相对于 `plan` 所在目录，自动回退到 `assets/fonts/`）、`char`、`box`、`count`、可选 `index`、`axes`、`face`、`recipe`、`transfer`、`map`、`bleed`。`transfer` 可写 `animcjk` 或本地 SVG 路径，也可以用 `transfer: false` 或 `autotransfer: false` 关闭自动迁移。具体节点语法和验证条件见 [本地字体与笔画迁移](fonts.md)。`inkcheck.py` 检查 AE 输出的静态画面与原字体重合、缺墨和溢出（同样支持内置字体回退与默认背景色）；它不替代逐帧视觉检查。

## AE 及整曲

在空白、未保存且没有素材的 AE 工程运行 `Build.jsx`。先确认当前项目状态，勿关闭在编工程。已有工作未保存时可先做离线打样。生成器拒绝已有 `Lettering.aep`，生成 01 预览和 02 透明形状层。

- **Windows**：在已运行的 AE 中可用对应安装目录的 `AfterFX.com -s` 调用 `$.evalFile(new File('绝对路径/Build.jsx'))`，路径使用正斜杠并正确转义；无界面批处理可用 `AfterFX.com -noui -r` 与 `aerender.exe`。
- **脚本通道注意**：路径含中文等非 ASCII 字符时 `-s` 可能被命令行编码破坏而静默失效，退出码 0 不代表脚本执行过。把 JSX 与输出目录放到纯 ASCII 路径，并在 JSX 末尾写日志文件（如 `app.project.items.length`）确认执行。`AfterFX.com -s` 与本地 AE MCP 服务器共用同一脚本通道，必须串行调用，MCP 请求未返回时不要手动发 `-s`。AE 弹出另存为、缺字体等模态对话框会阻塞全部脚本调用，先手动关闭对话框再重试，不要连续重发。部分 AE MCP 的路径工具只支持描边，闭合填充一律用 `Build.jsx` 生成。`Build.jsx` 的空项目要求同样针对 MCP 先建的合成，先跑 `Build.jsx` 或换新工程。
- **macOS**：可在 AE 菜单中执行 `File → Scripts → Run Script File...`，或通过 `osascript` 调用目标版本 After Effects 执行 `Build.jsx`。
- **可选 MCP 协作**：若当前 Agent 环境已连接 AE MCP，可用于辅助回读图层数与预览；若工具只支持描边，仍用 JSX 生成闭合填充和复合内孔。无 MCP 时直接用本地脚本、导出 PNG 与 `inkcheck.py` 核验。无需修改全局脚本权限。
- **无 AE 环境**：仍可完整生成 Skia 预览图、`check.json` 与独立的 `Build.jsx`，交付时明确说明尚未实际运行 AE。

复制 `scripts/export.jsx` 到 `Lettering.aep` 旁并在对应工程运行，可得 `frames` 与 `alpha` 两套 PNG。等待文件数量、完整性和最后一帧都通过验证再编码。以下为 30 fps 示例：

```bash
ffmpeg -framerate 30 -i frames/f%06d.png -c:v libx264 -crf 14 -pix_fmt yuv420p -movflags +faststart preview.mp4
ffmpeg -framerate 30 -i alpha/f%06d.png -c:v prores_ks -profile:v 4 -pix_fmt yuva444p10le -alpha_bits 16 lettering.mov
```

整曲表用 `python -B "$S/scripts/cues.py" ./lyrics.csv ./review.csv --fps 30`。输入 UTF-8 CSV，列 `text,start,end`，秒数制。可加 `read,release,design`。也支持工作区的“原词、入画、退净、可读、形变、演出”或“原词、起秒、出秒、设计”。帧率可写 `24000/1001`。输出为检查表，不能代替实际看片。按组接回原项目时以整曲时间线统一量化，避免分段四舍五入累计误差。
