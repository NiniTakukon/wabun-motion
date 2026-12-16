# 本地字体与笔画迁移

## 两种粒度

现成字体先用结构模式看清字形，再决定是否需要笔画模式。**连通墨迹不是笔画。** 黑体「実」往往只有一个连通块，但它仍是 8 画；粗黑体和粗明朝体的字内空白可能合并。结构块适合整体飞入、部件拼贴和保留原字形的动作；笔画动作要重建被覆盖的交叉区域。

- 结构模式：glyph 设置 file、char、box、count、index、axes，不设 recipe。fonts.py 从字体轮廓提取连通墨迹，保留内孔，count 必须等于实际结构块数。
- 笔画模式：加 recipe（每字一张锚点映射表），由同一字体轮廓重建笔画闭合区域，再加 transfer 把参考笔顺和数据中线迁入这些区域。
- 任何模式都先记录字库文件、字族、PostScript 名、SHA-256、许可；修改字体或替换版本后重新检查，不能复用旧的节点编号。

## 字体清点

```bash
python -B "$S/scripts/fonts.py" "真実" ./scan.csv ./fonts
python -B "$S/scripts/fonts.py" "真実" ./nodes.txt ./fonts --nodes
# 若检查 TTC/OTC 集合中的第 N 个字面（0 起算）：
python -B "$S/scripts/fonts.py" "真実" ./nodes-1.txt ./font.ttc --nodes --index 1
```

**内置资产。** glyph 的 file 可以只写字体文件名，fonts.py 会依次在当前 plan 目录和 assets/fonts/ 查找。KAGE db 同样会回退到 assets/glyphwiki/。AnimCJK 参考直接使用随 Skill 内置的完整日文字库，`graphicsJa.txt` 有 7,368 条记录，`graphicsJaKana.txt` 有 187 条记录。

recipe 存在但未写 transfer 时，autotransfer 默认为 true，脚本会按 char 从全库自动迁移。需要显式指定时，可写 `"transfer": "animcjk"` 或 `"transfer": true`。关闭自动迁移可写 `"autotransfer": false` 或 `"transfer": false`。查询字符与笔数可用 `python -B "$S/scripts/animcjk.py" "真実パー"`。

scan.csv 列出文件、TTC 索引、家族、样式、可变轴和缺字。nodes.txt 以每个字体和字为单位写出结构块数、每轮廓末尾编号、全部 on-curve 节点坐标。坐标已归一到 420×420 设计框，顶部附近为 y 小、底部附近为 y 大。CFF/OTF 没有 glyf 节点时不能直接用 --nodes 的锚点表，应转换字体、使用 SVG 轮廓或把轮廓拆成独立笔画。

## 写 recipe

recipe 是按书写顺序排列的字符串数组，每项是一条笔画；每项内部由一个或多个子路径用 | 连接，形成带内孔的复合轮廓。子路径记号：

| 记号 | 作用 |
|---|---|
| a 或 a~b | 在同一轮廓里沿节点编号顺序切片；波浪号反向走节点 |
| x,y | 在当前轮廓插入一个 on-curve 点 |
| x1,y1,x2,y2 | 插入一段二次曲线控制点和终点 |
| @k | 直接复制整条第 k 条原始轮廓（0 起算），适合内孔或完全独立的点 |

节点序号取自 nodes.txt，连笔点要落在 on-curve 节点上。横折、横钩、撇与相邻笔画相交时，先从原轮廓分配每段边界给正确的笔，再为每笔补出被遮住的公共边。把全部原轮廓还原后，fonts.py 会对照原字体做栅格差检查：计算得到的 iou 与 missing/extra 记录在 tests 缓存或单独抽取报告里；一般要求 iou 接近 1（如 ≥ 0.997）且没有局部明显缺块。AE 实片最终还要用 inkcheck.py 对照。IoU 只能拦住大漏，仍要打开叠图放大检查交叉点与笔锋。

本次「真実」的可复用映射在 references/shinjitsu-maps.json（若随包分发）；它只适用于对应字体版本。示例笔画名和动画键值也要按当前镜头重新设计。

## 迁移参考笔顺

脚本从 AnimCJK 日文全库或本地 SVG 文件读取每条实体轮廓和中线。transfer 可指向本地 SVG，也可写内置库别名。脚本先按笔画包围盒的归一化位置做匈牙利匹配，输出 suggested。字体设计变化较大时，人工设 map（从 1 开始的源笔序号排列，长度等于笔画数），随后查看 guides。guides 是吸附到目标笔画内部的数据中线点列，可作为入场锚点、逐笔点亮顺序或手写轨迹。

map 只决定“哪一笔是第几笔”。目标笔画的实际轮廓始终来自该字体和 recipe，不能把 AnimCJK/KAGE 的图形当成该字体的轮廓。参考中线和目标墨迹的内切关系也要放大检查。

## 接缝与实片墨色

字体原始轮廓拼回去时完全重合，拆开动画后相邻抗锯齿边缘可能在背景上露出细缝。glyph 可设 bleed：用很小的设计单位（如 420 格上的 0.3–0.8）把每笔在**原字形内部**略微扩展并与原轮廓相交，绝不增加原字之外的墨；这样既保住交叉覆盖，又保留孔洞。扩展量过大或字形很细时，脱离状态下会看到笔端变厚，必须复查。

```bash
python -B "$S/scripts/inkcheck.py" ./plan.json ./shot-v3/AE.png
```

inkcheck 在原始尺寸静态 PNG 上对照原字体和实际渲染，报告 missing、extra、weak 与 iou。透明 PNG（RGBA/LA/带透明调色板）会先按计划 `background`（默认 #111829）合成再比较，倾斜字形按 `letter.py` 相同的画面坐标剪切处理，审计范围自动覆盖斜体边缘。它只检查约定墨迹框内的定格画面，不验证动效中的接触、遮挡、笔顺或审美。若成片有标题、底纹或 3D，使用纯字卡或导出透明层做此检查，再检查整片。

## 已知边界

recipe 由字形节点人工或视觉辅助绘出，当前脚本不会从任意字体自动恢复交叉处被合并的笔画；结构模式是自动的，完整逐笔模式需要每字复核。自动中线迁移是有用的起点，不能代替笔画归属检查。字体授权不随本 Skill 改变，分发工程时必须附原许可或只提供字体下载出处。

