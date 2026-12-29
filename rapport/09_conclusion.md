# 9. Conclusion

*Rôles A, B et C. Chiffres tirés des sections 2 à 6, de `results/hesitants_par_famille.csv` et de
`results/detecteur/metrics.json`.*

## 9.1 Réponses aux trois questions

**Performance.** On peut reconnaître la famille d'un malware sans l'exécuter. Sur les 30 948
fichiers du test, le modèle retenu (HistGradientBoosting) donne la bonne famille dans 98,2 % des
cas, avec un F1 macro de 0,917. Ce score monte à 0,966 sans sinowal, qui n'a que 9 fichiers dans le
test. Avec 20 familles au lieu de 10, le F1 macro reste à 0,911 (section 5.5). Sur les 561 erreurs,
545 passent par wacatac, un nom générique que les antivirus donnent à des malwares variés. Une
partie de ces erreurs vient donc sans doute de l'étiquette, et non du modèle.

**Robustesse dans le temps.** Nous ne mesurons pas de baisse sur les trois mois du test. Pour les
familles d'au moins 20 fichiers dans la semaine, le F1 macro reste entre 0,961 et 0,985, sans
tendance (section 5.3). Ce qui change, c'est le mélange des familles : sfone, grandoreiro et sinowal
ont presque disparu du test. Trois mois restent une période courte, et nous ne savons pas ce que
deviendrait le score après un an.

**Interprétation.** Le modèle regarde d'abord l'en-tête du fichier. Mélanger ses 74 champs fait
perdre 0,32 de F1 macro, trois fois plus que n'importe quel autre groupe, et un modèle entraîné sur
l'en-tête seul atteint 0,891 (section 6.2). Les champs les plus utiles sont la version de l'éditeur
de liens, la taille de pile réservée et la somme de contrôle. Ils décrivent la façon dont le fichier
a été fabriqué, pas ce qu'il fait une fois lancé. Chaque famille a aussi ses propres indices :
l'en-tête pour berbew, les bibliothèques importées pour sfone. Enfin, beaucoup de features se
répètent : les 100 plus importantes donnent le même F1 macro que les 2 568, avec un entraînement
16 fois plus court (section 5.6).

## 9.2 Ce que nous avons construit

La chaîne de préparation télécharge les données, les vérifie et les transforme en un jeu prêt à
l'emploi. Son contrôle a montré que chaque ligne des archives Win32 y figure deux fois. Tous les
résultats de ce rapport viennent du jeu corrigé (section 2.4).

L'analyse SHAP nous a fait trouver une autre erreur. Le paquet `shap` attribuait les résultats de
notre modèle à de mauvaises colonnes. Nous avons écrit notre propre calcul, dont la somme redonne
bien le score du modèle (section 6.1).

Une démonstration permet d'essayer le modèle. Elle existe sous trois formes :

- une application locale, qui fait tourner le modèle Python ;
- une [page web](https://abou-arch.github.io/Projet-Cyber-securite-semestre1/), qui montre des
  résultats calculés à l'avance ;
- une extension Chrome, qui recalcule la réponse et son explication dans le navigateur, sans
  serveur.

On y choisit un fichier du test, on voit la famille prédite, la probabilité de chaque famille et les
features qui ont compté. Les trois versions n'utilisent que des features : aucune n'accepte
d'exécutable.

## 9.3 Limites et perspectives

La démonstration contient des malwares célèbres, et elle rend visible la principale limite du projet.
Le modèle reconnaît les cinq dont il a appris la famille, comme Glupteba et Berbew. Mais il range
WannaCry et LockBit dans wacatac, car il ne sait répondre que par l'une de ses 10 familles. Or
58 % des malwares du test appartiennent à d'autres familles (section 2.7).

Demander au modèle de répondre « inconnu » quand il hésite ne suffit pas. Nous l'avons vérifié sur
13 243 fichiers de 41 familles qu'il n'a jamais apprises. Avec un seuil de 0,5, il n'en signale que
46 (0,35 %). Avec un seuil de 0,9, il en signale 2 850 (21,5 %) : près de quatre fichiers sur cinq
reçoivent encore une mauvaise famille, avec une probabilité élevée. La première suite à donner au
projet est donc une vraie méthode pour détecter les familles inconnues.

Le modèle suppose aussi que le fichier est déjà connu comme malveillant. Pour analyser n'importe quel
programme, il faut d'abord un détecteur qui sépare les fichiers sains des malwares. Nous en avons
entraîné un premier. Sur 60 000 fichiers de test, avec un seuil réglé pour environ 1 % de fausses
alertes, il trouve 94,0 % des malwares et accuse à tort 1,06 % des fichiers sains. Il n'est pas
encore relié à la démonstration.

Trois autres pistes prolongeraient ce travail :

- mesurer le score sur une période plus longue et réentraîner le modèle régulièrement. Le modèle à
  100 features s'y prête par sa rapidité, mais il faudrait d'abord refaire son classement sur la
  validation, car il a été établi sur le test (section 5.6) ;
- étendre l'étude aux autres types de fichiers d'EMBER2024, comme Win64 et .NET ;
- vérifier si le modèle résiste à un attaquant qui modifie les champs de l'en-tête, puisque c'est là
  qu'il cherche ses indices.

En l'état, le classifieur peut aider un analyste à trier des fichiers déjà jugés malveillants. Sa
réponse doit être lue avec sa probabilité, et vérifiée quand il annonce wacatac.
