# Malayalam LED strip height simulation

Render Malayalam sample text as LED dot-matrix panels at varying strip heights (H) to eyeball legibility.

Pipeline: HarfBuzz shaping → FreeType 1-bit mono rasterization → PNG dot panels.

- corpus.py – representative corpus (base letters, vowel signs, conjuncts, worst-case stacks); its tallest cluster sets the shared vertical scale.
- ledviz.py – rendering core + a CLI that renders SAMPLE at each height in HEIGHTS → out/*.png. Edit `HEIGHTS` and `SAMPLE` at the top of the file to explore.
- server.py / index.html – a small web demo: edit the text, pick a font, drag a slider for H, and see the panel render live.

Run the CLI with `uv run ledviz.py`.

Run the web demo with `uv run python server.py`, then open http://127.0.0.1:5000.

Run the web demo in a container with `docker run -p 5000:5000 ghcr.io/santhoshtr/malayalam-led-simulator`, then open http://localhost:5000. GitHub Actions builds and publishes that image on every push to the default branch; build locally with `docker build -t malayalam-led .`.

To serve it under a sub-path behind a reverse proxy (e.g. `https://host/malayalam-led-server`), set `BASE_PATH=/malayalam-led-server` and have the proxy strip that prefix before forwarding (nginx: `location /malayalam-led-server/ { proxy_pass http://…:5000/; }` — note both trailing slashes). `BASE_PATH` only sets the page's `<base href>`; the app keeps serving its routes at the root.

Fonts tested: Manjari (traditional orthography, deep stacks), Noto Sans Malayalam.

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
(`FT_LOAD_TARGET_MONO`). One more piece, **HarfBuzz**, runs first: it decides
*which* glyphs to draw and where to stack them — essential for Malayalam, where
consonants combine into conjuncts and vowel signs reorder around the base
letter. So the full chain is: HarfBuzz works out the glyphs → FreeType rasterizes
each to a 1-bit grid → we paint that grid as coloured dots to look like LEDs.

The interesting part is what happens as H shrinks. With few rows to work with,
the 1-bit grid gets coarse: thin strokes touch and merge, the hole inside a loop
fills in solid, and two different letters can collapse to the same blob. Sliding
H up and down (in the web demo) shows the smallest height at which each letter
still survives.

### Exploring further with FreeType's own tools

In Linux based systems you can install freetype tools like ftview and ftgrid. In Debian or Ubuntu,the package name is `freetype-demos`. These tools are a great way to build intuition interactively

- `ftgrid 16 ./fonts/Manjari-Regular.ttf` — shows a single glyph sitting on the
  pixel grid at 16 px, so you can watch how the outline snaps to pixels as you
  change the size. This is exactly the middle/right panels above, live.
- `ftview 24 ./fonts/Manjari-Regular.ttf` — renders whole strings at a chosen
  pixel size; press keys to toggle between smooth (anti-aliased) and mono.
- `ftdump ./fonts/Manjari-Regular.ttf` — prints the font's internals as text
  useful for seeing what glyphs and tables a font contains.
