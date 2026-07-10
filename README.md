# Malayalam LED strip height simulation

Render Malayalam sample text as LED dot-matrix panels at varying strip heights (H) to eyeball legibility.

Pipeline: HarfBuzz shaping → FreeType 1-bit mono rasterization → PNG dot panels.

- corpus.py – representative corpus (base letters, vowel signs, conjuncts, worst-case stacks); its tallest cluster sets the shared vertical scale.
- ledviz.py – renders SAMPLE at each height in HEIGHTS → out/*.png. Edit `HEIGHTS` and `SAMPLE` at the top of the file to explore.

Run with `uv run ledviz.py`.

Fonts tested: Manjari (traditional orthography, deep stacks), Noto Sans Malayalam.
