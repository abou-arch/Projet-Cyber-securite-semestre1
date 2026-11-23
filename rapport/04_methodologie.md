# 4. Méthodologie

*Rôle B. Jeu `Win32_top10` dédoublonné : 100 000 fichiers en train, 30 948 en test, 2 568
features. Code : `scripts/train.py` (choix du modèle), `scripts/evaluate.py` (évaluation
détaillée) et `scripts/synthese.py` (chiffres complémentaires). Les paramètres et les scores
sont dans `results/metrics.json` et `results/evaluation.json`.*

Cette section décrit comment nous avons choisi et évalué le classifieur. Une règle guide toute
la démarche : **le test ne sert qu'à mesurer**. Aucun modèle, aucun paramètre et aucun seuil
n'est choisi en regardant le test.

## 4.1 Modèles comparés

Nous comparons six modèles, du plus simple au plus élaboré (tableau 4.1). Tous sont des modèles
de scikit-learn [scikit-learn], sauf LightGBM [LightGBM].

- **Un plancher à battre.** `DummyClassifier(strategy="most_frequent")` répond toujours la même
  famille. Il donne le score d'un modèle qui n'a rien appris.
- **Deux forêts aléatoires** [Breiman2001]. Une forêt fait voter des centaines d'arbres de
  décision, chacun appris sur un tirage différent des données. Ce modèle de référence pour les
  données tabulaires demande peu de réglages et tolère des milliers de colonnes. Avec
  `class_weight="balanced_subsample"`, chaque famille pèse autant dans chaque arbre.
- **Deux HistGradientBoosting** [Friedman2001]. Le *gradient boosting* construit les arbres
  l'un après l'autre : chaque nouvel arbre corrige les erreurs des précédents. La version
  `Hist` de scikit-learn découpe d'abord chaque colonne en 255 intervalles au plus, ce qui
  accélère beaucoup l'apprentissage sur 100 000 lignes.
- **LightGBM** [LightGBM], une autre implémentation du *gradient boosting*, très utilisée pour
  les jeux EMBER [EMBER2024]. Elle s'arrête d'ajouter des arbres dès que le score de validation
  ne progresse plus pendant 50 itérations (arrêt anticipé).

Pourquoi des arbres ? Les features d'EMBER2024 mélangent des comptes, des tailles, des
proportions, des colonnes hachées et des codes (section 3). Les arbres traitent ces échelles
très différentes sans normalisation. Ils sont aussi la référence du domaine : les modèles de
base d'EMBER et d'EMBER2024 sont des modèles de *gradient boosting* [EMBER2018, EMBER2024].

**Tableau 4.1 – Modèles comparés et paramètres principaux.**

| Nom | Modèle | Paramètres principaux |
|---|---|---|
| `dummy` | DummyClassifier | toujours la famille la plus fréquente |
| `rf_200_depth20` | RandomForest | 200 arbres, profondeur 20, `max_features="sqrt"`, `class_weight="balanced_subsample"` |
| `rf_300_depth_none` | RandomForest | 300 arbres, profondeur libre, mêmes autres paramètres |
| `hgb_lr0.1_leaves31` | HistGradientBoosting | `learning_rate=0,1`, 200 itérations au plus, 31 feuilles, `l2_regularization=0` |
| `hgb_lr0.05_leaves63` | HistGradientBoosting | `learning_rate=0,05`, 300 itérations au plus, 63 feuilles, `l2_regularization=1` |
| `lightgbm` | LGBMClassifier | `learning_rate=0,1`, 63 feuilles, 50 % des colonnes et 80 % des lignes par arbre, arrêt anticipé |

Tous les modèles utilisent la même graine (`random_state=42`) : relancer `scripts/train.py`
redonne exactement les mêmes modèles et les mêmes prédictions. La variabilité due à la graine est
mesurée à part (section 4.5).

## 4.2 Prétraitement

Les modèles à base d'arbres demandent très peu de prétraitement.

- **Pas de mise à l'échelle.** Un arbre compare une colonne à un seuil : multiplier une colonne
  par une constante ne change rien. Nous gardons donc les valeurs brutes.
- **Features constantes.** Les 43 colonnes constantes du train (section 2.8) sont gardées dans
  `X`. Un arbre ne peut pas couper sur une colonne constante, et le résultat est donc le même que
  si elles étaient retirées. Les garder conserve les mêmes indices de colonnes dans tous les
  scripts (importance, modèle réduit, démo).
- **Colonnes catégorielles.** Sept colonnes sont des codes et non des quantités (section 3.2) :
  `general_is_pe`, les quatre premiers octets du fichier, `header_coff_machine` et
  `header_optional_subsystem`. HistGradientBoosting les déclare comme catégorielles
  (`categorical_features`) : il peut alors regrouper des codes sans supposer d'ordre entre eux.
  Il exige des entiers de 0 à 254. Une colonne qui prend la valeur 255 resterait numérique ;
  sur notre jeu, les sept colonnes respectent cette limite.
