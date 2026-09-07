# -*- coding: utf-8 -*-
"""Render sample Malayalam text as LED dot-matrix panels at varying strip heights.

For each height H in HEIGHTS, the SAMPLE text is scaled so the corpus's tallest
stack fits in H rows (the realistic fixed-strip constraint), rasterized at 1-bit
mono, and drawn as a grid of round LEDs. Edit HEIGHTS / SAMPLE and re-run to
eyeball legibility. Output: out/*.png.
"""

import io
import re
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
import uharfbuzz as hb
import freetype
from corpus import corpus


def read_native_ppem(ft_face):
    """Return a pixel font's native ppem, or None for a normal outline font.

    Pixel fonts built by nupuram-pixel / manjari-pixel stamp their design size
    into the unique-ID name record (e.g. "ManjaPixel-14px;..."). Such fonts are
    only correct at that one size — every glyph outline is a grid of squares —
    so the simulator must render them there instead of scaling to fit.
    """
    for i in range(ft_face.sfnt_name_count):
        rec = ft_face.get_sfnt_name(i)
        if rec.name_id != 3:  # unique font identifier
            continue
        raw = bytes(rec.string)
        text = raw.decode("utf-16-be", "ignore") if rec.platform_id == 3 \
            else raw.decode("latin-1", "ignore")
        m = re.search(r"(\d+)px", text)
        if m:
            return int(m.group(1))
    return None

SAMPLE = "കേരളം ക ജ കു ല്ല ണ്ണു സ്ത്രീ"
HEIGHTS = (12, 16, 20, 24, 28, 30)


def unpack_mono(bmp):
    """Expand a FreeType 1-bit mono bitmap into a boolean pixel array.

    Mono bitmaps pack 8 pixels per byte and pad each row to `pitch` bytes, so we
    reshape by pitch, unpack every bit, then trim the padding back to `width`.
    """
    packed = np.frombuffer(bytes(bmp.buffer), dtype=np.uint8).reshape(bmp.rows, bmp.pitch)
    return np.unpackbits(packed, axis=1)[:, : bmp.width].astype(bool)


class Font:
    """A loaded font (HarfBuzz for shaping + metrics, FreeType for rasterizing).

    `threshold` is the grayscale on/off cut used in font2badge (font) mode —
    0.5 for solid fonts, ~0.25 for dotted ones like Nupuram Dots whose strokes
    never reach full coverage. `native_ppem` is set only for pixelshaper-built
    pixel fonts, read from the ppem stamp in the name table. `corpus_span` /
    `corpus_top` are the whole corpus's tallest-stack extent, used by the
    original uniform-scale mode.
    """

    def __init__(self, path, threshold=0.5):
        self.blob = hb.Blob.from_file_path(path)
        self.face = hb.Face(self.blob)
        self.font = hb.Font(self.face)
        self.upem = self.face.upem  # units per em (font's internal coordinate scale)
        self.ft = freetype.Face(path)
        self.native_ppem = read_native_ppem(self.ft)  # set only for pixel fonts
        self.threshold = threshold
        corpus_bottom, corpus_top = 1e9, -1e9
        for cluster in corpus:
            ink_bottom, ink_top = self.span_units(cluster)
            corpus_bottom = min(corpus_bottom, ink_bottom)
            corpus_top = max(corpus_top, ink_top)
        self.corpus_top = corpus_top
        self.corpus_span = corpus_top - corpus_bottom

    def span_units(self, text):
        """Vertical extent of the shaped cluster's ink, in font units.

        HarfBuzz y grows upward: `y_bearing` is the glyph top and `height` is
        negative (reaches downward), so the top edge is `y_offset + y_bearing`
        and the bottom edge is that plus `height`. Returns (bottom, top).
        """
        buffer = hb.Buffer()
        buffer.add_str(text)
        buffer.guess_segment_properties()
        hb.shape(self.font, buffer, {})
        ink_bottom, ink_top = 1e9, -1e9
        for glyph_info, glyph_pos in zip(buffer.glyph_infos, buffer.glyph_positions):
            extents = self.font.get_glyph_extents(glyph_info.codepoint)
            if extents.width == 0 and extents.height == 0:
                continue  # mark/space glyph with no ink
            top = glyph_pos.y_offset + extents.y_bearing
            ink_top = max(ink_top, top)
            ink_bottom = min(ink_bottom, top + extents.height)
        return ink_bottom, ink_top


