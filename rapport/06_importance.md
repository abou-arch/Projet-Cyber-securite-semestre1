# 6. Importance des features

*Rôle C (Kenneth). Modèle final `hgb_lr0.1_leaves31`, jeu `Win32_top10` dédoublonné, 30 948
fichiers de test. Chiffres tirés de `results/importances_groupes.csv`, `results/importances.csv`,
`results/ablation.csv`, `results/shap_groupes_par_famille.csv`, `results/shap_top_par_famille.csv`
et `results/confusions_features.csv`, produits par `scripts/importance.py`. Le calcul complet de
Kenneth (17/11) et celui refait sur la branche `Abou` (19/11) donnent les mêmes prédictions ;
l'ablation vient du calcul de Kenneth, car elle manque de mémoire sur la machine d'Abou.*

## 6.1 Méthodes

Nous mesurons l'importance de trois façons, qui répondent à des questions différentes.

- **Importance par permutation, sur le test** [permutation-importance]. On mélange une colonne
  (ou un groupe de colonnes) entre les fichiers du test, ce qui casse son lien avec la famille,
  et on mesure la baisse du F1 macro. Une grande baisse veut dire que le modèle a besoin de cette
  information. Cinq tirages par colonne ou par groupe ; nous donnons la moyenne et l'écart type.
  HistGradientBoosting ne fournit pas d'importance « interne » (MDI) : une petite forêt aléatoire
  sert seulement à choisir les 50 features à permuter une à une, les baisses mesurées sont
  celles du vrai modèle.
- **Ablation par groupe.** On réentraîne le modèle avec un seul groupe de features (« seul »), puis
  avec tous les groupes sauf un (« sans »). La permutation dit ce que le modèle *utilise* ;
  l'ablation dit ce qui *suffit* et ce qui est *irremplaçable*.
- **SHAP, par famille** [shap]. Pour 200 fichiers de test par famille (moins si la famille en a
  moins), SHAP répartit la décision du modèle entre les features. En additionnant les valeurs
  absolues par groupe, on obtient la part de la décision qui revient à chaque groupe, pour chaque
  famille. Nous calculons ces valeurs nous-mêmes (`malware_family/tree_shap.py`) : scikit-learn
  place les colonnes catégorielles en tête avant d'entraîner ses arbres, ce que le paquet `shap`
  ignore, et ses résultats étaient attribués à de mauvaises colonnes. Avec notre calcul, la somme
  des valeurs redonne le score du modèle à 10⁻¹⁴ près.

Les colonnes hachées (`imports_library_hash051`…) sont nommées avec `scripts/hash_lookup.py`,
qui retrouve les vrais noms (DLL, fonctions, sections) tombés dans chaque case (section 3.3).

## 6.2 Les groupes de features

**Tableau 6.1 – Importance des groupes : baisse du F1 macro par permutation (test), et F1 macro
du modèle réentraîné avec ce seul groupe ou sans lui.** Modèle complet : 0,917.

| Groupe | Colonnes | Baisse par permutation | F1 « seul » | F1 « sans » |
|---|---:|---:|---:|---:|
| `header` | 74 | **0,315** ± 0,007 | **0,891** | 0,896 |
| `imports` | 1 282 | 0,101 ± 0,009 | 0,713 | 0,914 |
| `datadirectories` | 34 | 0,078 ± 0,002 | 0,844 | 0,917 |
| `section` | 224 | 0,031 ± 0,008 | 0,874 | 0,934 |
| `pefilewarnings` | 88 | 0,030 ± 0,005 | 0,192 | 0,916 |
| `strings` | 177 | 0,019 ± 0,004 | 0,852 | 0,919 |
| `byteentropy` | 256 | 0,015 ± 0,002 | 0,818 | 0,922 |
| `histogram` | 256 | 0,010 ± 0,008 | 0,816 | 0,924 |
| `richheader` | 33 | 0,007 ± 0,001 | 0,492 | 0,919 |
| `general` | 7 | 0,002 ± 0,001 | 0,579 | 0,920 |
| `authenticode` | 8 | 0,000 | 0,079 | 0,925 |
| `exports` | 129 | 0,000 | 0,073 | 0,918 |

![Figure 6.1](../results/figures/C_importance_par_groupe.png)

