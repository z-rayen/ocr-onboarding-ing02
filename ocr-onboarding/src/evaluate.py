"""Évaluation de la précision.

    python src/evaluate.py            # complet (~5-10 min sur 2 cœurs)
    python src/evaluate.py --quick    # version réduite

Trois niveaux de mesure :
  A. les 2 fiches livrées (version « scannée »)
  B. les 2 mêmes fiches sous 4 niveaux d'acquisition × 5 tirages aléatoires
  C. généralisation : fiches aléatoires (noms, adresses, libellés, ordre, mise en page
     tirés au hasard) × 4 niveaux d'acquisition, avec étude d'ablation (4 configurations)

Métriques par champ :
  - EM strict    : égalité exacte après nettoyage d'espaces/ponctuation (seule mesure « métier »)
  - EM normalisé : égalité après normalisation (casse, accents, variantes de lettres arabes)
  - CER          : taux d'erreur caractère = distance de Levenshtein / longueur attendue
"""
from __future__ import annotations

import argparse
import json
import os
import re
import unicodedata
import zlib
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault("OMP_THREAD_LIMIT", "1")

from rapidfuzz.distance import Levenshtein

from extract import TARGETS, clean
from fiche_data import FICHE_AR, FICHE_FR, random_fiche
from pipeline import FULL, Config, run
from render import degrade, render

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"
SEVERITY_NAMES = {0: "numérique", 1: "scan", 2: "photo", 3: "photo dégradée"}

ALL_STEPS = ("rescale", "stamp", "background", "deskew", "lines")
CONFIGS = [
    Config("1. Tesseract brut", preprocess_steps=(), mixed_langs=False, fuzzy_labels=False,
           reocr_mf=False, digit_vote=False, fallback=False),
    Config("2. + modèles mixtes (ara+eng)", preprocess_steps=(), mixed_langs=True, fuzzy_labels=False,
           reocr_mf=False, digit_vote=False, fallback=False),
    Config("3. + prétraitement image", preprocess_steps=ALL_STEPS, mixed_langs=True, fuzzy_labels=False,
           reocr_mf=False, digit_vote=False, fallback=False),
    Config("4. complet (+ libellés flous, validation MF, re-OCR)", preprocess_steps=ALL_STEPS),
]


def strict(s):
    if s is None:
        return None
    s = clean(s).replace("،", ",")
    return re.sub(r"\s*,\s*", ", ", s).strip(" ,")


def loose(s):
    if s is None:
        return None
    s = strict(s).casefold()
    s = re.sub(r"[ً-ْـ]", "", s)
    s = re.sub("[إأآٱ]", "ا", s).replace("ى", "ي").replace("ة", "ه")
    s = "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^\w]", "", s)


def score_doc(pred: dict, gt: dict) -> dict:
    out = {}
    for k in TARGETS:
        p, g = pred.get(k), gt[k]
        sp, sg = strict(p), strict(g)
        cer = 1.0 if sp is None else Levenshtein.distance(sp, sg) / max(1, len(sg))
        out[k] = {"em": sp == sg, "em_norm": loose(p) == loose(g), "cer": min(1.0, cer),
                  "pred": p, "gt": g}
    return out


def _job(args):
    cfg_idx, fiche, sev, seed = args
    img = degrade(render(fiche, seed=seed), sev, seed=seed)
    pred = run(img, CONFIGS[cfg_idx], doc_name=fiche.id)
    pred.pop("_texte_ocr", None)
    return {"config": CONFIGS[cfg_idx].name, "doc": fiche.id, "lang": fiche.lang, "layout": fiche.layout,
            "severity": sev, "seed": seed, "lang_ok": pred["langue_detectee"] == fiche.lang,
            "time": pred["meta"]["duree_s"], "fields": score_doc(pred, fiche.ground_truth())}


def aggregate(rows, keys):
    agg = defaultdict(lambda: defaultdict(list))
    for r in rows:
        g = tuple(r[k] for k in keys)
        for f, s in r["fields"].items():
            agg[g][f + "_em"].append(s["em"])
            agg[g][f + "_emn"].append(s["em_norm"])
            agg[g][f + "_cer"].append(s["cer"])
        agg[g]["doc_em"].append(all(s["em"] for s in r["fields"].values()))
        agg[g]["time"].append(r["time"])
    return {g: {m: sum(v) / len(v) for m, v in d.items()} | {"n": len(d["doc_em"])} for g, d in agg.items()}


