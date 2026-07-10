# -*- coding: utf-8 -*-
"""Render sample Malayalam text as LED dot-matrix panels at varying strip heights.

For each height H in HEIGHTS, the SAMPLE text is scaled so the corpus's tallest
stack fits in H rows (the realistic fixed-strip constraint), rasterized at 1-bit
mono, and drawn as a grid of round LEDs. Edit HEIGHTS / SAMPLE and re-run to
eyeball legibility. Output: out/*.png.
"""

import io
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
import uharfbuzz as hb
import freetype
from corpus import corpus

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

    On load it measures the whole corpus's vertical ink span so every panel can
    share one scale, keyed to the tallest cluster.
    """

    def __init__(self, path):
        self.blob = hb.Blob.from_file_path(path)
        self.face = hb.Face(self.blob)
        self.font = hb.Font(self.face)
        self.upem = self.face.upem  # units per em (font's internal coordinate scale)
        self.ft = freetype.Face(path)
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


def strip_bitmap(font, text, H):
    """Rasterize `text` on an H-pixel strip, scaled by the full corpus span."""
    # Pixels-per-em so the corpus span maps to H pixels; char size is 26.6
    # fixed point (1/64 px), hence the *64.
    ppem = H * font.upem / font.corpus_span
    font.ft.set_char_size(int(round(ppem * 64)))
    hb_font = hb.Font(font.face)
    hb_font.scale = (int(ppem * 64),) * 2
    buffer = hb.Buffer()
    buffer.add_str(text)
    buffer.guess_segment_properties()
    hb.shape(hb_font, buffer, {})
    if not buffer.glyph_infos:  # empty input shapes to nothing → blank strip
        return np.zeros((H, 1), bool)

    canvas_width = int(H * len(text) * 0.9) + 40
    panel = np.zeros((H, canvas_width), bool)
    baseline_top_px = font.corpus_top * (ppem / font.upem)
    pen_x = 2.0
    load_flags = (
        freetype.FT_LOAD_RENDER
        | freetype.FT_LOAD_TARGET_MONO
        | freetype.FT_LOAD_NO_HINTING
    )
    for glyph_info, glyph_pos in zip(buffer.glyph_infos, buffer.glyph_positions):
        font.ft.load_glyph(glyph_info.codepoint, load_flags)
        bitmap = font.ft.glyph.bitmap
        if bitmap.width and bitmap.rows:
            glyph_bits = unpack_mono(bitmap)
            x = int(round(pen_x + glyph_pos.x_offset / 64 + font.ft.glyph.bitmap_left))
            y = int(round(baseline_top_px - (glyph_pos.y_offset / 64 + font.ft.glyph.bitmap_top)))
            # Blit with clipping: clamp the destination window to the panel,
            # then shift the source slice by the same amount we clamped.
            row_start, col_start = max(y, 0), max(x, 0)
            row_end = min(y + glyph_bits.shape[0], H)
            col_end = min(x + glyph_bits.shape[1], canvas_width)
            if row_end > row_start and col_end > col_start:
                panel[row_start:row_end, col_start:col_end] |= glyph_bits[
                    row_start - y : row_end - y, col_start - x : col_end - x
                ]
        pen_x += glyph_pos.x_advance / 64
    inked_cols = np.where(panel.any(axis=0))[0]
    return panel[:, : inked_cols.max() + 3] if len(inked_cols) else panel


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


def panel_png(font, text, H, dot=10, gap=3, margin=12):
    """Render a single LED panel for (font, text, H) and return PNG bytes."""
    bitmap = strip_bitmap(font, text, H)
    cell = dot + gap
    width = margin * 2 + bitmap.shape[1] * cell
    height = margin * 2 + bitmap.shape[0] * cell
    image = Image.new("RGB", (width, height), (12, 12, 16))
    _blit_leds(ImageDraw.Draw(image), bitmap, margin, margin, dot, gap)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


if __name__ == "__main__":
    Path("out").mkdir(exist_ok=True)
    for path, name, out in [
        ("./fonts/Manjari-Regular.ttf", "Manjari", "out/led_heights_manjari.png"),
        ("./fonts/NotoSansMalayalam-Regular.ttf", "Noto Sans Malayalam", "out/led_heights_noto.png"),
    ]:
        font = Font(path)
        panels = [
            (strip_bitmap(font, SAMPLE, H), f"{name}  |  H = {H} LEDs") for H in HEIGHTS
        ]
        draw_led(panels, out, dot=10, gap=3)
    print("done")
