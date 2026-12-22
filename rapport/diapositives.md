# Soutenance : trame des diapositives

*A coordonne ; chacun prépare et présente sa partie. Durée proposée : **15 minutes** et
questions. À ajuster dès que la durée officielle est connue.*

## Répartition et minutage

| Partie | Diapositives | Présente | Durée |
|---|---|---|---:|
| Introduction et données | 1 à 8 | A | 5 min |
| Modèles et résultats | 9 à 12 | B | 5 min |
| Importance des features | 13 à 15 | C | 4 min |
| Limites, éthique, conclusion | 16 à 18 | A, B et C | 1 min |

## Règles communes

- **Une idée par diapositive**, dite dans son titre : « Le test est 1 000 fois plus déséquilibré
  que le train », plutôt que « Effectifs ».
- **Au plus 5 lignes de texte.** Le détail va à l'oral et dans le rapport.
- **Figures** prises dans `results/figures/` (style commun, une couleur fixe par famille).
- **Chiffres** identiques à ceux du rapport, sur le jeu `Win32_top10` dédoublonné.
- **Même modèle de diapositives pour tous.** A le fournit avant la répétition.
- **Transitions** : chacun annonce la partie suivante et la personne qui la présente.

---

## Partie A : introduction et données (5 min)

### 1. Titre
- Classification de familles de malwares par analyse statique (EMBER2024).
- Noms de A, B et C, formation, date.

### 2. Pourquoi reconnaître la famille d'un malware ?
- La plupart des malwares sont des variantes de quelques familles.
- La famille indique quoi faire : réagir, prioriser, suivre une campagne.
- *Oral* : les antivirus ne s'accordent pas sur les noms, d'où ClarAVy.

### 3. Notre approche : l'analyse statique, sans exécuter le fichier
- Statique = examiner sans exécuter (en-têtes, imports, sections, octets). Rapide et sans danger.
- EMBER2024 : 3,2 millions de fichiers, déjà réduits à des features. **Aucun exécutable.**
- Question : prédire la famille avec scikit-learn, et expliquer ce qui compte.

### 4. Le jeu : 10 familles, 100 000 fichiers en train
- Win32, 10 familles les plus fréquentes du train, 10 000 fichiers au plus par famille.
- **Figure** : `A_effectifs_familles.png`.
- Message : le train est équilibré, mais le test va de 10 000 berbew à **9 sinowal** (×1 111).

### 5. Un défaut des données, détecté et corrigé
- Chaque ligne des archives figurait **deux fois** : 49 658 lignes de test pour 30 190 fichiers.
- Correction : une ligne par `sha256`, et aucun fichier du test présent dans le train.
- *Oral* : sans cela, les petites familles auraient compté double (18 sinowal au lieu de 9).

### 6. Les malwares arrivent par vagues
- **Figure** : `A_echantillons_par_semaine.png`.
- sfone, grandoreiro et sinowal actives dans le train, presque absentes du test.
- Message : dérive temporelle, d'où une **validation temporelle** (transition vers B).

### 7. Toutes les étiquettes ne se valent pas
- **Figure** : `A_confiance_etiquettes.png`.
- wacatac : étiquette générique (confiance médiane 0,13). Des confusions sont à prévoir.
- Garder les étiquettes sûres vide wacatac, sinowal et grandoreiro (variante A : 148 wacatac).

### 8. 2 568 features, et des familles aux profils distincts
- 12 groupes : en-têtes, sections, imports, chaînes, octets… dont 1 650 colonnes hachées.
- **Figure** : `A_part_non_nulle_features.png` (ou `A_boxplots_features.png`).
- Exemples : grandoreiro, minuscule et sans imports ; glupteba et berbew, sans Rich header ;
  expiro, qui ressemble à un programme normal.
- *Transition* : « Ces différences, B va montrer jusqu'où un modèle les exploite. »

---

## Partie B : modèles et résultats (5 min)

*Rédigé par B (phase 4). Chiffres : `results/metrics.json`, `results/evaluation.json`,
`results/synthese.json` ; détail dans les sections 4 et 5 du rapport.*

### 9. Choisir le modèle sur les dernières semaines du train, jamais sur le test
- 6 modèles : un plancher (`Dummy`), 2 forêts aléatoires, 2 HistGradientBoosting, LightGBM.
- Validation temporelle : apprentissage sur les 85 % les plus anciens, choix sur les 15 % les
  plus récents ; puis réentraînement sur tout le train et **une seule** mesure sur le test.
