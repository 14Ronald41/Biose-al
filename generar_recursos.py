"""
generar_recursos.py
Genera las imágenes de Recursos/img (logo, ADN, banner, fondos y tarjetas).
Ejecutar una vez:  python generar_recursos.py
"""
import math
import os
import random

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "Recursos", "img")
os.makedirs(OUT, exist_ok=True)
S = 3   # supersampling


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def degradado(w, h, c1, c2, modo="v"):
    c1, c2 = np.array(hexrgb(c1), float), np.array(hexrgb(c2), float)
    if modo == "v":
        t = np.linspace(0, 1, h)[:, None, None] * np.ones((1, w, 1))
    elif modo == "h":
        t = np.linspace(0, 1, w)[None, :, None] * np.ones((h, 1, 1))
    else:
        t = (np.linspace(0, 1, w)[None, :] + np.linspace(0, 1, h)[:, None])[..., None] / 2
    return Image.fromarray((c1 + (c2 - c1) * t).astype(np.uint8), "RGB")


def pegar_degradado(mascara, c1, c2, modo="v"):
    g = degradado(mascara.width, mascara.height, c1, c2, modo).convert("RGBA")
    g.putalpha(mascara)
    return g


def glow(img, radio, intensidad=1.0):
    b = img.filter(ImageFilter.GaussianBlur(radio))
    if intensidad != 1.0:
        a = b.split()[3].point(lambda v: min(255, int(v * intensidad)))
        b.putalpha(a)
    return Image.alpha_composite(b, img)


# ------------------------------------------------------------------ logo
def escudo(size, c1, c2, huella, brillo=False):
    W = size * S
    m = Image.new("L", (W, W), 0)
    d = ImageDraw.Draw(m)
    pts = [(.5, .03), (.88, .15), (.9, .50), (.74, .76), (.5, .96), (.26, .76), (.1, .50), (.12, .15), (.5, .03)]
    pts = [(x * W, y * W) for x, y in pts]
    d.line(pts, fill=255, width=int(W * .06), joint="curve")
    borde = pegar_degradado(m, c1, c2, "d")
    capa = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    capa = Image.alpha_composite(capa, borde)
    # huella: arcos concéntricos
    mh = Image.new("L", (W, W), 0)
    dh = ImageDraw.Draw(mh)
    cx, cy = W * .5, W * .46
    rng = random.Random(4)
    for i, r in enumerate(np.linspace(.07, .30, 7)):
        ext = rng.randint(14, 40)
        a0, a1 = 195 + ext, 345 - ext
        bb = [cx - r * W, cy - r * W * 1.05, cx + r * W, cy + r * W * 1.05]
        dh.arc(bb, a0, a1, fill=255, width=int(W * .026))
        if i % 2 == 0 and i > 0:
            dh.arc(bb, 20 + ext, 160 - ext, fill=255, width=int(W * .026))
    dh.line([(cx, cy + W * .06), (cx, cy + W * .30)], fill=255, width=int(W * .026))
    dh.arc([cx - .045 * W, cy - .045 * W, cx + .045 * W, cy + .045 * W], 180, 360, fill=255, width=int(W * .026))
    capa = Image.alpha_composite(capa, pegar_degradado(mh, huella[0], huella[1], "v"))
    if brillo:
        capa = glow(capa, W * .02, 1.4)
    return capa.resize((size, size), Image.LANCZOS)


