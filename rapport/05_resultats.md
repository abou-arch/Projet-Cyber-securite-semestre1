# 5. Résultats

*Rôle B. Jeu `Win32_top10` dédoublonné : 100 000 fichiers en train (dont 15 000 de
validation), 30 948 en test. Chiffres tirés de `results/metrics.json`,
`results/evaluation.json` et `results/synthese.json`, produits par `scripts/train.py`,
`scripts/evaluate.py` et `scripts/synthese.py` sur le modèle final (calcul du 17/11, refait à
l'identique sur la branche `Abou` le 19/11).*

## 5.1 Scores globaux

**Tableau 5.1 – Comparaison des modèles sur la validation temporelle (15 000 fichiers les plus
récents du train).** Durée : apprentissage sur 85 000 fichiers et prédiction, sur un même
même machine.

| Modèle | F1 macro | Exactitude | Exactitude équilibrée | Durée |
|---|---:|---:|---:|---:|
| `dummy` | 0,000 | 0,001 | 0,100 | < 1 s |
| `rf_200_depth20` | 0,955 | 0,977 | 0,963 | 178 s |
| `rf_300_depth_none` | 0,951 | 0,979 | 0,966 | 112 s |
| **`hgb_lr0.1_leaves31`** | **0,962** | **0,979** | **0,968** | 747 s |
| `hgb_lr0.05_leaves63` | 0,956 | 0,978 | 0,968 | 794 s |
| `lightgbm` (41 arbres) | 0,960 | 0,979 | 0,968 | 272 s |

Le plancher (`dummy`) répond toujours berbew : il n'en reste presque aucun dans les dernières
semaines du train, d'où un F1 macro quasi nul. Tous les autres modèles se tiennent dans un écart
d'à peine plus d'un point de F1 macro (de 0,951 à 0,962). Les trois modèles de *gradient boosting* devancent
légèrement les deux forêts.

**Modèle retenu : `hgb_lr0.1_leaves31`** (HistGradientBoosting, taux d'apprentissage 0,1,
31 feuilles par arbre), meilleur F1 macro de validation (0,962). LightGBM le suit de près
(0,960) en presque trois fois moins de temps : c'est une alternative raisonnable si le temps de
calcul compte.

**Tableau 5.2 – Modèle final, réentraîné sur les 100 000 fichiers du train, évalué une seule fois
sur le test (30 948 fichiers).**

| Mesure | Valeur |
|---|---:|
| F1 macro | **0,917** |
| F1 macro sans sinowal (familles d'au moins 30 fichiers du test) | **0,966** |
| Exactitude | 0,982 |
| Exactitude équilibrée | 0,918 |
| Fichiers mal classés | 561 sur 30 948 (1,8 %) |
| Temps d'entraînement (100 000 fichiers) | 516 s |

Le F1 macro passe de 0,962 en validation à 0,917 sur le test. Presque tout cet écart vient de
sinowal : sans elle, le F1 macro du test (0,966) est au niveau de la validation. Sur les
familles assez représentées pour être mesurées, le modèle ne perd donc rien entre la fin du
train et les 12 semaines du test.

**Stabilité.** Réentraîné avec trois autres graines (0, 1 et 2), le modèle obtient un F1 macro de
0,913 à 0,922, soit **0,918 ± 0,004** (moyenne ± écart-type), et une exactitude de
0,982 ± 0,0004 (`results/stabilite.csv`). L'exactitude ne bouge presque pas : les variations du
F1 macro viennent donc de quelques fichiers des petites familles, sans doute surtout de sinowal,
dont chaque fichier pèse lourd dans la moyenne. L'écart
entre les deux meilleurs modèles du tableau 5.1 (0,002) est donc bien plus petit que le bruit dû
à la graine : le
choix entre HistGradientBoosting et LightGBM n'est pas tranché nettement.

## 5.2 Résultats par famille

**Tableau 5.3 – Précision, rappel et F1 par famille sur le test (modèle final).**

| Famille | Fichiers du test | Précision | Rappel | F1 |
|---|---:|---:|---:|---:|
| berbew | 10 000 | 0,999 | 0,997 | 0,998 |
| cosmu | 4 781 | 0,999 | 0,990 | 0,994 |
| upatre | 3 215 | 0,993 | 0,981 | 0,987 |
| expiro | 3 983 | 0,988 | 0,976 | 0,982 |
| glupteba | 1 706 | 0,976 | 0,962 | 0,969 |
| sfone | 66 | 1,000 | 0,924 | 0,961 |
| wacatac | 6 119 | 0,941 | 0,971 | 0,956 |
| flystudio | 956 | 0,946 | 0,935 | 0,941 |
| grandoreiro | 113 | 0,935 | 0,885 | 0,909 |
| sinowal | 9 | 0,417 | 0,556 | 0,476 |

Huit familles sur dix dépassent 0,94 de F1. berbew et cosmu sont reconnues presque parfaitement.
Les plus faibles sont grandoreiro (0,909) et surtout sinowal (0,476), deux des trois familles
presque absentes du test.

![Figure 5.1](../results/figures/B_matrice_confusion.png)

*Figure 5.1 – Matrice de confusion normalisée par ligne du modèle final (test) : pour chaque
famille réelle, la répartition des familles prédites.*

**Presque toutes les erreurs passent par wacatac.** La figure 5.1 a une seule colonne hors
diagonale bien visible : celle de wacatac. Sur les 561 erreurs du test, **545 (97 %)**
concernent wacatac : 370 fichiers d'autres familles rangés dans wacatac, et 175 wacatac rangés
ailleurs. Les paires les plus fréquentes sont :

- expiro → wacatac : 91 fichiers (2,3 % des expiro) ;
- glupteba → wacatac : 65 (3,8 %) ;
- flystudio → wacatac : 59 (6,2 %) ;
- upatre → wacatac : 52 (1,6 %) ;
- cosmu → wacatac : 50 (1,0 %) ;
- dans l'autre sens, wacatac → flystudio (49), → expiro (41), → glupteba (39).

En proportion, ce sont les petites familles qui perdent le plus vers wacatac : sinowal (4 sur 9),
grandoreiro (13 sur 113, soit 11,5 %) et sfone (5 sur 66, soit 7,6 %). Ce résultat est cohérent
avec la section 2.6 : wacatac est un nom de détection **générique**, donné à des malwares variés,
avec une étiquette presque toujours peu sûre (confiance médiane 0,13). Une partie de ces
« erreurs » est donc sans doute un désaccord d'étiquetage plutôt qu'une vraie faute du modèle :
un fichier étiqueté wacatac peut très bien être un glupteba ou un flystudio. La section 6.4
cherche quelles features rapprochent ces familles.

**sinowal.** Sur ses 9 fichiers du test, 5 sont reconnus et 4 sont rangés dans wacatac. À
l'inverse, 7 fichiers d'autres familles sont prédits sinowal (4 wacatac, 2 expiro, 1 flystudio).
Avec si peu de fichiers, son F1 de 0,476 ne permet pas de conclure sur la famille.

![Figure 5.2](../results/figures/B_f1_selon_effectif_test.png)

*Figure 5.2 – F1 de chaque famille sur le test, selon son nombre de fichiers dans le test
(échelle logarithmique).*

**Effectifs.** Toutes les familles ont 10 000 fichiers d'entraînement : le nombre d'exemples
d'entraînement n'explique donc pas les écarts de F1 (une corrélation n'a pas de sens ici). La
figure 5.2 montre en revanche que les deux familles les plus faibles ont **très peu de fichiers
dans le test** : sinowal (9) et grandoreiro (113). Le lien n'est pas automatique : sfone, avec
66 fichiers, obtient 0,961. Ce sont aussi des familles actives
au début du train et presque disparues dans le test (section 2.5) : le modèle les a apprises sur
des fichiers anciens.

## 5.3 Dérive temporelle

![Figure 5.3](../results/figures/B_score_par_semaine.png)

*Figure 5.3 – F1 macro et exactitude du modèle final, semaine par semaine sur le test. Les barres
grises donnent le nombre de fichiers de chaque semaine.*

Sur les 13 semaines du test (du 16/09 au 15/12/2024), le F1 macro brut va de 0,975 (semaine du
16/09) à 0,944 (semaine du 09/12), avec une pente de **−0,005 par semaine**. Mais il présente
trois creux nets : 0,862 (semaine du 14/10), 0,868 (25/11) et 0,892 (02/12). Pendant ce temps,
l'**exactitude reste entre 0,978 et 0,989** toutes les semaines.

![Figure 5.4](../results/figures/B_score_par_semaine_robuste.png)

*Figure 5.4 – F1 macro par semaine : avec toutes les familles présentes (pointillés), et avec les
seules familles d'au moins 20 fichiers dans la semaine (trait plein).*

Ces creux ne traduisent pas une baisse du modèle. Le F1 macro d'une semaine compte toutes les
familles présentes, même avec un seul fichier. Or une famille représentée par un fichier mal
classé a un F1 de 0, qui pèse autant que berbew et ses centaines de fichiers. C'est ce qui se
passe la semaine du 14/10 (un seul sfone, mal classé) et celle du 25/11 (un seul sinowal, mal
classé). Si l'on ne garde, chaque semaine, que les familles d'au moins 20 fichiers (figure 5.4),
le F1 macro reste **entre 0,961 et 0,985**, et sa pente devient nulle (+0,0001 par semaine).

**Conclusion sur la dérive.** Sur trois mois, nous ne mesurons **pas de dégradation** pour les
familles bien représentées : le score de validation (0,962, fin du train) et celui du test sans
sinowal (0,966) sont du même niveau, et le score par semaine ne baisse pas. La dérive temporelle
se voit surtout ailleurs : dans la **composition** du flux. Des familles disparaissent presque
(sfone, grandoreiro, sinowal) et, pour celles-ci, le modèle s'appuie sur des fichiers anciens qui
ressemblent moins aux nouveaux (section 2.6). Trois mois restent une période courte : sur un an,
ou face à de nouvelles versions d'une famille, la baisse pourrait être plus nette.

## 5.4 Variante : étiquettes plus sûres

Nous avons réentraîné le même modèle sur la **variante A** : mêmes 10 familles, mais seulement les
fichiers dont l'étiquette a une confiance ≥ 0,5 (section 2.6, tableau 2.5). Son train ne compte
plus que 60 732 fichiers, très déséquilibrés (148 wacatac, 761 sinowal, 1 052 grandoreiro), et
son test 21 546 fichiers.

**Tableau 5.4 – Modèle de base et modèle de la variante, sur les deux tests.**

| Modèle (train) | Test | F1 macro | Exactitude | Exactitude équilibrée |
|---|---|---:|---:|---:|
| Base (100 000) | test complet (30 948) | **0,917** | 0,982 | 0,918 |
| Variante A (60 732) | test complet (30 948) | 0,691 | 0,836 | 0,832 |
| Variante A (60 732) | test de la variante (21 546) | 0,807 | 0,990 | 0,823 |
| Base (100 000) | test de la variante (21 546) | **0,859** | **0,995** | **0,890** |

![Figure 5.5](../results/figures/B_bruit_etiquettes.png)

*Figure 5.5 – Scores du modèle de base et du modèle appris sur les seules étiquettes sûres, sur
les deux tests.*

**Retirer les étiquettes peu sûres n'aide pas.** Même sur le test à étiquettes sûres, le modèle
de base fait mieux (F1 macro 0,859) que le modèle appris sur la variante (0,807). Sur le test
complet, la variante s'effondre (0,691) : elle n'a vu que 148 wacatac et ne sait plus reconnaître
cette famille, qui forme 20 % du test. Les étiquettes « peu sûres » apportent donc surtout des
**exemples utiles** : les filtrer retire presque entièrement wacatac, sinowal et grandoreiro.

Attention aux comparaisons : le test de la variante ne compte que 4 sinowal, 28 sfone, 88 wacatac
et 90 grandoreiro. Son F1 macro est encore plus sensible aux petites familles. Par ailleurs, le
modèle est réentraîné sans `class_weight` (section 4.2) alors que ce train est très déséquilibré ;
une pondération des familles pourrait réduire l'écart, sans changer la conclusion sur wacatac.

## 5.5 Variante : 20 familles

Même protocole que la référence, sur le jeu `Win32_top20` (section 2.2, tableau 2.3), préparé
le 4 décembre 2026 : 162 778 fichiers en train (dont 24 417 de validation, les 15 % les plus
récents) et 39 513 en test. Commande :

```bash
python -m scripts.train --dataset C:\ember2024\processed\Win32_top20 --results-dir results/top20 --model models/top20.joblib
```

Les 10 premières familles ont les mêmes fichiers, les mêmes effectifs de test et les mêmes
indices `y` que la référence. Les 10 familles ajoutées comptent de 4 632 à 8 987 fichiers en
train. Chiffres : `results/top20/metrics.json` et `results/top20/predictions_test.csv`.

**Tableau – Comparaison des modèles sur la validation temporelle du jeu à 20 familles
(24 417 fichiers).** Durée : apprentissage sur 138 361 fichiers.

| Modèle | F1 macro | Exactitude | Exactitude équilibrée | Durée |
|---|---:|---:|---:|---:|
| `dummy` | 0,000 | 0,000 | 0,050 | < 1 s |
| `rf_200_depth20` | 0,943 | 0,949 | 0,942 | 73 s |
| `rf_300_depth_none` | 0,948 | 0,953 | 0,946 | 118 s |
| `hgb_lr0.1_leaves31` | 0,955 | 0,959 | 0,954 | 482 s |
| **`hgb_lr0.05_leaves63`** | **0,956** | **0,961** | **0,954** | 715 s |
| `lightgbm` (43 arbres) | 0,954 | 0,959 | 0,954 | 178 s |

**Modèle retenu : `hgb_lr0.05_leaves63`** (taux d'apprentissage 0,05, 63 feuilles, régularisation
L2 de 1), meilleur F1 macro de validation, devant `hgb_lr0.1_leaves31` de 0,001 seulement. Sur
les 10 familles, c'était l'inverse. Les trois *gradient boosting* se tiennent entre 0,954 et
0,956.

**Tableau – Modèle retenu, réentraîné sur les 162 778 fichiers du train, évalué une seule fois
sur le test (39 513 fichiers).**

| Mesure | Valeur |
|---|---:|
| F1 macro | **0,911** |
| F1 macro sans sinowal (familles d'au moins 30 fichiers du test) | **0,943** |
| Exactitude | 0,965 |
| Exactitude équilibrée | 0,914 |
| Fichiers mal classés | 1 370 sur 39 513 (3,5 %) |
| Temps d'entraînement (162 778 fichiers) | 1 072 s |

Le F1 macro du test (0,911) reste proche de la référence (0,917), pour le double de familles.
Sans sinowal, l'écart est plus net : 0,943 contre 0,966. L'exactitude passe de 0,982 à 0,965 :
le test compte 8 565 fichiers des 10 familles ajoutées, et chaque erreur a davantage de
familles où se ranger.

**Effet sur les 10 familles de la référence.** Le F1 macro de ces dix familles, avec le modèle
à 20 classes, tombe à 0,892 (0,959 sans sinowal), contre 0,917 et 0,966 dans le tableau 5.2.
Presque toute la perte porte sur wacatac (0,956 → 0,907) et, sur neuf fichiers seulement,
sinowal (0,476 → 0,296). flystudio perd 0,019 et cosmu 0,007 ; les autres bougent de moins
de deux points, et sfone gagne 0,016 sur 66 fichiers.

| Famille | F1 référence (tableau 5.3) | F1 à 20 familles | Écart |
|---|---:|---:|---:|
| berbew | 0,998 | 0,998 | 0,000 |
| cosmu | 0,994 | 0,987 | −0,007 |
| wacatac | 0,956 | 0,907 | −0,050 |
| sfone | 0,961 | 0,977 | +0,016 |
| upatre | 0,987 | 0,989 | +0,002 |
| grandoreiro | 0,909 | 0,900 | −0,009 |
| glupteba | 0,969 | 0,970 | +0,001 |
| expiro | 0,982 | 0,979 | −0,003 |
| sinowal | 0,476 | 0,296 | −0,180 |
| flystudio | 0,941 | 0,922 | −0,019 |

**Tableau – Précision, rappel et F1 des 10 familles ajoutées sur le test.**

| Famille | Fichiers du test | Précision | Rappel | F1 |
|---|---:|---:|---:|---:|
| tempedreve | 414 | 1,000 | 0,998 | 0,999 |
| virut | 2 132 | 0,939 | 0,938 | 0,939 |
| barys | 227 | 0,769 | 0,617 | 0,685 |
| floxif | 2 754 | 0,985 | 0,982 | 0,984 |
| emdup | 291 | 0,986 | 0,993 | 0,990 |
| blackmoon | 620 | 0,959 | 0,905 | 0,931 |
| ekstak | 1 013 | 0,955 | 0,969 | 0,962 |
| urelas | 300 | 0,997 | 0,973 | 0,985 |
| ipamor | 626 | 0,774 | 0,893 | 0,829 |
| shipshape | 188 | 0,989 | 1,000 | 0,995 |

Leur F1 macro est de 0,930. Huit familles sur dix dépassent 0,93. Les deux faibles sont barys
(0,685, 227 fichiers du test) et ipamor (0,829, 626 fichiers).

**wacatac reste le principal point de passage des erreurs, mais moins exclusivement.** Sur les
1 370 erreurs, **1 163 (85 %)** concernent wacatac : 682 fichiers d'autres familles rangés dans
wacatac, et 481 wacatac rangés ailleurs, contre 97 % sur les 10 familles. Les paires les plus
fréquentes sont wacatac et ipamor (221 erreurs) et wacatac et virut (167). 499 erreurs restent
entre les 10 familles d'origine ; 871 impliquent au moins une des 10 familles ajoutées.

## 5.6 Un modèle réduit suffit

À partir du classement de C (importance par permutation, section 6), nous avons réentraîné le
modèle sur une partie des features seulement (`results/modele_reduit.csv`).

**Tableau 5.5 – Modèles réduits (test).** Temps : entraînement sur les 100 000 fichiers du train ;
pour le modèle complet, moyenne des trois graines de la section 5.1.

| Features utilisées | Colonnes | F1 macro | Exactitude | Temps d'entraînement |
|---|---:|---:|---:|---:|
| Toutes (modèle complet) | 2 568 | 0,917 | 0,982 | 536 s |
| 100 features les plus importantes | 100 | **0,917** | 0,980 | **32 s** |
| Groupe `header` seul | 74 | 0,890 | 0,973 | 26 s |
| 3 meilleurs groupes (`header`, `imports`, `datadirectories`) | 1 390 | 0,898 | 0,980 | 285 s |

![Figure 5.6](../results/figures/B_modele_reduit.png)

*Figure 5.6 – F1 macro et temps d'entraînement des modèles réduits.*

**100 features suffisent** : le F1 macro est le même qu'avec les 2 568 colonnes, pour un
entraînement **16 fois plus court**. Choisir les meilleures features une à une vaut mieux que
garder des groupes entiers : les trois meilleurs groupes, avec 1 390 colonnes, font moins bien.
La plupart des colonnes, en particulier les cases hachées rares (section 2.8), n'apportent donc
presque rien. Une réserve : les 100 features ont été classées par C **sur le test** (importance par permutation
pour les 50 premières, importance interne du modèle ensuite). Pour un
modèle réduit définitif, ce classement devrait être refait sur la validation.

## 5.7 Rejeter les prédictions incertaines

Le modèle donne une probabilité pour chaque famille. Ses bonnes réponses sont très sûres
(probabilité maximale médiane 0,9999), ses erreurs moins (médiane 0,906). On peut donc faire
répondre « inconnu » au modèle quand sa probabilité maximale est sous un seuil
(`results/rejet.csv`).

**Tableau 5.6 – Effet du seuil de rejet (test).**

| Seuil | Fichiers acceptés (couverture) | Précision des réponses données | F1 macro des réponses données |
|---:|---:|---:|---:|
| aucun | 100 % | 98,2 % | 0,917 |
| 0,5 | 99,96 % | 98,2 % | 0,923 |
| 0,8 | 98,5 % | 98,7 % | 0,940 |
| **0,9** | **97,2 %** | **99,1 %** | **0,948** |
| 0,95 | 95,3 % | 99,3 % | 0,946 |
| 0,99 | 87,8 % | 99,7 % | 0,991 |

![Figure 5.7](../results/figures/B_rejet_couverture.png)

*Figure 5.7 – Précision des réponses données selon la part de fichiers acceptés, pour des seuils
de 0 à 0,99.*

Avec un **seuil de 0,9**, le modèle répond pour 97,2 % des fichiers et se trompe deux fois moins
(environ 1 % d'erreurs au lieu de 1,8 %). C'est le seuil que nous proposons pour la démonstration. Ce
mécanisme ne règle pas pour autant le problème du **monde fermé** (section 2.7) : un malware
d'une autre famille peut recevoir une probabilité élevée pour l'une des 10 familles connues.
Nous l'avons mesuré sur 13 243 fichiers de 41 autres familles du test : 2 850 (21,5 %) passent sous
le seuil de 0,9, et seulement 46 (0,35 %) sous 0,5 (`results/hesitants_par_famille.csv`).

## 5.8 Synthèse

| Question | Réponse |
|---|---|
| Meilleur modèle | HistGradientBoosting (`hgb_lr0.1_leaves31`), à égalité pratique avec LightGBM, un peu devant les forêts |
| Performance sur le test | F1 macro 0,917 ; 0,966 sans sinowal (9 fichiers) ; exactitude 0,982 |
| Erreurs | 97 % passent par wacatac, étiquette générique et peu sûre |
| Familles difficiles | sinowal et grandoreiro : presque absentes du test, apprises sur des fichiers anciens |
| Dérive sur 3 mois | pas de baisse mesurable pour les familles bien représentées ; les creux hebdomadaires viennent de familles à quelques fichiers |
| Étiquettes sûres seulement | moins bien : on perd surtout des exemples de wacatac |
| Stabilité | F1 macro 0,918 ± 0,004 selon la graine |
| Modèle réduit | 100 features : même F1, entraînement 16 fois plus court |
| Rejet « inconnu » | seuil 0,9 : 97,2 % des fichiers acceptés, 99,1 % de réponses justes |
| Variante 20 familles | modèle `hgb_lr0.05_leaves63` ; F1 macro 0,911 sur le test (0,943 sans sinowal) ; wacatac perd 0,050 de F1 ; barys et ipamor les plus faibles des familles ajoutées |
