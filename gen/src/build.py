"""Gera a arte do perfil (SVG com texto convertido em curvas, sem dependências externas)."""
import json
import math
import random
import sys
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "assets"
RED, DARK, BLACK, WHITE = "#e60012", "#8c000b", "#0b0b0b", "#ffffff"
W = 1200
STATS = json.loads((ROOT / "src" / "stats.json").read_text())


class Font:
    def __init__(self, name):
        self.f = TTFont(ROOT / "fonts" / name)
        self.glyphs = self.f.getGlyphSet()
        self.cmap = self.f.getBestCmap()
        self.upm = self.f["head"].unitsPerEm

    def path(self, ch):
        g = self.cmap.get(ord(ch), ".notdef")
        pen = SVGPathPen(self.glyphs)
        self.glyphs[g].draw(pen)
        return pen.getCommands(), self.glyphs[g].width

    def width(self, s, size, sp=0):
        return sum(self.path(c)[1] * size / self.upm + sp for c in s) - sp

    def text(self, s, x, y, size, fill, anchor="start", sp=0, extra=""):
        w = self.width(s, size, sp)
        x -= {"start": 0, "middle": w / 2, "end": w}[anchor]
        k, out = size / self.upm, []
        for c in s:
            d, adv = self.path(c)
            if d:
                out.append(f'<path transform="translate({x:.1f} {y}) scale({k:.4f} {-k:.4f})" d="{d}"/>')
            x += adv * k + sp
        return f'<g fill="{fill}" {extra}>{"".join(out)}</g>'


ANTON = Font("Anton-Regular.ttf")
SLAB = Font("AlfaSlabOne-Regular.ttf")
TYPE = Font("SpecialElite-Regular.ttf")
BLK = Font("ArchivoBlack-Regular.ttf")


def poly(pts, fill, extra=""):
    return f'<polygon points="{" ".join(f"{x:.0f},{y:.0f}" for x, y in pts)}" fill="{fill}" {extra}/>'


def star(cx, cy, r1, r2, n, fill, seed=1, extra=""):
    rnd = random.Random(seed)
    pts = []
    for i in range(n * 2):
        r = r1 * rnd.uniform(0.75, 1.15) if i % 2 == 0 else r2
        a = math.pi * i / n + rnd.uniform(-0.05, 0.05)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return poly(pts, fill, extra)


def halftone(x0, y0, x1, y1, fill, step=18, rmax=6.5, grow=(1, 1)):
    out, row, y = [], 0, y0
    while y <= y1:
        x = x0 + (step / 2 if row % 2 else 0)
        while x <= x1:
            tx, ty = (x - x0) / (x1 - x0), (y - y0) / (y1 - y0)
            tx = tx if grow[0] > 0 else 1 - tx
            ty = ty if grow[1] > 0 else 1 - ty
            r = rmax * max(0, (tx + ty) / 2 - 0.15)
            if r > 0.6:
                out.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r:.1f}"/>')
            x += step
        y += step * 0.86
        row += 1
    return f'<g fill="{fill}">{"".join(out)}</g>'


def ransom(word, cx, cy, size, seed, delay=0.0):
    """Letras recortadas de revista, cada uma no seu pedaço de papel."""
    rnd = random.Random(seed)
    styles = [(WHITE, BLACK), (BLACK, WHITE), (WHITE, RED), (BLACK, WHITE), (WHITE, BLACK)]
    fonts = [ANTON, SLAB, BLK, ANTON]
    tiles, x, last = [], 0, None
    for i, ch in enumerate(word):
        if ch == " ":
            x += size * 0.38
            continue
        font = rnd.choice(fonts)
        s = size * rnd.uniform(0.86, 1.1)
        bg, fg = rnd.choice([st for st in styles if st != last])
        last = (bg, fg)
        w = font.width(ch, s) + s * 0.22
        tiles.append((i, ch, font, s, bg, fg, x, w, rnd.uniform(-9, 9), rnd.uniform(-7, 7)))
        x += w + size * 0.025
    out, left = [], cx - x / 2
    for n, (i, ch, font, s, bg, fg, tx, w, rot, dy) in enumerate(tiles):
        h = s * 1.14
        mx, my = left + tx + w / 2, cy + dy
        j = lambda: rnd.uniform(-s * 0.05, s * 0.05)
        pts = [(-w / 2 + j(), -h / 2 + j()), (w / 2 + j(), -h / 2 + j()),
               (w / 2 + j(), h / 2 + j()), (-w / 2 + j(), h / 2 + j())]
        shadow = poly([(a + 7, b + 9) for a, b in pts], BLACK, 'opacity=".55"')
        letter = font.text(ch, 0, round(s * 0.40), s, fg, "middle")
        out.append(
            f'<g transform="translate({mx:.0f} {my:.0f}) rotate({rot:.1f})">'
            f'<g class="slam" style="animation-delay:{delay + n * 0.06:.2f}s">'
            f'{shadow}{poly(pts, bg)}{letter}</g></g>'
        )
    return "".join(out)