- **Équilibre des familles.** Le train compte 10 000 fichiers par famille (section 2.2) : il est
  déjà équilibré. Les forêts gardent `class_weight="balanced_subsample"`, qui ne change presque
  rien ici. Nous n'utilisons pas `class_weight` pour HistGradientBoosting : avec des poids,
  scikit-learn 1.9 calcule ses intervalles colonne par colonne, environ 150 fois plus lentement,
  soit des heures sur 2 568 colonnes, pour un train de toute façon équilibré.

## 4.3 Validation temporelle et choix du modèle

Les malwares arrivent par vagues (section 2.5). Une validation croisée aléatoire mettrait des
fichiers d'une même campagne des deux côtés, et surestimerait les scores. Nous utilisons donc
une **validation temporelle** :

1. les lignes du train sont triées par date de première soumission (`first_seen`) ;
2. les **85 % les plus anciennes** (85 000 fichiers) servent à l'apprentissage ;
3. les **15 % les plus récentes** (15 000 fichiers, les dernières semaines du train) servent de
   validation ;
4. le modèle qui obtient le **meilleur F1 macro de validation** est retenu ;
5. il est **réentraîné sur tout le train** (100 000 fichiers), puis évalué **une seule fois**
   sur le test, qui couvre les 12 semaines suivantes.

La validation imite ainsi la situation du test : prédire des fichiers plus récents que ceux de
l'apprentissage. Pour LightGBM, l'arrêt anticipé se règle aussi sur cette validation. Le nombre
d'arbres atteint (41) est ensuite gardé pour le réentraînement sur tout le train. HistGradientBoosting
a aussi son propre arrêt anticipé, actif par défaut au-delà de 10 000 lignes : il met de côté
10 % de ses données d'apprentissage, tirées au hasard, et s'arrête quand la perte ne baisse plus
pendant 10 itérations.

Les hyperparamètres testés sont volontairement peu nombreux (tableau 4.1) : deux réglages par
type de modèle, choisis pour comparer un modèle plus contraint et un modèle plus libre. Une
recherche plus large aurait coûté des heures de calcul par essai (section 5.1) pour un gain
probablement faible, les meilleurs candidats étant à moins d'un point de F1 les uns des autres.

## 4.4 Métriques

Le test est très déséquilibré : 10 000 berbew, mais 9 sinowal (section 2.2). Nous suivons donc
plusieurs métriques.

- **F1 macro (métrique principale).** Pour chaque famille, le F1 combine la **précision** (parmi
  les fichiers rangés dans la famille, la part qui en fait vraiment partie) et le **rappel**
  (parmi les fichiers de la famille, la part retrouvée). Le F1 macro en fait la moyenne simple :
  chaque famille compte autant, quelle que soit sa taille.
- **Exactitude** (*accuracy*) : la part de fichiers bien classés. Elle est dominée par berbew,
  wacatac et cosmu (deux tiers du test). Nous la donnons pour information.
- **Exactitude équilibrée** (*balanced accuracy*) : la moyenne des rappels par famille.
- **Précision, rappel et F1 par famille**, et **matrice de confusion normalisée par ligne** :
  chaque ligne donne, pour une famille réelle, la répartition des familles prédites.
- **F1 macro sans les petites familles.** Une famille de moins de 30 fichiers dans le test donne
  un F1 trop instable : pour sinowal, un seul fichier de plus ou de moins bien classé fait
  bouger son rappel de 11 points, et le F1 macro de 0,01 à 0,03. Nous donnons donc aussi le F1 macro sans ces familles
  (seule sinowal est concernée).

sfone (66 fichiers) et grandoreiro (113) restent dans toutes les moyennes, mais leurs scores
sont à lire avec prudence.

## 4.5 Évaluation détaillée

Au-delà du score global, `scripts/evaluate.py` mesure la fiabilité du modèle final :

- **Dérive temporelle** : F1 macro et exactitude **semaine par semaine** sur le test (semaines
  du lundi au dimanche, d'après `first_seen`). Une semaine de moins de 50 fichiers est jugée peu
  fiable. Une droite ajustée sur les semaines donne la tendance (pente par semaine).
  `scripts/synthese.py` recalcule ce F1 en ne gardant, chaque semaine, que les familles d'au
  moins 20 fichiers : une famille présente avec un seul fichier mal classé ferait sinon chuter le
  score de la semaine.
- **Bruit des étiquettes** : le même modèle est réentraîné sur la variante A (étiquettes de
  confiance ≥ 0,5, mêmes 10 familles, section 2.6), puis comparé au modèle de base sur les deux
  tests.
- **Stabilité** : le modèle final est réentraîné avec trois graines (0, 1 et 2) ; nous donnons
  la moyenne et l'écart-type des scores.
- **Modèle réduit** : le modèle est réentraîné sur les seuls groupes ou features les plus
  importants selon C (importance par permutation, section 6), pour comparer le score et le temps
  d'entraînement.
- **Rejet des prédictions incertaines** : si la probabilité maximale du modèle est sous un
  seuil, le modèle répond « inconnu ». Nous traçons la précision des réponses données selon la
  part de fichiers acceptés (la couverture).

Toutes ces mesures portent sur le test, mais aucune ne sert à choisir le modèle : elles décrivent
le modèle déjà retenu.
