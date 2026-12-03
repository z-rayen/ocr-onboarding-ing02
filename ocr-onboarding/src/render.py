"""Rendu d'une `Fiche` en image (A4 @ 200 dpi) + effets « scan » / « photo ».

L'arabe est rendu avec libraqm (mise en forme des lettres + sens RTL). Les
polices arabes utilisées ne contiennent pas les chiffres latins : chaque ligne
arabe est découpée en segments (arabe / latin) placés de droite à gauche, ce qui
reproduit l'affichage bidirectionnel d'un vrai document tunisien
(texte arabe + matricule fiscal et chiffres en caractères latins).
"""
from __future__ import annotations

import math
import random
import re
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from fiche_data import Fiche

FONTS = Path(__file__).resolve().parent.parent / "assets" / "fonts"
W, H = 1654, 2339            # A4 à 200 dpi
MARGIN = 110

_cache: dict = {}


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    key = (name, size)
    if key not in _cache:
        _cache[key] = ImageFont.truetype(str(FONTS / name), size,
                                         layout_engine=ImageFont.Layout.RAQM)
    return _cache[key]


# ---------------------------------------------------------------- texte bidi
_AR_RE = re.compile(r"[؀-ۿݐ-ݿﭐ-﷿ﹰ-﻿]")
_L = r"0-9A-Za-z@+\-./_()|—"
# segment latin (LTR) | ponctuation neutre rendue en police latine | texte arabe
_TOKEN = re.compile(rf"(?P<lat>[{_L}]+(?:[ ][{_L}]+)*)|(?P<neu>:)|(?P<ar>[^{_L}:]+)")


def _runs(text: str):
    """Découpe une ligne logique en segments (texte, police_latine), dans l'ordre logique.

    Les segments sont ensuite posés de droite à gauche : c'est l'algorithme bidi
    simplifié (paragraphe RTL, segments latins conservés en LTR)."""
    return [(m.group(), m.lastgroup != "ar") for m in _TOKEN.finditer(text)]


class Painter:
    def __init__(self, lang: str):
        self.lang = lang
        self.img = Image.new("RGB", (W, H), (255, 255, 255))
        self.d = ImageDraw.Draw(self.img)
        if lang == "ar":
            self.reg, self.bold = "NotoNaskhArabic-Regular.woff", "NotoNaskhArabic-Bold.woff"
            self.lat, self.lat_b = "LiberationSans-Regular.ttf", "LiberationSans-Bold.ttf"
        else:
            self.reg, self.bold = "LiberationSerif-Regular.ttf", "LiberationSerif-Bold.ttf"
            self.lat, self.lat_b = self.reg, self.bold

    # largeur d'un texte (gère les segments arabes/latins)
    def width(self, text: str, size: int, bold=False) -> float:
        if self.lang != "ar":
            return font(self.bold if bold else self.reg, size).getlength(text)
        w = 0.0
        for seg, latin in _runs(text):
            if latin:
                w += font(self.lat_b if bold else self.lat, size).getlength(seg)
            else:
                w += font(self.bold if bold else self.reg, size).getlength(seg, direction="rtl")
        return w

    def text(self, xy, text: str, size: int, bold=False, anchor="start", fill=(20, 20, 20)):
        """anchor = start (gauche en FR / droite en AR), end, center."""
        x, y = xy
        w = self.width(text, size, bold)
        if self.lang != "ar":
            x0 = {"start": x, "end": x - w, "center": x - w / 2}[anchor]
            self.d.text((x0, y), text, font=font(self.bold if bold else self.reg, size), fill=fill)
            return w
        # RTL : x désigne le bord droit pour anchor=start
        right = {"start": x, "end": x + w, "center": x + w / 2}[anchor]
        cur = right
        for seg, latin in _runs(text):
            if latin:
                f = font(self.lat_b if bold else self.lat, size)
                sw = f.getlength(seg)
                self.d.text((cur - sw, y + size * 0.12), seg, font=f, fill=fill)
            else:
                f = font(self.bold if bold else self.reg, size)
                sw = f.getlength(seg, direction="rtl")
                self.d.text((cur - sw, y - size * 0.18), seg, font=f, fill=fill, direction="rtl")
            cur -= sw
        return w


