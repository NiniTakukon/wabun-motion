# wabun-motion

[简体中文](README.md) · **English** · [日本語](README.ja.md)

**Animate each stroke on its own.** Wabun Motion is an Agent Skill for Japanese lyric videos, promotional videos, and title sequences. It helps you map lyrics to beats, storyboard a sequence, break glyphs into strokes, build vector outlines, check joins, and generate a JSX script that builds editable shape layers in desktop Adobe After Effects.

[Download the 3.1.3 preview](https://github.com/NiniTakukon/wabun-motion/releases/download/v3.1.3-preview/wabun-motion-3.1.3-universal-licensed.zip) · [Watch the demo](https://github.com/NiniTakukon/wabun-motion/releases/download/v3.1.2-preview/wabun-motion-demo.mp4) · [View the illustrated overview (Chinese PDF)](https://github.com/NiniTakukon/wabun-motion/releases/download/v3.1.2-preview/wabun-motion-overview.pdf)

![Two independent diagonal strokes cross in the demo](docs/images/stroke-cross.jpg)

The demo uses AI-generated sound effects. The PDF shows the design and examples, but its version number and installation paths are from an earlier release. Use the README inside the 3.1.3 ZIP for installation. That ZIP also contains the complete corresponding source code; GitHub's automatically generated “Source code” archives are not the install package.

## What it does

- **Animate strokes, not rectangular slices.** The bundled Japanese AnimCJK data contains 7,555 glyph records, including one blank record. Each stroke has its own outline, so you can cross, separate, stretch, and reassemble strokes into a complete character.
- **Set the timing before shaping the type.** Give entrance accents, a readable hold, and exits their own time. Generate Mincho (serif) and Gothic (sans-serif) styles with KAGE, or try rounded, slanted, pixel, and double-outline styles.
- **Keep the look of the original font.** Local fonts can be split automatically into connected ink regions. Recovering individual strokes where they intersect requires a mapping for that specific font and character. A connected region is not necessarily a stroke.
- **Check a preview before opening After Effects.** Generate a local Skia preview, a geometry report, and `Build.jsx`. The report and ink comparison can flag unwanted contact, out-of-bounds geometry, and missing ink, but they don't replace watching the finished animation.

**Type choices across a song.** Give the main lyrics a recognizable style. Vary spacing, composition and timing from line to line. Use other typefaces when they help distinguish singers, clarify small annotations or mark a dramatic turn. There is no fixed limit on the number of typefaces. Keep the lettering consistent within a word even when another source makes one character easier to animate.

**Specify your typeface and level of motion upfront.** If you leave the typeface unspecified, an agent will often default to **Kaisho** (AnimCJK), since it has the broadest built-in stroke coverage. Before starting, tell the agent the **font or style** you want (such as offline Mincho, Gothic, Kaisho, or a specific local font) and the **degree of deformation and visual style** you expect (from restrained stroke-by-stroke entrances and selective horizontal stretching or radical splits, to bolder deconstruction, slant, pixel, or double-outline treatments).

## Four examples from the demo

| Example | What to look for |
| --- | --- |
| **Crossing and reassembling strokes** | The diagonals of 文 cross, then the independent strokes separate and recombine into 和文. See the image above. |
| **Stretching an ultra-light Mincho stroke** | ![Long Mincho horizontals extend toward the center](docs/images/stretch-mincho.jpg) The horizontal stroke grows longer without stretching the serifs and verticals along with the whole glyph. |
| **One set of characters, four styles** | ![Four treatments of the same glyphs](docs/images/four-faces.jpg) Slanted, rounded, pixel, and double-outline styles use the same characters and timing, but change the outlines and the feel of the rhythm. |
| **Recovering strokes from a local font** | ![Red highlights show individual strokes in the two characters](docs/images/font-reconstruction.jpg) A character-specific node map reconstructs 18 strokes from 6 connected regions in the Kaisei Decol sample. This result was checked character by character and does not imply automatic stroke extraction for arbitrary fonts. |

## Quick start

Use the skills CLI for an interactive install and choose your agent when prompted. It installs the skill, not the Python or Node.js dependencies below or After Effects.

```sh
npx skills add NiniTakukon/wabun-motion --skill wabun-motion
```

Use the Release ZIP above to pin the 3.1.2 preview, install offline, or run the sample below.

1. Download and extract the preview ZIP. Run the bundled installer or copy its `wabun-motion/` directory into your agent's skills directory. Codex uses `~/.agents/skills/` or the project's `.agents/skills/`.
2. Python 3.10+ is enough for glyph lookup. Full previews need additional dependencies including NumPy, fontTools, skia-python, and Shapely 2+. The KAGE workflow requires Node.js 18+. Once dependencies are installed, the bundled glyph data and engines can run offline.
3. From the extracted directory, check the data and run the bundled sample:

```sh
python -B wabun-motion/scripts/doctor.py --mode lookup
python -B wabun-motion/scripts/animcjk.py --verify
python -B wabun-motion/scripts/letter.py wabun-motion/references/moonlight.json ./moon-preview
```

Tested on Windows and Linux; macOS has not been tested. You can generate previews and diagnostic reports without After Effects. Generating `Build.jsx` does not verify that it imports or renders successfully in After Effects.

## License

The original code, Skill instructions, templates, and documentation are licensed under [GPL-3.0-only](LICENSE). Third-party glyph data, engines, and fonts retain their respective licenses; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). The promotional PDF, example screenshots, and demo video are not covered by the project's GPL license.
