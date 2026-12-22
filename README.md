# Classification de familles de malwares par analyse statique

Projet de cybersécurité (semestre 1) : classer des malwares par **famille** à partir de
caractéristiques statiques **déjà extraites**, sans jamais exécuter ni manipuler de binaire.

- **Features** : bibliothèques importées, taille du fichier, sections, chaînes de caractères,
  statistiques de fréquence des octets.
- **Outils** : Python, scikit-learn.
- **Dataset** : [EMBER2024](https://github.com/FutureComputing4AI/EMBER2024), hébergé sur
  [Hugging Face](https://huggingface.co/datasets/joyce8/EMBER2024).
- **Livrable** : un classifieur de familles de malwares, avec une analyse de l'importance des features.
- **Sécurité** : uniquement des features extraites, aucun échantillon exécutable.

Ce document explique comment **installer le dataset** et le préparer pour scikit-learn.

**Débutants :** commencez par [GUIDE_DEBUTANT.txt](GUIDE_DEBUTANT.txt). Il explique le projet
simplement, donne les commandes pour Windows et macOS, et contient un glossaire.

---

## 1. Le dataset EMBER2024

EMBER2024 décrit 3,2 millions de fichiers soumis à VirusTotal entre septembre 2023 et
décembre 2024. Chaque fichier y est représenté par une ligne JSON de caractéristiques.
**Le dataset ne contient aucun exécutable.** Le projet n'utilise que les exécutables Windows
(PE), car ses features (imports, sections…) n'existent que pour eux :

| Type    | Train     | Test    | Taille annoncée (train + test) |
|---------|----------:|--------:|-------------------------------:|
| Win32   | 1 560 000 | 360 000 | 28,6 Go                        |
| Win64   |   520 000 | 120 000 | 15,4 Go                        |
| .NET    |   260 000 |  60 000 |  2,2 Go                        |

Chiffres du [README officiel](https://github.com/FutureComputing4AI/EMBER2024). Chaque type
contient des fichiers bénins et malveillants.

- **Étiquette de famille** : le champ `family` est calculé par
  [ClarAVy](https://github.com/FutureComputing4AI/ClarAVy) à partir des verdicts des
  antivirus. Il est accompagné d'un score de confiance, `family_confidence`.
- **Découpage temporel** : le train couvre les 52 premières semaines, le test les 12
  dernières. On évalue donc le classifieur sur des malwares plus récents que ceux de
  l'apprentissage.
- **Familles les plus fréquentes** (tous types confondus, d'après le notebook officiel) :
  berbew, wacatac, expiro, cosmu, xmrig, upatre, sfone, glupteba, grandoreiro, flystudio.

Correspondance entre les features demandées et les groupes EMBER2024 (format « version 3 ») :

| Feature du sujet         | Groupe EMBER2024           | Exemples de colonnes                                          |
|--------------------------|----------------------------|---------------------------------------------------------------|
| Bibliothèques importées  | `imports`                  | `imports_library_count`, `imports_library_hash…`, `imports_function_hash…` |
| Taille du fichier        | `general`, `header`        | `general_size`, `header_optional_sizeof_image`                |
| Sections                 | `section`                  | `section_count`, `section_entropy_max`, `section_rx_count`   |
| Chaînes de caractères    | `strings`                  | `strings_numstrings`, `strings_pattern_url`, `strings_pattern_powershell` |
| Fréquence des octets     | `histogram`, `byteentropy` | `histogram_byte_0x00` … `histogram_byte_0xff`                 |
| En plus                  | `header`, `exports`, `datadirectories`, `richheader`, `authenticode`, `pefilewarnings` | `authenticode_num_certs`, `richheader_pairs` |

Chaque échantillon devient un vecteur de **2568 features**. Les noms de bibliothèques, de
fonctions et de sections sont regroupés par « hashing trick » : une colonne `…_hashNN`
rassemble plusieurs noms. Il faut en tenir compte pour interpréter l'importance des features.

## 2. Ce qui est téléchargé, et ce qui ne l'est pas

Seules les données nécessaires au projet sont récupérées :

- **Téléchargé** : `Win32_train.zip` et `Win32_test.zip` par défaut, ou les archives des types
  choisis avec `--file-types`.
- **Jamais téléchargé** :
  - les fichiers APK, ELF et PDF ;
  - le « challenge set » ;
  - les modèles de référence ;
  - le jeu complémentaire **EMBER2024-capa**, qui contient du code malveillant désassemblé et
    sort du cadre de sécurité du projet.
- **Pas de décompression** : les archives restent compressées sur le disque, et
  `prepare` lit directement leur contenu.
- **Données préparées** : seuls les malwares des familles retenues sont vectorisés, à
  raison d'environ 10 Ko par échantillon.

## 3. Prérequis

- **Python 3.10 ou plus récent**.
- **De l'espace disque pour les archives.** Leur taille réelle est affichée par le script
  avant le téléchargement. Win32 est le type le plus volumineux (voir le tableau ci-dessus).
- Un accès à `huggingface.co`.

## 4. Installation

### 4.1 Environnement Python

```bash
git clone https://github.com/abou-arch/Projet-Cyber-securite-semestre1.git
cd Projet-Cyber-securite-semestre1
git checkout Abou

python -m venv .venv
source .venv/bin/activate          # Windows : .venv\Scripts\activate
pip install -r requirements.txt

python -m pytest                   # optionnel : ~10 s, hors ligne, vérifie que tout fonctionne
```

Toutes les commandes suivantes se lancent **depuis la racine du projet**.

### 4.2 Télécharger les archives nécessaires

```bash
python -m malware_family.download                          # exécutables Win32 (défaut)
python -m malware_family.download --file-types Win32 Win64 # plusieurs types
```

Les archives arrivent dans `data/raw/ember2024/`. Le script :

- vérifie chacune avec la **somme SHA-256** publiée par Hugging Face ;
- reprend un téléchargement interrompu là où il s'était arrêté : il suffit de relancer la commande ;
- ne retélécharge pas une archive déjà vérifiée.

Si le téléchargement est impossible par ce script (réseau d'école, proxy…), passe par ton
navigateur :

1. Va sur la page [Files and versions](https://huggingface.co/datasets/joyce8/EMBER2024/tree/main)
   du dataset.
2. Télécharge `Win32_train.zip` et `Win32_test.zip`.
3. Place-les dans `data/raw/ember2024/`.
4. Relance `python -m malware_family.download` : il les vérifie sans les retélécharger.

### 4.3 Préparer le jeu « familles de malwares »

```bash
python -m malware_family.prepare --top-families 10
```

Le script lit les archives et garde les malwares dont la famille est connue. Il retient les
**10 familles les plus fréquentes du train**, sans jamais regarder le test pour ce choix. Il
vectorise ensuite ces échantillons dans `data/processed/ember2024_Win32_top10/` :

| Fichier                           | Contenu                                                     |
|-----------------------------------|-------------------------------------------------------------|
| `X_train.npy`, `X_test.npy`       | matrices `(n, 2568)` en `float32`, lignes triées par date   |
| `y_train.npy`, `y_test.npy`       | indice de la famille de chaque ligne                        |
| `families.txt`                    | nom de la famille pour chaque indice (ligne `i` ↔ `y = i`)  |
| `feature_names.txt`               | nom des 2568 colonnes                                       |
| `meta_train.csv`, `meta_test.csv` | `sha256`, date de première soumission, type, famille, confiance et position dans les archives de chaque ligne |
| `family_counts.csv`               | effectifs de **toutes** les familles, train et test         |
| `dataset_info.json`               | paramètres et statistiques, pour le rapport                 |

Options utiles :

- `--top-families N` : nombre de familles à classer.
- `--max-per-family M` : au plus `M` échantillons par famille et par split, tirés au hasard
  (graine `--seed`). La valeur par défaut, 10 000, limite `X_train` à environ 1 Go pour
  10 familles et réduit le déséquilibre entre familles. `0` garde tout, mais les familles
  les plus fréquentes comptent des dizaines de milliers d'échantillons.
- `--min-confidence 0.5` : ignore les étiquettes de famille peu sûres.
- `--families berbew cosmu …` : familles à classer, dans cet ordre (`y = 0, 1…`), au lieu des
  plus fréquentes. Sert à garder les familles d'un autre jeu dans une variante (§ 4.5).
- `--file-types Win32` : restreint la préparation à certains types téléchargés.
- `--jobs K` : nombre de processus. Par défaut, tous les cœurs sont utilisés.

Les malwares du test qui appartiennent à d'autres familles sont écartés. Leur nombre est
indiqué dans `dataset_info.json`.

Les archives d'EMBER2024 répètent des lignes : chaque fichier (`sha256`) n'est gardé qu'une
fois, et un fichier du test déjà présent dans le train est écarté (sinon le modèle serait
évalué sur des fichiers qu'il a appris). Le nombre de lignes en double est aussi indiqué dans
`dataset_info.json`. Un jeu préparé avant cette correction est refusé par `load_dataset` :
relance alors `prepare` avec la même commande.

### 4.4 Vérifier l'installation

```bash
python -m malware_family.dataset data/processed/ember2024_Win32_top10
```

La commande affiche la taille des matrices et le nombre d'échantillons par famille. Elle
vérifie aussi qu'aucune valeur n'est aberrante (infinie ou manquante). Si elle se termine par
« Installation vérifiée », le dataset est prêt.

Avec plusieurs dossiers, elle vérifie chacun puis compare leurs effectifs famille par famille.

### 4.5 Variantes du jeu de données

Les variantes servent aux expériences de la section Résultats. Chacune a **son propre
dossier** : ne réutilise jamais celui du jeu de référence. Sans `--out-dir`, le nom du dossier
par défaut indique la variante (`…_conf0.5`, `…_top20`). Les commandes ci-dessous suivent la
convention de l'équipe (`C:\ember2024`, ou `~/ember2024` sous macOS), et chacun les relance chez
soi. Compte environ 7 minutes par variante, et 1 à 2 Go sur le disque.

**Référence** (déjà préparée) : 10 familles les plus fréquentes, toutes les étiquettes.

```bash
python -m malware_family.prepare --data-dir C:\ember2024\raw --out-dir C:\ember2024\processed\Win32_top10
```

**Variante A, étiquettes sûres, mêmes familles** (expérience de B) : mêmes 10 familles, dans le
même ordre (mêmes `y`), mais seulement les étiquettes de confiance ≥ 0,5. Elle mesure l'effet
du bruit d'étiquetage, à familles égales.

```bash
python -m malware_family.prepare --data-dir C:\ember2024\raw --out-dir C:\ember2024\processed\Win32_top10_conf05 --min-confidence 0.5 --families berbew cosmu wacatac sfone upatre grandoreiro glupteba expiro sinowal flystudio
```

Résultat obtenu : 60 732 fichiers en train et 21 546 en test. Plusieurs familles passent sous le
plafond de 10 000 dans le train : 148 wacatac, 761 sinowal, 1 052 grandoreiro, 3 799 glupteba et
4 972 flystudio. Le train devient donc déséquilibré : il faut `class_weight="balanced"` ou une
métrique par famille. Dans le test, il ne reste que 4 sinowal et 28 sfone.

**Variante B, étiquettes sûres, familles recalculées** (optionnelle) : les 10 familles les plus
fréquentes **parmi les étiquettes sûres**. La liste change : wacatac, grandoreiro et sinowal sont
remplacées par floxif, urelas et eggnog. Les scores ne sont donc pas directement comparables à la
référence, et eggnog n'a que 2 fichiers de test (73 376 en train, 24 322 en test au total).

```bash
python -m malware_family.prepare --data-dir C:\ember2024\raw --out-dir C:\ember2024\processed\Win32_top10_conf05_top --min-confidence 0.5
```

**Variante C, 20 familles** (optionnelle) : problème plus difficile. Avec le plafond par défaut,
`X_train` passe à 200 000 lignes (environ 2 Go). Sur un ordinateur de 8 Go de mémoire, ajoute
`--max-per-family 5000` pour rester à 100 000 lignes.

```bash
python -m malware_family.prepare --data-dir C:\ember2024\raw --out-dir C:\ember2024\processed\Win32_top20 --top-families 20
```

Résultat obtenu : 162 778 fichiers en train (1,7 Go) et 39 513 en test. Les 10 premières familles
et leurs `y` sont ceux de la référence. Les 10 ajoutées ont de 4 632 à 8 987 fichiers en train.

**Vérifier et comparer** : la commande vérifie chaque jeu puis affiche un tableau des effectifs
train / test par famille, un jeu par colonne.

```bash
python -m malware_family.dataset C:\ember2024\processed\Win32_top10 C:\ember2024\processed\Win32_top10_conf05 C:\ember2024\processed\Win32_top20
```

À vérifier pour chaque variante, et à noter dans le rapport :

- la liste des familles et leurs effectifs (train et test) ;
- dans `dataset_info.json` : `min_confidence`, `requested_families`, `duplicate_lines`, et
  `test_malware_seen_in_train`, qui doit rester à 0 ;
- les mêmes chiffres sur les trois machines (A, B et C).

Les notebooks lisent un autre jeu si la variable `EMBER_DATASET` pointe vers son dossier. Pour
nommer les colonnes hachées d'une variante, lance `python -m scripts.hash_lookup index <dossier>`.

## 5. Utiliser les données avec scikit-learn

```python
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report

from malware_family.dataset import load_dataset

data = load_dataset("data/processed/ember2024_Win32_top10")
print(data.X_train.shape, data.families)

clf = RandomForestClassifier(n_estimators=100, n_jobs=-1, random_state=0)
clf.fit(data.X_train, data.y_train)
print(classification_report(data.y_test, clf.predict(data.X_test), target_names=data.families))
```

Pour l'analyse d'importance, `data.feature_names[j]` donne le nom de la colonne `j`.
`malware_family.ember_features.feature_groups()` renvoie la position de chaque groupe
(`imports`, `section`, `strings`…), pour agréger l'importance par groupe.
`CATEGORICAL_FEATURES` liste les colonnes qui sont des codes et non des quantités : type de
machine, sous-système, premiers octets.

## 6. Exploration et outils communs

### 6.1 Notebooks d'exploration

```bash
jupyter lab notebooks/01_exploration.ipynb
```

- `01_exploration.ipynb` : effectifs par famille, échantillons par semaine, confiance des
  étiquettes, features constantes (liste écrite dans `results/` pour l'équipe modèles),
  malwares du test d'autres familles.
- `02_features.ipynb` : ce que mesurent les 2568 colonnes, puis comparaison des familles sur
  12 features lisibles (boîtes à moustaches).

Les notebooks trouvent seuls le jeu préparé s'il est dans l'un des dossiers conseillés :
`data/processed/ember2024_Win32_top10` (dans le projet), `C:\ember2024\processed\Win32_top10` ou
`~/ember2024/processed/Win32_top10`. Si tes données sont ailleurs, indique leur dossier dans la
variable d'environnement `EMBER_DATASET` avant de lancer Jupyter :

```bash
set EMBER_DATASET=C:\ember2024\processed\Win32_top10        # Windows (cmd)
$env:EMBER_DATASET = "C:\ember2024\processed\Win32_top10"   # Windows (PowerShell)
export EMBER_DATASET=~/ember2024/processed/Win32_top10       # macOS / Linux
```

Avant de commiter un notebook, vide ses sorties (*Kernel → Restart Kernel and Clear Outputs*) :
les figures sont déjà enregistrées dans `results/figures/`.

### 6.2 Noms réels derrière les colonnes hachées

Une colonne `…_hashNN` regroupe plusieurs noms (§ 1). `scripts/hash_lookup.py` les retrouve,
avec la même formule que scikit-learn : `abs(murmurhash3_32(texte, seed=0)) % n`.

```bash
# Colonne d'un nom, sans données
python -m scripts.hash_lookup colonne imports_function "KERNEL32.dll:VirtualAlloc"
#   imports_function_hash0581  (signe +1)  <- kernel32.dll:VirtualAlloc

# Index des noms présents dans le jeu préparé (relit une fois les archives du train)
python -m scripts.hash_lookup index data/processed/ember2024_Win32_top10

# Tous les noms derrière des colonnes : nombre d'échantillons, signe, familles principales
python -m scripts.hash_lookup noms imports_function_hash0581 section_size_hash41
```

| Colonnes                                    | Texte haché                                         | Cases |
|---------------------------------------------|-----------------------------------------------------|------:|
| `imports_library_hashNNN`                   | bibliothèque en minuscules : `kernel32.dll`         |   256 |
| `imports_function_hashNNNN`                 | `bibliothèque:fonction` : `kernel32.dll:VirtualAlloc` | 1024 |
| `section_size/vsize/entropy_hashNN`         | nom de section : `.text`                            |    50 |
| `section_props_hashNN`                      | `section:droit` : `.text:MEM_EXECUTE`               |    50 |
| `section_entry_name_hashN`                  | section du point d'entrée                           |    10 |
| `exports_function_hashNNN`                  | fonction exportée : `DllMain`                       |   128 |
| `richheader_hashNN`                         | comp.id du Rich header (produit et build du compilateur) | 32 |

- L'index `hash_lookup.csv` est écrit dans le dossier du jeu préparé, donc hors de git :
  chacun le génère chez soi. `--data-dir` indique les archives si elles ont changé de dossier.
- Pour les sections, les exports et le Rich header, scikit-learn ajoute la valeur d'un nom
  avec le **signe** de son hash : un nom de signe -1 rend la colonne négative.
- Dans un notebook :

  ```python
  from scripts.hash_lookup import load_index, names_for, readable_name

  index = load_index("data/processed/ember2024_Win32_top10")
  names_for("imports_function_hash0581", index)       # tableau de tous les noms de la case
  readable_name("imports_function_hash0581", index)   # libellé court pour une figure
  ```

### 6.3 Conventions pour les figures et les fichiers

```python
from malware_family.figures import family_colors, new_figure, save_figure

fig, ax = new_figure()                          # 16 x 9 cm, police 10 pt
colors = family_colors(data.families)           # une couleur fixe par famille
save_figure(fig, "B_matrice_confusion")         # -> results/figures/B_matrice_confusion.png
```

- Une figure = un PNG dans `results/figures/`, préfixé par le rôle (`A_`, `B_`, `C_`), en
  minuscules, sans espace ni accent. `save_figure` refuse les autres noms.
- Largeur 16 cm (pleine page) ou 8 cm (demi-page, `HALF_WIDTH`), 200 dpi, police 10 pt.
- Une couleur par famille (`family_colors`), la même dans toutes les figures du rapport.
- **Palette du projet**, presque monochrome : violets, ors, beiges et gris. `new_figure` l'applique
  d'office. `color="C0"` donne le violet (série principale), `"C1"` l'or (deuxième série). Pour une
  carte de chaleur, `cmap="projet_seq"` (beige pâle → violet foncé) ou `cmap="projet_div"`
  (or ← beige → violet, valeurs de signe variable), et `text_color_on(cmap, valeur)` choisit un
  texte lisible. Les constantes `ACCENT`, `SECOND`, `NEUTRAL`… sont dans `malware_family/figures.py`.
- Titres et axes en français, unités entre parenthèses : « Taille (octets) ».

### 6.4 Modèle final (rôle B)

```bash
python -m scripts.train
```

Le script compare six candidats sur une validation temporelle (les 15 % de fichiers les plus
récents du train) :

- `DummyClassifier`, le plancher à battre ;
- deux forêts aléatoires ;
- deux `HistGradientBoosting` réglés par Bryce (colonnes catégorielles déclarées : type de
  machine, sous-système, premiers octets ; sans `class_weight`, qui le rend des centaines de
  fois plus lent avec scikit-learn 1.9, alors que le train est déjà équilibré) ;
- LightGBM, avec les paramètres de Kenneth et un arrêt anticipé sur la validation.

Compter de 20 à 40 minutes : les modèles de boosting sont les plus longs.

Le meilleur F1 macro de validation est réentraîné sur tout le train, puis évalué une seule fois
sur le test. Résultats : `models/best_model.joblib` (hors de git), `results/metrics.json` et
`results/predictions_test.csv`. `metrics.json` donne aussi le F1 macro sans les familles de
moins de 30 fichiers dans le test : sinowal n'en a que 9, et un seul fichier fait bouger le F1
macro de 0,01 à 0,03. `--candidates lightgbm` n'entraîne que LightGBM, par exemple pour
l'analyser à part :

```bash
python -m scripts.train --candidates lightgbm --model models/lightgbm.joblib --results-dir results/lightgbm
```

**Évaluation approfondie** (phase 3, écrite par Bryce) : `scripts/evaluate.py` analyse le modèle
final sans en choisir un autre. Le test sert seulement à mesurer.

```bash
python -m scripts.evaluate                                         # les 7 étapes
python -m scripts.evaluate --etapes confusion effectifs derive rejet   # sans réentraînement : 1 min
```

| Étape | Question | Sorties (`results/`) |
|---|---|---|
| `confusion` | Quelles familles sont confondues ? | `B_matrice_confusion.png` |
| `effectifs` | Les familles plus fournies sont-elles mieux reconnues ? | `f1_par_famille.csv`, `B_f1_par_famille_effectifs.png` |
| `derive` | Le score baisse-t-il au fil des semaines du test ? | `score_par_semaine.csv`, `B_score_par_semaine.png` |
| `bruit` | Des étiquettes plus sûres aident-elles ? (variante `…_conf05`) | `B_bruit_etiquettes.png` |
| `stabilite` | Le score dépend-il de la graine ? (3 graines) | `stabilite.csv` |
| `reduit` | Un modèle réduit aux groupes importants selon C suffit-il ? | `modele_reduit.csv`, `B_modele_reduit.png` |
| `rejet` | Et si le modèle répondait « inconnu » quand il hésite ? | `rejet.csv`, `B_rejet_couverture.png` |

Tous les chiffres vont dans `results/evaluation.json`, étape par étape : relancer une étape ne
fait pas perdre les autres. La variante à étiquettes sûres est cherchée à côté du jeu, avec le
suffixe `_conf05` (ex. `C:\ember2024\processed\Win32_top10_conf05`, voir § 4.5) ; si elle
manque, l'étape `bruit` est sautée. Les étapes `bruit`, `stabilite` et `reduit` réentraînent le
modèle (de 10 à 30 minutes au total). `reduit` classe les groupes avec les résultats de C
(`results/importances_groupes.csv`) : lancez donc `scripts.importance` avant.

### 6.5 Importance des features (rôle C)

Sur le modèle final de B (`models/best_model.joblib`, produit par `python -m scripts.train`) :

```bash
python -m scripts.hash_lookup index C:\ember2024\processed\Win32_top10   # noms réels (une fois)
python -m scripts.importance --max-rows 5000    # essai rapide (une minute environ)
python -m scripts.importance --ablation         # calcul complet, environ 30 min
```

Le script mesure sur le test, avec le F1 macro :

- l'importance interne du modèle, normalisée : MDI pour une forêt, gain pour LightGBM ;
- la permutation par groupe (12 groupes, avec la baisse du F1 de chaque famille) ;
- la permutation feature par feature des 50 meilleures selon l'importance interne ;
- l'ablation (un groupe seul, tous sauf un) ;
- les features qui rapprochent les fichiers mal classés de la famille prédite ;
- SHAP par famille, l'analyse de Kenneth : sur quels groupes et quelles features le modèle
  s'appuie pour reconnaître chaque famille (200 fichiers par famille, `--shap-per-family`).

SHAP est exact et rapide pour LightGBM et HistGradientBoosting (`malware_family/tree_shap.py` ;
`--seulement-shap` ne refait que cette partie, en une minute). Pour une forêt, il faut le paquet `shap`
(`python -m pip install shap`), et le calcul est lent : commence par `--shap-per-family 20`.

Il vérifie aussi que le modèle donne les mêmes prédictions que `results/predictions_test.csv`.
Résultats : `results/importances.csv`, `importances_groupes.csv`, `confusions_features.csv`,
`ablation.csv`, `shap_top_par_famille.csv`, `shap_groupes_par_famille.csv`,
`importance_info.json`, et les figures `results/figures/C_*.png`, commentées dans
`notebooks/04_importance.ipynb`.

### 6.6 Interface web de démonstration

Pour tester le modèle à la main et pour la démo de la soutenance, depuis la racine du projet
(après `python -m scripts.train`) :

```bash
python -m streamlit run app/demo.py
```

La page s'ouvre sur http://localhost:8501. Elle est servie à cet ordinateur seulement, sans
statistiques d'usage (`.streamlit/config.toml`). Elle a quatre pages :

| Page | Ce qu'elle montre |
|---|---|
| Tester un fichier du test | un fichier tiré au hasard (ou par son empreinte) : famille prédite, vraie famille, probabilités, et les 10 features qui ont le plus pesé (SHAP, avec leurs vrais noms) |
| Analyser une ligne de features | des lignes JSON EMBER2024 déposées ou collées, avec leurs données statiques (taille, sections, imports, date de l'en-tête…). Deux boutons : **Malwares célèbres** (20 vrais fichiers du test, dont WannaCry, Emotet et LockBit, voir § 6.8) et l'exemple `tests/data/exemple_ember2024.jsonl` (44 vraies lignes de familles hors des 10) |
| Résultats du modèle | scores de `results/metrics.json` et figures `A_`, `B_`, `C_` |
| Famille inconnue ? | effet du seuil « inconnue » sur le test, et sur les familles jamais vues de l'exemple |

**Elle n'accepte jamais d'exécutable.** Un fichier binaire est refusé (exécutable PE ou ELF,
archive, PDF), comme tout fichier de plus de 5 Mo. Les empreintes `sha256` restent de simples
identifiants. Le seuil « famille inconnue » se règle dans la barre latérale.

Les variables `EMBER_DATASET`, `EMBER_MODEL` et `EMBER_RESULTS` désignent un autre jeu, un
autre modèle ou un autre dossier de résultats (par exemple une variante). L'explication SHAP
d'une forêt aléatoire demande le paquet `shap` (dans
`requirements.txt`) ; LightGBM la calcule lui-même.

### 6.7 Démo en ligne (GitHub Pages)

GitHub Pages ne sert que des fichiers statiques : ni Python, ni le modèle, ni les données n'y
tournent. La version en ligne, dans `docs/`, est une page HTML animée qui lit des résultats
calculés à l'avance par le modèle final :

```bash
python -m scripts.export_demo        # -> docs/data/demo.json (environ 100 Ko)
```

Le fichier contient :

- un échantillon de fichiers du test (20 par famille), avec la probabilité de chaque famille et
  les features qui ont le plus pesé (SHAP) ;
- la courbe du seuil « famille inconnue » ;
- les 32 fichiers de familles jamais vues de l'exemple ;
- les 20 fichiers de malwares célèbres (§ 6.8), avec leurs données statiques : un bouton par malware dans la
  section « Démo » de la page ;
- les scores et l'importance des groupes.

Il ne contient aucun exécutable, et seulement les 12 premiers caractères des empreintes.

Pour publier :

1. Lancer l'export sur le modèle final (après `scripts.train` et `scripts.importance`), puis
   commiter `docs/data/demo.json`.
2. Sur GitHub : *Settings → Pages → Build and deployment*, source *Deploy from a branch*, la
   branche fusionnée (par exemple `main`) et le dossier `/docs`.
3. La page est en ligne quelques minutes plus tard, à
   `https://abou-arch.github.io/Projet-Cyber-securite-semestre1/`.

GitHub Pages depuis un dépôt privé demande un compte payant (GitHub Pro ou une organisation
« Team ») : sinon, le dépôt doit être public. Pour regarder la page en local :
`python -m http.server --directory docs`, puis http://localhost:8000.

Animations, inspirées de la page de référence choisie par A et écrites pour le projet :

- **Un fond en 3D** (`docs/assets/scene.js`, WebGL) : un siphon lumineux aspire un
  bactériophage ; en défilant, la caméra plonge dans le siphon et débouche sur un circuit
  imprimé où le phage infecte les puces une à une. Three.js 0.160 (licence MIT) est chargé
  depuis jsDelivr.
- **Un viseur** suit la souris pour encadrer la carte survolée (`docs/assets/fx.js`).
- **Le reste du texte** : une section s'estompe quand on la quitte, les chiffres défilent, les
  barres se remplissent, la courbe se trace.
- **Sans WebGL**, le fond reste noir et la page reste lisible.

Tout est coupé si l'ordinateur demande moins de mouvements (réglage d'accessibilité « réduire les
animations »).

### 6.8 Malwares célèbres et présentation de soutenance

**Vingt fichiers de malwares célèbres pour la démo.** `tests/data/celebres_ember2024.jsonl` contient les
lignes de features EMBER2024 de 20 vrais fichiers du test, chacun avec un court texte (`demo`)
qui dit ce qui a rendu sa famille célèbre :

- **5 familles parmi les 10 du modèle** : Glupteba, Upatre, Sinowal (Torpig), Expiro et Berbew
  (le fichier bien classé dont l'étiquette est la plus sûre). Le modèle les reconnaît toutes.
- **10 familles très connues hors des 10** : WannaCry, Petya, Emotet, Zeus, TrickBot, Conficker,
  Mydoom, LockBit, REvil et Ryuk (le fichier dont l'étiquette est la plus sûre ; pour Ryuk, un seul
  fichier dans le test, confiance 0,34). Le modèle ne peut pas les nommer : il répond wacatac,
  l'étiquette fourre-tout, pour les dix, avec une probabilité d'au moins 0,9 pour neuf d'entre
  elles. Mydoom (0,79) n'est signalé « inconnu » que si l'on monte
  le seuil à 0,9 ; au seuil par défaut des démos (0,5), aucun ne l'est. C'est la limite du monde
  fermé.
- **5 fichiers que le modèle signale vraiment « inconnus »** au seuil par défaut : Emotet (0,41), Zeus
  (0,48), Sality (0,48), Ramnit (0,49) et RedLine (0,49). Ils sont **choisis pour cela** et rares : sur
  13 243 fichiers de 41 familles célèbres du test, 46 (0,35 %) passent sous 0,5 et 2 850 (21,5 %)
  sous 0,9 (`results/hesitants.csv`, `results/hesitants_par_famille.csv`).

**Ce sont des features, pas des exécutables** : rien n'est téléchargé ni exécuté.

```bash
python -m scripts.celebres          # -> tests/data/celebres_ember2024.jsonl (164 Ko, parcourt
                                    #    l'archive du test : quelques minutes)
python -m scripts.celebres --seulement-hesitants   # ne refait que les 5 derniers (10 s)
python -m scripts.hesitants         # -> results/hesitants*.csv (une dizaine de minutes)
python -m scripts.export_demo       # les ajoute à docs/data/demo.json
```

Les deux démos les chargent d'un clic : le bouton « Malwares célèbres » de l'interface
Streamlit (page « Analyser une ligne de features », puis le choix du malware par son nom) et les
trois rangées de boutons de la page statique (connus du modèle / hors des 10 / signalés inconnus).

**Présentation en anglais.** `rapport/soutenance_EN.pptx` (14 diapositives, notes d'oral
comprises) se reconstruit à partir des résultats :

```bash
python rapport/soutenance/figures_en.py     # 3 figures en anglais (jeu préparé nécessaire)
python rapport/soutenance/build_pptx.py     # -> rapport/soutenance_EN.pptx (python-pptx)
```

### 6.9 Extension Chrome

[extension/](extension/README.md) montre la démo dans un panneau latéral de Chrome. Le modèle y
tourne en JavaScript, sans serveur. Installation : `chrome://extensions`, mode développeur,
« Charger l'extension non empaquetée », dossier `extension/`. Après un nouvel entraînement :

```bash
python -m scripts.export_extension
```

La version 2 (analyser un `.exe`) demande un détecteur sain / malveillant. Les commandes sont dans
[DETECTEUR.md](DETECTEUR.md) : `malware_family.prepare_detector` (données), `scripts.train_detector`
(entraînement), `scripts.ablation_portable` (features à garder).

## 7. Sécurité

- EMBER2024 ne contient **que des caractéristiques extraites**. Aucun code malveillant n'est
  téléchargé, stocké ou exécuté.
- Le jeu complémentaire EMBER2024-capa, qui contient du code malveillant désassemblé, n'est
  jamais téléchargé.
- Le code du projet ne lit que du JSON. Il n'analyse jamais de fichier exécutable.
- Les `sha256` servent uniquement d'identifiants. Ne télécharge pas les binaires
  correspondants depuis une plateforme d'analyse de malwares.
- Le dossier `data/` est exclu de git (`.gitignore`) : ne versionne jamais les données.

## 8. Dépannage

| Problème | Solution |
|----------|----------|
| `Impossible d'interroger Hugging Face` | Vérifie ta connexion et un éventuel proxy, ou télécharge les archives avec ton navigateur (§ 4.2). |
| `… est corrompu` | L'archive a été supprimée : relance la commande. |
| `Attention : il faut … Go` | Libère de l'espace, ou choisis un autre disque avec `--dest`, puis utilise `prepare --data-dir`. |
| Manque de RAM pendant l'entraînement | Relance `prepare` avec un plafond plus bas, par exemple `--max-per-family 3000`. |
| `Archives EMBER2024 introuvables` | Lance d'abord `python -m malware_family.download`, ou indique `--data-dir`. |
| Google Colab | Les mêmes commandes fonctionnent, préfixées par `!` (`!python -m malware_family.download`). Change de dossier avec `%cd`. |

**Pourquoi ne pas utiliser le paquet officiel `thrember` ?**

- **Son installation échoue aujourd'hui.** Avec `signify` ≥ 0.9, `import thrember` plante.
  Sous Linux avec un OpenSSL récent, `oscrypto` ne trouve pas la bibliothèque.
- **Sa préparation ne passe pas sur un portable.** Il vectorise tous les fichiers, bénins
  compris (environ 24 Go pour le train PE), puis charge tout en mémoire.

`malware_family/ember_features.py` reproduit exactement sa vectorisation, sans ces
dépendances. Les tests vérifient qu'elle donne des vecteurs identiques au bit près.

## 9. Structure du dépôt

```
malware_family/
  download.py        téléchargement et vérification des archives EMBER2024 utiles
  prepare.py         sélection des familles et vectorisation → data/processed/
  prepare_detector.py  jeu sain / malveillant pour l'extension (DETECTEUR.md)
  dataset.py         load_dataset() pour scikit-learn, et vérification de l'installation
  ember_features.py  vectorisation EMBER2024 (2568 features) et noms des features
  tree_shap.py       SHAP exact pour HistGradientBoosting
  figures.py         conventions communes pour les figures du rapport
notebooks/           01_exploration, 02_features (A) ; 03_modeles (B) ; 04_importance (C)
scripts/             hash_lookup.py (A) ; train.py, evaluate.py (B) ; importance.py (C) ;
                     train_detector.py (B), ablation_portable.py (C), export_extension.py (A)
extension/           extension Chrome (version 1)
app/                 interface web de démonstration (Streamlit) : demo.py, et core.py (sa logique)
.streamlit/          réglages de l'interface : en local seulement, thème sombre
docs/                démo statique pour GitHub Pages (HTML, CSS, JS) ; données : scripts/export_demo.py
results/             métriques, prédictions, importances, listes de features
  figures/           figures PNG du rapport, préfixées par le rôle (A_, B_, C_)
rapport/             rapport (une section par fichier, voir rapport/README.md) et diapositives
plan/                répartition du travail à trois : A (données), B (modèles), C (importance)
AVANCEMENT.md        checklist de l'avancement de l'équipe, à cocher au fil de l'eau
GUIDE_DEBUTANT.txt   explications pour débutants, commandes Windows et macOS, glossaire
tests/               tests hors ligne sur des données synthétiques
data/                (non versionné) raw/ = archives EMBER2024, processed/ = données préparées
models/              (non versionné) modèles entraînés .joblib
```

Chacun ne modifie que ses fichiers (voir `plan/`) : pas de conflit git. Jamais de données,
de modèles ni de `.venv` dans git.

## Références

- R. J. Joyce, G. Miller, P. Roth, R. Zak, E. Zaresky-Williams, H. Anderson, E. Raff et J. Holt,
  *EMBER2024 – A Benchmark Dataset for Holistic Evaluation of Malware Classifiers*, KDD 2025.
  [arXiv:2506.05074](https://arxiv.org/abs/2506.05074)
- Code d'origine de la vectorisation : [thrember](https://github.com/FutureComputing4AI/EMBER2024)
  (licence Apache 2.0).