def render(fiche: Fiche, seed: int = 0) -> Image.Image:
    rng = random.Random(seed)
    p = Painter(fiche.lang)
    rtl = fiche.lang == "ar"
    start_x = W - MARGIN if rtl else MARGIN

    def sx(off):  # position horizontale relative au bord "début de ligne"
        return W - MARGIN - off if rtl else MARGIN + off

    # En-tête
    p.d.rectangle([MARGIN, 90, W - MARGIN, 96], fill=(25, 60, 120))
    p.text((W / 2, 120), fiche.header, 30, bold=True, anchor="center", fill=(25, 60, 120))
    p.text((W / 2, 230), fiche.title, 52, bold=True, anchor="center")
    p.text((start_x, 330), fiche.ref, 26, fill=(70, 70, 70))
    p.d.rectangle([MARGIN, 385, W - MARGIN, 388], fill=(25, 60, 120))

    size = 32
    line_h = int(size * 1.75)
    y = 450
    label_col = 520 if not rtl else 560

    if fiche.layout == "table":
        x0, x1 = MARGIN, W - MARGIN
        split = sx(label_col)
        for f in fiche.fields:
            h = line_h * len(f.lines) + 30
            p.d.rectangle([x0, y, x1, y + h], outline=(90, 90, 90), width=2)
            p.d.line([split, y, split, y + h], fill=(90, 90, 90), width=2)
            p.text((sx(25), y + 18), f.label, size, bold=True)
            for i, ln in enumerate(f.lines):
                p.text((sx(label_col + 25), y + 18 + i * line_h), ln, size)
            y += h
    else:  # inline « Libellé : valeur »
        for f in fiche.fields:
            first = f"{f.label} : {f.lines[0]}"
            p.text((sx(0), y), first, size)
            indent = p.width(f"{f.label} : ", size)
            for ln in f.lines[1:]:
                y += line_h
                p.text((sx(indent), y), ln, size)
            y += line_h + 22

    # Cachet fictif + signature
    cx = MARGIN + 260 if rtl else W - MARGIN - 260
    cy, r = min(y + 210, H - 380), 150
    stamp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(stamp)
    col = (30, 70, 200, 150)
    sd.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col, width=7)
    sd.ellipse([cx - r + 22, cy - r + 22, cx + r - 22, cy + r - 22], outline=col, width=3)
    fs = font("LiberationSans-Bold.ttf", 44)
    sd.text((cx, cy), "SPÉCIMEN", font=fs, fill=col, anchor="mm")
    stamp = stamp.rotate(rng.uniform(-18, 18), center=(cx, cy))
    p.img.paste(stamp, (0, 0), stamp)

    # Filigrane diagonal léger
    wm = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    wd = ImageDraw.Draw(wm)
    wd.text((W / 2, H / 2), "DOCUMENT FICTIF", font=font("LiberationSans-Bold.ttf", 150),
            fill=(150, 150, 150, 38), anchor="mm")
    wm = wm.rotate(35, center=(W / 2, H / 2))
    p.img.paste(wm, (0, 0), wm)

    p.d.rectangle([MARGIN, H - 170, W - MARGIN, H - 168], fill=(25, 60, 120))
    p.text((W / 2, H - 140), fiche.footer, 24, anchor="center", fill=(90, 90, 90))
    return p.img


# ------------------------------------------------------------- dégradations
def degrade(img: Image.Image, severity: int, seed: int = 0) -> Image.Image:
    """Simule une acquisition réelle.

    0 = image numérique propre · 1 = scan correct · 2 = photo smartphone
    3 = photo médiocre (faible résolution, flou, perspective, éclairage).
    """
    if severity == 0:
        return img.copy()
    rng = np.random.default_rng(seed)
    angle = rng.uniform(-1, 1) * [0, 1.0, 3.0, 5.0][severity]
    out = img.rotate(angle, resample=Image.BICUBIC, expand=False, fillcolor=(235, 235, 230))

    if severity >= 2:  # perspective légère (photo prise de biais)
        k = [0, 0, 25, 60][severity]
        src = [(0, 0), (W, 0), (W, H), (0, H)]
        dst = [(rng.uniform(0, k), rng.uniform(0, k)), (W - rng.uniform(0, k), rng.uniform(0, k)),
               (W - rng.uniform(0, k), H - rng.uniform(0, k)), (rng.uniform(0, k), H - rng.uniform(0, k))]
        coeffs = _perspective_coeffs(dst, src)
        out = out.transform((W, H), Image.PERSPECTIVE, coeffs, Image.BICUBIC, fillcolor=(200, 200, 195))

    arr = np.asarray(out).astype(np.float32)
    # éclairage non uniforme
    if severity >= 2:
        yy, xx = np.mgrid[0:H, 0:W]
        gx, gy = rng.uniform(-1, 1, 2)
        grad = 1 - [0, 0, 0.18, 0.35][severity] * (0.5 + 0.5 * (gx * xx / W + gy * yy / H))
        arr *= grad[..., None]
    # teinte papier + bruit
    arr = arr * np.array([0.98, 0.97, 0.93]) + rng.normal(0, [0, 5, 9, 14][severity], arr.shape)
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))

    out = out.filter(ImageFilter.GaussianBlur([0, 0.6, 1.1, 1.6][severity]))
    scale = [1, 1, 0.75, 0.5][severity]          # résolution effective
    if scale < 1:
        small = out.resize((int(W * scale), int(H * scale)), Image.BILINEAR)
        out = small
    import io
    buf = io.BytesIO()
    out.save(buf, "JPEG", quality=[95, 80, 60, 40][severity])
    buf.seek(0)
    return Image.open(buf).convert("RGB")


def _perspective_coeffs(src, dst):
    m = []
    for (x, y), (u, v) in zip(src, dst):
        m.append([x, y, 1, 0, 0, 0, -u * x, -u * y])
        m.append([0, 0, 0, x, y, 1, -v * x, -v * y])
    a = np.array(m, dtype=float)
    b = np.array(dst, dtype=float).reshape(8)
    return np.linalg.solve(a, b).tolist()
