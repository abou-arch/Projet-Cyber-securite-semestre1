"""Compare l'extraction JavaScript de l'extension à l'extracteur Python d'EMBER2024.

    python -m scripts.verifier_extraction C:/Windows/SysWOW64 --nombre 300

Ne prend que des programmes déjà présents sur la machine (ceux de Windows) : ils sont lus, pas
exécutés. Demande Node.js, ``pefile`` et une copie d'EMBER2024 dans ``EMBER2024/`` (README § 8).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import random
import subprocess
import sys
import types
from collections import Counter
from pathlib import Path

import numpy as np

from malware_family.ember_features import feature_names, vectorize
from scripts.export_extension import vectorizer_config

ROOT = Path(__file__).resolve().parents[1]
THREMBER = ROOT / "EMBER2024" / "src" / "thrember" / "features.py"
NOT_EXTRACTED = ("authenticode", "pefilewarnings")


def official_extractor():
    """Extracteur d'origine, sans la lecture des signatures (paquet ``signify``), qu'on ne compare pas."""
    for name in ("signify", "signify.authenticode"):
        sys.modules.setdefault(name, types.ModuleType(name))
    sys.modules["signify.authenticode"].SignedPEFile = None
    spec = importlib.util.spec_from_file_location("thrember_features", THREMBER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    extractor = module.PEFeatureExtractor()
    extractor.features = [f for f in extractor.features if f.name not in NOT_EXTRACTED]
    return extractor


def javascript_rows(paths):
    done = subprocess.run(["node", str(ROOT / "tests" / "js" / "extract.mjs")], capture_output=True, text=True,
                          encoding="utf-8", check=True,
                          input=json.dumps({"files": [str(p) for p in paths], "config": vectorizer_config()}))
    return [json.loads(line) for line in done.stdout.splitlines()]


def compare(paths, tolerance=1e-5):
    """Pour chaque fichier : les features différentes [(nom, JavaScript, Python)]."""
    extractor, names, differences = official_extractor(), feature_names(), {}
    for path, result in zip(paths, javascript_rows(paths)):
        raw = extractor.raw_features(path.read_bytes())
        expected = vectorize({**raw, **{group: {} for group in NOT_EXTRACTED}}).astype(float)
        actual = np.array(result["x"], dtype=float)
        wrong = np.flatnonzero(~np.isclose(actual, expected, rtol=tolerance, atol=1e-6))
        differences[path] = [(names[j], actual[j], expected[j]) for j in wrong]
    return differences


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m scripts.verifier_extraction", description=__doc__.splitlines()[0])
    parser.add_argument("dossier", type=Path)
    parser.add_argument("--nombre", type=int, default=100, help="fichiers tirés au hasard (défaut : 100)")
    parser.add_argument("--max-mo", type=float, default=3, help="taille maximale en Mo (défaut : 3)")
    parser.add_argument("--graine", type=int, default=0)
    args = parser.parse_args(argv)
    paths = sorted(p for p in args.dossier.iterdir() if p.suffix.lower() in (".exe", ".dll", ".ocx", ".cpl")
                   and p.is_file() and 0 < p.stat().st_size <= args.max_mo * 1e6)
    paths = random.Random(args.graine).sample(paths, min(args.nombre, len(paths)))
    differences = {path: wrong for path, wrong in compare(paths).items()}
    bad = {path: wrong for path, wrong in differences.items() if wrong}
    print(f"{len(paths) - len(bad)} fichiers identiques sur {len(paths)}")
    for path, wrong in list(bad.items())[:10]:
        print(f"  {path.name} : {len(wrong)} features, ex. " + " ; ".join(f"{n} {a:g} / {e:g}" for n, a, e in wrong[:3]))
    groups = Counter(name.split("_")[0] for wrong in bad.values() for name, _, _ in wrong)
    if groups:
        print("Par groupe :", dict(groups))


if __name__ == "__main__":
    main()
