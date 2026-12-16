# 随 Skill 内置的离线资产

- kage-engine/：@kurgm/kage-engine 0.7.0 的运行文件，保留原 package.json、lib/、dist/、README.md 与 COPYING。kage.cjs 会优先从这里加载。
- animcjk/graphicsJa.txt：AnimCJK 日文汉字、部件和基本笔画完整数据表，共 7,368 条记录，每行一个字形的闭合笔画与中线数据。
- animcjk/graphicsJaKana.txt：AnimCJK 日文假名数据表，共 187 条记录。两个数据表合计 7,555 条，其中 7,554 条含笔画，1 条全角空格 `U+3000` 为空记录。
- animcjk/manifest.json：记录上游提交、条目数量、文件大小、SHA-256、Git blob SHA-1 与许可归属，便于离线核验来源。
- animcjk/contour-edits.json：101 个字共 102 处经几何复核的轮廓修复。每处记录笔号、原路径 SHA-256 与最小替换段，animcjk.py 读取时按哈希匹配后应用，上游数据表保持原样。--verify 会核对全部修正的绑定与生效情况。
- animcjk/svgsJa/：此前实验使用的独立 SVG 样例，保留用于兼容旧计划和非日文字形实验。日文全库字符无需再为每个字生成 SVG，`letter.py` 可直接按 char 懒加载。
- animcjk/licenses/：AnimCJK 许可说明、Arphic Public License 与 LGPL 3.0 文本。复制或再分发数据表或 SVG 时保留这些文件。
- fonts/：Dela Gothic One、Kaisei Decol、Yuji Syuku、Zen Maru Gothic Bold 及各自 OFL 许可。
- kage-engine/kage-engine-0.7.0-source.zip：与运行文件对应的 KAGE Engine v0.7.0 完整源码（GPLv3 第 6 条再分发要求），内容与上游 v0.7.0 标签一致。
- glyphwiki/shinjitsu.json：本 Skill 实验中使用的「真実」GlyphWiki/KAGE 数据片段。它是输入数据样例，不是完整 GlyphWiki 全库。
- GlyphWiki 样例来源为公开归档 glyphwiki.org/dump.tar.gz，遵循其站点数据使用条款。「月光」样例（references/moonlight-glyphs.json）同源，取 u6708-j、u5149-jn 及别名。svgsJa/ 旧样例中「动、效、笔、词」来自上游简体中文（zh-Hans）字形集，其余为日文字形。
