# Résultats d'évaluation

_Généré par `src/evaluate.py` (jeu de test tenu à part : fiches aléatoires n° 1000+, tirages de dégradation n° 200+, jamais vus pendant la mise au point)._

## A. Les 2 fiches du test (image « scannée » livrée)

| Fiche | Champ | Attendu | Extrait | Exact | CER |
|---|---|---|---|---|---|
| fiche_fr | nom_entreprise | OLIVÉA DIGITAL SERVICES SARL | OLIVÉA DIGITAL SERVICES SARL | ✅ | 0.000 |
| fiche_fr | matricule_fiscal | 1847293K/A/M/000 | 1847293K/A/M/000 | ✅ | 0.000 |
| fiche_fr | adresse | 27 Rue Ibn Khaldoun, Immeuble Yasmine, 2ème étage, 1002 Tunis Belvédère | 27 Rue Ibn Khaldoun, Immeuble Yasmine, 2ème étage, 1002 Tunis Belvédère | ✅ | 0.000 |
| fiche_ar | nom_entreprise | شركة النخيل للحلول الرقمية | شركة النخيل للحلول الرقمية | ✅ | 0.000 |
| fiche_ar | matricule_fiscal | 1593846P/B/M/000 | 1593846P/B/M/000 | ✅ | 0.000 |
| fiche_ar | adresse | 15 نهج الطاهر صفر، عمارة الأمل، 4000 سوسة | 15 نهج الطاهر صفر، عمارة الأمل، 4000 سوسة | ✅ | 0.000 |

**Précision (exact match) : 6/6 champs.**

## B. Mêmes fiches, conditions d'acquisition variables (5 tirages par niveau)

| Fiche | Acquisition | Nom | Matricule | Adresse | Fiche 100 % correcte | CER moyen |
|---|---|---|---|---|---|---|
| fiche_ar | 0 – numérique | 100 % | 100 % | 100 % | 100 % | 0.000 |
| fiche_ar | 1 – scan | 100 % | 100 % | 100 % | 100 % | 0.000 |
| fiche_ar | 2 – photo | 100 % | 100 % | 100 % | 100 % | 0.000 |
| fiche_ar | 3 – photo dégradée | 60 % | 100 % | 20 % | 0 % | 0.044 |
| fiche_fr | 0 – numérique | 100 % | 100 % | 100 % | 100 % | 0.000 |
| fiche_fr | 1 – scan | 100 % | 100 % | 100 % | 100 % | 0.000 |
| fiche_fr | 2 – photo | 80 % | 100 % | 80 % | 80 % | 0.003 |
| fiche_fr | 3 – photo dégradée | 100 % | 100 % | 60 % | 60 % | 0.002 |

## C. Généralisation : 24 fiches aléatoires × 4 niveaux = 96 images par configuration

### C.1 Ablation (exact match par champ, toutes conditions confondues)

| Configuration | Langue | Nom | Matricule | Adresse | Fiche 100 % | CER moyen | Temps/doc |
|---|---|---|---|---|---|---|---|
| 1. Tesseract brut | ar | 52 % | 0 % | 0 % | 0 % | 0.609 | 0.7 s |
| 1. Tesseract brut | fr | 71 % | 65 % | 62 % | 58 % | 0.324 | 0.6 s |
| 2. + modèles mixtes (ara+eng) | ar | 52 % | 44 % | 0 % | 0 % | 0.501 | 0.8 s |
| 2. + modèles mixtes (ara+eng) | fr | 71 % | 65 % | 60 % | 56 % | 0.317 | 0.8 s |
| 3. + prétraitement image | ar | 79 % | 67 % | 2 % | 2 % | 0.243 | 1.0 s |
| 3. + prétraitement image | fr | 90 % | 94 % | 85 % | 77 % | 0.060 | 0.9 s |
| 4. complet (+ libellés flous, validation MF, re-OCR) | ar | 85 % | 94 % | 67 % | 62 % | 0.050 | 1.7 s |
| 4. complet (+ libellés flous, validation MF, re-OCR) | fr | 96 % | 96 % | 85 % | 81 % | 0.013 | 0.9 s |

### C.2 Pipeline complet par niveau d'acquisition

| Langue | Acquisition | Nom | Matricule | Adresse | Fiche 100 % | CER moyen |
|---|---|---|---|---|---|---|
| ar | 0 – numérique | 100 % | 100 % | 75 % | 75 % | 0.004 |
| ar | 1 – scan | 100 % | 100 % | 100 % | 100 % | 0.000 |
| ar | 2 – photo | 100 % | 100 % | 58 % | 58 % | 0.011 |
| ar | 3 – photo dégradée | 42 % | 75 % | 33 % | 17 % | 0.184 |
| fr | 0 – numérique | 100 % | 100 % | 83 % | 83 % | 0.001 |
| fr | 1 – scan | 100 % | 100 % | 92 % | 92 % | 0.001 |
| fr | 2 – photo | 100 % | 100 % | 100 % | 100 % | 0.000 |
| fr | 3 – photo dégradée | 83 % | 83 % | 67 % | 50 % | 0.049 |

