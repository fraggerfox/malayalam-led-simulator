# -*- coding: utf-8 -*-
"""Minimal Flask backend for the LED-strip demo.

Serves the single-page frontend and one endpoint that renders a panel PNG for a
(font, height, text) request. Both fonts are loaded once at startup.
"""

import threading
from pathlib import Path
from flask import Flask, request, abort, Response, send_file
from ledviz import Font, panel_png

BASE = Path(__file__).parent
FONTS = {
    "manjari": "./fonts/Manjari-Regular.ttf",
    "noto": "./fonts/NotoSansMalayalam-Regular.ttf",
}
H_MIN, H_MAX = 8, 40  # must match the slider range in index.html

app = Flask(__name__)

# Preload both fonts (each precomputes the corpus span). A FreeType face is
# stateful and mutated per render (set_char_size / load_glyph), so serialize
# renders with a lock — Flask's dev server handles requests on threads.
_fonts = {name: Font(path) for name, path in FONTS.items()}
_render_lock = threading.Lock()


@app.get("/")
def index():
    return send_file(BASE / "index.html")


@app.get("/render")
def render():
    name = request.args.get("font", "manjari")
    if name not in _fonts:
        abort(404, "unknown font")
    try:
        H = int(request.args.get("h", 20))
    except ValueError:
        abort(400, "h must be an integer")
    H = max(H_MIN, min(H_MAX, H))
    text = request.args.get("text", "")
    with _render_lock:
        png = panel_png(_fonts[name], text, H)
    return Response(png, mimetype="image/png")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
