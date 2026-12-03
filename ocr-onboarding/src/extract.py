"""Extraction des champs (nom, matricule fiscal, adresse) à partir des lignes OCR.

Stratégie : « ancrage sur libellé » + validation par format.
  1. normaliser le texte (marques bidi, variantes de lettres arabes, chiffres arabes-indiens)
  2. reconnaître le libellé en début de ligne par correspondance floue (tolère les erreurs OCR)
     en tenant compte des libellés NON ciblés (ex. « Adresse électronique » ≠ « Adresse »)
  3. la valeur = reste de la ligne (+ lignes de continuation pour l'adresse)
  4. valider/corriger le matricule fiscal avec sa grammaire (7 chiffres + clé + TVA + catégorie + 000)
  5. repli : recherche par motif dans tout le document si aucun libellé n'est trouvé
"""
from __future__ import annotations

import re
import unicodedata

from rapidfuzz import fuzz

# --------------------------------------------------------------- libellés
LABELS = {
    "fr": {
        "nom_entreprise": ["Dénomination sociale", "Raison sociale", "Nom de l'entreprise", "Dénomination"],
        "matricule_fiscal": ["Matricule fiscal", "Identifiant fiscal", "M.F.", "MF", "Matricule"],
        "adresse": ["Adresse du siège social", "Adresse du siège", "Siège social", "Adresse"],
        None: ["Forme juridique", "Identifiant RNE", "Date de création", "Activité principale",
               "Capital social", "N° affiliation CNSS", "Gérant(e)", "Gérant", "Téléphone",
               "Adresse électronique", "E-mail", "Réf. dossier"],
    },
    "ar": {
        "nom_entreprise": ["التسمية الاجتماعية", "اسم المؤسسة", "الاسم التجاري", "التسمية"],
        "matricule_fiscal": ["المعرف الجبائي الوحيد", "المعرف الجبائي", "الرقم الجبائي"],
        "adresse": ["عنوان المقر الاجتماعي", "المقر الاجتماعي", "العنوان"],
        None: ["الشكل القانوني", "تاريخ التأسيس", "النشاط الرئيسي", "رأس المال",
               "رقم الانخراط بالضمان الاجتماعي", "الهاتف", "البريد الإلكتروني", "مرجع الملف"],
    },
}
TARGETS = ("nom_entreprise", "matricule_fiscal", "adresse")

# ---------------------------------------------------------- normalisation
_BIDI = re.compile(r"[‎‏‪-‮⁦-⁩؜]")
_HARAKAT = re.compile(r"[ً-ْٰـ]")       # voyelles courtes + tatweel
_AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")


def clean(text: str) -> str:
    """Nettoyage conservateur appliqué aux valeurs extraites."""
    text = unicodedata.normalize("NFKC", text)
    text = _BIDI.sub("", text).translate(_AR_DIGITS)
    text = re.sub(r"\s+([,،.;:])", r"\1", text)
    return re.sub(r"\s+", " ", text).strip()


def _tokens(text: str) -> list[str]:
    """Normalisation agressive pour la COMPARAISON de libellés uniquement
    (minuscules, sans accents ni voyelles courtes, alef/ya/ta marbuta unifiés)."""
    t = clean(text).lower()
    t = _HARAKAT.sub("", t)
    t = re.sub("[إأآٱ]", "ا", t).replace("ى", "ي").replace("ة", "ه")
    t = "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^\w\s°]", " ", t).split()


# ------------------------------------------------------- matricule fiscal
MF_STRICT = re.compile(r"\b(\d{7})([A-Z])/([APBDN])/([MPCNE])/(\d{3})\b")
_MF_TOL = re.compile(
    r"([0-9OoIlLSZBG]{7})\s*/?\s*([A-Z0-9])\s*[/|\\]\s*([A-Z0-9])\s*[/|\\]\s*([A-Z0-9])\s*[/|\\]\s*([0-9Oo]{3})")
_TO_DIGIT = str.maketrans("OoIlLSZBG", "001115286")
_TO_LETTER = str.maketrans("0815264", "OBISZGA")
KEY_LETTERS, TVA_CODES, CAT_CODES = set("ABCDEFGHJKLMNPQRSTVWXYZ"), set("APBDN"), set("MPCNE")


