# -*- coding: utf-8 -*-
"""Minimal Flask backend for the LED-strip demo.

Serves the single-page frontend and one endpoint that renders a panel PNG for a
(font, height, text) request. All fonts are loaded once at startup.
"""

import os
import threading
from pathlib import Path
import markdown
from flask import Flask, request, abort, Response, send_from_directory
from ledviz import Font, panel_png

BASE = Path(__file__).parent
# (path, grayscale threshold for font2badge mode). Dotted fonts need a lower
# cut or their dots fall below it; pixel fonts render 1-bit so it is unused.
FONTS = {
    "manjari": ("./fonts/Manjari-Regular.ttf", 0.5),
    "manjari-thin": ("./fonts/Manjari-Thin.ttf", 0.5),
    "noto": ("./fonts/NotoSansMalayalam-Regular.ttf", 0.5),
    "manjaripixel": ("./fonts/ManjariPixel.ttf", 0.5),
    "notosansmalayalampixel": ("./fonts/NotoSansMalayalamPixel.ttf", 0.5),
}
H_MIN, H_MAX = 8, 40  # must match the slider range in index.html

# To serve under a sub-path (e.g. behind a reverse proxy at /malayalam-led-server)
# set BASE_PATH. It is injected as the page's <base href>, so the browser sends
# every request with that prefix; the proxy is expected to STRIP the prefix, so
# this app keeps serving its routes at the root. Empty = served at the root.
_prefix = os.environ.get("BASE_PATH", "").strip().strip("/")
BASE_HREF = f"/{_prefix}/" if _prefix else "/"

app = Flask(__name__)

# Preload every font once. A FreeType face is stateful and mutated per render
# (set_char_size / load_glyph), so serialize renders with a lock — Flask's dev
# server handles requests on threads.
_fonts = {name: Font(path, threshold) for name, (path, threshold) in FONTS.items()}
_render_lock = threading.Lock()


@app.get("/")
def index():
    # Inject <base href> so the page's relative URLs resolve under BASE_HREF.
    html = (BASE / "index.html").read_text(encoding="utf-8")
    html = html.replace("<head>", f'<head>\n    <base href="{BASE_HREF}" />', 1)
    return Response(html, mimetype="text/html")


@app.get("/explainer")
def explainer():
    # Render the "How it works" section of the README so the page and the README
    # stay in sync from a single source.
    readme = (BASE / "README.md").read_text(encoding="utf-8")
    start = readme.find("## How it works")
    section = readme[start:] if start != -1 else ""
    # "tables" so the Rendering-modes table renders; base Markdown drops it.
    html = markdown.markdown(section, extensions=["tables"])
    return Response(html, mimetype="text/html")


@app.get("/docs/<path:filename>")
def docs(filename):
    # Serves images referenced by the README section (e.g. the illustration).
    return send_from_directory(BASE / "docs", filename)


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
    scaling = request.args.get("scaling", "font")
    if scaling not in ("pixel", "font", "corpus"):
        abort(400, "scaling must be font, pixel or corpus")
    with _render_lock:
        png = panel_png(_fonts[name], text, H, scaling=scaling)
    return Response(png, mimetype="image/png")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
