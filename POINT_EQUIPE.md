# Point d'équipe du 22/12

Tout le travail est maintenant sur `main` : la branche `Abou`, la branche `phase4` de Bryce et
les ajouts du jour. Les 88 tests passent. La liste détaillée des cases reste dans
[AVANCEMENT.md](AVANCEMENT.md).

## Pour repartir sur la même base

```bash
git checkout main
git pull
python -m pip install -r requirements.txt
```

`python-pptx` a été ajouté aux dépendances : il sert à reconstruire le PowerPoint.

## Ce qui a changé

- **La branche de Bryce est intégrée.** Sections 4 et 5 du rapport, variante à 20 familles
  (`results/top20/`, F1 macro 0,911), `scripts/synthese.py` et ses tests, diapositives 9 à 12.
- **La partie de Kenneth est rédigée.** [Section 6](rapport/06_importance.md) du rapport et
  diapositives 13 à 15 de [la trame](rapport/diapositives.md), écrites à partir de son calcul du
  17/11. Kenneth, relis-les : c'est ton travail, il faut que tu puisses le défendre à l'oral.
- **Vingt fichiers de malwares célèbres pour la démo**, dans `tests/data/celebres_ember2024.jsonl` : un vrai
  fichier du test pour chacun, seulement ses features, aucun exécutable.
  - 5 familles que le modèle connaît : Glupteba, Upatre, Sinowal, Expiro, Berbew. Il les
    reconnaît toutes.
  - 10 familles très connues qu'il n'a jamais apprises : WannaCry, Petya, Emotet, Zeus, TrickBot,
    Conficker, Mydoom, LockBit, REvil, Ryuk. Il répond **wacatac** pour les dix (l'étiquette
    fourre-tout), avec au moins 0,9 pour neuf. Au seuil par défaut (0,5), aucun n'est
    signalé « inconnu ». C'est l'exemple parfait de la limite du monde fermé, à garder pour l'oral.
  - 5 fichiers que le modèle signale vraiment « inconnus » : Emotet, Zeus, Sality, Ramnit, RedLine.
    Ils sont choisis pour l'exemple : seulement 46 fichiers sur 13 243 (0,35 %) de familles célèbres
    passent sous 0,5. À dire si on nous pose la question. Un bouton les charge dans la démo Streamlit (page « Analyser une
  ligne de features ») et dans la page statique (section « Démo »). On y voit leurs données
  statiques : taille, entropie, sections, imports, date écrite dans l'en-tête, détections.
  Le modèle reconnaît les cinq.
- **Le PowerPoint de soutenance est en anglais.** [rapport/soutenance_EN.pptx](rapport/soutenance_EN.pptx),
  15 diapositives avec les notes d'oral. Il s'ouvre dans PowerPoint (F5 pour présenter). Pour le
  reconstruire après un changement de résultats : README § 6.8.
- **Une erreur corrigée dans les explications SHAP.** Le paquet `shap` décalait les colonnes de notre
  modèle : les features affichées n'étaient pas toujours les bonnes. L'indice « password » de Berbew
  était faux, **ne le dites pas à l'oral**. La section 6.4, la figure 6.4, la diapositive 10 et la
  démo sont refaites. Les scores, la permutation et l'ablation ne changent pas.
- **Une extension Chrome** ([extension/](extension/README.md)) : la même démo dans un panneau du
  navigateur, sans connexion. La suite, et ce que Bryce et Kenneth doivent entraîner, est dans
  [DETECTEUR.md](DETECTEUR.md).
- **Un test qui échouait sur le PC d'Abou** (le dossier `C:\ember2024` le faisait réussir à tort)
  ne dépend plus de la machine.

## Les chiffres à connaître par cœur

| | |
|---|---|
| Modèle | HistGradientBoosting (scikit-learn), choisi sur les semaines les plus récentes du train |
| Test | 30 948 fichiers, F1 macro 0,917, exactitude 98,2 % |
| Sans sinowal (9 fichiers) | F1 macro 0,966 |
| Erreurs | 545 sur 561 passent par wacatac, une étiquette générique |
| Groupe le plus utile | l'en-tête PE : le mélanger fait perdre 0,32 de F1 macro |
| Modèle réduit | 100 features donnent le même score, entraînement 16 fois plus court |