def parse_mf(text: str) -> tuple[str | None, bool, bool]:
    """Retourne (matricule normalisé, format_valide, corrigé)."""
    s = clean(text).upper().replace("|", "/").replace("\\", "/")
    m = MF_STRICT.search(s.replace(" ", ""))
    if m:
        return "{}{}/{}/{}/{}".format(*m.groups()), True, False
    # séparateurs « / » lus comme I, l ou 1 : on teste la forme compacte à 16 caractères
    c = s.replace(" ", "")
    m = re.search(r"([0-9OIlLSZBG]{7})([A-Z])[/Il1]([A-Z])[/Il1]([A-Z])[/Il1]([0-9O]{3})", c)
    if m:
        s = "{}{}/{}/{}/{}".format(*m.groups())
    m = _MF_TOL.search(s)
    if not m:
        return None, False, False
    digits, key, tva, cat, etab = m.groups()
    digits, etab = digits.translate(_TO_DIGIT), etab.translate(_TO_DIGIT)
    key, tva, cat = (c.translate(_TO_LETTER) for c in (key, tva, cat))
    mf = f"{digits}{key}/{tva}/{cat}/{etab}"
    valid = key in KEY_LETTERS and tva in TVA_CODES and cat in CAT_CODES
    return mf, valid, True


# ---------------------------------------------------------- libellés
def match_label(words: list[str], lang: str, fuzzy: bool = True):
    """Cherche le libellé connu en tête de ligne. Retourne (clé, libellé, nb_mots_consommés, score)."""
    toks = [_tokens(w) for w in words]
    best = None
    for key, labels in LABELS[lang].items():
        for lab in labels:
            lt = " ".join(_tokens(lab))
            n = len(lt.split())
            for k in {n - 1, n, n + 1}:
                if k < 1 or k > len(words):
                    continue
                cand = " ".join(t for tk in toks[:k] for t in tk)
                if not cand:
                    continue
                score = fuzz.ratio(cand, lt)
                short = len(lt) <= 4
                thr = 100 if (short or not fuzzy) else (75 if len(lt) >= 12 else 84)
                if score >= thr:
                    # le score prime ; à score égal le libellé le plus long l'emporte
                    # (« Adresse électronique » > « Adresse »)
                    cand_key = score + 0.3 * len(lt)
                    if best is None or cand_key > best[4]:
                        best = (key, lab, k, score, cand_key)
    return None if best is None else best[:4]


# ------------------------------------------------------------ extraction
def _value_after(words, k):
    rest = list(words[k:])
    # libellé partiellement reconnu : si un « : » apparaît dans les premiers mots, on coupe après
    for j, w in enumerate(rest[:4]):
        if w.endswith(":") or w.startswith(":") and len(w) == 1:
            rest = rest[j + 1:]
            break
    while rest and rest[0] in (":", "：", "-", "—"):
        rest.pop(0)
    if rest and rest[0].startswith(":"):
        rest[0] = rest[0][1:]
    return rest


