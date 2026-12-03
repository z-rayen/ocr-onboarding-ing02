# Résultats d'évaluation

_Généré par `src/evaluate.py` (jeu de test tenu à part : fiches aléatoires n° 2000+, tirages de dégradation n° 400+, jamais vus pendant la mise au point)._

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
| fiche_ar | 3 – photo dégradée | 80 % | 100 % | 20 % | 20 % | 0.022 |
| fiche_fr | 0 – numérique | 100 % | 100 % | 100 % | 100 % | 0.000 |
| fiche_fr | 1 – scan | 100 % | 100 % | 100 % | 100 % | 0.000 |
| fiche_fr | 2 – photo | 100 % | 100 % | 100 % | 100 % | 0.000 |
| fiche_fr | 3 – photo dégradée | 60 % | 100 % | 60 % | 40 % | 0.007 |

## C. Généralisation : 24 fiches aléatoires × 4 niveaux = 96 images par configuration

### C.1 Ablation (exact match par champ, toutes conditions confondues)

| Configuration | Langue | Nom | Matricule | Adresse | Fiche 100 % | CER moyen | Temps/doc |
|---|---|---|---|---|---|---|---|
| 1. Tesseract brut | ar | 56 % | 0 % | 0 % | 0 % | 0.554 | 0.7 s |
| 1. Tesseract brut | fr | 77 % | 62 % | 67 % | 56 % | 0.292 | 0.7 s |
| 2. + modèles mixtes (ara+eng) | ar | 56 % | 35 % | 0 % | 0 % | 0.473 | 0.8 s |
| 2. + modèles mixtes (ara+eng) | fr | 73 % | 65 % | 67 % | 56 % | 0.286 | 0.8 s |
| 3. + prétraitement image | ar | 77 % | 54 % | 0 % | 0 % | 0.254 | 1.0 s |
| 3. + prétraitement image | fr | 98 % | 94 % | 92 % | 85 % | 0.022 | 0.9 s |
| 4. complet (+ libellés flous, validation MF, re-OCR) | ar | 83 % | 92 % | 73 % | 67 % | 0.034 | 2.0 s |
| 4. complet (+ libellés flous, validation MF, re-OCR) | fr | 100 % | 98 % | 92 % | 90 % | 0.001 | 0.9 s |

### C.2 Pipeline complet par niveau d'acquisition

| Langue | Acquisition | Nom | Matricule | Adresse | Fiche 100 % | CER moyen |
|---|---|---|---|---|---|---|
| ar | 0 – numérique | 100 % | 100 % | 75 % | 75 % | 0.004 |
| ar | 1 – scan | 100 % | 100 % | 92 % | 92 % | 0.001 |
| ar | 2 – photo | 92 % | 100 % | 100 % | 92 % | 0.001 |
| ar | 3 – photo dégradée | 42 % | 67 % | 25 % | 8 % | 0.132 |
| fr | 0 – numérique | 100 % | 100 % | 100 % | 100 % | 0.000 |
| fr | 1 – scan | 100 % | 100 % | 100 % | 100 % | 0.000 |
| fr | 2 – photo | 100 % | 100 % | 100 % | 100 % | 0.000 |
| fr | 3 – photo dégradée | 100 % | 92 % | 67 % | 58 % | 0.004 |

### C.3 Erreurs du pipeline complet (extrait)