def raven(x, y, s, body=BLACK, mask=WHITE, eye=RED):
    """Emblema original: cabeça de corvo de perfil com máscara."""
    head = ("M-95 70 L-60 30 L-82 22 L-48 2 L-70 -18 L-34 -22 L-44 -52 L-8 -44 L0 -78 L20 -50 "
            "C62 -58 92 -34 100 -8 L178 26 L104 30 L150 42 L88 46 C76 66 62 76 46 84 L60 118 L18 92 "
            "L4 128 L-16 90 L-52 112 L-44 78 Z")
    m = "M-6 -26 L34 -40 L66 -30 L108 -34 L90 -6 L62 4 L46 -8 L30 6 L6 0 Z"
    e = "M36 -22 L72 -18 L52 -8 Z"
    return (f'<g transform="translate({x} {y}) scale({s})"><path d="{head}" fill="{body}" stroke="{WHITE}" '
            f'stroke-width="7" stroke-linejoin="miter"/><path d="{m}" fill="{mask}"/><path d="{e}" fill="{eye}"/></g>')


CSS = """
.slam{animation:slam .45s cubic-bezier(.2,1.6,.4,1) both}
@keyframes slam{from{opacity:0;transform:scale(2.4) rotate(20deg)}to{opacity:1;transform:none}}
.spin{transform-box:fill-box;transform-origin:center;animation:spin 24s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
.pulse{animation:pulse 1.6s steps(2,end) infinite}
@keyframes pulse{50%{transform:translate(4px,-3px)}}
.slide{animation:slide .5s ease-out both}
@keyframes slide{from{opacity:0;transform:translateX(-90px)}to{opacity:1;transform:none}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
"""


def save(name, h, body, label):
    OUT.mkdir(exist_ok=True)
    (OUT / name).write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}" '
        f'role="img" aria-label="{label}"><title>{label}</title><style>{CSS}</style>'
        f'<clipPath id="c"><rect width="{W}" height="{h}"/></clipPath><g clip-path="url(#c)">{body}</g></svg>'
    )


def banner():
    h = 480
    b = [f'<rect width="{W}" height="{h}" fill="{RED}"/>']
    b.append(f'<g class="spin" opacity=".55">{star(600, 240, 900, 40, 26, DARK, 4)}</g>')
    b.append(halftone(760, 0, 1200, 300, BLACK, grow=(1, -1)))
    b.append(halftone(0, 250, 420, 480, BLACK, grow=(-1, 1)))
    b.append(poly([(0, 0), (330, 0), (150, 62), (260, 70), (0, 190)], BLACK))
    b.append(poly([(0, 400), (380, 372), (340, 396), (760, 350), (720, 384), (1200, 300), (1200, 480), (0, 480)], BLACK))
    b.append(poly([(0, 388), (372, 362), (334, 385), (752, 339), (712, 372), (1200, 286), (1200, 296),
                   (722, 382), (760, 351), (341, 395), (379, 373), (0, 399)], WHITE))
    b.append(ransom("PHANTOM", 520, 135, 130, 7))
    b.append(ransom("DEV", 640, 292, 150, 12, 0.45))
    b.append(f'<g class="pulse">{raven(990, 250, 0.95)}</g>')
    b.append('<g class="slide" style="animation-delay:1s"><g transform="rotate(-6 210 420)">'
             + poly([(46, 398), (392, 386), (378, 448), (58, 456)], WHITE)
             + ANTON.text("CODINOME:", 72, 436, 30, BLACK)
             + ANTON.text("RAVEN", 222, 440, 52, RED) + "</g></g>")
    b.append(ANTON.text("PEDRO BUENO", 1160, 448, 40, WHITE, "end", 4))
    save("banner.svg", h, "".join(b), "Phantom Dev. Codinome Raven, Pedro Bueno")


def card():
    h = 660
    b = [f'<rect width="{W}" height="{h}" fill="{BLACK}"/>']
    b.append(halftone(0, 0, 520, 330, RED, grow=(-1, -1)))
    b.append(halftone(680, 330, 1200, 660, RED, grow=(1, 1)))
    b.append(poly([(150, 70), (1085, 42), (1120, 600), (105, 622)], RED, 'transform="rotate(2.2 600 330)"'))
    b.append(poly([(140, 72), (1064, 52), (1078, 590), (128, 602)], WHITE, 'transform="rotate(-1.2 600 330)"'))
    b.append(f'<g transform="rotate(-1.2 600 330)">')
    b.append(TYPE.text("AOS BUGS DE CORAÇÃO PODRE,", 200, 205, 40, BLACK))
    lines = ["vocês quebram o build de madrugada e se", "escondem onde ninguém pensa em olhar.",
             "Esta noite eu vou entrar no código de vocês", "e roubar cada um. Sem deixar rastro,",
             "só um commit limpo."]
    for i, t in enumerate(lines):
        b.append(f'<g class="slide" style="animation-delay:{0.3 + i * 0.18:.2f}s">'
                 + TYPE.text(t, 200, 272 + i * 52, 36, BLACK) + "</g>")
    b.append(poly([(640, 508), (1030, 492), (1018, 566), (652, 574)], BLACK))
    b.append(ANTON.text("RAVEN, PHANTOM DEV", 836, 547, 36, WHITE, "middle", 2))
    b.append("</g>")
    b.append(ransom("CALLING CARD", 600, 66, 66, 21))
    b.append(f'<g class="pulse">{raven(150, 545, 0.62, RED, WHITE, BLACK)}</g>')
    save("calling-card.svg", h, "".join(b),
         "Calling card: aos bugs de coração podre, esta noite eu vou roubar cada um. Raven, Phantom Dev")


