"""Extrait les features EMBER2024 de malwares célèbres, pour la démonstration.

Pour cinq familles connues du grand public, le script choisit un fichier réel du test (celui dont
l'étiquette est la plus sûre parmi ceux que le modèle classe bien) et recopie sa ligne de
features telle qu'elle figure dans l'archive EMBER2024. Le résultat, ``tests/data/celebres_ember2024.jsonl``,
ne contient que des features : aucun exécutable, rien qui puisse s'exécuter.

Les deux démos le chargent d'un clic : le bouton « Malwares célèbres » de l'interface Streamlit
(page « Lignes de features ») et celui de la page statique (docs/, via scripts.export_demo).

Usage, depuis la racine du projet (après ``python -m scripts.train``) :

    python -m scripts.celebres            # -> tests/data/celebres_ember2024.jsonl
"""
from __future__ import annotations

import argparse
import io
import json
import sys
import zipfile
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd

from malware_family.dataset import find_dataset

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "tests" / "data" / "celebres_ember2024.jsonl"

# Ce qu'on raconte de chaque famille pendant la démo (sources : rapports publics des éditeurs).
FAMOUS = {
    "glupteba": {
        "nom": "Glupteba",
        "periode": "depuis 2011",
        "resume": "Botnet modulaire : minage de cryptomonnaie, vol de mots de passe, proxy. "
                  "Google l'a perturbé et a poursuivi ses opérateurs en décembre 2021.",
    },
    "upatre": {
        "nom": "Upatre",
        "periode": "2013 à 2016",
        "resume": "Petit téléchargeur diffusé par e-mail, qui installait les chevaux de Troie "
                  "bancaires Dyre et GameOver Zeus.",
    },
    "sinowal": {
        "nom": "Sinowal (Torpig, Mebroot)",
        "periode": "2006 à 2010",
        "resume": "Cheval de Troie bancaire caché dans le secteur de démarrage (MBR) ; il a volé "
                  "des centaines de milliers d'identifiants bancaires.",
    },
    "expiro": {
        "nom": "Expiro",
        "periode": "depuis 2010",
        "resume": "Virus qui infecte les programmes .exe déjà présents sur la machine et vole "
                  "des identifiants.",
    },
    "berbew": {
        "nom": "Berbew (Padodor)",
        "periode": "depuis 2003",
        "resume": "Porte dérobée qui vole les mots de passe et les données saisies dans le navigateur.",
    },
}


def choose(meta_test, predictions, families):
    """Un fichier par famille : bien classé, étiquette la plus sûre, puis probabilité la plus haute."""
    table = meta_test.reset_index(drop=True).join(predictions[["y_pred", "proba_max"]])
    chosen = []
    for family in families:
        ok = table[(table.family == family) & (table.y == table.y_pred)]
        if ok.empty:
            raise SystemExit(f"Aucun fichier de {family} bien classé dans le test.")
        chosen.append(ok.sort_values(["family_confidence", "proba_max"], ascending=False).iloc[0])
    return chosen


def raw_line(raw_dir, archive, member, line_no):
    with zipfile.ZipFile(raw_dir / archive) as zf, io.BufferedReader(zf.open(member), 1 << 20) as lines:
        for number, line in enumerate(lines):
            if number == line_no:
                return json.loads(line)
    raise SystemExit(f"{archive}/{member} : ligne {line_no} introuvable")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m scripts.celebres", description=__doc__.splitlines()[0])
    parser.add_argument("--dataset", type=Path, help="jeu préparé (défaut : find_dataset())")
    parser.add_argument("--raw", type=Path, help="dossier des archives EMBER2024 (défaut : <jeu>/../../raw)")
    parser.add_argument("--predictions", type=Path, default=ROOT / "results" / "predictions_test.csv")
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args(argv)

    dataset = args.dataset or find_dataset()
    raw_dir = args.raw or dataset.parent.parent / "raw"
    meta = pd.read_csv(dataset / "meta_test.csv")
    predictions = pd.read_csv(args.predictions, dtype={"sha256": str})
    if list(predictions.sha256) != list(meta.sha256):
        raise SystemExit("predictions_test.csv ne correspond pas au jeu préparé : relancez scripts.train.")

    lines = []
    for row in choose(meta, predictions, list(FAMOUS)):
        record = raw_line(raw_dir, row.archive, row.member, int(row.line))
        if record.get("sha256") != row.sha256:
            raise SystemExit(f"L'archive ne correspond pas au jeu préparé ({row.sha256[:12]}).")
        record["demo"] = FAMOUS[row.family]
        lines.append(json.dumps(record, separators=(",", ":")))
        print(f"{row.family:<10} {row.sha256[:12]}  confiance de l'étiquette {row.family_confidence:.2f}  "
              f"probabilité {row.proba_max:.3f}")
    args.out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(lines)} lignes -> {args.out} ({args.out.stat().st_size / 1e3:.0f} Ko)")


if __name__ == "__main__":
    main()
