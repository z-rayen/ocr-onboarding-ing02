"""Contenu (100 % fictif) des fiches d'entreprise.

- `FICHE_FR` / `FICHE_AR` : les deux fiches livrées pour le test.
- `random_fiche(lang, seed)` : fiches aléatoires (noms, adresses, libellés,
  ordre des champs, mise en page) utilisées uniquement pour l'évaluation de
  robustesse, afin de ne pas juger le pipeline sur les 2 seules images qu'il
  "connaît".

Toutes les entreprises, personnes, numéros et adresses sont inventés.
Les noms de rues/villes sont génériques ; les combinaisons n'existent pas.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field

TARGET_KEYS = ("nom_entreprise", "matricule_fiscal", "adresse")


@dataclass
class Field:
    label: str
    lines: list[str]            # valeur, éventuellement sur plusieurs lignes
    key: str | None = None      # clé cible (None = champ distracteur)


@dataclass
class Fiche:
    id: str
    lang: str                   # "fr" | "ar"
    layout: str                 # "table" | "inline"
    title: str
    header: str
    ref: str
    footer: str
    fields: list[Field] = field(default_factory=list)

    def ground_truth(self) -> dict:
        gt = {k: None for k in TARGET_KEYS}
        for f in self.fields:
            if f.key:
                gt[f.key] = " ".join(f.lines)
        return gt


# ---------------------------------------------------------------------------
# Fiches livrées
# ---------------------------------------------------------------------------
FICHE_FR = Fiche(
    id="fiche_fr",
    lang="fr",
    layout="table",
    header="REGISTRE FICTIF DES ENTREPRISES — SPÉCIMEN",
    title="FICHE D'IDENTIFICATION D'ENTREPRISE",
    ref="Réf. dossier : FIE-2026-004521   |   Édité le 02/12/2026",
    footer="Document entièrement fictif, généré pour un test technique. Aucune valeur légale.",
    fields=[
        Field("Dénomination sociale", ["OLIVÉA DIGITAL SERVICES SARL"], "nom_entreprise"),
        Field("Forme juridique", ["Société à responsabilité limitée (SARL)"]),
        Field("Identifiant RNE", ["1847293K"]),
        Field("Matricule fiscal", ["1847293K/A/M/000"], "matricule_fiscal"),
        Field("Date de création", ["14/03/2019"]),
        Field("Adresse du siège social",
              ["27 Rue Ibn Khaldoun, Immeuble Yasmine, 2ème étage,", "1002 Tunis Belvédère"],
              "adresse"),
        Field("Activité principale", ["Développement de logiciels et conseil informatique"]),
        Field("Capital social", ["50 000 TND"]),
        Field("N° affiliation CNSS", ["0412345-67"]),
        Field("Gérant(e)", ["Mme Amira Ben Fictif"]),
        Field("Téléphone", ["+216 70 000 111"]),
        Field("Adresse électronique", ["contact@olivea-digital.example"]),
    ],
)

FICHE_AR = Fiche(
    id="fiche_ar",
    lang="ar",
    layout="inline",
    header="السجل الوهمي للمؤسسات — نموذج",
    title="بطاقة تعريف مؤسسة",
    ref="مرجع الملف : FIE-2026-007813",
    footer="وثيقة وهمية بالكامل أُعدّت لاختبار تقني ولا تحمل أي قيمة قانونية",
    fields=[
        Field("التسمية الاجتماعية", ["شركة النخيل للحلول الرقمية"], "nom_entreprise"),
        Field("الشكل القانوني", ["شركة ذات مسؤولية محدودة"]),
        Field("المعرف الجبائي", ["1593846P/B/M/000"], "matricule_fiscal"),
        Field("تاريخ التأسيس", ["05/09/2021"]),
        Field("عنوان المقر الاجتماعي",
              ["15 نهج الطاهر صفر، عمارة الأمل،", "4000 سوسة"], "adresse"),
        Field("النشاط الرئيسي", ["تجارة المعدات الطبية"]),
        Field("رأس المال", ["100000 دينار"]),
        Field("رقم الانخراط بالضمان الاجتماعي", ["0598712-34"]),
        Field("الهاتف", ["+216 73 000 222"]),
        Field("البريد الإلكتروني", ["info@nakhil-solutions.example"]),
    ],
)

# ---------------------------------------------------------------------------
# Générateur aléatoire (évaluation de robustesse)
# ---------------------------------------------------------------------------
_MF_LETTERS = "ABCDEFGHJKLMNPQRSTVWXYZ"   # clé de contrôle (sans I, O, U)
_TVA = "APBDN"
_CAT = "MPCNE"

_FR = dict(
    name_lbl=["Dénomination sociale", "Raison sociale", "Nom de l'entreprise"],
    mf_lbl=["Matricule fiscal", "Identifiant fiscal", "M.F."],
    addr_lbl=["Adresse du siège social", "Adresse", "Siège social"],
    prefix=["", "Société ", "Ets ", "Groupe "],
    core=["Carthago Data", "Medina Soft", "Jasmin Logistique", "Atlas Agro", "Byrsa Conseil",
          "Zitouna Pack", "Kerkenna Marine", "Dougga Énergies", "Sidi Bou Print", "Hannibal Mobilité"],
    suffix=["SARL", "SA", "SUARL"],
    streets=["Rue Ibn Khaldoun", "Avenue Habib Thameur", "Rue de Marseille", "Avenue de la République",
             "Rue Ali Belhouane", "Rue de Palestine", "Avenue Taïeb Mhiri", "Rue Mongi Slim"],
    bld=["Immeuble Yasmine", "Résidence Les Oliviers", "Immeuble El Amal", "Bloc C"],
    floor=["1er étage", "2ème étage", "Bureau B4", "RDC"],
    cities=[("Tunis", 1002), ("Sousse", 4000), ("Sfax", 3000), ("Nabeul", 8000),
            ("Bizerte", 7000), ("Monastir", 5000), ("Kairouan", 3100), ("Gabès", 6000)],
    distract=[("Forme juridique", ["SARL"]), ("Date de création", ["03/06/2018"]),
              ("Capital social", ["20 000 TND"]), ("N° affiliation CNSS", ["0377120-15"]),
              ("Téléphone", ["+216 70 000 333"]), ("Adresse électronique", ["info@exemple.example"])],
)

_AR = dict(
    name_lbl=["التسمية الاجتماعية", "اسم المؤسسة", "الاسم التجاري"],
    mf_lbl=["المعرف الجبائي", "الرقم الجبائي", "المعرف الجبائي الوحيد"],
    addr_lbl=["عنوان المقر الاجتماعي", "العنوان", "المقر الاجتماعي"],
    prefix=["شركة", "مؤسسة"],
    core=["النخيل", "الياسمين", "قرطاج", "الزيتونة", "الأطلس", "المدينة", "البحر الأزرق", "السنبلة"],
    activity=["للحلول الرقمية", "للتجارة", "للخدمات اللوجستية", "للصناعات الغذائية",
              "للاستشارات", "للبرمجيات", "للنقل", "الفلاحية"],
    stype=["نهج", "شارع", "زنقة"],
    streets=["ابن خلدون", "الحبيب ثامر", "المنجي سليم", "الطاهر صفر", "علي البلهوان",
             "الجمهورية", "فلسطين", "ابن رشيق"],
    bld=["عمارة الأمل", "إقامة الياسمين", "عمارة النور", "المركب التجاري"],
    cities=[("تونس", 1002), ("سوسة", 4000), ("صفاقس", 3000), ("نابل", 8000),
            ("بنزرت", 7000), ("المنستير", 5000), ("القيروان", 3100), ("قابس", 6000)],
    distract=[("الشكل القانوني", ["شركة خفية الاسم"]), ("تاريخ التأسيس", ["12/01/2020"]),
              ("رأس المال", ["50000 دينار"]), ("رقم الانخراط بالضمان الاجتماعي", ["0611234-09"]),
              ("الهاتف", ["+216 71 000 444"]), ("البريد الإلكتروني", ["contact@exemple.example"])],
)


def random_mf(rng: random.Random) -> str:
    digits = "".join(rng.choice("0123456789") for _ in range(7))
    return f"{digits}{rng.choice(_MF_LETTERS)}/{rng.choice(_TVA)}/{rng.choice(_CAT)}/000"


def random_fiche(lang: str, seed: int) -> Fiche:
    rng = random.Random(seed)
    mf = random_mf(rng)
    if lang == "fr":
        d = _FR
        name = f"{rng.choice(d['prefix'])}{rng.choice(d['core'])} {rng.choice(d['suffix'])}".upper()
        city, cp = rng.choice(d["cities"])
        addr = [f"{rng.randint(1, 120)} {rng.choice(d['streets'])}, {rng.choice(d['bld'])}, "
                f"{rng.choice(d['floor'])},", f"{cp} {city}"]
        header, title = "REGISTRE FICTIF DES ENTREPRISES — SPÉCIMEN", "FICHE D'IDENTIFICATION D'ENTREPRISE"
        ref, footer = f"Réf. dossier : FIE-2026-{rng.randint(0, 999999):06d}", "Document fictif — test technique."
    else:
        d = _AR
        name = f"{rng.choice(d['prefix'])} {rng.choice(d['core'])} {rng.choice(d['activity'])}"
        city, cp = rng.choice(d["cities"])
        addr = [f"{rng.randint(1, 120)} {rng.choice(d['stype'])} {rng.choice(d['streets'])}، "
                f"{rng.choice(d['bld'])}،", f"{cp} {city}"]
        header, title = "السجل الوهمي للمؤسسات — نموذج", "بطاقة تعريف مؤسسة"
        ref, footer = f"مرجع الملف : FIE-2026-{rng.randint(0, 999999):06d}", "وثيقة وهمية لاختبار تقني"

    targets = [Field(rng.choice(d["name_lbl"]), [name], "nom_entreprise"),
               Field(rng.choice(d["mf_lbl"]), [mf], "matricule_fiscal"),
               Field(rng.choice(d["addr_lbl"]), addr, "adresse")]
    distractors = [Field(l, v) for l, v in rng.sample(d["distract"], k=4)]
    fields = targets + distractors
    rng.shuffle(fields)
    return Fiche(id=f"rand_{lang}_{seed:03d}", lang=lang, layout=rng.choice(["table", "inline"]),
                 title=title, header=header, ref=ref, footer=footer, fields=fields)
