# /// script
# dependencies = ["fonttools"]
# ///
"""The badges of README.md, in the red of the wordmark: `uv run tools/media/badges.py`. A release changes the first one."""
import pathlib, subprocess
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

OUT = pathlib.Path(__file__).parents[2] / "media"
RED, INK, PAPER, SIZE, PAD = "#c6130e", "#1a1210", "#ffffff", 17, 11
FONT = TTFont(subprocess.check_output(["fc-match", "-f", "%{file}", "Nimbus Sans Narrow:bold:fontformat=CFF"], text=True))
GLYPHS, CMAP, K = FONT.getGlyphSet(), FONT.getBestCmap(), SIZE / FONT["head"].unitsPerEm


def text(s, x):
    pen = SVGPathPen(GLYPHS, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
    for c in s:
        g = GLYPHS[CMAP[ord(c)]]
        g.draw(TransformPen(pen, (K, 0, 0, -K, x, 21)))
        x += g.width * K
    return f'<path fill="{PAPER}" d="{pen.getCommands()}"/>', x


for name, left, right in [("version", "version", "2.0"), ("software", "software", "10.5281/zenodo.25563812"),
                          ("rattle", "built with Rattle", "3237c1496"), ("oracle", "compared with", "Chocolate Doom 3.1.1")]:
    a, x = text(left, PAD)
    w = x + PAD
    b, x = text(right, w + PAD)
    (OUT / f"badge-{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{x + PAD:.1f}" height="30" role="img"><title>{left}: {right}</title>'
        f'<rect width="{w:.1f}" height="30" fill="{INK}"/><rect x="{w:.1f}" width="{x + PAD - w:.1f}" height="30" fill="{RED}"/>'
        f'<rect x="1" y="1" width="{x + PAD - 2:.1f}" height="28" fill="none" stroke="{RED}" stroke-width="2"/>{a}{b}</svg>\n')