## Qui présente quoi (PowerPoint anglais)

| Diapositives | Sujet | Qui |
|---|---|---|
| 1 à 4 | question, données, deux problèmes corrigés | Abou |
| 5 à 8 | méthode, résultats, erreurs, stabilité dans le temps | Bryce |
| 9 et 10 | ce que regarde le modèle, un indice par famille | Kenneth |
| 11 | démo : 5 malwares célèbres que le modèle reconnaît | Abou (Bryce aux commandes) |
| 12 | démo : WannaCry, Emotet, LockBit… que le modèle n'a jamais vus | Abou |
| 13 | de la démo à un vrai outil : lire un `.exe`, détecteur, famille (ajoutée le 29/12) | Abou |
| 14 et 15 | limites et conclusion | tous |

## Scénario de démo (2 minutes)

1. Ouvrir la page de démo, section « Démo ».
2. Cliquer sur **Glupteba** : l'en-tête dit 1971 (une fausse date), 16 sections, pas de Rich
   header. Le modèle répond glupteba, surtout à cause de sa taille de pile.
3. Cliquer sur **Berbew** : le modèle décide presque seulement sur l'en-tête (97 %), surtout la version
   de l'éditeur de liens. Il reconnaît la fabrication du fichier, pas son comportement.
4. Dans « Très connus, mais hors des 10 familles », cliquer sur **WannaCry** : le modèle répond
   wacatac à 96 %. Il ne connaît pas WannaCry et range ce qu'il ne connaît pas dans l'étiquette
   fourre-tout.
5. Dans la rangée « signalés inconnue », cliquer sur **Emotet** : probabilité 0,41, sous le seuil
   de 0,5, la démo répond « inconnue ? ». C'est ce qu'on voudrait pour tous, mais c'est rare.

Si la page ne charge pas le jour J, l'extension Chrome marche sans connexion, et les diapositives 11 et 12 montrent les mêmes résultats.

## Ce qu'il reste à faire

**Abou**
- [x] Extraire les features d'un `.exe` en JavaScript ([DETECTEUR.md](DETECTEUR.md))
- [ ] Brancher l'extraction et le détecteur dans l'extension, quand Bryce aura livré les deux modèles de l'étape 4
- [x] Section 9 (conclusion), à relire par Bryce et Kenneth
- [ ] Assemblage du rapport, quand la section 7 sera rédigée
- [ ] Faire servir GitHub Pages depuis `main` (Settings → Pages)

**Bryce**
- [x] Entraîner le détecteur sain / malveillant : 94,0 % des malwares détectés, 1,06 % de fausses alertes
- [ ] Réentraîner les deux modèles sans `pefilewarnings` ni `authenticode` ([DETECTEUR.md](DETECTEUR.md), étape 4)
- [ ] Choisir le seuil du détecteur et le justifier en une demi-page
- [ ] Relire la section 6 de Kenneth (relecture croisée)
- [ ] Section 7 (discussion) avec Kenneth, à partir de `rapport/apports_B_discussion.md`. Attention, ce
  fichier dit que le seuil de rejet n'a pas été testé sur d'autres familles : c'est fait depuis (section 5.7)
- [ ] Relire la fin de la section 5.7 : Abou y a ajouté la mesure sur 41 autres familles
- [ ] Préparer l'oral des diapositives 5 à 8 avec les notes du PowerPoint

**Kenneth**
- [x] Coût du retrait des features difficiles à porter, pour les familles
- [ ] Même mesure pour le détecteur : `python -m scripts.ablation_portable detecteur`
- [ ] Relire la section 6.4 et la diapositive 10 après la correction SHAP
- [ ] Relire la section 6 et les diapositives 13 à 15, corriger ce qui ne te convient pas
- [ ] Remplir les cellules « À compléter » du notebook 04
- [ ] Préparer l'oral des diapositives 9 et 10

**Tous**
- [ ] Relecture croisée : A relit B, B relit C, C relit A
- [ ] Une répétition complète et chronométrée, avec la démo
