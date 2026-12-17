# 日文明朝、黑体与逐笔选择

先确定正文、注音、声部和外文各自的用字方向。已有批准稿或指定字体时沿用。需要试排时，可用同一词比较明朝、黑体和楷书。

## 离线例子

下列 PowerShell 命令中，$S 是本技能目录。输出路径须是新的。

~~~powershell
python -B "$S/scripts/doctor.py" --mode kage
python -B "$S/scripts/glyph_source.py" "$S/references/ja-mincho.json"
python -B "$S/scripts/letter.py" "$S/references/ja-mincho.json" ./mincho-proof
python -B "$S/scripts/letter.py" "$S/references/ja-gothic.json" ./gothic-proof
python -B "$S/scripts/letter.py" "$S/references/ja-kaisho.json" ./kaisho-proof
~~~

明朝和黑体的两个例子使用同一组已核对的「真実」笔画。楷书例子把 AnimCJK 选为画面字源。预检返回全部字的字源、参考、粒度和问题。正式编译把来源写入 sources.json，并生成 segments.json、审查报告、定格与可在空白 AE 工程运行的 Build.jsx。

## 计划字段

| 字段 | 用法 |
| --- | --- |
| typography.style | mincho 或 gothic 用日文 KAGE。kaisho 明示采用 AnimCJK。font 使用指定字体，svg 使用指定的本地 SVG。 |
| typography.locale | KAGE 和 AnimCJK 使用 ja。本地字体使用所选字体文件中的字形。 |
| typography.granularity | stroke 要求逐笔。whole 允许整字运动。candidate 供审阅 KAGE 分组。component 供本地字体连通块运动。 |
| typography.roles | 为 role 指定共用样式、粒度、地区或 file。glyphs 每项的 typography 可明确覆盖角色或正文。 |
| glyphs[].file | 指定字体文件。相对路径从计划目录解析，也可引用内置字体文件名。此字段优先使用指定字体。 |
| glyphs[].count | 可选的独立断言。填写后，实际运动单元数必须符合。 |
| glyphs[].word / repeat | 给同一个词或复现词设置相同标识。报告提醒检查同一角色中的字源变化。intentional_mix 可标明有意对比。 |

每个 glyph 接收一个 Unicode 标量。把空格排成间距。注音「世界（ほし）が」应排正文「世界が」，再给「ほし」自己的 role 和较小的 box。需要展示两种声部时给声部配置角色。对话、广播、外文可以各用合适的设计。

## 源、笔画和缺口

- 明朝或黑体的逐笔模式要求对应样式达到 verified_strokes。证据绑定根 ID、所有依赖内容与分组规则。更换字重、部件或轮廓后需要以新几何核对。
- candidate 是分组审阅模式，可能把一笔拆成几段或保留待核的次序。whole 保留整字的墨迹，适用于已认可的整字运动。
- 缺索引字形时，选择经过核对的同风格补字，或明确指定一个替代字源。地区待确认的全库记录留给维护者审阅。
- 指定的字体有字形时，可先用 whole 试排。逐笔需提供 recipe 和字体 sha256。transfer 提供参考中线，画面轮廓仍由目标字体决定。
- 显式本地 SVG 缺失时应恢复文件，或在计划里明确选择替代来源。隐式使用楷书会报样式冲突。
- 旧计划省略 typography 即沿用旧解析，包括显式 db、id、groups、edit、replace、文件或 SVG 以及旧 SVG 回退警告。想迁移时先按实际画面选风格，再运行预检。

[日文使用说明](../README.ja.md) · [本地字体与笔画迁移](fonts.md) · [字形与笔画](strokes.md)

