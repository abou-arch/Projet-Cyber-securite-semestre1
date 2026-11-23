# Apports de B pour la section 7 (Discussion et limites)

*Rôle B, phase 4 (« aider C sur Discussion et limites »). Ce fichier n'est pas une section du
rapport : `pandoc 0*.md` ne le prend pas. C reprend ce qu'il veut dans `07_discussion.md`, puis le
fichier peut être supprimé. Chiffres : sections 5.1 à 5.7.*

## Points à ajouter ou à préciser

- **Dérive temporelle : plus faible que prévu, mais sur 3 mois seulement.** Sur les familles
  d'au moins 20 fichiers par semaine, le F1 macro reste entre 0,961 et 0,985, sans tendance
  (pente +0,0001 par semaine, section 5.3). La pente brute de −0,005 par semaine vient de familles
  présentes avec un ou quelques fichiers. La dérive se voit surtout dans la **composition** du flux
  (familles qui disparaissent) et dans les étiquettes (section 2.6). À nuancer : 12 semaines de
  test, c'est court.
- **Étiquettes bruitées : les filtrer n'aide pas.** Le modèle appris sur les seules étiquettes
  sûres fait moins bien, même sur un test à étiquettes sûres (0,807 contre 0,859, section 5.4) :
  le filtre retire presque toute la famille wacatac. Les « erreurs » vers wacatac (97 % des
  erreurs, section 5.2) sont en partie des désaccords d'étiquetage : le F1 mesuré est donc
  probablement une **borne basse** de la qualité réelle sur les autres familles.
- **Petites familles du test.** Le rappel de sinowal (9 fichiers) varie de 11 points par fichier ;
  le F1 macro avec et sans sinowal (0,917 et 0,966) doit toujours être donné ensemble.
- **Monde fermé et seuil de rejet.** Le seuil 0,9 rend les réponses plus sûres (99,1 % de
  réponses justes pour 97,2 % des fichiers, section 5.7), mais il n'a pas été testé sur des
  malwares d'autres familles (58 % du test d'EMBER2024, section 2.7). Piste : mesurer la part de
  ces fichiers rejetés avec le seuil 0,9.
- **Choix du modèle.** Les candidats sont à 1 point de F1 près en validation, et l'écart entre
  HistGradientBoosting et LightGBM (0,002) est plus petit que l'effet de la graine (± 0,004).
  Seulement deux réglages par modèle ont été testés : une recherche plus large changerait peu le
  résultat, mais n'a pas été faite.
- **Importance calculée sur le test.** Le classement des features de C (permutation sur le test)
  sert au modèle réduit de la section 5.6 : il faudrait le refaire sur la validation pour un
  modèle réduit définitif.
- **Coût.** 100 features donnent le même F1 que 2 568, pour un entraînement 16 fois plus court
  (section 5.6) : intéressant pour un modèle à réentraîner souvent face à la dérive.
- **Variante à 20 familles** : pas encore entraînée (section 5.5).

## Relecture des sections de C (phase 4 : « B relit C »)

État au 23/11 : `06_importance.md` et `07_discussion.md` ne contiennent encore que le plan. Points
à vérifier quand C aura rédigé :

- citer les paires confondues de la section 5.2 (expiro, glupteba, flystudio → wacatac) dans la
  section 6.4 ;
- la section 6.5 (modèle réduit) peut renvoyer à la section 5.6 au lieu de refaire le calcul ;
- préciser que l'importance par permutation est mesurée sur le test, avec le modèle final
  HistGradientBoosting (et non la forêt du premier calcul) ;
- utiliser les mêmes chiffres que `results/` (F1 macro 0,917 de référence).
