# wabun-motion — licensing and third-party notices

## Original project material

Copyright © 2026 Takukon, for the original contributions.

The original portions of wabun-motion, including its install scripts, skill
instructions, tool scripts and templates, documentation, and original sample
material, are licensed under the GNU General Public License, version 3 only
(SPDX: `GPL-3.0-only`). See [LICENSE](LICENSE) for the full terms. This
statement applies only to material the project has the right to license.
Third-party material, including inputs and derivatives identified below,
retains its applicable upstream terms and attribution.

Commercial use and modification are permitted. If you convey a modified
covered work, the GPL's notices, licensing and Corresponding Source
requirements apply. Distribution of non-source forms is subject to GPLv3
section 6. This summary is not a modification of the license text.

## Bundled third-party material

| Component | Upstream and license | Bundled files and notices |
| --- | --- | --- |
| AnimCJK Japanese stroke data and sample SVGs | [AnimCJK](https://github.com/parsimonhi/animCJK), commit `5bcfadee2ecdea8f87bea22fef6985017b116191` for the data tables. The upstream notice identifies Arphic Public License for the graphics tables and SVGs; it also offers an LGPL option for specified SVG categories. Refer to the upstream notice rather than applying LGPL to the whole collection. | `wabun-motion/assets/animcjk/graphicsJa.txt`, `graphicsJaKana.txt`, and `svgsJa/`. The provenance and hashes are recorded in `manifest.json`. Retain `licenses/ANIMCJK_LICENSE.txt`, `licenses/APL-english-ARPHICPL.TXT` and `licenses/LGPL-3.0.txt`. The original graphics tables remain unchanged; the separate `contour-edits.json` records 102 runtime contour corrections against them. |
| KAGE Engine 0.7.0 | [@kurgm/kage-engine](https://github.com/kurgm/kage-engine), GNU GPL v3 per upstream. | `wabun-motion/assets/kage-engine/` contains runtime files, upstream `COPYING`, and `kage-engine-0.7.0-source.zip` with the source and build files. Keep them together when distributing this package. |
| GlyphWiki example data | [GlyphWiki dump](https://glyphwiki.org/dump.tar.gz). The excerpts retain the terms of the upstream dump; the project license does not replace them. | `wabun-motion/assets/glyphwiki/shinjitsu.json` and `wabun-motion/references/moonlight-glyphs.json`. The Moonlight sample uses `u6708-j`, `u5149-jn` and related aliases. See the upstream dump's `LICENSE.txt`. |
| Dela Gothic One, Kaisei Decol, Yuji Syuku, Zen Maru Gothic Bold | Each font retains its own SIL Open Font License 1.1 and its original notices. | `wabun-motion/assets/fonts/`: retain the matching `*-OFL.txt` with each redistributed font. |

## Outputs and separate media

Using the skill does not by itself put your finished videos, artwork or own
inputs under the GPL. Outputs that reproduce covered material may still be
subject to its terms: for example, generated `Build.jsx` embeds the project's
`native.jsx` template. Check the terms of any glyphs, fonts, footage, lyrics,
music or other external inputs you redistribute. The standalone promotional
PDF and demo video are not licensed by this package notice.

The Japanese KAGE index keeps exact dependency names and pins the reviewed pilot definitions. See `skills/wabun-motion/assets/glyphwiki/ja-sources.json` for provenance and counts, and `skills/wabun-motion/assets/glyphwiki/LICENSE-GlyphWiki.txt` for the license from the source archive. KanjiVG provided the stroke order reference. The index contains KAGE skeletons and group numbers.
