"""Extrait les features EMBER2024 de malwares célèbres, pour la démonstration.

Deux groupes de fichiers réels du test, dont le script recopie la ligne de features telle qu'elle
figure dans l'archive EMBER2024 :

- cinq familles parmi les 10 du modèle (Glupteba, Upatre, Sinowal, Expiro, Berbew) : le fichier
  bien classé dont l'étiquette est la plus sûre ;
- dix familles très connues **hors des 10** (WannaCry, Petya, Emotet, Zeus, TrickBot, Conficker,
  Mydoom, LockBit, REvil, Ryuk) : le fichier dont l'étiquette est la plus sûre. Le modèle ne les a
  jamais vues ; elles montrent la limite du « monde fermé » et l'intérêt du seuil « inconnue ».
  Trouver ces fichiers demande de parcourir l'archive du test (environ 11 Go, quelques minutes).
 Le résultat, ``tests/data/celebres_ember2024.jsonl``,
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


# Familles célèbres absentes des 10 du modèle (effectifs du test : family_counts.csv).
FAMOUS_UNKNOWN = {
    "wannacry": {
        "nom": "WannaCry",
        "periode": "mai 2017",
        "resume": "Rançongiciel qui se propageait seul grâce à la faille EternalBlue : plus de "
                  "200 000 ordinateurs touchés dans 150 pays, dont les hôpitaux britanniques (NHS).",
    },
    "petya": {
        "nom": "Petya",
        "periode": "depuis 2016",
        "resume": "Rançongiciel qui chiffre la table des fichiers du disque. Sa variante NotPetya "
                  "(juin 2017) a paralysé Maersk et Merck : environ 10 milliards de dollars de dégâts.",
    },
    "emotet": {
        "nom": "Emotet",
        "periode": "2014 à 2023",
        "resume": "Cheval de Troie bancaire devenu le premier distributeur d'autres malwares. Europol "
                  "l'a démantelé en janvier 2021 ; il est revenu à la fin de la même année.",
    },
    "zeus": {
        "nom": "Zeus (Zbot)",
        "periode": "depuis 2007",
        "resume": "Le cheval de Troie bancaire le plus copié : son code source a fuité en 2011 et a "
                  "donné naissance à GameOver Zeus et à des dizaines de variantes.",
    },
    "trickbot": {
        "nom": "TrickBot",
        "periode": "2016 à 2022",
        "resume": "Botnet bancaire modulaire qui ouvrait la porte aux rançongiciels Ryuk et Conti. "
                  "Microsoft a saisi une partie de son infrastructure en 2020.",
    },
    "conficker": {
        "nom": "Conficker",
        "periode": "depuis 2008",
        "resume": "Ver qui exploitait la faille MS08-067 de Windows : environ 10 millions de machines "
                  "infectées, dont des réseaux militaires.",
    },
    "mydoom": {
        "nom": "Mydoom",
        "periode": "depuis 2004",
        "resume": "Ver diffusé par e-mail, le plus rapide de l'histoire à son époque ; il servait à "
                  "des attaques par déni de service.",
    },
    "lockbit": {
        "nom": "LockBit",
        "periode": "2019 à 2024",
        "resume": "Rançongiciel vendu « en service » à des affiliés, le plus actif en 2022 et 2023. "
                  "Démantelé par l'opération Cronos (FBI, NCA, Europol) en février 2024.",
    },
    "revil": {
        "nom": "REvil (Sodinokibi)",
        "periode": "2019 à 2022",
        "resume": "Rançongiciel de l'attaque contre Kaseya (juillet 2021, plus de 1 000 entreprises) "
                  "et contre le géant de la viande JBS.",
    },
    "ryuk": {
        "nom": "Ryuk",
        "periode": "2018 à 2021",
        "resume": "Rançongiciel ciblé, installé après TrickBot ou Emotet, qui visait hôpitaux, "
                  "villes et grandes entreprises.",
    },
}


def _scan_member(task):
    """Dans un fichier JSONL de l'archive, la ligne la plus sûre de chaque famille recherchée."""
    from malware_family.prepare import _open_lines, _read_metadata

    zip_path, member, families = task
    best = {}
    with zipfile.ZipFile(zip_path) as archive, _open_lines(archive, member) as lines:
        for line_no, line in enumerate(lines):
            if not line.strip() or not any(f.encode() in line for f in families):
                continue
            meta = _read_metadata(line)
            family = meta["family"]
            if meta["label"] == 1 and family in families:
                score = meta["family_confidence"] or 0
                if family not in best or score > best[family][0]:
                    best[family] = (score, member, line_no, meta["sha256"])
    return best


def find_unknown(zip_path, families, jobs=4):
    """Pour chaque famille, (confiance, fichier, ligne, sha256) de sa ligne la plus sûre du test."""
    from multiprocessing import Pool

    with zipfile.ZipFile(zip_path) as archive:
        members = [info.filename for info in archive.infolist() if info.filename.endswith(".jsonl")]
    best = {}
    with Pool(min(jobs, len(members))) as pool:
        for found in pool.imap_unordered(_scan_member, [(zip_path, m, set(families)) for m in members]):
            for family, value in found.items():
                if family not in best or value[0] > best[family][0]:
                    best[family] = value
    return best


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
    parser.add_argument("--jobs", type=int, default=4, help="processus pour parcourir l'archive du test")
    parser.add_argument("--sans-inconnues", action="store_true",
                        help="seulement les 5 familles connues du modèle (pas de parcours de l'archive)")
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
        record["demo"] = {**FAMOUS[row.family], "connue": True}
        lines.append(json.dumps(record, separators=(",", ":")))
        print(f"{row.family:<10} {row.sha256[:12]}  confiance de l'étiquette {row.family_confidence:.2f}  "
              f"probabilité {row.proba_max:.3f}")
    if not args.sans_inconnues:
        zip_path = raw_dir / "Win32_test.zip"
        print(f"Recherche de {len(FAMOUS_UNKNOWN)} familles hors des 10 dans {zip_path}…")
        best = find_unknown(zip_path, list(FAMOUS_UNKNOWN), args.jobs)
        for family in FAMOUS_UNKNOWN:
            if family not in best:
                print(f"{family:<10} absente du test : ignorée")
                continue
            score, member, line_no, sha256 = best[family]
            record = raw_line(raw_dir, "Win32_test.zip", member, line_no)
            if record.get("sha256") != sha256:
                raise SystemExit(f"Ligne inattendue pour {family} ({sha256[:12]}).")
            record["demo"] = {**FAMOUS_UNKNOWN[family], "connue": False}
            lines.append(json.dumps(record, separators=(",", ":")))
            print(f"{family:<10} {sha256[:12]}  confiance de l'étiquette {score:.2f}  (hors des 10)")
    args.out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(lines)} lignes -> {args.out} ({args.out.stat().st_size / 1e3:.0f} Ko)")


if __name__ == "__main__":
    main()
