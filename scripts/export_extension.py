"""Exporte un HistGradientBoosting en JSON pour l'extension Chrome (``extension/``).

    python -m scripts.export_extension       # -> extension/data/model.json et samples.json

Le JSON contient les arbres, les catégories et les constantes de vectorisation : le JavaScript de
l'extension n'en recopie aucune. Le format accepte aussi un modèle à deux classes : c'est par là
que passera le futur détecteur sain / malveillant (``--model``, ``--familles``, ``--out``).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import joblib

from app import core
from malware_family import ember_features as ember
from malware_family.dataset import find_dataset
from malware_family.tree_shap import HGBTrees
from scripts.hash_lookup import load_index, readable_name

ROOT = Path(__file__).resolve().parents[1]
FORMAT = 1


def vectorizer_config():
    return {name: list(getattr(ember, constant)) for name, constant in {
        "machines": "MACHINE_TYPES", "subsystems": "SUBSYSTEM_TYPES", "coff": "COFF_FIELDS",
        "optional": "OPTIONAL_FIELDS", "characteristics": "IMAGE_CHARACTERISTICS",
        "dll_characteristics": "DLL_CHARACTERISTICS", "dos": "DOS_MEMBERS",
        "directories": "DATA_DIRECTORY_NAMES", "authenticode": "AUTHENTICODE_FIELDS",
        "patterns": "STRING_PATTERNS", "warnings": "PEFILE_WARNINGS"}.items()}


def export_model(model, labels, names=None, index=None, threshold=core.DEFAULT_THRESHOLD):
    """Dictionnaire JSON d'un HGB ; ``labels[k]`` : nom de la classe ``model.classes_[k]``."""
    trees = HGBTrees(model)
    used = sorted({f for column in trees.trees for tree in column for f in tree["feature"] if f >= 0})
    names = names or [f"f{j}" for j in range(trees.n_features)]
    return {
        "format": FORMAT, "labels": list(labels), "threshold": threshold, "n_features": trees.n_features,
        "baseline": trees.baseline.tolist(),
        "categories": {str(c): values.tolist() for c, values in trees.categories.items()},
        "names": {str(j): readable_name(names[j], index) if index is not None else names[j] for j in used},
        # Une liste d'arbres par classe (une seule liste si le modèle n'a que deux classes).
        "trees": [[{**{key: tree[key] for key in ("feature", "threshold", "left", "right", "missing_left",
                                                  "value", "count")},
                    "left_values": {str(i): v for i, v in enumerate(tree["left_values"]) if v is not None}}
                   for tree in column] for column in trees.trees],
        "vectorizer": vectorizer_config(),
    }


def write_json(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(content, separators=(",", ":"), ensure_ascii=False, allow_nan=False), encoding="utf-8")
    print(f"{path} ({path.stat().st_size / 1e6:.2f} Mo)")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m scripts.export_extension", description=__doc__.splitlines()[0])
    parser.add_argument("--model", type=Path, default=None, help="défaut : le modèle final")
    parser.add_argument("--familles", nargs="+", help="noms des classes (défaut : familles du jeu préparé)")
    parser.add_argument("--out", type=Path, default=ROOT / "extension" / "data" / "model.json")
    parser.add_argument("--seuil", type=float, default=core.DEFAULT_THRESHOLD,
                        help="seuil de décision écrit dans le JSON (détecteur : donné par train_detector)")
    args = parser.parse_args(argv)
    dataset = find_dataset()
    model = joblib.load(args.model or core.default_model_path())
    labels = args.familles or (dataset / "families.txt").read_text(encoding="utf-8").split()
    if len(labels) != len(model.classes_):
        raise SystemExit(f"{len(labels)} noms pour {len(model.classes_)} classes.")
    try:
        index = load_index(dataset)
    except FileNotFoundError:
        index = None
    write_json(args.out, export_model(model, labels, ember.feature_names(), index, args.seuil))
    samples = [json.loads(line) for line in core.FAMOUS.read_text(encoding="utf-8").splitlines() if line.strip()]
    write_json(args.out.parent / "samples.json", samples)


if __name__ == "__main__":
    main()
