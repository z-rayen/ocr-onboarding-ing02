"""Prétraitement d'image avant OCR.

Chaque étape répond à une difficulté observée sur des scans/photos réels :

1. remise à l'échelle      -> Tesseract est optimal pour ~25-35 px de hauteur de majuscule
2. suppression du cachet    -> les tampons bleus chevauchent souvent le texte (filtre HSV)
3. normalisation du fond    -> éclairage non uniforme des photos, filigrane clair
4. redressement (deskew)    -> les lignes inclinées cassent la segmentation en lignes
5. suppression des traits   -> les bordures de tableau sont lues comme « | » ou « I »
"""
from __future__ import annotations

import cv2
import numpy as np

TARGET_WIDTH = 1650   # ≈ A4 à 200 dpi


def load_bgr(path_or_img) -> np.ndarray:
    if isinstance(path_or_img, np.ndarray):
        return path_or_img
    if hasattr(path_or_img, "convert"):          # image PIL
        return cv2.cvtColor(np.asarray(path_or_img.convert("RGB")), cv2.COLOR_RGB2BGR)
    img = cv2.imread(str(path_or_img), cv2.IMREAD_COLOR)
    if img is None:
        raise FileNotFoundError(path_or_img)
    return img


def rescale(img: np.ndarray) -> np.ndarray:
    h, w = img.shape[:2]
    if w < 0.9 * TARGET_WIDTH or w > 1.6 * TARGET_WIDTH:
        f = TARGET_WIDTH / w
        img = cv2.resize(img, None, fx=f, fy=f,
                         interpolation=cv2.INTER_CUBIC if f > 1 else cv2.INTER_AREA)
    return img


def remove_colored_stamp(img: np.ndarray) -> np.ndarray:
    """Blanchit les pixels clairs et saturés (encre de tampon bleue/violette/rouge).
    Le texte noir/gris foncé (faible saturation) et les titres bleu foncé (V bas) sont conservés."""
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    s, v = hsv[..., 1].astype(int), hsv[..., 2].astype(int)
    mask = (s > 80) & (v > 150)
    mask = cv2.dilate(mask.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    out = img.copy()
    out[mask] = (255, 255, 255)
    return out


def normalize_background(gray: np.ndarray) -> np.ndarray:
    """Divise par une estimation du fond (fermeture morphologique) : corrige
    l'éclairage et efface les éléments très clairs (filigrane)."""
    bg = cv2.morphologyEx(gray, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (31, 31)))
    bg = cv2.GaussianBlur(bg, (0, 0), 15)
    norm = cv2.divide(gray, bg, scale=255)
    # écrase les gris très clairs (filigrane ~ 85-95 % de blanc) vers le blanc
    norm = np.where(norm > 215, 255, norm).astype(np.uint8)
    return norm


def estimate_skew(gray: np.ndarray, max_angle=7.0) -> float:
    """Angle maximisant la variance du profil de projection horizontal
    (les lignes de texte deviennent des pics nets quand le document est droit)."""
    small = cv2.resize(gray, None, fx=0.35, fy=0.35, interpolation=cv2.INTER_AREA)
    bw = cv2.threshold(small, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]
    h, w = bw.shape
    center = (w / 2, h / 2)

    def score(a):
        m = cv2.getRotationMatrix2D(center, a, 1.0)
        r = cv2.warpAffine(bw, m, (w, h), flags=cv2.INTER_NEAREST, borderValue=0)
        return float(np.var(r.sum(axis=1)))

    best = max(np.arange(-max_angle, max_angle + 1e-6, 0.5), key=score)
    best = max(np.arange(best - 0.5, best + 0.5 + 1e-6, 0.1), key=score)
    return float(best)


def rotate(gray: np.ndarray, angle: float) -> np.ndarray:
    if abs(angle) < 0.05:
        return gray
    h, w = gray.shape
    m = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
    return cv2.warpAffine(gray, m, (w, h), flags=cv2.INTER_CUBIC, borderValue=255)


def remove_table_lines(gray: np.ndarray) -> np.ndarray:
    bw = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]
    w = gray.shape[1]
    horiz = cv2.morphologyEx(bw, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (w // 12, 1)))
    vert = cv2.morphologyEx(bw, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (1, w // 30)))
    lines = cv2.dilate(cv2.bitwise_or(horiz, vert), np.ones((3, 3), np.uint8))
    out = gray.copy()
    out[lines > 0] = 255
    return out


def preprocess(path_or_img, steps=("rescale", "stamp", "background", "deskew", "lines")):
    """Retourne (image niveaux de gris prête pour l'OCR, infos de debug)."""
    img = load_bgr(path_or_img)
    info = {}
    if "rescale" in steps:
        img = rescale(img)
    if "stamp" in steps:
        img = remove_colored_stamp(img)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    if "background" in steps:
        gray = normalize_background(gray)
    if "deskew" in steps:
        info["angle_redressement"] = round(estimate_skew(gray), 2)
        gray = rotate(gray, info["angle_redressement"])
    if "lines" in steps:
        gray = remove_table_lines(gray)
    return gray, info
