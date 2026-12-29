# Extension Chrome « EMBER Familles » (version 1)

Un panneau latéral qui montre ce que répond le modèle de familles : 20 malwares célèbres prêts à
cliquer, ou un fichier de features EMBER2024 (`.jsonl`) que vous déposez. Le modèle tourne dans le
navigateur, sans serveur et sans connexion. **Ce n'est pas un antivirus.**

## Installer

1. Ouvrir `chrome://extensions` et activer le **Mode développeur** (en haut à droite).
2. **Charger l'extension non empaquetée**, puis choisir ce dossier `extension/`.
3. Cliquer sur l'icône de l'extension (au besoin, l'épingler depuis le menu en forme de puzzle).

Il faut Chrome 116 ou plus récent. Après une modification des fichiers, cliquer sur la flèche de
rechargement de l'extension dans `chrome://extensions`.

## Ce qu'elle ne fait pas

- Elle refuse les programmes (.exe, .dll, archives, PDF) : il lui faut des features déjà extraites.
- Elle ne sait pas dire « ce fichier est sain ». Le modèle n'a vu que des malwares : sur 810
  fichiers sains du test d'EMBER2024, il en nomme 808 comme un malware (797 fois wacatac).
- Elle ne lit ni vos pages ni vos téléchargements. Sa seule permission est `sidePanel`.

## Fichiers

| Fichier | Rôle |
|---|---|
| `manifest.json`, `background.js` | déclaration (Manifest V3), ouverture du panneau |
| `panel.html`, `panel.css`, `panel.js` | l'interface |
| `core/vectorize.js` | ligne de features → 2 568 valeurs (portage de `ember_features.py`) |
| `core/model.js` | probabilités et explication SHAP |
| `core/pe.js`, `core/extract.js`, `core/tables.js` | features d'un `.exe`, pour la version 2 (pas encore branché sur le panneau) |
| `core/input.js` | lecture du fichier déposé, refus des binaires |
| `data/` | modèle et exemples, écrits par `python -m scripts.export_extension` |

Après un nouvel entraînement, relancer cette commande suffit. `tests/test_extension.py` (Node.js
nécessaire) compare le JavaScript au Python. Sur 1 500 vraies lignes du test, les probabilités sont
les mêmes à 10⁻¹⁶ près.

La suite (version 2, analyser un `.exe`) est décrite dans [../DETECTEUR.md](../DETECTEUR.md).
