# 整曲可编辑合成

从 [两幕示例](song.json) 和 [单句偏旁计划](song-radicals.json) 开始。命令中的 $S 指向技能目录。首次用新的输出目录离线生成 Build.jsx，再给本机安装的 AE 指定 Support Files 目录实跑。

~~~powershell
python -B "$S/scripts/song.py" "$S/references/song.json" ./draft
python -B "$S/scripts/song.py" "$S/references/song.json" ./render --support "$AE_SUPPORT"
~~~

生成器按总合成、分幕、单句三级编排。以整数帧为单位，start_f 包含，end_f 排除。幕和句都使用总时间线帧号，句内笔画键使用从零起的局部帧号。允许相邻句有重叠，每句必须完整落在其所属幕内。整曲输入的 width、height、fps、total_frames 描述总合成。可选 render 为总时间线上的起止帧数组，默认渲染全长。可选 audio 和 plate 分别指向音轨和底片。素材和 plan 相对整曲 JSON 定位，单句计划里的字体和字库相对单句文件定位。

- acts 每项提供唯一 id、name、start_f、end_f。cues 每项含唯一 index、act、start_f、end_f，以及指向单句文件的 plan。句长、尺寸和帧率须一致。单句使用 typography 和 glyphs，沿用 [字源检查](typography.md)。先用 letter.py 做单句结构和长横碰撞检查。
- 每字的 radical_groups 用已解析的笔号 strokes 组合。每组可设置 name、color、keys、curve、pivot、end，单笔字段优先。默认锚点取组内路径顶点均值。避免重复归组。组内共用运动参数，同时保留各笔的可编辑形状层。部件归属应逐字核对。
- 固定轮廓以锚点为原点写入一次。位置、缩放、角度和透明度使用原生属性，恒定值直接设置，其余批量写键。elong 单独写路径变化。AE 使用原生时间缓动和 144 度快门，插值帧需在 AE 复核。--reference 供逐键写入对照。
- 已有制作数据可以直接给每句提供 shapes。每层包含 name、in_f、out_f、color、loops 及 pos_keys、scale_keys、rot_keys、op_keys。loops 的顶点为 x、y、入切线偏移、出切线偏移，共六个数。各键为帧号、相应属性值、缓动名。缩放用百分比。可选 morph_frames 使用 [帧号, 完整轮廓数组]。此入口沿用已有分笔结果，输入方负责对应关系。
- plate_mode 可选 white、water、split_puppet。前景序列用 foreground.path 指向首帧，foreground.start_f 指向全局起帧。分层模式用 glyph.group 或 shape.group 的 back 和 front 区分两侧。white 可用 registration 指定横纵偏移和不透明度。water 可调整 waterline。
- 接入已验证字库逐笔入场：加 `--verified-index assets/glyphwiki/ja-index.json`。对 shape 名符合「字 s序号」（如 KiLLKiSS 数据的「音 s05」）且该字明朝和黑体均为 verified_strokes 的图层，脚本通过索引和 KAGE 默认分组反查各旧层对应的原始笔画段，按 verified groups 合并同一笔的多段轮廓（并在旧分组需拆分时通过仿射拟合从索引 `db` 局部重算拆分笔）、自动清理单层微距自触顶点、按验证笔顺重排为 `字 u笔号` 图层。每笔入场起点按 `--stroke-step`（默认 1）错开，淡入长度 `--stroke-fade`（默认 3），并受 `--max-stagger-span`（默认 12，设 0 不压缩）和退场余量约束，对高笔画字和短句自动均匀压缩跨度以留足阅读时间；同时同步顺移入场变换窗口与长横形变 `morph_frames`。合并子层存在颜色或位移差异时记录于 `meta.merge_warnings`。同一句内重复出现的字各自沿用原有起点，原有峰值不透明度与退场起止帧保持不变。未提供该参数时保持原样。
- 实跑使用 Windows 独立 AE 和本机含 H.264、40 Mbps 字样的输出模块。输出 Song.aep、preview.mp4、song.log 和 metrics.json。工程引用外部素材，移动时需保留素材或重新链接。可用 --timeout 指定每阶段秒数。没有目标模板时请先用本机 AE 配置适配的输出模块。