# ------------------------------------------------------------------ ADN
def adn(w=380, h=1000):
    W, H = w * S, h * S
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    per, A, cx = H / 2.6, W * .36, W * .5
    ys = np.arange(0, H, 3)

    def col(y, fase):
        t = y / H
        c1, c2 = np.array(hexrgb("#38BDF8")), np.array(hexrgb("#8B5CF6"))
        return tuple(int(v) for v in (c1 + (c2 - c1) * t)) + (235,)

    for y in ys[::14]:
        x1 = cx + A * math.sin(2 * math.pi * y / per)
        x2 = cx - A * math.sin(2 * math.pi * y / per)
        d.line([(x1, y), (x2, y)], fill=col(y, 0)[:3] + (110,), width=int(W * .018))
        for x in (x1, x2):
            d.ellipse([x - W * .02, y - W * .02, x + W * .02, y + W * .02], fill=col(y, 0)[:3] + (200,))
    for sgn, fase in ((1, 0), (-1, 0)):
        pts = [(cx + sgn * A * math.sin(2 * math.pi * y / per), y) for y in ys]
        for i in range(len(pts) - 1):
            prof = (math.cos(2 * math.pi * ys[i] / per) * sgn + 1) / 2
            ancho = int(W * (.03 + .035 * prof))
            d.line([pts[i], pts[i + 1]], fill=col(ys[i], 0), width=ancho)
    img = glow(img, W * .012, 1.2)
    return img.resize((w, h), Image.LANCZOS)


# ------------------------------------------------------------------ hexágonos
def hexagonos(img, color, alpha, paso=70, seed=1):
    W, H = img.size
    capa = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    rng = random.Random(seed)
    r = paso / 2
    for j in range(-1, int(H / (r * 1.5)) + 2):
        for i in range(-1, int(W / (r * 1.74)) + 2):
            if rng.random() > .22:
                continue
            x = i * r * 1.74 + (r * .87 if j % 2 else 0)
            y = j * r * 1.5
            pts = [(x + r * math.cos(math.radians(60 * k + 30)), y + r * math.sin(math.radians(60 * k + 30))) for k in range(6)]
            d.polygon(pts, outline=hexrgb(color) + (alpha,))
    return Image.alpha_composite(img.convert("RGBA"), capa)


# ------------------------------------------------------------------ banner
def tubos(img, x0, h):
    d = ImageDraw.Draw(img)
    colores = ["#38BDF8", "#8B5CF6", "#22D3EE", "#C026D3", "#38BDF8"]
    for i, c in enumerate(colores):
        x = x0 + i * 62
        alto = h * (.52 + .08 * (i % 3))
        y0 = h - alto - 18
        d.rounded_rectangle([x, y0, x + 40, h - 18], 14, fill=(255, 255, 255, 40), outline=(210, 235, 255, 200), width=2)
        nivel = y0 + alto * (.35 + .1 * (i % 2))
        d.rounded_rectangle([x + 3, nivel, x + 37, h - 21], 12, fill=hexrgb(c) + (210,))
    # matraz
    fx = x0 + 340
    d.polygon([(fx + 22, h * .28), (fx + 52, h * .28), (fx + 52, h * .50), (fx + 86, h - 22), (fx - 12, h - 22), (fx + 22, h * .50)],
              fill=(255, 255, 255, 40), outline=(210, 235, 255, 210))
    d.polygon([(fx + 8, h * .76), (fx + 66, h * .76), (fx + 86, h - 25), (fx - 12, h - 25)], fill=hexrgb("#8B5CF6") + (220,))


def banner(w=1600, h=260, claro=True):
    img = degradado(w, h, "#021B44", "#0B6FA4", "h").convert("RGBA")
    img = hexagonos(img, "#7FD8FF", 90, 90, 3)
    capa = Image.new("RGBA", img.size, (0, 0, 0, 0))
    tubos(capa, int(w * .56), h)
    capa = glow(capa, 8, 1.3)
    img = Image.alpha_composite(img, capa)
    sombra = degradado(w, h, "#010B22", "#010B22", "h").convert("RGBA")
    a = np.tile(np.linspace(230, 0, w)[None, :], (h, 1)).astype(np.uint8)
    sombra.putalpha(Image.fromarray(a))
    img = Image.alpha_composite(img, sombra)
    return img.convert("RGB")


