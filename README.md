# Malayalam LED strip height simulation

Render Malayalam sample text as LED dot-matrix panels at varying strip heights (H) to eyeball legibility.

Pipeline: HarfBuzz shaping → FreeType 1-bit mono rasterization → PNG dot panels.

- corpus.py – representative corpus (base letters, vowel signs, conjuncts, worst-case stacks); its tallest cluster sets the shared vertical scale.
- ledviz.py – rendering core + a CLI that renders SAMPLE at each height in HEIGHTS → out/*.png. Edit `HEIGHTS` and `SAMPLE` at the top of the file to explore.
- server.py / index.html – a small web demo: edit the text, pick a font, drag a slider for H, and see the panel render live.

Run the CLI with `uv run ledviz.py`.

Run the web demo with `uv run python server.py`, then open http://127.0.0.1:5000.

Fonts tested: Manjari (traditional orthography, deep stacks), Noto Sans Malayalam.
