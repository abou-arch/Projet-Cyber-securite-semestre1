"""Ce que coûte le retrait des features difficiles à recalculer dans un navigateur (rôle de Kenneth).

    python -m scripts.ablation_portable detecteur
    python -m scripts.ablation_portable familles

Réentraîne le même réglage sans certains groupes de features (colonnes mises à zéro) et mesure sur le
test. Chaque ligne est enregistrée dès qu'elle est calculée dans results/detecteur/ablation_*.csv :
relancer la commande reprend où elle s'est arrêtée (--recommencer pour tout refaire).
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.metrics import f1_score

from malware_family.dataset import find_dataset, load_dataset, without_groups
from scripts.train import RANDOM_STATE, VALIDATION_FRACTION, candidates, usable_categorical
from scripts.train_detector import DATASET, DEFAULT_ROWS, SETTINGS, evaluate, spaced_rows, thresholds_from

ROOT = Path(__file__).resolve().parents[1]
VARIANTS = {"complet": (), "sans pefilewarnings": ("pefilewarnings",), "sans authenticode": ("authenticode",),
            "sans strings": ("strings",), "sans pefilewarnings ni authenticode": ("pefilewarnings", "authenticode"),
            "sans les trois": ("pefilewarnings", "authenticode", "strings")}


def reference_model(path, X):
    """Réglage du modèle déjà entraîné ; sinon le premier réglage essayé par train_detector."""
    if path.is_file():
        return clone(joblib.load(path))
    print(f"{path.name} absent : réglage {SETTINGS[0]}.")
    return candidates(RANDOM_STATE, usable_categorical(X))[SETTINGS[0]]


def measure(target, model, X, y, data, groups):
    """Une ligne du tableau : le modèle réentraîné sans ``groups``, mesuré sur le test."""
    X = without_groups(X, data.feature_names, groups)
    predict = lambda m: np.concatenate([
        m.predict_proba(without_groups(data.X_test[i:i + 5000], data.feature_names, groups))
        for i in range(0, len(data.y_test), 5000)])
    if target == "familles":
        fitted = clone(model).fit(X, y)
        predicted = fitted.classes_[predict(fitted).argmax(axis=1)]
        f1 = f1_score(data.y_test, predicted, labels=range(len(data.families)), average=None, zero_division=0)
        return {"f1_macro": f1.mean(), **{f"f1_{name}": value for name, value in zip(data.families, f1)}}
    # Seuil fixé sur les dernières semaines du train, comme dans train_detector.
    cut = len(y) - max(1, round(len(y) * VALIDATION_FRACTION))
    fitted = clone(model).fit(X[:cut], y[:cut])
    result = evaluate(data.y_test, predict(fitted)[:, 1],
                      thresholds_from(y[cut:], fitted.predict_proba(X[cut:])[:, 1]))
    return {"auc": result["auc"], **{f"{kind}_{name}": result[name][kind] for name in result if name != "auc"
                                     for kind in ("detection", "fausses_alertes")}}


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m scripts.ablation_portable", description=__doc__.splitlines()[0])
    parser.add_argument("cible", choices=("detecteur", "familles"))
    parser.add_argument("--dataset", type=Path, help="défaut : le jeu du détecteur, ou celui des familles")
    parser.add_argument("--model", type=Path, help="modèle dont on reprend le réglage")
    parser.add_argument("--lignes", type=int, default=DEFAULT_ROWS,
                        help=f"lignes du train utilisées (défaut : {DEFAULT_ROWS} ; 0 = toutes)")
    parser.add_argument("--results-dir", type=Path, default=ROOT / "results" / "detecteur")
    parser.add_argument("--recommencer", action="store_true", help="ignore les lignes déjà calculées")
    args = parser.parse_args(argv)
    detector = args.cible == "detecteur"
    try:
        data = load_dataset(args.dataset or (DATASET if detector else find_dataset(ROOT)))
    except (FileNotFoundError, ValueError) as error:
        raise SystemExit(str(error))
    if detector != (data.families == ["sain", "malveillant"]):
        raise SystemExit(f"Ce jeu ne correspond pas à la cible « {args.cible} ».")

    rows = spaced_rows(len(data.y_train), args.lignes)
    X, y = np.array(data.X_train[rows]), data.y_train[rows]
    model = reference_model(args.model or ROOT / "models" / ("detecteur.joblib" if detector else "best_model.joblib"), X)
    main_metric = "detection_fa_1%" if detector else "f1_macro"
    args.results_dir.mkdir(parents=True, exist_ok=True)
    path = args.results_dir / f"ablation_{args.cible}.csv"
    table = [] if args.recommencer or not path.is_file() else pd.read_csv(path).to_dict("records")
    if table and any(line["lignes_train"] != len(y) for line in table):
        raise SystemExit(f"{path} a été calculé avec un autre nombre de lignes : ajoutez --recommencer.")
    for name, groups in VARIANTS.items():
        if name in {line["variante"] for line in table}:
            print(f"{name} : déjà calculé")
            continue
        start = time.perf_counter()
        line = {"variante": name, "lignes_train": len(y), **measure(args.cible, model, X, y, data, groups)}
        table.append({**line, "secondes": round(time.perf_counter() - start)})
        pd.DataFrame(table).to_csv(path, index=False)
        print(f"{name:<38} {main_metric} {line[main_metric]:.4f}  ({table[-1]['secondes']} s)", flush=True)

    reference = next(line for line in table if line["variante"] == "complet")[main_metric]
    print("\nPerte par rapport au modèle complet, en points :")
    for line in table:
        print(f"  {line['variante']:<38} {100 * (line[main_metric] - reference):+.2f}")
    print(f"Tableau : {path}")


if __name__ == "__main__":
    main()
