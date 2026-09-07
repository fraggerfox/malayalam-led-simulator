# Malayalam LED strip height simulation

Render Malayalam sample text as LED dot-matrix panels at varying strip heights (H) to eyeball legibility.

Pipeline: HarfBuzz shaping → FreeType rasterization → 1-bit dot panels.

- corpus.py – representative corpus (base letters, vowel signs, conjuncts, worst-case stacks); its tallest cluster sets the shared vertical scale for the uniform-fit mode.
- ledviz.py – rendering core + a CLI that renders the sample at each height in `HEIGHTS` → out/*.png. Edit `HEIGHTS` and `SAMPLE` at the top of the file, or pass `--text` / `--scaling` / `--font` (below).
- server.py / index.html – a small web demo: edit the text, pick a font, choose a rendering mode, drag a slider for H, and see the panel render live.

### Running the CLI

`uv run ledviz.py` with no arguments renders the built-in sample in
**Self-scaled outline** mode for Manjari and Noto Sans Malayalam, writing
`out/led_heights_manjari.png` and `out/led_heights_noto.png`. Options:

- `--scaling {font,pixel,corpus}` — the rendering mode (default `font`); these map to the web demo's "Self-scaled outline", "Native pixel font" and "Uniform fit" options respectively:
  - `font` — self-scale each height's own ink to fill the strip, then grayscale + threshold. The badge look you get from [font2badge](https://github.com/fraggerfox/font2badge); the default.
  - `pixel` — 1-bit mono at the font's stamped native ppem, exact for a pixel font (the [pixelshaper](https://github.com/fraggerfox/pixelshaper) look). Needs a pixel font — pass one via `--font`; on an outline font it falls back to a rounded self-scale.
  - `corpus` — the demo's original uniform scale, keyed to the corpus's tallest stack, in 1-bit mono.
- `--font PATH` — render only this font file instead of the default Manjari + Noto pair (e.g. `./fonts/ManjariPixel.ttf` for a true `pixel` render). The output PNG is named after the font.
- `--text TEXT` — the text to render (default: the built-in sample).

Examples:

```sh
uv run ledviz.py                                               # default: font mode, both fonts
uv run ledviz.py --scaling corpus                              # original uniform scale
uv run ledviz.py --scaling pixel --font ./fonts/ManjariPixel.ttf
uv run ledviz.py --text "കേരളം"
```

Run the web demo with `uv run python server.py`, then open http://127.0.0.1:5000.

Run the web demo in a container with `docker run -p 5000:5000 ghcr.io/santhoshtr/malayalam-led-simulator`, then open http://localhost:5000. GitHub Actions builds and publishes that image on every push to the default branch; build locally with `docker build -t malayalam-led .`.

To serve it under a sub-path behind a reverse proxy (e.g. `https://host/malayalam-led-server`), set `BASE_PATH=/malayalam-led-server` and have the proxy strip that prefix before forwarding (nginx: `location /malayalam-led-server/ { proxy_pass http://…:5000/; }` — note both trailing slashes). `BASE_PATH` only sets the page's `<base href>`; the app keeps serving its routes at the root.

Fonts included: Manjari (traditional orthography, deep stacks), Manjari Thin,
Noto Sans Malayalam, and pixel variants of Manjari and Noto Sans Malayalam
derived with [pixelshaper](https://github.com/fraggerfox/pixelshaper).

Licensed under the MIT License — see [LICENSE](LICENSE).

## How it works, from the ground up

An LED dot-matrix strip is a grid of little lights. Each light can only be **on
or off** — there is no dimming, no shades of grey. To show a letter, the system
has to decide, for every light in the grid, whether it is on or off. This tool
answers a practical question: on a strip only H lights tall, does a Malayalam
letter still look like itself, or do its parts merge into a blob?

Getting from a letter to that grid of on/off lights takes three ideas.

![Outline, then anti-aliased pixels, then 1-bit pixels, for the letter ka](docs/how-rasterization-works.png)

**1. A font is not a picture — it's an outline.** A font file does not store a
bitmap image of each letter. It stores the *outline*: the curves and lines that
trace the edge of the shape (left panel above, the letter ക "ka"). Because it is
math, not pixels, that outline can be drawn at any size without getting blurry.

**2. Rasterization turns the outline into pixels.** A screen or an LED panel
cannot display a curve directly — it only has a grid of squares (pixels).
*Rasterization* is the step that fills in that grid from the outline: for each
pixel, how much of the shape falls inside it? Normally the answer is softened
with grey — a pixel half-covered by ink becomes 50% grey. That greying of edges
is called **anti-aliasing** (middle panel), and it's why text on your screen
looks smooth.

**3. "1-bit mono" throws the grey away.** An LED light has no grey setting, so we
tell the rasterizer to make every pixel fully black or fully white — nothing in
between. "1-bit" literally means one bit per pixel: two possible values, on or
off. "Mono" is short for monochrome (right panel). This is the honest model of
what an LED strip can actually show.

We do steps 2 and 3 with **FreeType**, a widely used C library that reads font
files and rasterizes glyphs. Asking it for pure on/off output is one flag
(`FT_LOAD_TARGET_MONO`); the alternative is to rasterize to anti-aliased grey
and then *threshold* — light a pixel that is more than, say, 50% covered — which
gives finer control over where the on/off line falls. Either way the result is
a 1-bit grid. One more piece, **HarfBuzz**, runs first: it decides *which*
glyphs to draw and where to stack them — essential for Malayalam, where
consonants combine into conjuncts and vowel signs reorder around the base
letter. So the full chain is: HarfBuzz works out the glyphs → FreeType
rasterizes each → we reduce it to a 1-bit grid → we paint that grid as coloured
dots to look like LEDs.

The interesting part is what happens as H shrinks. With few rows to work with,
the 1-bit grid gets coarse: thin strokes touch and merge, the hole inside a loop
fills in solid, and two different letters can collapse to the same blob. Sliding
H up and down (in the web demo) shows the smallest height at which each letter
still survives.

### Rendering modes

The demo's **Rendering** control picks one of three ways to get from the
outline to the dots. The two badge modes size each message the way the badge
does — they scale *this message's* own ink to fill the strip, so a plain word
uses the whole height and the panel is pixel-for-pixel what the badge shows.
The third keeps the demo's original uniform scaling.

| Option | Sizing | On/off decision | Reproduces |
|---|---|---|---|
| **Uniform fit** | one scale shared across the whole corpus, keyed to its tallest stack; one baseline | 1-bit mono | the demo's original behaviour — consistent size across a set of words, so ordinary words render short |
| **Self-scaled outline** | this message's own ink stretched to fill the strip | grayscale + threshold (0.5; 0.25 for dotted fonts) | [font2badge](https://github.com/fraggerfox/font2badge) — any outline font, exactly as pushed to the badge |
| **Native pixel font** | the font's stamped native pixels-per-em | 1-bit mono, exact by construction | [pixelshaper](https://github.com/fraggerfox/pixelshaper) — pixel fonts built for one fixed size |

Try the same font across modes: an outline font looks best **Self-scaled**, a
pixel font (the "(Pixel)" entries in the font list) only renders correctly as a
**Native pixel font**, and **Uniform fit** shows why a fixed strip is hard —
the tallest stack sets the scale and everything else shrinks to match.

### The limits of font scaling — and why bitmap pixel fonts exist

Scaling an outline font down (**Self-scaled outline** mode in the demo) works
beautifully until the pixels get scarce, and then it fails for a precise
reason: **nobody is deciding which pixel a stroke owns.**

At reading sizes a stem several pixels wide can land anywhere on the grid and
still look fine. But shrink Manjari until its em is ~11 pixels and the numbers
turn hostile: a stroke drawn ~170/2048 em thick is now **less than one pixel
wide**, and a letter body of half an em has ~5 rows to hold the loops and
counters that tell ത from ന from വ. A sub-pixel stroke cannot be rendered
correctly — only approximated. Anti-aliasing smears it across two grey columns,
and the 1-bit step then either erases it or fattens it to double width,
depending on where the threshold falls. Worse, every stem edge sits at some
*fractional* pixel position and rounds independently: the same stroke comes out
1 px in one letter and 2 px in the next, parallel strokes merge here and
separate there. Historically, **TrueType hinting** existed exactly to fix this
— tiny programs in the font that snap stems to the grid at small sizes — but
Malayalam fonts (like nearly all Indic fonts) have none, so no intelligence
anywhere in the chain makes those calls.

A **bitmap pixel font** is that missing intelligence, applied by hand. Someone
looks at every glyph at one fixed size and decides, pixel by pixel, which dots
are on: this loop keeps its hole, this stem owns exactly this column, this
vowel sign moves up a row so the word fits the strip. The results are baked in
— as literal square outlines on a pixel grid (the "Manjari (Pixel)" and
"Noto Sans Malayalam (Pixel)" entries in the font picker, derived from Manjari
and Noto Sans Malayalam by
[pixelshaper](https://github.com/fraggerfox/pixelshaper)), as classic
hand-drawn designs ([k8x12](https://fontmeme.com/fonts/k8x12-font/),
[Terminal Vector](https://www.yohng.com/software/terminalvector.html)), or as
embedded bitmap strikes inside a scalable font. The shaping is untouched: the font keeps its
OpenType tables, HarfBuzz still builds conjuncts and places vowel signs, only
the *shapes* are pre-decided.

The price is that such a font is only correct at **one size** — its native
pixels-per-em. Scale it like an outline and its baked squares get resampled
off the grid, garbling it worse than the original ever was; that is what
**Native pixel font** mode is for, rendering the font at the size it was drawn
for and centring it in the strip. Try the same pixel font in both modes: the
difference *is* the argument for bitmap fonts on LED displays.

## Going deeper into Fonts

On Linux-based systems you can install FreeType tools like ftview and ftgrid. In Debian or Ubuntu, the package name is `freetype-demos`. These tools are a great way to build intuition interactively.

- `ftgrid 16 ./fonts/Manjari-Regular.ttf` — shows a single glyph sitting on the
  pixel grid at 16 px, so you can watch how the outline snaps to pixels as you
  change the size. This is exactly the middle/right panels above, live.
- `ftview 24 ./fonts/Manjari-Regular.ttf` — renders whole strings at a chosen
  pixel size; press keys to toggle between smooth (anti-aliased) and mono.
- `ftdump ./fonts/Manjari-Regular.ttf` — prints the font's internals as text —
  useful for seeing what glyphs and tables a font contains.
