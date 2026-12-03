# Onboarding intelligent par OCR : extraction de fiches d'entreprise (FR / AR)

Test technique, PFE **ING-02 – Onboarding intelligent par OCR**, AmbuLink.

**Objectif :** à partir d'une image de fiche d'entreprise, en français ou en arabe, extraire automatiquement
**le nom de l'entreprise**, **le matricule fiscal** et **l'adresse**, puis produire un **JSON**.

> Toutes les données (entreprises, personnes, numéros, adresses) sont **fictives** et générées par le code.

---

## 1. Résultats en bref

| | Français | Arabe |
|---|---|---|
| **Les 2 fiches du test** (image « scannée » livrée) | **3 / 3 champs exacts** | **3 / 3 champs exacts** |
| Mêmes fiches, 5 acquisitions aléatoires × 3 niveaux réalistes (numérique, scan, photo) | 100 % des champs | 100 % des champs |
| **Jeu de test tenu à part** : 12 fiches aléatoires / langue, conditions numérique → photo | **100 %** des champs, 100 % des fiches | **95 %** des champs, 86 % des fiches entièrement correctes |
| Même jeu, photo dégradée (flou, perspective, 100 dpi effectifs) | 86 % des champs | 44 % des champs |
| Temps moyen par document (CPU, 1 cœur) | ≈ 1 s | ≈ 2 s |

« Exact » signifie que la chaîne extraite est **strictement identique** à la vérité terrain (un seul caractère faux = erreur).
C'est la mesure qui compte pour l'onboarding. Le taux d'erreur par caractère (CER) est donné en complément dans
[`reports/resultats.md`](reports/resultats.md).

**Lecture honnête :** 6/6 sur les deux fiches livrées ne prouve presque rien, puisque je les ai eues sous les yeux pendant
toute la mise au point. Les chiffres qui comptent sont ceux du **jeu de test tenu à part** (§ 5).

![Ablation et robustesse](reports/ablation.png)

---

## 2. Les deux fiches

| Fiche française (`data/images/fiche_fr.png`) | Fiche arabe (`data/images/fiche_ar.png`) |
|---|---|
| <img src="data/images/fiche_fr.png" width="380"> | <img src="data/images/fiche_ar.png" width="380"> |

Pour se rapprocher d'un vrai dossier d'onboarding, les fiches contiennent volontairement des pièges :

* deux **mises en page** : tableau à bordures (FR) et lignes « libellé : valeur » de droite à gauche (AR) ;
* des **champs distracteurs** : *Identifiant RNE* (même préfixe que le matricule), *N° CNSS*, téléphone,
  *Adresse électronique* (qui commence par « Adresse »), dates ;
* un **cachet** bleu, un **filigrane** diagonal et une adresse **sur deux lignes** ;
* sur la fiche arabe, un **texte bidirectionnel** : arabe de droite à gauche, avec matricule, e-mail et chiffres latins.

La version livrée simule un **scan** (rotation, bruit, flou léger, JPEG). Les versions numériques propres sont dans
`data/images/*_numerique.png` et la vérité terrain dans `data/ground_truth/*.json`.

## 3. Sortie JSON

`python src/pipeline.py data/images/fiche_ar.png` produit `outputs/fiche_ar.json` :

```json
{
  "document": "fiche_ar.png",
  "langue_detectee": "ar",
  "nom_entreprise": "شركة النخيل للحلول الرقمية",
  "matricule_fiscal": "1593846P/B/M/000",
  "adresse": "15 نهج الطاهر صفر، عمارة الأمل، 4000 سوسة",
  "details": {
    "nom_entreprise": {
      "confiance": 0.92, "methode": "libellé", "libelle_detecte": "التسمية الاجتماعية"
    },
    "matricule_fiscal": {
      "confiance": 0.92, "methode": "libellé", "libelle_detecte": "المعرف الجبائي",
      "format_valide": true, "corrige": false
    },
    "adresse": {
      "confiance": 0.859, "methode": "libellé", "libelle_detecte": "عنوان المقر الاجتماعي"
    }
  },
  "meta": {"modele_tesseract": "ara+eng", "part_caracteres_arabes": 0.907,
           "angle_redressement": -0.1, "mots_relus_arabe": 1, "duree_s": 2.34}
}
```

Les trois champs demandés sont au premier niveau. Le bloc `details` sert à l'**intégration métier** : un champ
dont le format est invalide (`format_valide: false`), qui a été trouvé par motif plutôt que par libellé, ou dont la
confiance est faible peut être envoyé en **vérification humaine** au lieu d'être validé automatiquement.

---

## 4. Démarche

### 4.1 Choix techniques