| Doc | Acq. | Champ | Attendu | Extrait | CER |
|---|---|---|---|---|---|
| rand_fr_2001 | 3 | adresse | 9 Avenue Taïeb Mhiri, Immeuble Yasmine, Bureau B4, 3000 Sfax | 9 Avenue Taleb Mhiri, Immeuble Yasmine, Bureau B4, 3000 Sfax | 0.02 |
| rand_fr_2004 | 3 | adresse | 115 Avenue Taïeb Mhiri, Immeuble El Amal, RDC, 1002 Tunis | 115 Avenue Taleb Mhiri, Immeuble El Amal, RDC, 1002 Tunis | 0.02 |
| rand_fr_2009 | 3 | adresse | 117 Rue Ibn Khaldoun, Immeuble Yasmine, RDC, 3000 Sfax | 117 Rue fbn Khaldoun, Immeuble Yasmine, RDC, 3000 Sfax | 0.02 |
| rand_fr_2010 | 3 | matricule_fiscal | 2773877J/P/P/000 | 2773877)/P/P/000 | 0.06 |
| rand_fr_2011 | 3 | adresse | 117 Rue Ibn Khaldoun, Résidence Les Oliviers, Bureau B4, 1002 Tunis | 117 Rue fbn Khaldoun, Résidence Les Oliviers, Bureau B4, 1002 Tunis | 0.01 |
| rand_ar_2000 | 3 | nom_entreprise | مؤسسة المدينة للنقل | مؤسسة المدينة للتقل | 0.05 |
| rand_ar_2000 | 3 | matricule_fiscal | 7074292N/P/P/000 | 7074292NI/PIPIOOO | 0.38 |
| rand_ar_2002 | 3 | adresse | 44 شارع الجمهورية، عمارة الأمل، 1002 تونس | 44 شارع الجمهورية، عمارة الأمل، i تونس 1002 | 0.22 |
| rand_ar_2003 | 0 | adresse | 79 نهج فلسطين، المركب التجاري، 3100 القيروان | 9 نهج فلسطين، المركب التجاري، 3100 القيروان | 0.02 |
| rand_ar_2003 | 1 | adresse | 79 نهج فلسطين، المركب التجاري، 3100 القيروان | 9 نهج فلسطين، المركب التجاري، 3100 القيروان | 0.02 |
| rand_ar_2003 | 3 | nom_entreprise | مؤسسة الياسمين للبرمجيات | مؤسسة الياسهين البرمجيات | 0.08 |
| rand_ar_2003 | 3 | adresse | 79 نهج فلسطين، المركب التجاري، 3100 القيروان | 9 لهج فلسطين، المركب التجاري، 3100 القيروان مؤسسة الياسهين البرمجيات | 0.61 |
| rand_ar_2004 | 3 | adresse | 115 شارع الجمهورية، المركب التجاري، 1002 تونس | 115 شارع الجعهورية، المركب التجاري، 1002 تونس | 0.02 |
| rand_ar_2005 | 3 | nom_entreprise | مؤسسة البحر الأزرق للتجارة | مؤممة البحر الأزرق للتجارة | 0.08 |
| rand_ar_2005 | 3 | adresse | 16 نهج علي البلهوان، إقامة الياسمين، 7000 بنزرت | 16 نهج علي البلهوان، إقامة الياسمين، 7000 بدزرت | 0.02 |
| rand_ar_2006 | 3 | adresse | 72 شارع الطاهر صفر، عمارة الأمل، 8000 نابل | 72 شارع الطاهر صفر، عمارة الأمل الأمل 8000 نابل | 0.14 |
| rand_ar_2007 | 3 | nom_entreprise | شركة السنبلة للنقل | شركة السئيلة للنقل | 0.11 |
| rand_ar_2007 | 3 | matricule_fiscal | 3169528Z/P/M/000 | 22# [| 00 | 0.81 |
| rand_ar_2007 | 3 | adresse | 75 شارع ابن خلدون، عمارة الأمل، 7000 بنزرت | 75 شارع لبن خلدون، عمارة الأمل، 7000 بدزرت | 0.05 |
| rand_ar_2008 | 0 | adresse | 73 زنقة المنجي سليم، عمارة النور، 5000 المنستير | 73 زنقة المند يم، عمارة النور، 5000 المنستير | 0.09 |
| rand_ar_2008 | 2 | nom_entreprise | مؤسسة الزيتونة للصناعات الغذائية | مؤمسة الزيتونة للصناعات الغذائية | 0.03 |
| rand_ar_2008 | 3 | nom_entreprise | مؤسسة الزيتونة للصناعات الغذائية | مؤسسة الزيتونة للصناعات الفذائية | 0.03 |
| rand_ar_2009 | 0 | adresse | 117 زنقة ابن خلدون، عمارة الأمل، 3000 صفاقس | 117 ذنقة ابن خلدون، عمارة الأمل، 3000 صفاقس | 0.02 |
| rand_ar_2009 | 3 | nom_entreprise | شركة الزيتونة للصناعات الغذائية | شركة الزيتونة للصداعات الغذائية | 0.03 |
| rand_ar_2009 | 3 | matricule_fiscal | 4926052J/N/M/000 | 222201011110000 | 0.69 |
| rand_ar_2009 | 3 | adresse | 117 زنقة ابن خلدون، عمارة الأمل، 3000 صفاقس | 117 زنقة ابن خلدون، عمارة الآملء 3000 صفاقس | 0.05 |
| rand_ar_2010 | 3 | matricule_fiscal | 2773877J/P/P/000 | None | 1.00 |
| rand_ar_2010 | 3 | adresse | 17 زنقة ابن رشيق، عمارة النور، 6000 قابس | 17 زئقة ابن feds عمارة النور، 6000 قايس | 0.17 |
| rand_ar_2011 | 3 | nom_entreprise | مؤسسة الزيتونة للصناعات الغذائية | مؤمسة الزيتونة للصناعات الغذائية | 0.03 |
| rand_ar_2011 | 3 | adresse | 117 نهج المنجي سليم، عمارة النور، 1002 تونس | نهج 117 المنجبي سليم، عمارة النور، 1002 تونس | 0.16 |
| fiche_fr | 3 | nom_entreprise | OLIVÉA DIGITAL SERVICES SARL | OLIVEA DIGITAL SERVICES SARL | 0.04 |
| fiche_fr | 3 | adresse | 27 Rue Ibn Khaldoun, Immeuble Yasmine, 2ème étage, 1002 Tunis Belvédère | 27 Rue Ibn Khaidoun, Immeuble Yasmine, 2ème étage, 1002 Tunis Belvédère | 0.01 |
| fiche_fr | 3 | adresse | 27 Rue Ibn Khaldoun, Immeuble Yasmine, 2ème étage, 1002 Tunis Belvédère | 27 Rue Ibn Khaïdoun, Immeuble Yasmine, 2ème étage, 1002 Tunis Belvédère | 0.01 |
| fiche_fr | 3 | nom_entreprise | OLIVÉA DIGITAL SERVICES SARL | OLIVEA DIGITAL SERVICES SARL | 0.04 |
| fiche_ar | 3 | adresse | 15 نهج الطاهر صفر، عمارة الأمل، 4000 سوسة | 15 نهج الطاهر صفر، عمارة الأمل، 4000 سوصة | 0.02 |
| fiche_ar | 3 | adresse | 15 نهج الطاهر صفر، عمارة الأمل، 4000 سوسة | 15 نهج الطاهر صفر، عمارة الأمل، 4000 صوسة | 0.02 |
| fiche_ar | 3 | nom_entreprise | شركة النخيل للحلول الرقمية | شركة الدخيل للحلول الرقمية | 0.04 |
| fiche_ar | 3 | adresse | 15 نهج الطاهر صفر، عمارة الأمل، 4000 سوسة | 15 نهج الطاهر صفر، عمارة الأمل، 4000 سوصة | 0.02 |
| fiche_ar | 3 | adresse | 15 نهج الطاهر صفر، عمارة الأمل، 4000 سوسة | 15 نهج الطاهر صفر.، عمارة الأمل، dug 4000 | 0.22 |

_39 champs erronés au total sur 408._


Détection de langue correcte : 98 % des images.