def strip_bitmap(font, text, H, scaling="font"):
    """Rasterize `text` on an H-pixel strip. Three renderings:

      "font"   — font2badge: self-scale THIS message's ink to H rows, grayscale
                 raster + threshold (font.threshold). Pixel-for-pixel what you
                 push to the badge with an ordinary outline font; antialiased
                 curves near the cut flip between 1- and 2-px strokes.
      "pixel"  — pixelshaper: 1-bit mono at the font's stamped native ppem
                 (exact — a pixel font is squares on a grid), centred per
                 message. Outline fonts with no stamp fall back to the rounded
                 self-scale ppem.
      "corpus" — the original demo: every message shares one scale keyed to the
                 corpus's tallest stack, 1-bit mono, one baseline. Consistent
                 size across a set of words, so ordinary words render short.
    """
    ink_bottom, ink_top = font.span_units(text)
    span = ink_top - ink_bottom
    if span <= 0:  # whitespace/no ink shapes to nothing → blank strip
        return np.zeros((H, 1), bool)
    # Pixels-per-em; char size is 26.6 fixed point (1/64 px), hence the *64.
    if scaling == "corpus":
        ppem = H * font.upem / font.corpus_span
    elif scaling == "pixel":
        ppem = font.native_ppem or max(1, round(H * font.upem / span))
    else:
        ppem = H * font.upem / span
    mono = scaling in ("corpus", "pixel")

    font.ft.set_char_size(int(round(ppem * 64)))
    hb_font = hb.Font(font.face)
    hb_font.scale = (int(round(ppem * 64)),) * 2
    buffer = hb.Buffer()
    buffer.add_str(text)
    buffer.guess_segment_properties()
    hb.shape(hb_font, buffer, {})
    if not buffer.glyph_infos:
        return np.zeros((H, 1), bool)

    scale = ppem / font.upem
    total_advance = sum(p.x_advance for p in buffer.glyph_positions) / 64
    canvas_width = int(total_advance) + int(ppem) + 8
    panel = np.zeros((H, canvas_width), np.uint8)
    if scaling == "corpus":
        top_px = font.corpus_top * scale  # one baseline shared across messages
    else:
        # Centre this message's own ink band; when self-scaling span_px ≈ H so
        # it simply fills the strip (matches font2badge's top_px computation).
        span_px = round(span * scale)
        top_px = ink_top * scale + max(0, (H - span_px) // 2)
    load_flags = freetype.FT_LOAD_RENDER
    if mono:
        load_flags |= freetype.FT_LOAD_TARGET_MONO
    if scaling == "corpus":
        load_flags |= freetype.FT_LOAD_NO_HINTING  # as the original rendered
    pen_x = 2.0
    for glyph_info, glyph_pos in zip(buffer.glyph_infos, buffer.glyph_positions):
        font.ft.load_glyph(glyph_info.codepoint, load_flags)
        bitmap = font.ft.glyph.bitmap
        if bitmap.width and bitmap.rows:
            if mono:
                glyph = unpack_mono(bitmap).astype(np.uint8) * 255
            else:
                glyph = np.frombuffer(bytes(bitmap.buffer), np.uint8).reshape(
                    bitmap.rows, bitmap.pitch
                )[:, : bitmap.width]
            x = int(round(pen_x + glyph_pos.x_offset / 64 + font.ft.glyph.bitmap_left))
            y = int(round(top_px - (glyph_pos.y_offset / 64 + font.ft.glyph.bitmap_top)))
            # Blit with clipping: clamp the destination window to the panel,
            # then shift the source slice by the same amount we clamped.
            row_start, col_start = max(y, 0), max(x, 0)
            row_end = min(y + glyph.shape[0], H)
            col_end = min(x + glyph.shape[1], canvas_width)
            if row_end > row_start and col_end > col_start:
                dst = panel[row_start:row_end, col_start:col_end]
                np.maximum(
                    dst,
                    glyph[row_start - y : row_end - y, col_start - x : col_end - x],
                    out=dst,
                )
        pen_x += glyph_pos.x_advance / 64

    if mono:
        bits = panel > 0
    else:
        bits = panel >= max(int(panel.max() * font.threshold), 1)
    inked_cols = np.where(bits.any(axis=0))[0]
    if not len(inked_cols):
        return np.zeros((H, 1), bool)
    lo = max(inked_cols.min() - 1, 0)
    hi = min(inked_cols.max() + 2, bits.shape[1])
    return bits[:, lo:hi]


def _blit_leds(draw, bitmap, ox, oy, dot, gap):
    """Paint one boolean bitmap as a grid of round LEDs, top-left corner at (ox, oy)."""
    cell = dot + gap
    for row in range(bitmap.shape[0]):
        for col in range(bitmap.shape[1]):
            cx = ox + col * cell
            cy = oy + row * cell
            color = (255, 60, 40) if bitmap[row, col] else (30, 30, 36)
            draw.ellipse([cx, cy, cx + dot, cy + dot], fill=color)


def draw_led(bitmaps_with_labels, out, dot=14, gap=4, margin=30, label_h=34):
    """Draw each labelled bitmap as a grid of round LEDs and save to `out`."""
    cell = dot + gap
    max_cols = max(bitmap.shape[1] for bitmap, _ in bitmaps_with_labels)
    width = margin * 2 + max_cols * cell
    total_height = margin
    for bitmap, _ in bitmaps_with_labels:
        total_height += label_h + bitmap.shape[0] * cell + 24
    image = Image.new("RGB", (width, total_height), (12, 12, 16))
    draw = ImageDraw.Draw(image)
    y = margin
    for bitmap, label in bitmaps_with_labels:
        draw.text((margin, y), label, fill=(180, 180, 190))
        y += label_h
        _blit_leds(draw, bitmap, margin, y, dot, gap)
        y += bitmap.shape[0] * cell + 24
    image.save(out)


def panel_png(font, text, H, dot=10, gap=3, margin=12, scaling="font"):
    """Render a single LED panel for (font, text, H) and return PNG bytes."""
    bitmap = strip_bitmap(font, text, H, scaling)
    cell = dot + gap
    width = margin * 2 + bitmap.shape[1] * cell
    height = margin * 2 + bitmap.shape[0] * cell
    image = Image.new("RGB", (width, height), (12, 12, 16))
    _blit_leds(ImageDraw.Draw(image), bitmap, margin, margin, dot, gap)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Render the sample at several strip heights as stacked LED "
        "panels, one image per font. Output: out/*.png."
    )
    parser.add_argument(
        "--scaling",
        choices=("font", "pixel", "corpus"),
        default="font",
        help="rendering mode (default: font — font2badge self-scaled). 'pixel' "
        "needs a pixel font (see --font); 'corpus' is the original uniform-scale "
        "mode.",
    )
    parser.add_argument(
        "--font",
        metavar="PATH",
        help="render only this font file instead of the default Manjari + Noto "
        "outline pair (e.g. ./fonts/ManjariPixel.ttf for pixel mode).",
    )
    parser.add_argument(
        "--text",
        default=SAMPLE,
        help="text to render (default: the built-in sample).",
    )
    args = parser.parse_args()

    if args.font:
        stem = Path(args.font).stem
        fonts = [(args.font, stem, f"out/led_heights_{stem.lower()}.png")]
    else:
        fonts = [
            ("./fonts/Manjari-Regular.ttf", "Manjari", "out/led_heights_manjari.png"),
            ("./fonts/NotoSansMalayalam-Regular.ttf", "Noto Sans Malayalam", "out/led_heights_noto.png"),
        ]

    Path("out").mkdir(exist_ok=True)
    for path, name, out in fonts:
        font = Font(path)
        panels = [
            (strip_bitmap(font, args.text, H, args.scaling), f"{name}  |  H = {H} LEDs")
            for H in HEIGHTS
        ]
        draw_led(panels, out, dot=10, gap=3)
    print("done")