| Option | Pourquoi je l'ai écartée ou retenue |
|---|---|
| API cloud (Azure Document Intelligence, Google Document AI) | Très performantes, mais des documents KYC partiraient chez un tiers, et le test évalue la démarche plutôt qu'un appel d'API. Je la garde comme référence de comparaison pour le PFE. |
| LLM multimodal (lecture de l'image → JSON) | Approche prometteuse, mais coûteuse, peu explicable, et sujette aux hallucinations sur les identifiants, ce qui est grave pour un matricule fiscal. |
| **Tesseract 5 (LSTM) + règles validées** ✅ | Open source, exécution locale, modèles `fra` et `ara` disponibles, comportement explicable. Les erreurs se diagnostiquent et se corrigent, et une base solide permet ensuite de mesurer ce qu'apporterait un modèle plus lourd. |

### 4.2 Pipeline

```
image
 ├─ 1. prétraitement    échelle · cachet (HSV) · fond · redressement · traits de tableau
 ├─ 2. langue           passe rapide ara+fra → part de lettres arabes
 ├─ 3. OCR Tesseract    fra+eng ou ara+eng (psm 4) → mots, boîtes, confiances
 ├─ 4. corrections AR   nombres relus en eng · mots arabes lus en latin relus en ara
 ├─ 5. extraction       libellés flous · adresse multi-ligne alignée sur sa colonne
 ├─ 6. validation       grammaire du matricule · re-OCR ciblé · vraisemblance
 └─ JSON
```

| Fichier | Rôle |
|---|---|
| `src/fiche_data.py` | contenu des 2 fiches + générateur de fiches aléatoires (évaluation) |
| `src/render.py` | rendu A4 200 dpi, rendu bidi arabe/latin, cachet, filigrane, simulation scan/photo |
| `src/preprocess.py` | prétraitement OpenCV |
| `src/ocr.py` | Tesseract, détection de langue, corrections croisées entre modèles |
| `src/extract.py` | ancrage sur libellés, continuation multi-lignes, validation du matricule, replis |
| `src/pipeline.py` | orchestration + CLI image → JSON |
| `src/evaluate.py` | métriques, ablation, jeu de test tenu à part |

### 4.3 Extraction : libellé d'abord, format ensuite

1. **Ancrage sur libellé.** Pour chaque ligne OCR, on cherche en tête un libellé connu (FR et AR, avec synonymes :
   *Dénomination sociale / Raison sociale*, *المعرف الجبائي / الرقم الجبائي*…) par correspondance floue
   (`rapidfuzz`). La comparaison se fait sur un texte normalisé : sans accents ni voyelles courtes, avec
   أ/إ/آ→ا, ى→ي, ة→ه. Le dictionnaire contient aussi les **libellés non ciblés**, pour qu'« Adresse électronique »
   ne soit pas pris pour « Adresse ».
2. **Valeur** = reste de la ligne. Pour l'adresse, on ajoute les lignes de **continuation** : proches verticalement,
   sans libellé et **alignées sur la colonne de la valeur** (bord gauche en FR, bord droit en AR).
3. **Validation du matricule fiscal** par sa grammaire : `7 chiffres + clé (lettre sauf I/O/U) / code TVA (A,P,B,D,N) /
   catégorie (M,P,C,N,E) / 3 chiffres`. Les confusions OCR sont corrigées **selon la position** : `O→0` dans la
   partie chiffres, `8→B` dans la partie lettres, `/` lu `I` ou `1`. Si le format reste invalide, la ligne est
   **relue seule** avec le modèle anglais et un alphabet restreint.
4. **Contrôles de vraisemblance** : une adresse contient un chiffre et pas de `@`. Si aucun libellé n'est trouvé,
   on se replie sur des motifs (motif du matricule, mot « Rue / نهج », forme juridique « SARL / شركة »), avec une
   confiance réduite.

---

## 5. Évaluation de la précision

### 5.1 Protocole

Évaluer sur deux images seulement ne mesure pas la précision, cela mesure ma capacité à ajuster des règles sur
deux exemples. J'ai donc construit trois niveaux d'évaluation :

* **A.** les 2 fiches livrées ;
* **B.** les 2 mêmes fiches sous **4 niveaux d'acquisition × 5 tirages** : numérique, scan, photo smartphone
  (perspective, éclairage non uniforme), photo dégradée (flou, ≈ 100 dpi, JPEG q40) ;
* **C.** **24 fiches aléatoires** (12 FR + 12 AR) × 4 niveaux = 96 images par configuration. Les noms, adresses,
  matricules, **libellés (synonymes), l'ordre des champs et la mise en page** sont tirés au hasard.

Pour éviter le surapprentissage, j'ai séparé les jeux de données :

| Jeu | Graines | Usage |
|---|---|---|
| Développement | fiches 0–11, dégradations 100+ | diagnostic des erreurs et mise au point des règles |
| Test v1 | fiches 1000+, dégradations 200+ | première mesure « aveugle » ([`reports/resultats_test_v1.md`](reports/resultats_test_v1.md)) |
| **Test v2** | fiches 2000+, dégradations 400+ | mesure finale, après corrections ([`reports/resultats.md`](reports/resultats.md)) |

Le test v1 a révélé une **régression** : une règle ajoutée sur le jeu de développement remplaçait parfois un vrai
code postal par un mot arabe (« 6000 قابس » → « قابس قابس »). Je l'ai corrigée en exigeant l'**accord des deux
modèles** avant de toucher à un nombre. Comme les données du test v1 étaient alors « vues », la mesure finale est faite
sur un **nouveau** jeu (v2). Les deux résultats sont publiés.

### 5.2 Ablation (test v2, % de champs exacts, toutes conditions confondues)

| Configuration | FR | AR |
|---|---|---|
| 1. Tesseract brut (`fra` ou `ara`, aucun prétraitement) | 69 % | 19 % |
| 2. + modèles mixtes (`fra+eng`, `ara+eng`) | 68 % | 31 % |
| 3. + prétraitement image | 94 % | 44 % |
| **4. complet** (+ libellés flous, corrections bilingues, validation et re-OCR du matricule) | **97 %** | **83 %** |

* Pour le **français**, le gain vient surtout du **prétraitement** : redressement, suppression du cachet et des
  bordures de tableau.
* Pour l'**arabe**, le gain vient surtout du **post-traitement bilingue**. Tesseract brut ne lit correctement
  *aucun* matricule (0 %) et *aucune* adresse (0 %), parce qu'ils contiennent des caractères latins.

### 5.3 Pipeline complet par champ (test v2)

| | Nom | Matricule | Adresse | Fiche 100 % correcte |
|---|---|---|---|---|
| FR – numérique / scan / photo | 100 % | 100 % | 100 % | 100 % |
| FR – photo dégradée | 100 % | 92 % | 67 % | 58 % |
| AR – numérique / scan / photo | 97 % | 100 % | 89 % | 86 % |
| AR – photo dégradée | 42 % | 67 % | 25 % | 8 % |

Langue correctement détectée sur 98 % des images.

---

## 6. Difficultés rencontrées

Chaque difficulté suit le même schéma : **symptôme observé → cause → solution → effet mesuré**.

**1. Le matricule fiscal est en caractères latins dans un document arabe.**
Le modèle `ara` lit `1593846P/B/M/000` comme `75/8/1//000 1593846`. Il ne connaît pas les lettres latines, et le
sens de lecture inverse l'ordre des segments.
→ Passage aux modèles combinés `ara+eng` (matricule AR : 0 % → 35 % sur le jeu de test), puis validation par grammaire et **re-OCR
ciblé** de la ligne avec le modèle `eng` et un alphabet restreint (→ 92 %).

**2. Le mélange `ara+eng` crée l'erreur inverse.**
Des mots arabes peu nets sont « lus » par le modèle anglais : `صفر` → `yao`, `زنقة` → `2835`, `الأمل،` → `«Jol`.
→ Pour une ligne arabe, chaque mot court non arabe est **relu avec le modèle `ara` seul sur toute la ligne** (le
modèle LSTM a besoin du contexte), puis remplacé par le mot arabe qui occupe la même position. Ce remplacement n'a lieu
que si `ara` y voit clairement des lettres arabes et si les deux modèles ne s'accordent pas sur un nombre.

**3. Les nombres latins en début de ligne arabe disparaissent, avec une confiance de 95 %.**
`4000 سوسة` devient `0 سوسة`, et Tesseract annonce **95 % de confiance** sur ce « 0 ». Le score de confiance de
Tesseract n'est donc **pas** un détecteur d'erreur fiable.
→ **Vote entre modèles** : la ligne est relue avec `eng`. La lecture latine d'un nombre est retenue si elle est plus
complète et qu'elle n'empiète pas sur un mot arabe voisin. Sinon, il faut un entier lu avec plus de 85 % de confiance
qui contient la lecture arabe (cette garde évite `97` → `243.97`).

**4. Bidirectionnalité et ponctuation arabe.**
Tesseract insère des marques invisibles LRM/RLM autour du latin, renvoie la virgule arabe `،` sous forme `,` ou
`.`, et inverse l'ordre des groupes d'un numéro de téléphone (`+216 73 000 222` → `222 000 73 216+`).
→ Nettoyage des marques bidi à la source, normalisation de la ponctuation dans les valeurs arabes. Le téléphone
n'est pas un champ cible, mais le problème est noté pour la suite.

**5. Libellés proches ou partiellement lus.**
« Adresse » / « Adresse électronique », « Identifiant RNE » / « Identifiant fiscal ». En baissant le seuil flou pour
tolérer les libellés abîmés, j'ai fait prendre l'Identifiant RNE pour le matricule. Je l'ai repéré grâce à
l'évaluation.
→ Score de sélection = **similarité d'abord**, longueur du libellé ensuite. Le dictionnaire contient aussi les
libellés **non ciblés**, et un second candidat de matricule est accepté s'il est valide alors que le premier ne l'est
pas.

**6. Éléments graphiques : bordures de tableau, cachet, filigrane, inclinaison.**
Les bordures sont lues comme `|` ou `I`, le cachet chevauche le texte, la photo est inclinée et mal éclairée.
→ Suppression des traits par ouverture morphologique, du cachet par seuillage HSV (encre claire et saturée), du fond
par division par une estimation morphologique, redressement par maximisation de la variance du profil de
projection. Effet : FR de 68 % à 94 %.

**7. Erreurs OCR résiduelles en français.**
Accents sur les majuscules (`É` → `E` : `DOUGGA ENERGIES`), confusion `1/l` (`1er` → `ler`), `Ibn` → `fbn`
sur photo dégradée.
→ Correction ciblée de `ler/1er` uniquement. Les accents sur majuscules restent une limite : il faudrait un lexique ou
un modèle de langue.

**8. Générer les fiches arabes a aussi été un problème.**
Les polices arabes libres disponibles (Noto Naskh, Amiri) ne contiennent **pas les chiffres latins**, et Pillow ne
gère pas les polices de repli.
→ Petit moteur bidi : découpage de chaque ligne en segments arabes et latins, placés de droite à gauche, avec mise en
forme des lettres arabes par `libraqm`.

---

## 7. Limites (à connaître avant de lire les chiffres)

* **Données synthétiques.** Les fiches aléatoires partagent la même famille de mises en page et de polices.
  Les vrais documents tunisiens (extrait RNE, attestation fiscale, patente) seront plus variés : tampons sur le texte,
  écriture manuscrite, photocopies de photocopies. Les chiffres ci-dessus sont des **bornes optimistes**.
* **Dictionnaire de libellés.** Les synonymes testés viennent du même dictionnaire que celui de l'extracteur. Un
  libellé inconnu ne passe que par les replis par motif.
* **Clé de contrôle du matricule.** Je valide la *forme* (grammaire), pas la *clé de contrôle* : je n'ai pas
  vérifié l'algorithme officiel et je ne voulais pas l'inventer.
* **L'arabe sur photo dégradée reste insuffisant** (8 % de fiches entièrement correctes). C'est la limite du modèle
  Tesseract `ara` sur des images basse résolution.

## 8. Pistes pour le PFE

1. **Constituer un jeu réel annoté**, même petit (50 à 100 documents anonymisés), et garder ce banc d'évaluation
   comme référence de non-régression.
2. **Comparer les moteurs OCR à protocole identique** : Tesseract, PaddleOCR (modèle arabe), EasyOCR, une API cloud,
   un modèle multimodal (Qwen2-VL, Donut ou LayoutLMv3 affiné) dont la sortie JSON serait contrainte par un schéma.
3. **Validation croisée métier** : cohérence code postal ↔ gouvernorat, vérification du matricule auprès d'un
   registre, comparaison avec les données saisies par l'entreprise.
4. **Humain dans la boucle** : calibrer un score de confiance qui *prédit réellement* les erreurs (la confiance
   Tesseract seule ne suffit pas, cf. difficulté 3), puis envoyer en vérification uniquement les champs douteux.
5. **Qualité à la capture** : contrôle du flou, de la résolution et du cadrage côté application mobile, avant l'OCR.
   L'écart entre « photo » et « photo dégradée » montre que c'est le levier le plus rentable.

---

## 9. Reproduire

```bash
# Prérequis système : Tesseract 5 avec les langues fra, ara, eng
sudo apt install tesseract-ocr tesseract-ocr-fra tesseract-ocr-ara
pip install -r requirements.txt

python src/generate_fiches.py                     # 1. images + vérité terrain
python src/pipeline.py data/images/fiche_fr.png data/images/fiche_ar.png -o outputs   # 2. extraction -> JSON
python src/evaluate.py --quick                    # 3a. évaluation rapide (jeu de développement, ~2 min)
python src/evaluate.py --test-base 2000           # 3b. évaluation complète (jeu de test, ~6 min sur 2 cœurs)
```

Environnement de développement : Python 3.13, Tesseract 5.3.4, OpenCV 4, Pillow + libraqm.

```
├── assets/fonts/          polices libres (Liberation, Noto Naskh Arabic, Amiri – licence OFL)
├── data/images/           fiches livrées (scan) + versions numériques
├── data/ground_truth/     vérité terrain JSON
├── data/samples/          aperçu des 4 niveaux d'acquisition
├── outputs/               JSON produits par le pipeline
├── reports/               résultats détaillés, graphique, mesures brutes, rapport PDF
└── src/                   code
```
