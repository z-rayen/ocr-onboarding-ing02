"""Génère les 2 fiches fictives du test + leur vérité terrain.

    python src/generate_fiches.py

Sorties :
  data/images/fiche_fr.png, fiche_ar.png          -> version « scannée » (entrée du pipeline)
  data/images/fiche_fr_numerique.png, ...         -> version numérique propre (référence)
  data/ground_truth/fiche_fr.json, fiche_ar.json  -> valeurs attendues
"""
import json
from pathlib import Path

from fiche_data import FICHE_AR, FICHE_FR
from render import degrade, render

ROOT = Path(__file__).resolve().parent.parent


def main():
    (ROOT / "data/images").mkdir(parents=True, exist_ok=True)
    (ROOT / "data/ground_truth").mkdir(parents=True, exist_ok=True)
    for i, fiche in enumerate([FICHE_FR, FICHE_AR]):
        clean = render(fiche, seed=i)
        clean.save(ROOT / f"data/images/{fiche.id}_numerique.png")
        degrade(clean, severity=1, seed=i).save(ROOT / f"data/images/{fiche.id}.png")
        gt = {"document": f"{fiche.id}.png", "langue": fiche.lang, **fiche.ground_truth()}
        (ROOT / f"data/ground_truth/{fiche.id}.json").write_text(
            json.dumps(gt, ensure_ascii=False, indent=2), encoding="utf-8")
        print("ok", fiche.id, gt)


if __name__ == "__main__":
    main()