def skew_bar(x, y, w, h, fill, extra=""):
    return poly([(x + 18, y), (x + w + 18, y - 6), (x + w - 4, y + h), (x, y + h + 5)], fill, extra)


def status():
    h = 560
    b = [f'<rect width="{W}" height="{h}" fill="{RED}"/>']
    b.append(halftone(620, 0, 1200, 560, DARK, 22, 9, grow=(1, 1)))
    b.append(poly([(0, 0), (610, 0), (505, 560), (0, 560)], BLACK))
    b.append(poly([(610, 0), (628, 0), (523, 560), (505, 560)], WHITE))
    b.append(ransom("SKILLS", 265, 66, 66, 5))
    skills = [("C++", "Golpe crítico"), ("LUA", "Ataque em cadeia"), ("PHP", "Resistência total"),
              ("PYTHON", "Invocação rápida"), ("JAVASCRIPT", "Dano em área"), ("TYPESCRIPT", "Escudo de tipos")]
    for i, (n, d) in enumerate(skills):
        y = 135 + i * 68
        on = i == 0
        b.append(f'<g class="slide" style="animation-delay:{i * 0.1:.1f}s">')
        b.append(skew_bar(40, y, 440, 50, WHITE if on else "#1d1d1d"))
        if on:
            b.append(skew_bar(30, y + 9, 16, 34, RED))
        b.append(ANTON.text(n, 76, y + 38, 34, BLACK if on else WHITE, sp=2))
        b.append(TYPE.text(d, 470, y + 33, 21, RED if on else "#ff6b75", "end"))
        b.append("</g>")
    b.append(ransom(str(STATS["year"]), 905, 70, 76, 9, 0.2))
    b.append(poly([(670, 135), (1160, 118), (1135, 325), (648, 340)], BLACK))
    b.append(ANTON.text(str(STATS["total"]), 905, 270, 140, WHITE, "middle", 3))
    b.append(ANTON.text("CONTRIBUIÇÕES", 902, 313, 30, RED, "middle", 6))
    rows = [("MAIOR COMBO", f'{STATS["streak"]} DIAS SEGUIDOS'),
            ("ALL-OUT ATTACK", f'{STATS["best"]} EM UM SÓ DIA'),
            ("DIAS EM MISSÃO", str(STATS["days"]))]
    for i, (k, v) in enumerate(rows):
        y = 368 + i * 58
        b.append(f'<g class="slide" style="animation-delay:{0.6 + i * 0.15:.2f}s">')
        b.append(skew_bar(650, y, 490, 44, WHITE))
        b.append(ANTON.text(k, 682, y + 32, 27, RED, sp=1))
        b.append(ANTON.text(v, 1122, y + 30, 27, BLACK, "end", 1))
        b.append("</g>")
    save("status.svg", h, "".join(b),
         f'Skills: C++, Lua, PHP, Python, JavaScript e TypeScript. {STATS["year"]}: {STATS["total"]} contribuições, '
         f'maior sequência de {STATS["streak"]} dias, recorde de {STATS["best"]} em um dia, {STATS["days"]} dias ativos')


def footer():
    h = 250
    b = [f'<rect width="{W}" height="{h}" fill="{BLACK}"/>']
    b.append(f'<g class="spin">{star(600, 125, 760, 190, 18, RED, 8)}</g>')
    b.append(star(600, 125, 430, 130, 16, BLACK, 3, 'transform="translate(600 125) scale(1 .42) translate(-600 -125)"'))
    b.append(ransom("TAKE YOUR HEART", 600, 100, 74, 33))
    b.append(skew_bar(340, 176, 500, 44, WHITE))
    b.append(ANTON.text("PERSONA  •  MAGIC  •  BRASIL", 600, 208, 26, BLACK, "middle", 3))
    save("footer.svg", h, "".join(b), "Take your heart. Persona, Magic, Brasil")


if __name__ == "__main__":
    status()  # as outras peças são fixas e ficam em assets/
    print("ok", file=sys.stderr)
