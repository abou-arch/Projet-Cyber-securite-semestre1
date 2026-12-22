"""Fichiers de familles célèbres, hors des 10, que le modèle signale vraiment comme « inconnus ».

Parcourt l'archive du test (environ 11 Go, une dizaine de minutes), prédit chaque fichier des
familles de ``FAMILIES`` et garde ceux dont la probabilité maximale est sous le seuil par défaut
des démos (0,5). Features seulement : aucun exécutable.

    python -m scripts.hesitants      # -> results/hesitants.csv et results/hesitants_par_famille.csv
"""
from __future__ import annotations

import argparse
import json
import zipfile
from multiprocessing import Pool
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from app import core
from malware_family.dataset import find_dataset
from malware_family.ember_features import vectorize
from malware_family.prepare import _open_lines, _read_metadata

ROOT = Path(__file__).resolve().parents[1]
FAMILIES = frozenset("""wannacry petya emotet zeus trickbot conficker mydoom lockbit revil ryuk redline
cobaltstrike njrat gandcrab agenttesla remcos darkcomet virut sality ramnit formbook dridex locky cerber vidar
xmrig asyncrat amadey conti babuk blackmatter qbot icedid ursnif lokibot nanocore azorult phobos dharma neshta
smokeloader""".split())


def scan_member(task):
    """Métadonnées et features des fichiers de FAMILIES dans un fichier JSONL de l'archive."""
    zip_path, member = task
    meta, X = [], []
    with zipfile.ZipFile(zip_path) as archive, _open_lines(archive, member) as lines:
        for number, line in enumerate(lines):
            if not line.strip():
                continue
            m = _read_metadata(line)
            if m["label"] == 1 and m["family"] in FAMILIES:
                meta.append((m["family"], m["family_confidence"], m["sha256"], member, number))
                X.append(vectorize(json.loads(line)))
    return meta, np.asarray(X, dtype=np.float32)


def summarize(table, threshold=core.DEFAULT_THRESHOLD):
    """(fichiers sous le seuil, effectifs par famille), un seul exemplaire par empreinte."""
    table = table.drop_duplicates("sha256")
    by_family = table.groupby("family").p.agg(
        fichiers="size", sous_05=lambda p: int((p < 0.5).sum()), sous_09=lambda p: int((p < 0.9).sum()))
    low = table[table.p < threshold].sort_values(["conf", "p"], ascending=[False, True])
    return low.round({"p": 4}), by_family.reset_index()


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m scripts.hesitants", description=__doc__.splitlines()[0])
    parser.add_argument("--jobs", type=int, default=6)
    args = parser.parse_args(argv)
    dataset = find_dataset()
    zip_path = dataset.parent.parent / "raw" / "Win32_test.zip"
    families = (dataset / "families.txt").read_text(encoding="utf-8").split()
    with zipfile.ZipFile(zip_path) as archive:
        members = [i.filename for i in archive.infolist() if i.filename.endswith(".jsonl")]
    with Pool(min(args.jobs, len(members))) as pool:
        parts = pool.map(scan_member, [(zip_path, m) for m in members], chunksize=1)
    table = pd.DataFrame([r for meta, _ in parts for r in meta],
                         columns=["family", "conf", "sha256", "member", "line"])
    model = joblib.load(core.default_model_path())
    proba = core.predict_proba(model, np.vstack([X for _, X in parts if len(X)]), len(families))
    table["p"], table["pred"] = proba.max(1), [families[k] for k in proba.argmax(1)]
    low, by_family = summarize(table)
    low.to_csv(ROOT / "results" / "hesitants.csv", index=False)
    by_family.to_csv(ROOT / "results" / "hesitants_par_famille.csv", index=False)
    print(f"{len(low)} fichiers sous le seuil sur {by_family.fichiers.sum()} -> results/hesitants.csv")


if __name__ == "__main__":
    main()