*Figure 6.1 – Baisse du F1 macro quand on permute chaque groupe (à gauche) et importance MDI
de la forêt de présélection (à droite).*

![Figure 6.2](../results/figures/C_ablation.png)

*Figure 6.2 – Ablation : F1 macro du modèle réentraîné avec un seul groupe, ou sans lui.*

Trois constats :

- **L'en-tête PE domine.** Mélanger ses 74 champs fait perdre 0,32 de F1 macro, trois fois plus
  que n'importe quel autre groupe. Avec l'en-tête seul, le modèle atteint déjà 0,891.
- **Aucun groupe n'est irremplaçable.** Retirer un groupe coûte au plus 0,021 (l'en-tête) ; retirer
  `section` améliore même un peu le score (0,934). L'information est redondante : quand un groupe
  manque, le modèle la retrouve ailleurs.
- **Permutation et MDI ne disent pas la même chose.** La forêt de présélection donne beaucoup de
  poids aux histogrammes d'octets (`histogram`, `byteentropy`), mais les permuter change peu le
  score : ce sont des colonnes nombreuses et corrélées entre elles, que la MDI favorise.

## 6.3 Les features les plus importantes

**Tableau 6.2 – Les 8 features dont la permutation fait le plus baisser le F1 macro (test).**

| Rang | Feature | Groupe | Baisse du F1 macro |
|---:|---|---|---:|
| 1 | `header_optional_minor_linker_version` (version mineure de l'éditeur de liens) | header | 0,102 |
| 2 | `header_optional_sizeof_stack_reserve` (taille de pile réservée) | header | 0,031 |
| 3 | `header_optional_checksum` (somme de contrôle de l'en-tête) | header | 0,023 |
| 4 | `richheader_hash07` (identifiants d'outils Microsoft 729064, 663407…) | richheader | 0,002 |
| 5 | `general_size` (taille du fichier) | general | 0,002 |
| 6 | `imports_library_hash051` (ws2_32.dll, api-ms-win-core-apiquery…, +10) | imports | 0,001 |
| 7 | `strings_char_0x76` (fréquence du caractère « v ») | strings | 0,001 |
| 8 | `richheader_hash10` | richheader | 0,001 |

![Figure 6.3](../results/figures/C_top_features.png)

*Figure 6.3 – Les features individuelles les plus importantes par permutation.*

Les trois premières features décrivent **la façon dont le fichier a été construit** : la version
de l'éditeur de liens, la taille de pile choisie à la compilation et la somme de contrôle (que
beaucoup d'outils laissent à zéro). Chaque famille est produite par sa propre chaîne d'outils :
ces valeurs fonctionnent comme une signature de fabrication. Les baisses individuelles sont
faibles après la troisième feature, ce qui confirme la redondance vue en 6.2.

Par rapport aux pistes de la section 3.5 :

- **confirmé** : le Rich header, la taille du fichier et les imports comptent ;
- **plus fort que prévu** : les champs de l'en-tête optionnel, que l'exploration n'avait pas
  isolés ;
- **plus faible que prévu** : l'entropie et les histogrammes d'octets. Ils distinguent bien les
  familles (section 3.4), mais d'autres features portent la même information.

## 6.4 Chaque famille a ses propres indices (SHAP)

**Tableau 6.3 – Part de la décision (SHAP) qui revient au groupe principal, et feature la plus
utilisée, pour chaque famille (test).**

| Famille | Groupe principal | Part | Feature la plus utilisée |
|---|---|---:|---|
| berbew | header | 97 % | version mineure de l'éditeur de liens (72 % à elle seule), puis version majeure du système visé (24 %) |
| glupteba | header | 66 % | taille de pile réservée (54 % à elle seule) |
| sinowal | header | 48 % | somme de contrôle de l'en-tête |
| sfone | imports | 82 % | `imports_library_hash218` (mpr.dll…) et `imports_function_hash0680` (ws2_32.dll:gethostbyaddr…) |
| cosmu | imports | 44 % | `imports_library_hash003` (mfc42.dll…), puis le Rich header (28 %) |
| grandoreiro | datadirectories | 49 % | taille de la table d'imports différés (`DELAY_IMPORT`) |
| expiro | section | 30 % | somme de contrôle ; taille des sections `.reloc` |
| upatre | byteentropy | 35 % | entropie locale des octets ; puis entropie de l'overlay (données ajoutées en fin de fichier) |
| flystudio | imports | 22 % | `richheader_hash07` (15 %) ; Rich header en tout : 20 % |
| wacatac | réparti | 19 % au plus | aucune feature au-dessus de 5 % |

![Figure 6.4](../results/figures/C_shap_groupes_par_famille.png)

*Figure 6.4 – Part de l'attribution SHAP de chaque groupe de features, par famille (%).*

Ces indices rejoignent les profils de la section 3.4 et ce que l'on sait publiquement des
familles :

- **berbew** se reconnaît presque uniquement à son en-tête : ses fichiers sortent de la même chaîne
  de fabrication (même éditeur de liens, même version de Windows visée). Ce n'est pas son
  comportement de voleur de mots de passe que le modèle détecte ;
- **grandoreiro**, minuscule chargeur sans imports classiques, se reconnaît à ses imports
  différés : il charge ses fonctions au dernier moment ;
- **sfone** et **cosmu** se reconnaissent aux bibliothèques qu'ils importent (réseau pour sfone,
  la bibliothèque MFC de Visual C++ pour cosmu) ;
- **upatre**, petit téléchargeur, se reconnaît surtout à la répartition de l'entropie dans le fichier, y compris dans les
  données ajoutées à la fin (overlay) ;
- **wacatac** n'a pas d'indice dominant : c'est un nom générique donné à des malwares variés
  (section 2.6), sans signature commune.

## 6.5 Pourquoi le modèle se trompe

97 % des erreurs passent par wacatac (section 5.2). Pour les trois confusions les plus
fréquentes, nous comparons, sur les features les plus importantes, les fichiers bien classés
de la vraie famille, les fichiers confondus et les wacatac bien classés.

**Tableau 6.4 – Moyenne de quelques features : vraie famille bien classée, fichiers confondus,
wacatac bien classés (test).**

| Confusion | Feature | Vraie famille | Confondus | wacatac |
|---|---|---:|---:|---:|
| expiro → wacatac (91) | version mineure de l'éditeur de liens | 9,1 | 12,6 | 16,9 |
| | taille de pile réservée | 1,10 Mo | 1,70 Mo | 2,07 Mo |
| glupteba → wacatac (65) | taille de pile réservée | 16,8 Mo | 1,10 Mo | 2,07 Mo |
| | version mineure de l'éditeur de liens | 4,0 | 11,1 | 16,9 |
| flystudio → wacatac (59) | version mineure de l'éditeur de liens | 0,7 | 5,2 | 16,9 |
| | somme de contrôle | 0,89 M | 2,77 M | 4,10 M |

Dans les trois cas, les fichiers confondus s'éloignent de leur famille et se rapprochent de
wacatac sur les features que le modèle utilise le plus. Le cas de glupteba est net : sa taille
de pile réservée (16,8 Mo) est son principal indice, et les 65 fichiers confondus ont une taille
ordinaire (1,1 Mo). Ces erreurs ne sont donc pas aléatoires : ce sont des variantes construites
autrement, que l'étiquette générique wacatac décrit parfois aussi bien que la leur.

## 6.6 Conséquence : un modèle réduit

Puisque l'information est concentrée et redondante, B a entraîné des modèles plus petits à partir
de ce classement (section 5.6). Les 100 features les plus importantes donnent le même F1 macro
(0,917) que les 2 568, avec un entraînement 16 fois plus court. L'en-tête seul (74 colonnes)
donne 0,890.

## 6.7 Synthèse

- Le modèle s'appuie d'abord sur **l'en-tête PE**, qui décrit la façon dont le fichier a été
  construit (éditeur de liens, pile, somme de contrôle).
- Les autres groupes apportent une information **redondante** : aucun n'est irremplaçable.
- Chaque famille a **ses propres indices**, qui décrivent surtout sa fabrication.
- Les erreurs viennent de fichiers **construits autrement** que le reste de leur famille, qui
  ressemblent alors à wacatac, une étiquette générique.

Limite de cette analyse : une feature importante pour le modèle est une feature *utile pour
séparer ces 10 familles dans ce jeu*, pas forcément un comportement malveillant. Un attaquant qui
modifie les champs de l'en-tête pourrait tromper le modèle (section 7).
