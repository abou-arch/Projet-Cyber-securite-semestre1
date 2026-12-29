# Extension, version 2 : ce qu'il faut entraîner

La version 1 de l'extension Chrome marche ([extension/](extension/README.md)). La version 2 doit
analyser un `.exe` que l'utilisateur dépose. Pour cela il manque deux modèles, à entraîner par
**Bryce** et **Kenneth**. Le reste (données, extraction des features en JavaScript, interface) est
pour **Abou**.

## Pourquoi un nouveau modèle

Le modèle actuel n'a vu que des malwares. Sur 810 fichiers sains du test, il en nomme 808 comme un
malware. Déposer la calculatrice de Windows donnerait donc presque sûrement « wacatac ». Il faut
d'abord un **détecteur** (sain ou malveillant), et ne demander la famille que s'il répond « malveillant ».

## Qui fait quoi

| Étape | Qui | Résultat attendu | État |
|---|---|---|---|
| 1. Préparer le jeu sain / malveillant | Abou | `Win32_detecteur/`, même format que `Win32_top10/` | fait |
| 2. Entraîner le détecteur | **Bryce** | `models/detecteur.joblib` et `results/detecteur/metrics.json` | fait, manque la demi-page (seuil choisi) |
| 3. Mesurer ce que coûtent les features difficiles à porter | **Kenneth** | `results/detecteur/ablation_*.csv` et une recommandation | familles : fait ; détecteur : à faire |
| 4. Réentraîner les deux modèles sur les features retenues | Bryce | deux `.joblib` | **à faire, bloque l'étape 6** |
| 5. Extraire les features d'un `.exe` en JavaScript | Abou | mêmes valeurs que l'extracteur Python | fait |
| 6. Brancher le tout dans l'extension | Abou | version 2 | attend l'étape 4 |

Les scripts des étapes 1 à 4 sont prêts. Bryce et Kenneth peuvent travailler en même temps : si le
modèle de Bryce n'existe pas encore, le script de Kenneth prend un réglage par défaut.

## Résultats reçus le 29 décembre

Premier détecteur de Bryce, avec toutes les features, sur les 60 000 fichiers du test (AUC 0,996).
Abou a recalculé les prédictions avec le modèle : mêmes chiffres.

| Seuil | Malwares détectés | Fausses alertes |
|---|---:|---:|
| 0,657 (1 % visé) | 94,0 % | 1,06 % |
| 0,976 (0,1 % visé) | 77,8 % | 0,02 % |

**Ce modèle ne va pas dans l'extension.** Elle laisse `pefilewarnings` et `authenticode` à zéro. Sans
réentraînement, les fausses alertes passent alors de 1,06 % à 2,86 % et la détection de 94,0 % à
92,5 % (seuil 0,657). D'où l'étape 4.

Pour les familles, retirer ces deux groupes ne coûte presque rien : F1 macro 0,914 au lieu de 0,915
(`results/detecteur/ablation_familles.csv`).

## Avant de commencer

```bash
git checkout main
git pull
python -m pip install -r requirements.txt
```

Il faut les deux archives `Win32_train.zip` et `Win32_test.zip` (les mêmes que pour les familles).
Les commandes supposent `C:/ember2024/raw` ; adaptez le chemin si les vôtres sont ailleurs.
**Mémoire** : fermez le navigateur et les gros logiciels avant d'entraîner. Si Python s'arrête avec
`MemoryError`, ajoutez `--lignes 50000`.

## Le jeu de données (étape 1)

```bash
python -m malware_family.prepare_detector --data-dir C:/ember2024/raw --out-dir C:/ember2024/processed/Win32_detecteur --jobs 5
python -m malware_family.dataset C:/ember2024/processed/Win32_detecteur
```

- `y = 0` : sain, `y = 1` : malveillant. Train : 100 000 de chaque. Test : 30 000 de chaque.
- Chaque semaine d'EMBER2024 fournit autant de fichiers des deux classes. Le découpage dans le temps
  est conservé et aucun fichier du test n'est dans le train.
- Le tirage est fixe (`--seed 0`) : tout le monde obtient exactement le même jeu.
- Il occupe 2,7 Go sur le disque. La préparation a pris 10 minutes sur le PC d'Abou.

## Bryce : le détecteur

```bash
python -m scripts.train_detector --dataset C:/ember2024/processed/Win32_detecteur
```

Le script compare deux réglages de `HistGradientBoostingClassifier` sur les dernières semaines du
train, fixe les seuils sur ces mêmes semaines, réentraîne le meilleur, puis mesure sur le test. Il
utilise 100 000 lignes par défaut ; `--lignes 0` prend les 200 000 si la mémoire suit (environ 8 Go).