# ------------------------------------------------------------------ fondos
def fondo(claro, w=1600, h=900):
    if claro:
        img = degradado(w, h, "#F4F9FF", "#DCEBFA", "d").convert("RGBA")
        hx, col = "#8CC8F0", 60
    else:
        img = degradado(w, h, "#030A1C", "#071B3F", "d").convert("RGBA")
        hx, col = "#1E7FD0", 70
    img = hexagonos(img, hx, col, 110, 7)
    blobs = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(blobs)
    for cx, cy, r, c, a in [(.9, .1, 260, "#8B5CF6", 70), (.1, .95, 300, "#22D3EE", 70), (.55, .5, 340, "#38BDF8", 30)]:
        d.ellipse([cx * w - r, cy * h - r, cx * w + r, cy * h + r], fill=hexrgb(c) + (a,))
    blobs = blobs.filter(ImageFilter.GaussianBlur(120))
    return Image.alpha_composite(img, blobs).convert("RGB")


# ------------------------------------------------------------------ tarjetas
def tarjeta(tipo, w=640, h=250):
    base = {"huella": ("#021B44", "#0B5C9B"), "voz": ("#1B0A44", "#4B1FA8"), "seg": ("#021B44", "#0A6A9C")}[tipo]
    img = degradado(w, h, *base, "d").convert("RGBA")
    img = hexagonos(img, "#9AD8FF", 70, 60, 5)
    cap = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(cap)
    cx, cy = w / 2, h / 2
    if tipo == "huella":
        for r in range(14, 112, 9):
            d.arc([cx - r * .85, cy - r, cx + r * .85, cy + r], 200, 340 - (r % 5) * 4, fill=(90, 210, 255, 255), width=4)
            d.arc([cx - r * .85, cy - r, cx + r * .85, cy + r], 20, 160 + (r % 4) * 3, fill=(90, 210, 255, 190), width=3)
    elif tipo == "voz":
        rng = random.Random(8)
        for i in range(60):
            x = 30 + i * (w - 60) / 59
            amp = (math.sin(i / 59 * math.pi) ** .8) * (20 + rng.random() * 85)
            d.rounded_rectangle([x - 3, cy - amp, x + 3, cy + amp], 3, fill=(190, 110, 255, 255))
    else:
        for i in range(12):
            y = 20 + i * 18
            d.line([(0, y), (cx - 70 + (i % 3) * 14, y), (cx - 40, y + 24)], fill=(60, 200, 255, 150), width=2)
            d.line([(w, y + 9), (cx + 70 - (i % 3) * 14, y + 9), (cx + 40, y + 30)], fill=(60, 200, 255, 150), width=2)
        d.rounded_rectangle([cx - 42, cy - 8, cx + 42, cy + 62], 10, fill=(40, 150, 235, 255), outline=(190, 240, 255, 255), width=3)
        d.arc([cx - 28, cy - 62, cx + 28, cy + 6], 180, 360, fill=(190, 240, 255, 255), width=8)
        d.ellipse([cx - 7, cy + 14, cx + 7, cy + 28], fill=(2, 20, 60, 255))
    cap = glow(cap, 5, 1.2)
    return Image.alpha_composite(img, cap).convert("RGB")


def main():
    escudo(512, "#0A2A6B", "#12B5D6", ("#0F4C9A", "#17B8D8")).save(os.path.join(OUT, "logo_claro.png"))
    escudo(512, "#22D3EE", "#8B5CF6", ("#B8F4FF", "#22D3EE"), brillo=True).save(os.path.join(OUT, "logo_oscuro.png"))
    escudo(64, "#0A2A6B", "#12B5D6", ("#0F4C9A", "#17B8D8")).save(os.path.join(OUT, "favicon.png"))
    adn().save(os.path.join(OUT, "adn.png"))
    banner().save(os.path.join(OUT, "banner.jpg"), quality=88)
    fondo(True).save(os.path.join(OUT, "fondo_claro.jpg"), quality=85)
    fondo(False).save(os.path.join(OUT, "fondo_oscuro.jpg"), quality=85)
    for t, n in (("huella", "card_huella"), ("voz", "card_voz"), ("seg", "card_seguridad")):
        tarjeta(t).save(os.path.join(OUT, n + ".jpg"), quality=88)
    print("Recursos generados en", OUT)


if __name__ == "__main__":
    main()
