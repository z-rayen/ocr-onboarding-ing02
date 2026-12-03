"""Couche OCR (Tesseract 5, moteur LSTM) : détection de langue + lignes avec boîtes et confiances."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

import cv2
import numpy as np
import pytesseract

AR_CHARS = re.compile(r"[؀-ۿ]")
LAT_CHARS = re.compile(r"[A-Za-zÀ-ÿ]")
BIDI_MARKS = re.compile("[‎‏‪-‮⁦-⁩؜]")


@dataclass
class Word:
    text: str
    conf: float
    box: tuple  # x, y, w, h


@dataclass
class Line:
    words: list[Word] = field(default_factory=list)

    @property
    def text(self):
        return " ".join(w.text for w in self.words)

    @property
    def box(self):
        xs = [w.box[0] for w in self.words]; ys = [w.box[1] for w in self.words]
        xe = [w.box[0] + w.box[2] for w in self.words]; ye = [w.box[1] + w.box[3] for w in self.words]
        return min(xs), min(ys), max(xe) - min(xs), max(ye) - min(ys)


def detect_language(gray: np.ndarray) -> tuple[str, float]:
    """Passe rapide sur l'image réduite avec les deux modèles ; on compare la part
    de caractères arabes et latins reconnus."""
    small = cv2.resize(gray, None, fx=0.6, fy=0.6, interpolation=cv2.INTER_AREA)
    txt = pytesseract.image_to_string(small, lang="ara+fra", config="--psm 4")
    n_ar, n_lat = len(AR_CHARS.findall(txt)), len(LAT_CHARS.findall(txt))
    ratio = n_ar / max(1, n_ar + n_lat)
    return ("ar" if ratio > 0.35 else "fr"), ratio


def ocr_lines(gray: np.ndarray, lang: str, psm: int = 4) -> list[Line]:
    data = pytesseract.image_to_data(gray, lang=lang, config=f"--psm {psm}",
                                     output_type=pytesseract.Output.DICT)
    lines: dict = {}
    for i, txt in enumerate(data["text"]):
        txt = BIDI_MARKS.sub("", txt or "").strip()   # marques LRM/RLM insérées par Tesseract
        if not txt or float(data["conf"][i]) < 0:
            continue
        key = (data["block_num"][i], data["par_num"][i], data["line_num"][i])
        lines.setdefault(key, Line()).words.append(
            Word(txt, float(data["conf"][i]),
                 (data["left"][i], data["top"][i], data["width"][i], data["height"][i])))
    out = list(lines.values())
    out.sort(key=lambda l: (l.box[1], l.box[0]))  # ordre de lecture vertical
    return out


_DIGITS = re.compile(r"\d[\d/\-.]*")


def fix_digits_with_latin_model(gray: np.ndarray, line: Line, pad: int = 6) -> int:
    """Documents arabes : le modèle `ara` lit parfois mal les nombres en chiffres latins
    (ex. « 4000 » -> « 0 » avec une confiance de 95 %). On relit la ligne avec le modèle
    `eng` et, pour chaque mot contenant des chiffres, on prend la lecture `eng` du mot
    qui le recouvre horizontalement si elle est plus complète. Retourne le nb de corrections."""
    if not any(_DIGITS.search(w.text) for w in line.words):
        return 0
    x, y, w, h = line.box
    x0, y0 = max(0, x - pad), max(0, y - pad)
    crop = gray[y0: y + h + pad, x0: x + w + pad]
    d = pytesseract.image_to_data(crop, lang="eng", config="--psm 7",
                                  output_type=pytesseract.Output.DICT)
    eng = []
    for i, t in enumerate(d["text"]):
        m = _DIGITS.fullmatch((t or "").strip().strip(",.:;"))
        if m:
            eng.append((m.group(), d["left"][i] + x0, d["width"][i], float(d["conf"][i])))
    others = [w for w in line.words if not _DIGITS.search(w.text)]
    n = 0
    for wd in line.words:
        m = _DIGITS.search(wd.text)
        if not m:
            continue
        wx, ww = wd.box[0], wd.box[2]
        best, best_ov = None, 0
        for txt, ex, ew, ec in eng:
            ov = min(wx + ww, ex + ew) - max(wx, ex)
            if ov <= best_ov:
                continue
            # garde-fous contre un mot `eng` qui aurait « avalé » des lettres arabes voisines
            # et les aurait lues comme des chiffres (ex. « 97 » -> « 243.97 ») :
            #  - soit il ne déborde pas sur un mot arabe voisin,
            #  - soit c'est un entier « propre », lu avec forte confiance, qui contient la lecture `ara`
            spill = sum(max(0, min(o.box[0] + o.box[2], ex + ew) - max(o.box[0], ex)) for o in others)
            clean_int = txt.isdigit() and ec >= 85 and m.group() in txt
            if spill < 0.25 * ew or clean_int:
                best, best_ov = txt, ov
        if best and best != m.group() and len(best) > len(m.group()):
            wd.text = wd.text[:m.start()] + best + wd.text[m.end():]
            n += 1
    return n


_SUSPECT = re.compile(r"[^\s@/]{1,6}")   # court mot non arabe (ni e-mail ni matricule)


def _line_words(gray, line: Line, lang: str, pad: int = 6):
    """Relit la zone d'une ligne avec un autre modèle ; renvoie [(texte, x_page, largeur)]."""
    x, y, w, h = line.box
    x0, y0 = max(0, x - pad), max(0, y - pad)
    crop = gray[y0: y + h + pad, x0: x + w + pad]
    d = pytesseract.image_to_data(crop, lang=lang, config="--psm 7",
                                  output_type=pytesseract.Output.DICT)
    return [(BIDI_MARKS.sub("", t).strip(), d["left"][i] + x0, d["width"][i])
            for i, t in enumerate(d["text"]) if t and BIDI_MARKS.sub("", t).strip()]


