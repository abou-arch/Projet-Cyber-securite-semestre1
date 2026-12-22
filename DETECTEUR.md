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

| Étape | Qui | Résultat attendu |
|---|---|---|
| 1. Préparer le jeu sain / malveillant | Abou | `Win32_detecteur/`, même format que `Win32_top10/` |
| 2. Entraîner le détecteur | **Bryce** | `models/detecteur.joblib` et `results/detecteur/metrics.json` |
| 3. Mesurer ce que coûtent les features difficiles à porter | **Kenneth** | `results/detecteur/ablation.csv` et une recommandation |
| 4. Réentraîner les deux modèles sur les features retenues | Bryce | deux `.joblib` |
| 5. Extraire les features d'un `.exe` en JavaScript | Abou | mêmes valeurs que l'extracteur Python |
| 6. Brancher le tout dans l'extension | Abou | version 2 |

Les étapes 2 et 3 attendent l'étape 1. **Le script de préparation n'existe pas encore** :
`malware_family/prepare.py` ne garde que les malwares. L'étape 5 peut avancer en parallèle.

## Le jeu de données (étape 1)

- EMBER2024 Win32 : 780 000 fichiers sains et 780 000 malveillants dans le train, 180 000 de chaque
  dans le test. Tout prendre ferait 16 Go en mémoire.
- Proposition : 100 000 de chaque pour le train, 30 000 de chaque pour le test, tirés au hasard
  avec une graine fixe et répartis sur toutes les semaines. Environ 2 Go pour le train.
- `y = 0` : sain, `y = 1` : malveillant. Découpage dans le temps conservé, doublons retirés, lignes
  triées par date.

## Bryce : le détecteur

1. Entraîner un `HistGradientBoostingClassifier` de scikit-learn, avec les mêmes colonnes
   catégorielles que `scripts/train.py`. **Pas de LightGBM ni de XGBoost** : l'export vers
   l'extension ne lit que ce type de modèle.
2. Choisir les réglages sur les dernières semaines du train, jamais sur le test.
3. Ne pas se contenter de l'exactitude. Un utilisateur dépose surtout des fichiers sains : à 1 % de
   fausses alertes, un fichier sain sur cent serait accusé à tort. À donner :
   - le taux de détection à 1 % et à 0,1 % de fausses alertes, et l'AUC ;
   - le seuil de probabilité correspondant, **fixé sur la validation**, puis le taux de fausses
     alertes réellement obtenu sur le test ;
   - les mêmes chiffres semaine par semaine, pour voir s'il vieillit.
4. Garder un modèle petit : moins de 5 Mo une fois exporté. Le modèle de familles en fait 1,8.

Pour vérifier que le modèle s'exporte :

```bash
python -m scripts.export_extension --model models/detecteur.joblib --familles sain malveillant --out extension/data/detecteur.json
```

## Kenneth : quelles features garder

Certaines features sont très difficiles à recalculer à l'identique dans un navigateur, et une
valeur légèrement différente peut changer la réponse. Mesure ce que l'on perd sans elles :

| Groupe | Features | Difficulté |
|---|---:|---|
| `pefilewarnings` | 88 | dépend des messages exacts de la bibliothèque Python `pefile` |
| `authenticode` | 8 | demande de lire la signature numérique et ses certificats |
| `strings` | 177 | 77 motifs de texte à reproduire exactement |

1. Pour chaque ligne, puis pour `pefilewarnings` + `authenticode`, puis pour les trois ensemble :
   réentraîner sans ces features et comparer au modèle complet.
2. Le faire pour le **détecteur** (détection à 1 % de fausses alertes) et pour le **modèle de
   familles** (F1 macro et F1 de chaque famille). À surveiller : `pefilewarnings` pèse 18 % dans les
   décisions pour sinowal.
3. **Mettre les colonnes à zéro au lieu de les supprimer.** Le modèle garde 2 568 colonnes et
   l'extension n'a rien à changer.
4. Conclure par une phrase : « on garde tel ensemble, on perd tant ».

Kenneth, relis aussi la section 6.4 : le calcul SHAP était faux et je l'ai refait (voir
[POINT_EQUIPE.md](POINT_EQUIPE.md)).

## Règles

- Aucun malware réel, ni téléchargé ni exécuté. Les entraînements n'utilisent que les features
  d'EMBER2024. Pour tester l'extraction, on prend des programmes sains.
- La version 2 change une règle du projet : l'extension **lira** un `.exe` choisi par
  l'utilisateur. Elle ne l'exécutera pas et ne l'enverra nulle part. À valider ensemble.
- Chacun travaille sur sa branche et prévient avant de fusionner dans `main`.
- Priorité à la soutenance : si le temps manque, la version 1 suffit pour la démo.