def extract_fields(lines, lang: str, fuzzy: bool = True) -> dict:
    """`lines` : liste d'objets ocr.Line. Retourne {champ: {valeur, confiance, methode, ...}}."""
    res = {k: None for k in TARGETS}
    parsed = []
    for ln in lines:
        words = [w.text for w in ln.words]
        m = match_label(words, lang, fuzzy)
        parsed.append((ln, m))

    for i, (ln, m) in enumerate(parsed):
        if not m or m[0] not in TARGETS:
            continue
        if res[m[0]] is not None:
            # un 2e candidat n'est utile que pour remplacer un matricule au format invalide
            if not (m[0] == "matricule_fiscal" and not parse_mf(res[m[0]]["valeur"])[1]):
                continue
        key, lab, k, score = m
        vwords = ln.words[k:]
        vtxt = " ".join(_value_after([w.text for w in ln.words], k))
        # valeur absente sur la ligne : chercher une ligne à la même hauteur (colonne voisine)
        if not vtxt.strip():
            y0, h0 = ln.box[1], ln.box[3]
            for ln2, m2 in parsed:
                if ln2 is not ln and not m2 and abs(ln2.box[1] - y0) < 0.6 * h0:
                    vwords, vtxt = ln2.words, ln2.text
                    break
        # lignes de continuation (adresse sur plusieurs lignes)
        last = ln
        if key == "adresse" and vwords:
            # bord de début de la valeur (gauche en FR, droit en AR) : une ligne de continuation
            # doit être alignée dans la colonne de la valeur, pas dans celle des libellés
            if lang == "ar":
                v_edge = max(w.box[0] + w.box[2] for w in vwords)
                aligned = lambda l2: l2.box[0] + l2.box[2] <= v_edge + 40
            else:
                v_edge = min(w.box[0] for w in vwords)
                aligned = lambda l2: l2.box[0] >= v_edge - 40
            for ln2, m2 in parsed[i + 1:]:
                gap = ln2.box[1] - (last.box[1] + last.box[3])
                if (m2 or gap > 1.3 * last.box[3] or ":" in ln2.text or len(ln2.words) > 12
                        or not aligned(ln2)):
                    break
                if clean(ln2.text) in clean(vtxt):        # ligne déjà lue (doublon de segmentation)
                    continue
                vtxt += " " + ln2.text
                vwords = list(vwords) + ln2.words
                last = ln2
        # contrôle de vraisemblance : une adresse contient un numéro/code postal et pas d'e-mail
        if key == "adresse" and ("@" in vtxt or not re.search(r"\d", vtxt)):
            continue
        conf = sum(w.conf for w in vwords) / max(1, len(vwords)) / 100
        res[key] = {"valeur": clean(vtxt), "confiance": round(conf * score / 100, 3),
                    "methode": "libellé", "libelle_detecte": lab, "ligne_box": ln.box}
    return res


def fallback_search(lines, lang, res):
    """Repli sans libellé : motifs caractéristiques."""
    if res["matricule_fiscal"] is None:
        for ln in lines:
            mf, valid, _ = parse_mf(ln.text)
            if mf and valid:
                res["matricule_fiscal"] = {"valeur": mf, "confiance": 0.6, "methode": "motif",
                                           "ligne_box": ln.box}
                break
    if res["adresse"] is None:
        street = r"\b(rue|avenue|av\.|route|cité|résidence)\b" if lang == "fr" else r"(نهج|شارع|زنقة|طريق|حي)"
        for ln in lines:
            if re.search(street, ln.text, re.I) and re.search(r"\b\d{1,4}\b", ln.text):
                res["adresse"] = {"valeur": clean(ln.text), "confiance": 0.4, "methode": "motif"}
                break
    if res["nom_entreprise"] is None:
        # FR : plus longue suite de mots en MAJUSCULES terminée par une forme juridique
        pat = (r"((?:[A-ZÀ-Ý0-9&'’\-]+\s+)+(?:SARL|SUARL|SAS|SA))\b" if lang == "fr"
               else r"((?:شركة|مؤسسة)\s.+)$")
        for ln in lines:
            m = re.search(pat, clean(ln.text))
            if m:
                res["nom_entreprise"] = {"valeur": m.group(1), "confiance": 0.4, "methode": "motif"}
                break
    return res


def postprocess(res: dict, lang: str) -> dict:
    mf = res.get("matricule_fiscal")
    if mf:
        val, valid, corrected = parse_mf(mf["valeur"])
        if val:
            mf["valeur"] = val
        mf["format_valide"] = bool(val) and valid
        mf["corrige"] = corrected
        if not mf["format_valide"]:
            mf["confiance"] = round(mf["confiance"] * 0.5, 3)
    for k in ("nom_entreprise", "adresse"):
        f = res.get(k)
        if f:
            v = re.sub(r"\s[|¦]\s", " ", f["valeur"])                 # résidus de bordure de tableau
            if lang == "fr":                                           # confusion classique 1 / l
                v = re.sub(r"\bl(er|ère|ème)\b", r"1\1", v)
            f["valeur"] = v.strip(" |")
        if f and lang == "ar":   # Tesseract renvoie « , » ou « . » pour la virgule arabe « ، »
            f["valeur"] = re.sub(r"\s*[,.](?=\s|$)", "،", f["valeur"]).rstrip("،").strip()
    return res