- Métrique principale : **F1 macro** (chaque famille compte autant, test ×1 111 déséquilibré).
- *Oral* : pourquoi des arbres (échelles très différentes, référence d'EMBER) ; graine fixée.

### 10. HistGradientBoosting : F1 macro 0,917 sur le test, 0,966 sans sinowal
- **Tableau** : F1 macro de validation des 6 modèles (tableau 5.1) : de 0,951 (forêt) à
  **0,962** (HistGradientBoosting), LightGBM 0,960 ; plancher 0,000.
- Test : F1 macro **0,917**, exactitude **0,982** ; **0,966** sans sinowal (9 fichiers).
- Stable : 0,918 ± 0,004 avec 3 autres graines.
- *Oral* : l'écart validation/test vient presque entièrement de sinowal.

### 11. 97 % des erreurs passent par wacatac, une étiquette générique
- **Figure** : `B_matrice_confusion.png`.
- 545 des 561 erreurs concernent wacatac : expiro → wacatac (91), glupteba (65), flystudio (59).
- wacatac = nom de détection générique, confiance médiane 0,13 (diapositive 7) : une partie de
  ces « erreurs » est un désaccord d'étiquetage.
- sinowal : 5 sur 9 reconnus, score non interprétable.

### 12. Pas de baisse mesurable sur 3 mois ; 100 features suffisent
- **Figure** : `B_score_par_semaine_robuste.png`. Les creux du F1 par semaine viennent de
  familles à un ou quelques fichiers ; sur les familles d'au moins 20 fichiers, F1 entre 0,961 et 0,985,
  pente nulle.
- Étiquettes sûres seulement (variante A) : **moins bien** (0,807 contre 0,859 pour le modèle de
  base, sur le même test) : on perd surtout les exemples de wacatac.
- 100 features : même F1 (0,917), entraînement **16 fois plus court**.
- Seuil « inconnu » à 0,9 : 97,2 % des fichiers acceptés, 99,1 % de réponses justes (démo).
- *Transition* : « Mais sur quoi le modèle s'appuie-t-il ? C va le montrer. »

### Réserve B (questions possibles)
- Tableau complet des 6 modèles avec les durées (tableau 5.1).
- Tableau 5.3 (précision, rappel, F1 par famille) et `B_f1_selon_effectif_test.png`.
- `B_rejet_couverture.png` : précision selon la couverture.
- Pourquoi pas `class_weight` pour HistGradientBoosting (150 fois plus lent, train déjà équilibré).

---

## Partie C : importance des features (4 min)

*Rédigé pour C (Kenneth), d'après la section 6 du rapport et ses résultats `C_`. Dans le
PowerPoint anglais (`rapport/soutenance_EN.pptx`), ce sont les diapositives 9 et 10.*

### 13. L'en-tête du fichier compte le plus
- **Figure** : `C_importance_par_groupe.png` (ou le graphique natif du PowerPoint).
- Méthode en une phrase : on mélange un groupe de features à la fois sur le test et on mesure
  la baisse du F1 macro.
- En-tête PE : **−0,32** ; imports : −0,10 ; data directories : −0,08. L'en-tête seul : 0,891.
- *Oral* : aucun groupe n'est irremplaçable (en retirer un coûte 0,021 au plus) : l'information
  est redondante.

### 14. Chaque famille a ses propres indices
- **Figure** : `C_shap_groupes_par_famille.png`.
- Les trois features les plus importantes décrivent la fabrication du fichier : version de
  l'éditeur de liens, taille de pile, somme de contrôle.
- berbew et glupteba : l'en-tête (97 %, 66 %) ; sfone : les imports (82 %) ; grandoreiro : les
  data directories (49 %), surtout les imports différés. Le modèle reconnaît la fabrication du
  fichier, pas son comportement.

### 15. Pourquoi le modèle se trompe
- **Tableau 6.4** : glupteba a d'ordinaire une pile de 16,8 Mo ; les 65 glupteba classés
  wacatac ont une pile ordinaire (1,1 Mo), comme wacatac.
- Même chose pour expiro → wacatac (91) et flystudio → wacatac (59) : les fichiers confondus
  sont construits autrement que leur famille.
- *Transition* : « Ces limites, nous les résumons maintenant. »

---

## Ensemble : limites, éthique et conclusion (1 min)

### 16. Limites (C, avec B)
- Monde fermé : 58 % des malwares du test sont d'autres familles.
- Étiquettes bruitées, petites familles du test, packing et obfuscation.

### 17. Éthique et sécurité (A)
- Aucun code malveillant téléchargé ni exécuté ; EMBER2024-capa exclu.
- Le classifieur aide l'analyste, il ne décide pas à sa place.

### 18. Conclusion et perspectives (A, B et C)
- Réponse en une phrase à chacune des 3 questions : performance, robustesse, interprétation.
- Perspectives : familles inconnues, Win64 et .NET, mise à jour du modèle dans le temps.
- « Merci, place aux questions. »

---

## Diapositives de réserve (questions possibles)

- **Le hashing trick** en détail : formule, collisions, signe des valeurs.
- **Les variantes** : tableau 2.5 du rapport (étiquettes sûres) et tableau 2.3 (20 familles).
- **La chaîne de préparation** : download, prepare, vérification ; vectorisation identique au bit
  près à celle du code officiel.
- **Les 43 features constantes** et `VarianceThreshold`.

Questions à préparer :

- Pourquoi ne pas avoir exécuté les fichiers (analyse dynamique) ?
- Pourquoi plafonner à 10 000 fichiers par famille ?
- Que ferait le modèle face à une famille inconnue ?
- Le modèle résisterait-il à un malware packé ou modifié volontairement ?

## Avant la répétition

- [ ] Durée officielle connue, et minutage ajusté.
- [ ] Modèle de diapositives commun choisi (A).
- [ ] Figures de B et C dans `results/figures/`.
- [ ] Chiffres vérifiés contre le rapport (A).
- [ ] Une répétition complète, chronométrée, avec les transitions.