### C.3 Erreurs du pipeline complet (extrait)

| Doc | Acq. | Champ | Attendu | Extrait | CER |
|---|---|---|---|---|---|
| rand_fr_1000 | 3 | nom_entreprise | SOCIÉTÉ ATLAS AGRO SA | SOCIETE ATLAS AGRO SA | 0.10 |
| rand_fr_1000 | 3 | adresse | 26 Rue de Palestine, Résidence Les Oliviers, RDC, 6000 Gabès | 26 Rue de Palestine, Résidence Les Oliviers, RDC, 6000 Gabés Dessiesiion sociale SOCIETE ATLAS AGRO SA | 0.72 |
| rand_fr_1003 | 3 | matricule_fiscal | 7853778Q/D/M/000 | 2853778Q/D/M/000 | 0.06 |
| rand_fr_1006 | 0 | adresse | 52 Rue Ibn Khaldoun, Immeuble El Amal, 1er étage, 4000 Sousse | 52 Rue Ibn Khaldoun, Immeuble EI Amal, 1er étage, 4000 Sousse | 0.02 |
| rand_fr_1006 | 3 | matricule_fiscal | 5037039L/A/P/000 | 507039L/A/P/000 | 0.06 |
| rand_fr_1007 | 3 | nom_entreprise | DOUGGA ÉNERGIES SUARL | DOUGGA ENERGIES SUARL | 0.05 |
| rand_fr_1007 | 3 | adresse | 94 Rue Ibn Khaldoun, Immeuble Yasmine, RDC, 7000 Bizerte | 94 Rue Ibn Khaidoun, Immeuble Yasmine, RDC, 7000 Bizerte | 0.02 |
| rand_fr_1009 | 3 | adresse | 26 Avenue Habib Thameur, Bloc C, 2ème étage, 8000 Nabeul | 26 Avenue Habib Thameur, Bloc C, 2éme étage, 8000 Nabeul | 0.02 |
| rand_fr_1011 | 0 | adresse | 85 Rue Ali Belhouane, Bloc C, 1er étage, 6000 Gabès | 85 Rue Ali Belhouane, Bloc C, 1er étage, 6000 Gabés | 0.02 |
| rand_fr_1011 | 1 | adresse | 85 Rue Ali Belhouane, Bloc C, 1er étage, 6000 Gabès | 85 Rue Ali Belhouane, Bloc C, 1er étage, 6000 Gabés | 0.02 |
| rand_fr_1011 | 3 | adresse | 85 Rue Ali Belhouane, Bloc C, 1er étage, 6000 Gabès | 85 Rue Ali Belhouane, Bloc C, 1er étage, 6000 Gabès ermiration ETS JASMIN LOGISTIQUE SARL | 0.75 |
| rand_ar_1000 | 2 | adresse | 26 زنقة الجمهورية، إقامة الياسمين، 6000 قابس | 26 زنقة الجمهورية، إقامة الياسمين، قابس قابس | 0.09 |
| rand_ar_1000 | 3 | nom_entreprise | شركة الزيتونة للبرمجيات |  | 1.00 |
| rand_ar_1000 | 3 | matricule_fiscal | 6165172T/D/P/000 |  | 1.00 |
| rand_ar_1000 | 3 | adresse | 26 زنقة الجمهورية، إقامة الياسمين، 6000 قابس | None | 1.00 |
| rand_ar_1001 | 0 | adresse | 92 زنقة الطاهر صفر، إقامة الياسمين، 6000 قابس | 92 زنقة الطاهر إقامة إقامة الياسمين، 6000 قابس | 0.11 |
| rand_ar_1001 | 2 | adresse | 92 زنقة الطاهر صفر، إقامة الياسمين، 6000 قابس | 92 زنقة الطاهر صفر، إقامة الياسمين، قابس قابس | 0.09 |
| rand_ar_1001 | 3 | nom_entreprise | شركة النخيل للحلول الرقمية | شركة النخيل للحلول الرفعية | 0.08 |
| rand_ar_1001 | 3 | adresse | 92 زنقة الطاهر صفر، إقامة الياسمين، 6000 قابس | 92 زنقة الطاهر صفر.، إظاعة الياسمين، 6000 قابس | 0.07 |
| rand_ar_1002 | 3 | adresse | 29 نهج فلسطين، عمارة الأمل، 8000 نابل | 29 نهج فلسطين، عمارة الأمل، 0 نابل | 0.08 |
| rand_ar_1003 | 3 | nom_entreprise | مؤسسة الياسمين الفلاحية | مؤسسة الياسهين الفلاحية | 0.04 |
| rand_ar_1004 | 3 | nom_entreprise | مؤسسة الياسمين للصناعات الغذائية | الاجتداعية مؤسسة الياسعين للصناعات الفذائية | 0.41 |
| rand_ar_1004 | 3 | adresse | 19 زنقة ابن خلدون، إقامة الياسمين، 1002 تونس | 19 زنقة ابن خلدون، إقامة الياسمين، 1002 تونس ش وأس المال 50000 دينار | 0.55 |
| rand_ar_1005 | 2 | adresse | 104 نهج ابن خلدون، عمارة النور، 8000 نابل | 104 نهج ابن خلدون، عمارة النور، نابل نابل | 0.10 |
| rand_ar_1007 | 0 | adresse | 5 شارع الطاهر صفر، إقامة الياسمين، 1002 تونس | 5 شارع الطاهر صفر إقامة الياسمين، 1002 تونس | 0.02 |
| rand_ar_1007 | 3 | nom_entreprise | شركة السنبلة للاستشارات | شركة السنيلة الاستشارات | 0.09 |
| rand_ar_1007 | 3 | adresse | 5 شارع الطاهر صفر، إقامة الياسمين، 1002 تونس | عنوان العقر placed!: 5 شارع الطاهر صفر، إقامة الياسمين | 0.73 |
| rand_ar_1008 | 3 | nom_entreprise | مؤسسة النخيل للبرمجيات | مؤسسة التخيل للبرمجيات | 0.05 |
| rand_ar_1009 | 0 | adresse | 26 زنقة الحبيب ثامر، المركب التجاري، 8000 نابل | 6 زنقة الحبيب ثامر، المركب التجاري، 8000 نابل | 0.02 |
| rand_ar_1009 | 2 | adresse | 26 زنقة الحبيب ثامر، المركب التجاري، 8000 نابل | 26 زنقة الحبيب ثامر، المركب التجاري، نابل نابل | 0.09 |
| rand_ar_1009 | 3 | nom_entreprise | مؤسسة الياسمين للحلول الرقمية | مؤمسة الياسمين للحلول الرقمية | 0.03 |
| rand_ar_1009 | 3 | adresse | 26 زنقة الحبيب ثامر، المركب التجاري، 8000 نابل | 26 زنقة الحبيب تامر، المركب التجاري، نابل نابل | 0.11 |
| rand_ar_1010 | 2 | adresse | 74 زنقة المنجي سليم، المركب التجاري، 7000 بنزرت | 4 زنقة المنجي سليم، المركب التجاري، 7000 بنزرت | 0.02 |
| rand_ar_1010 | 3 | matricule_fiscal | 9381666F/P/N/000 | 938:1666F/P/N/000 | 0.06 |
| rand_ar_1010 | 3 | adresse | 74 زنقة المنجي سليم، المركب التجاري، 7000 بنزرت | 0 74 زنقة المنجي صليم، المركب التجاري، 7000 بدزرت Stal! yal 50000 دينار | 0.55 |
| rand_ar_1011 | 3 | matricule_fiscal | 5406276Y/D/E/000 | §406276Y/D/E/000 | 0.06 |
| rand_ar_1011 | 3 | adresse | 85 شارع فلسطين، عمارة الأمل، 6000 قابس | فلسطين، شارع فلسطين، عمارة الأمل، 6000 قابس مؤسسة قرطاج للتجارة | 0.71 |
| fiche_fr | 2 | nom_entreprise | OLIVÉA DIGITAL SERVICES SARL | OLIVEA DIGITAL SERVICES SARL | 0.04 |
| fiche_fr | 2 | adresse | 27 Rue Ibn Khaldoun, Immeuble Yasmine, 2ème étage, 1002 Tunis Belvédère | 27 Rue Ibn Khaldoun, Immeuble Yasmine, 2ème étage, 1002 Tunis Belvédére | 0.01 |
| fiche_fr | 3 | adresse | 27 Rue Ibn Khaldoun, Immeuble Yasmine, 2ème étage, 1002 Tunis Belvédère | 27 Rue Iba Khaldoun, Immeuble Yasmine, 2ème étage, 1002 Tunis Belvédère | 0.01 |

_47 champs erronés au total sur 408._


Détection de langue correcte : 96 % des images.
