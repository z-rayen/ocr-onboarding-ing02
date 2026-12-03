"""Pipeline complet : image -> JSON.

    python src/pipeline.py data/images/fiche_fr.png data/images/fiche_ar.png -o outputs/

Les options de `Config` servent aussi à l'étude d'ablation (src/evaluate.py).
"""
from __future__ import annotations

import argparse
import json
import time
from dataclasses import dataclass
from pathlib import Path

import extract
from ocr import (detect_language, fix_digits_with_latin_model, fix_latin_junk_in_arabic,
                 ocr_crop, ocr_lines)
from preprocess import preprocess

MF_WHITELIST = "0123456789ABCDEFGHJKLMNPQRSTVWXYZ/"


@dataclass(frozen=True)
class Config:
    name: str = "complet"
    preprocess_steps: tuple = ("rescale", "stamp", "background", "deskew", "lines")
    mixed_langs: bool = True      # ara+eng / fra+eng au lieu d'un seul modèle
    fuzzy_labels: bool = True
    reocr_mf: bool = True         # re-OCR ciblé du matricule si format invalide
    digit_vote: bool = True       # arabe : relecture des nombres avec le modèle latin
    fallback: bool = True


FULL = Config()


def run(image, cfg: Config = FULL, doc_name: str | None = None) -> dict:
    t0 = time.time()
    gray, info = preprocess(image, cfg.preprocess_steps)
    lang, ratio = detect_language(gray)
    model = {"fr": "fra", "ar": "ara"}[lang] + ("+eng" if cfg.mixed_langs else "")
    lines = ocr_lines(gray, model)
    n_fix = 0
    if cfg.digit_vote and lang == "ar":
        n_fix = sum(fix_latin_junk_in_arabic(gray, ln) + fix_digits_with_latin_model(gray, ln)
                    for ln in lines)

    res = extract.extract_fields(lines, lang, fuzzy=cfg.fuzzy_labels)
    if cfg.fallback:
        res = extract.fallback_search(lines, lang, res)
    res = extract.postprocess(res, lang)

    mf = res.get("matricule_fiscal")
    if cfg.reocr_mf and mf and not mf.get("format_valide") and mf.get("ligne_box"):
        txt = ocr_crop(gray, mf["ligne_box"], lang="eng", whitelist=MF_WHITELIST)
        val, valid, corrected = extract.parse_mf(txt)
        if val and valid:
            mf.update(valeur=val, format_valide=True, corrige=corrected,
                      methode=mf["methode"] + "+re-OCR", confiance=max(mf["confiance"], 0.7))

    out = {
        "document": doc_name or (Path(image).name if isinstance(image, (str, Path)) else None),
        "langue_detectee": lang,
        "nom_entreprise": res["nom_entreprise"]["valeur"] if res["nom_entreprise"] else None,
        "matricule_fiscal": res["matricule_fiscal"]["valeur"] if res["matricule_fiscal"] else None,
        "adresse": res["adresse"]["valeur"] if res["adresse"] else None,
        "details": {k: ({kk: vv for kk, vv in v.items() if kk not in ("valeur", "ligne_box")} if v else None)
                    for k, v in res.items()},
        "meta": {"modele_tesseract": model, "part_caracteres_arabes": round(ratio, 3),
                 **info, "mots_relus_arabe": n_fix, "duree_s": round(time.time() - t0, 2)},
    }
    out["_texte_ocr"] = [ln.text for ln in lines]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("images", nargs="+")
    ap.add_argument("-o", "--out", default="outputs")
    ap.add_argument("--with-text", action="store_true", help="inclure le texte OCR brut dans le JSON")
    a = ap.parse_args()
    Path(a.out).mkdir(parents=True, exist_ok=True)
    for img in a.images:
        r = run(img)
        raw = r.pop("_texte_ocr")
        if a.with_text:
            r["texte_ocr"] = raw
        p = Path(a.out) / (Path(img).stem + ".json")
        p.write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps({k: r[k] for k in ("document", "langue_detectee", "nom_entreprise",
                                            "matricule_fiscal", "adresse")}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