| Fichier de `results/detecteur/` | Ce qu'il faut y regarder |
|---|---|
| `metrics.json` | AUC, malwares détectés et fausses alertes à deux seuils (1 % et 0,1 % visés) |
| `par_semaine.csv` | le détecteur vieillit-il au fil du test ? |
| `familles_manquees.csv` | les familles de malwares qui lui échappent le plus |

À faire ensuite :

1. **Choisir le seuil** et le justifier. Un utilisateur dépose surtout des fichiers sains : à 1 % de
   fausses alertes, un fichier sain sur cent est accusé à tort.
2. Comparer les fausses alertes visées à celles réellement obtenues sur le test.
3. Exporter vers l'extension avec la commande affichée à la fin de l'entraînement, et vérifier que
   le fichier fait moins de 5 Mo.
4. Écrire une demi-page : réglage, scores, seuil choisi, limites.

Si tu essaies d'autres réglages, reste sur `HistGradientBoostingClassifier` : l'export ne lit ni
LightGBM ni XGBoost. Et ne choisis jamais un réglage d'après le test.

## Kenneth : quelles features garder

Certaines features sont très difficiles à recalculer à l'identique dans un navigateur, et une
valeur légèrement différente peut changer la réponse. Mesure ce que l'on perd sans elles :

| Groupe | Features | Difficulté |
|---|---:|---|
| `pefilewarnings` | 88 | dépend des messages exacts de la bibliothèque Python `pefile` |
| `authenticode` | 8 | demande de lire la signature numérique et ses certificats |
| `strings` | 177 | 77 motifs de texte à reproduire exactement |

```bash
python -m scripts.ablation_portable detecteur
python -m scripts.ablation_portable familles
```

Chaque commande réentraîne le modèle complet, puis cinq versions sans un ou plusieurs de ces groupes.
C'est long, mais chaque ligne est enregistrée dès qu'elle est prête : si tu arrêtes, relance la même
commande et elle reprend. Tableaux : `results/detecteur/ablation_detecteur.csv` et
`ablation_familles.csv`.

À faire ensuite :

1. Pour le **détecteur**, regarder `detection_fa_1%` : combien de malwares détectés en moins ?
2. Pour les **familles**, regarder `f1_macro` et le F1 de chaque famille. À surveiller :
   `pefilewarnings` pèse 18 % dans les décisions pour sinowal, mais sinowal n'a que 9 fichiers dans
   le test, donc son F1 bouge beaucoup pour un seul fichier.
3. Conclure par une phrase : « on garde tel ensemble, on perd tant ».

Les features retirées sont mises à zéro : le modèle garde 2 568 colonnes et l'extension n'a rien à
changer.

## Étape 4 : les deux modèles définitifs (Bryce)

Sans les deux groupes que l'extension ne calcule pas :

```bash
python -m scripts.train_detector --sans pefilewarnings authenticode --model models/detecteur_portable.joblib --results-dir results/detecteur_portable
python -m scripts.train --candidates hgb_lr0.1_leaves31 hgb_lr0.05_leaves63 --sans pefilewarnings authenticode --model models/familles_portable.joblib --results-dir results/familles_portable
```

Les deux commandes écrivent à côté des modèles existants, qui ne changent pas.
Les modèles ne sont pas dans Git : envoie les deux `.joblib` à Abou.

Kenneth, relis aussi la section 6.4 : le calcul SHAP était faux et je l'ai refait (voir
[POINT_EQUIPE.md](POINT_EQUIPE.md)).

## Étape 5 : l'extraction en JavaScript (Abou)

`extension/core/extract.js` lit un programme et calcule les mêmes features que l'extracteur Python
d'EMBER2024, sans l'exécuter. Il laisse deux groupes à zéro, `authenticode` et `pefilewarnings` :
l'extension devra donc utiliser des modèles entraînés avec `--sans pefilewarnings authenticode`
(étape 4). Si Kenneth montre qu'on y perd trop, il faudra les ajouter.

Vérification sur des programmes sains déjà présents sur le PC (demande Node.js, le dossier
`EMBER2024/` et `python -m pip install pefile`) :

```bash
python -m scripts.verifier_extraction C:/Windows/SysWOW64 --nombre 60 --max-mo 1
```

Résultat : 190 programmes sur 190 identiques, et 990 copies volontairement abîmées sur 990.

## Règles

- Aucun malware réel, ni téléchargé ni exécuté. Les entraînements n'utilisent que les features
  d'EMBER2024. Pour tester l'extraction, on prend des programmes sains.
- La version 2 change une règle du projet : l'extension **lira** un `.exe` choisi par
  l'utilisateur. Elle ne l'exécutera pas et ne l'enverra nulle part. À valider ensemble.
- Chacun travaille sur sa branche et prévient avant de fusionner dans `main`.
- Priorité à la soutenance : si le temps manque, la version 1 suffit pour la démo.