def pct(x):
    return f"{100 * x:.0f} %"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--plot-only", action="store_true", help="refaire le graphique depuis metrics_raw.json")
    ap.add_argument("--test-base", type=int, default=2000,
                    help="graine du jeu de test (1000 = test v1, 2000 = test v2 après corrections)")
    a = ap.parse_args()
    if a.plot_only:
        raw = json.loads((REPORTS / "metrics_raw.json").read_text(encoding="utf-8"))
        return plot(raw["B"], raw["C"])
    # --quick = jeu de DÉVELOPPEMENT (graines vues pendant la mise au point des règles)
    # complet  = jeu de TEST tenu à part (graines jamais utilisées pendant le développement)
    n_rand, n_seeds = (4, 2) if a.quick else (12, 5)
    rand_base, deg_base = (0, 100) if a.quick else (a.test_base, a.test_base // 5)
    REPORTS.mkdir(exist_ok=True)
    md = ["# Résultats d'évaluation\n",
          f"_Généré par `src/evaluate.py`{' --quick (jeu de développement)' if a.quick else f' (jeu de test tenu à part : fiches aléatoires n° {a.test_base}+, tirages de dégradation n° {a.test_base // 5}+, jamais vus pendant la mise au point)'}._\n"]

    # ---------------- A. les deux fiches livrées
    md.append("## A. Les 2 fiches du test (image « scannée » livrée)\n")
    md.append("| Fiche | Champ | Attendu | Extrait | Exact | CER |\n|---|---|---|---|---|---|")
    a_rows = []
    for fiche in (FICHE_FR, FICHE_AR):
        pred = run(ROOT / f"data/images/{fiche.id}.png")
        pred.pop("_texte_ocr", None)
        sc = score_doc(pred, fiche.ground_truth())
        a_rows.append({"doc": fiche.id, "pred": pred, "scores": sc})
        for k, s in sc.items():
            md.append(f"| {fiche.id} | {k} | {s['gt']} | {s['pred']} | {'✅' if s['em'] else '❌'} | {s['cer']:.3f} |")
    n_ok = sum(s["em"] for r in a_rows for s in r["scores"].values())
    md.append(f"\n**Précision (exact match) : {n_ok}/6 champs.**\n")

    # ---------------- B + C : jobs parallèles
    jobs = []
    full_idx = len(CONFIGS) - 1
    for fiche in (FICHE_FR, FICHE_AR):
        for sev in range(4):
            for seed in range(n_seeds):
                jobs.append(("B", (full_idx, fiche, sev, deg_base + seed)))
    rand = [random_fiche(l, rand_base + s) for l in ("fr", "ar") for s in range(n_rand)]
    for ci in range(len(CONFIGS)):
        for fiche in rand:
            for sev in range(4):
                jobs.append(("C", (ci, fiche, sev, zlib.crc32(fiche.id.encode()) % 1000 + sev)))
    print(f"{len(jobs)} OCR à exécuter…", flush=True)
    with Pool(os.cpu_count() or 2) as pool:
        results = pool.map(_job, [j[1] for j in jobs], chunksize=2)
    rows_b = [r for (t, _), r in zip(jobs, results) if t == "B"]
    rows_c = [r for (t, _), r in zip(jobs, results) if t == "C"]

    md.append(f"## B. Mêmes fiches, conditions d'acquisition variables ({n_seeds} tirages par niveau)\n")
    md.append("| Fiche | Acquisition | Nom | Matricule | Adresse | Fiche 100 % correcte | CER moyen |\n|---|---|---|---|---|---|---|")
    ag = aggregate(rows_b, ["doc", "severity"])
    for (doc, sev), m in sorted(ag.items()):
        cer = (m["nom_entreprise_cer"] + m["matricule_fiscal_cer"] + m["adresse_cer"]) / 3
        md.append(f"| {doc} | {sev} – {SEVERITY_NAMES[sev]} | {pct(m['nom_entreprise_em'])} | "
                  f"{pct(m['matricule_fiscal_em'])} | {pct(m['adresse_em'])} | {pct(m['doc_em'])} | {cer:.3f} |")

    md.append(f"\n## C. Généralisation : {len(rand)} fiches aléatoires × 4 niveaux = {len(rand) * 4} images par configuration\n")
    md.append("### C.1 Ablation (exact match par champ, toutes conditions confondues)\n")
    md.append("| Configuration | Langue | Nom | Matricule | Adresse | Fiche 100 % | CER moyen | Temps/doc |\n|---|---|---|---|---|---|---|---|")
    ag = aggregate(rows_c, ["config", "lang"])
    for (cfg, lang), m in sorted(ag.items()):
        cer = (m["nom_entreprise_cer"] + m["matricule_fiscal_cer"] + m["adresse_cer"]) / 3
        md.append(f"| {cfg} | {lang} | {pct(m['nom_entreprise_em'])} | {pct(m['matricule_fiscal_em'])} | "
                  f"{pct(m['adresse_em'])} | {pct(m['doc_em'])} | {cer:.3f} | {m['time']:.1f} s |")

    md.append("\n### C.2 Pipeline complet par niveau d'acquisition\n")
    md.append("| Langue | Acquisition | Nom | Matricule | Adresse | Fiche 100 % | CER moyen |\n|---|---|---|---|---|---|---|")
    ag = aggregate([r for r in rows_c if r["config"] == CONFIGS[-1].name], ["lang", "severity"])
    for (lang, sev), m in sorted(ag.items()):
        cer = (m["nom_entreprise_cer"] + m["matricule_fiscal_cer"] + m["adresse_cer"]) / 3
        md.append(f"| {lang} | {sev} – {SEVERITY_NAMES[sev]} | {pct(m['nom_entreprise_em'])} | "
                  f"{pct(m['matricule_fiscal_em'])} | {pct(m['adresse_em'])} | {pct(m['doc_em'])} | {cer:.3f} |")

    # erreurs du pipeline complet (pour l'analyse qualitative)
    md.append("\n### C.3 Erreurs du pipeline complet (extrait)\n")
    md.append("| Doc | Acq. | Champ | Attendu | Extrait | CER |\n|---|---|---|---|---|---|")
    errs = [(r, k, s) for r in rows_c + rows_b if r["config"] == CONFIGS[-1].name
            for k, s in r["fields"].items() if not s["em"]]
    for r, k, s in errs[:40]:
        md.append(f"| {r['doc']} | {r['severity']} | {k} | {s['gt']} | {s['pred']} | {s['cer']:.2f} |")
    md.append(f"\n_{len(errs)} champs erronés au total sur {3 * (len(rows_b) + len(rows_c) // len(CONFIGS))}._\n")

    lang_ok = sum(r["lang_ok"] for r in rows_b + rows_c) / len(rows_b + rows_c)
    md.append(f"\nDétection de langue correcte : {pct(lang_ok)} des images.\n")

    (REPORTS / "resultats.md").write_text("\n".join(md), encoding="utf-8")
    (REPORTS / "metrics_raw.json").write_text(json.dumps(
        {"A": a_rows, "B": rows_b, "C": rows_c}, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    plot(rows_b, rows_c)
    print("\n".join(md))


def plot(rows_b, rows_c):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    def field_acc(rows):
        v = [s["em"] for r in rows for s in r["fields"].values()]
        return 100 * sum(v) / max(1, len(v))

    colors = {"fr": "#2a6fdb", "ar": "#e07b39"}
    labels = {"fr": "Français", "ar": "Arabe"}
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.3), gridspec_kw={"width_ratios": [1.25, 1]})
    x = np.arange(len(CONFIGS))
    for j, lang in enumerate(("fr", "ar")):
        ys = [field_acc([r for r in rows_c if r["config"] == c.name and r["lang"] == lang]) for c in CONFIGS]
        bars = a1.bar(x + (j - .5) * .38, ys, .38, color=colors[lang], label=labels[lang])
        a1.bar_label(bars, fmt="%.0f", fontsize=8, padding=2)
    a1.set_xticks(x, ["Tesseract\nbrut", "+ modèles\nmixtes", "+ prétraite-\nment image", "complet"], fontsize=9)
    a1.set_ylabel("% de champs exacts\n(nom, matricule, adresse)")
    a1.set_title("Ablation : apport de chaque étape (96 images / langue)", fontsize=10)
    a1.set_ylim(0, 110); a1.legend(frameon=False); a1.spines[["top", "right"]].set_visible(False)

    full = [r for r in rows_c if r["config"] == CONFIGS[-1].name]
    for lang in ("fr", "ar"):
        ys = [field_acc([r for r in full if r["lang"] == lang and r["severity"] == s]) for s in range(4)]
        a2.plot(range(4), ys, marker="o", color=colors[lang], label=labels[lang], lw=2)
        for s, y in enumerate(ys):
            a2.annotate(f"{y:.0f}", (s, y), textcoords="offset points", xytext=(0, 7 if lang == "fr" else -15), ha="center", fontsize=8)
    a2.set_xticks(range(4), [SEVERITY_NAMES[s] for s in range(4)], fontsize=9)
    a2.set_ylim(0, 110); a2.set_title("Pipeline complet selon la qualité d'acquisition", fontsize=10)
    a2.legend(frameon=False); a2.spines[["top", "right"]].set_visible(False); a2.grid(axis="y", alpha=.3)
    fig.tight_layout()
    fig.savefig(REPORTS / "ablation.png", dpi=160)


if __name__ == "__main__":
    main()