def _best_overlap(wx, ww, cands):
    best, best_ov = None, 0
    for txt, ex, ew in cands:
        ov = min(wx + ww, ex + ew) - max(wx, ex)
        if ov > best_ov:
            best, best_ov = (txt, ex, ew), ov
    return best, best_ov


def fix_latin_junk_in_arabic(gray: np.ndarray, line: Line) -> int:
    """Effet inverse du mélange ara+eng : un mot arabe peu lisible est parfois « lu »
    par le modèle anglais (« صفر » -> « yao », « زنقة » -> « 2835 », « الأمل، » -> « «Jol »). On relit la ligne avec le modèle `ara`
    seul (le contexte de la ligne aide le modèle LSTM) et on remplace le mot latin
    suspect par le mot arabe situé au même endroit."""
    if not AR_CHARS.search(line.text):
        return 0
    suspects = [wd for wd in line.words if _SUSPECT.fullmatch(wd.text) and not AR_CHARS.search(wd.text)]
    if not suspects:
        return 0
    ara = _line_words(gray, line, "ara")
    eng = _line_words(gray, line, "eng") if any(w.text.isdigit() for w in suspects) else []
    texts = [w.text for w in line.words]
    n = 0
    for wd in suspects:
        if wd.text.isdigit():
            # accord des deux modèles sur un nombre -> c'est un vrai nombre, on n'y touche pas
            e, eov = _best_overlap(wd.box[0], wd.box[2], eng)
            if e and wd.text in e[0]:
                continue
        cand, ov = _best_overlap(wd.box[0], wd.box[2], ara)
        # on ne remplace que si le modèle arabe voit clairement un MOT arabe à cet endroit
        # (un vrai nombre comme « 4000 » est relu en chiffres par `ara` et reste intact)
        if (cand and ov >= 0.5 * wd.box[2] and len(AR_CHARS.findall(cand[0])) >= 2
                and not re.search(r"[A-Za-z0-9]", cand[0])
                and cand[0].strip("،,.") not in [t.strip("،,.") for t in texts]):  # pas de doublon
            wd.text = cand[0]
            n += 1
    return n


def ocr_crop(gray: np.ndarray, box, lang="eng", whitelist=None, pad=8) -> str:
    """Re-OCR ciblé d'une zone (une ligne) avec un modèle et un alphabet restreints."""
    x, y, w, h = box
    crop = gray[max(0, y - pad): y + h + pad, max(0, x - pad): x + w + pad]
    crop = cv2.resize(crop, None, fx=1.5, fy=1.5, interpolation=cv2.INTER_CUBIC)
    cfg = "--psm 7"
    if whitelist:
        cfg += f" -c tessedit_char_whitelist={whitelist}"
    return pytesseract.image_to_string(crop, lang=lang, config=cfg).strip()
