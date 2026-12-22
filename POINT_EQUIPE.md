# Point d'équipe du 22/12

Tout le travail est maintenant sur `main` : la branche `Abou`, la branche `phase4` de Bryce et
les ajouts du jour. Les 76 tests passent. La liste détaillée des cases reste dans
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
- **Cinq malwares célèbres pour la démo.** Glupteba, Upatre, Sinowal, Expiro et Berbew : un vrai
  fichier du test pour chacun, dans `tests/data/celebres_ember2024.jsonl`. Ce sont seulement des
  features, aucun exécutable. Un bouton les charge dans la démo Streamlit (page « Analyser une
  ligne de features ») et dans la page statique (section « Démo »). On y voit leurs données
  statiques : taille, entropie, sections, imports, date écrite dans l'en-tête, détections.
  Le modèle reconnaît les cinq.
- **Le PowerPoint de soutenance est en anglais.** [rapport/soutenance_EN.pptx](rapport/soutenance_EN.pptx),
  13 diapositives avec les notes d'oral. Il s'ouvre dans PowerPoint (F5 pour présenter). Pour le
  reconstruire après un changement de résultats : README § 6.8.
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
| 11 | démo des malwares célèbres | Abou (Bryce aux commandes) |
| 12 et 13 | limites et conclusion | tous |

## Scénario de démo (2 minutes)

1. Ouvrir la page de démo, section « Démo ».
2. Cliquer sur **Glupteba** : l'en-tête dit 1971 (une fausse date), 16 sections, pas de Rich
   header. Le modèle répond glupteba, surtout à cause de sa taille de pile.
3. Cliquer sur **Berbew** : son deuxième indice est la chaîne « password », logique pour une porte
   dérobée qui vole des mots de passe.
4. Cliquer sur « Tirer un fichier » avec la famille wacatac, pour montrer une hésitation.

Si la page ne charge pas le jour J, la diapositive 11 montre les mêmes résultats.

## Ce qu'il reste à faire

**Abou**
- [ ] Compléter « [Program], [defense date] » sur la diapositive 1 (dans `rapport/soutenance/build_pptx.py`)
- [ ] Section 9 (conclusion) et assemblage du rapport
- [ ] Faire servir GitHub Pages depuis `main` (Settings → Pages)

**Bryce**
- [ ] Relire la section 6 de Kenneth (relecture croisée)
- [ ] Section 7 (discussion) avec Kenneth, à partir de `rapport/apports_B_discussion.md`
- [ ] Préparer l'oral des diapositives 5 à 8 avec les notes du PowerPoint

**Kenneth**
- [ ] Relire la section 6 et les diapositives 13 à 15, corriger ce qui ne te convient pas
- [ ] Remplir les cellules « À compléter » du notebook 04
- [ ] Préparer l'oral des diapositives 9 et 10

**Tous**
- [ ] Relecture croisée : A relit B, B relit C, C relit A
- [ ] Une répétition complète et chronométrée, avec la démo
