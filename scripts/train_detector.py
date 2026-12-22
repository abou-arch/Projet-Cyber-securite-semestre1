"""Entraîne le détecteur sain / malveillant de l'extension (rôle de Bryce, voir DETECTEUR.md).

    python -m scripts.train_detector --dataset C:/ember2024/processed/Win32_detecteur

1. Compare deux réglages de HistGradientBoosting sur les dernières semaines du train. Critère : part
   des malwares détectés quand 1 % des fichiers sains sont accusés à tort.
2. Fixe les seuils sur ces mêmes semaines, jamais sur le test.
3. Réentraîne le meilleur réglage sur tout le train choisi, puis mesure une seule fois sur le test.

Écrit models/detecteur.joblib et, dans results/detecteur/ : metrics.json, par_semaine.csv,
familles_manquees.csv et predictions_test.csv.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.metrics import roc_auc_score

from malware_family.dataset import load_dataset, without_groups
from malware_family.ember_features import FEATURE_GROUPS
from scripts.train import RANDOM_STATE, VALIDATION_FRACTION, candidates, usable_categorical

ROOT = Path(__file__).resolve().parents[1]
DATASET = Path("C:/ember2024/processed/Win32_detecteur")
SETTINGS = ("hgb_lr0.1_leaves31", "hgb_lr0.05_leaves63")
FALSE_ALARMS = (0.01, 0.001)
DEFAULT_ROWS = 100_000  # scikit-learn convertit en float64 : compter ~4 Go de mémoire pour 100 000 lignes


def threshold_at(proba_benign, rate):
    """Plus petit seuil qui accuse au plus ``rate`` des fichiers sains (accusé : proba > seuil)."""
    return float(np.quantile(proba_benign, 1 - rate, method="higher"))


def evaluate(y, proba, thresholds):
    """AUC, puis détection et fausses alertes réellement obtenues à chaque seuil."""
    result = {"auc": float(roc_auc_score(y, proba))}
    for name, threshold in thresholds.items():
        result[name] = {"seuil": threshold, "detection": float((proba[y == 1] > threshold).mean()),
                        "fausses_alertes": float((proba[y == 0] > threshold).mean())}
    return result


def thresholds_from(y, proba):
    return {f"fa_{100 * rate:g}%": threshold_at(proba[y == 0], rate) for rate in FALSE_ALARMS}


def spaced_rows(n, wanted):
    """Au plus ``wanted`` lignes régulièrement espacées : toutes les semaines restent présentes."""
    return np.arange(n) if not wanted or wanted >= n else np.linspace(0, n - 1, wanted).astype(int)


def by_week(meta, y, proba, thresholds):
    rows = []
    for week, index in meta.groupby(meta.member.str[:10]).indices.items():
        labels, scores = y[index], proba[index]
        rows.append({"semaine": week, "sains": int((labels == 0).sum()), "malveillants": int((labels == 1).sum()),
                     **{f"{kind}_{name}": round(float((scores[labels == k] > t).mean()), 5) if (labels == k).any() else None
                        for name, t in thresholds.items() for k, kind in ((1, "detection"), (0, "fausses_alertes"))}})
    return pd.DataFrame(rows)


def missed_families(meta, y, proba, threshold):
    """Familles du test les plus souvent manquées au seuil donné (au moins 20 fichiers)."""
    malware = pd.DataFrame({"famille": meta.family[y == 1].fillna("(inconnue)"), "manque": proba[y == 1] <= threshold})
    table = malware.groupby("famille").manque.agg(fichiers="size", manques="sum", part_manquee="mean").reset_index()
    return table[table.fichiers >= 20].sort_values(["part_manquee", "fichiers"], ascending=False).round(4)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m scripts.train_detector", description=__doc__.splitlines()[0])
    parser.add_argument("--dataset", type=Path, default=DATASET, help=f"jeu de prepare_detector (défaut : {DATASET})")
    parser.add_argument("--lignes", type=int, default=DEFAULT_ROWS,
                        help=f"lignes du train utilisées (défaut : {DEFAULT_ROWS} ; 0 = toutes, ~8 Go de mémoire)")
    parser.add_argument("--sans", nargs="+", choices=list(FEATURE_GROUPS), default=[], metavar="GROUPE",
                        help="groupes de features mis à zéro, ex. --sans pefilewarnings authenticode")
    parser.add_argument("--reglages", nargs="+", choices=SETTINGS, default=list(SETTINGS))
    parser.add_argument("--model", type=Path, default=ROOT / "models" / "detecteur.joblib")
    parser.add_argument("--results-dir", type=Path, default=ROOT / "results" / "detecteur")
    args = parser.parse_args(argv)
    try:
        data = load_dataset(args.dataset)
    except (FileNotFoundError, ValueError) as error:
        raise SystemExit(str(error))
    if data.families != ["sain", "malveillant"]:
        raise SystemExit(f"{args.dataset} n'est pas un jeu sain / malveillant (python -m malware_family.prepare_detector).")

    rows = spaced_rows(len(data.y_train), args.lignes)
    X, y = without_groups(data.X_train[rows], data.feature_names, args.sans), data.y_train[rows]
    cut = len(y) - max(1, round(len(y) * VALIDATION_FRACTION))
    categorical = usable_categorical(X[:cut])
    print(f"Entraînement {cut} lignes, validation {len(y) - cut} "
          f"(à partir du {data.meta_train.first_seen.iloc[rows[cut]]}), test {len(data.y_test)}"
          + (f", sans {', '.join(args.sans)}" if args.sans else ""), flush=True)

    trials = []
    for name in args.reglages:
        start = time.perf_counter()
        model = candidates(RANDOM_STATE, categorical)[name].fit(X[:cut], y[:cut])
        proba = model.predict_proba(X[cut:])[:, 1]
        thresholds = thresholds_from(y[cut:], proba)
        trials.append({"reglage": name, "secondes": round(time.perf_counter() - start), "seuils": thresholds,
                       "validation": evaluate(y[cut:], proba, thresholds)})
        print(f"  {name:<20} AUC {trials[-1]['validation']['auc']:.4f}  détection à 1 % de fausses alertes "
              f"{trials[-1]['validation']['fa_1%']['detection']:.4f}  ({trials[-1]['secondes']} s)", flush=True)
        del model
    best = max(trials, key=lambda trial: trial["validation"]["fa_1%"]["detection"])
    model = candidates(RANDOM_STATE, categorical)[best["reglage"]].fit(X, y)
    del X

    y_test, thresholds = data.y_test, best["seuils"]
    # Par blocs : le test entier ne passe pas en mémoire d'un coup.
    proba = np.concatenate([model.predict_proba(without_groups(data.X_test[i:i + 5000], data.feature_names, args.sans))[:, 1]
                            for i in range(0, len(y_test), 5000)])
    test = evaluate(y_test, proba, thresholds)
    args.model.parent.mkdir(parents=True, exist_ok=True)
    args.results_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, args.model)
    by_week(data.meta_test, y_test, proba, thresholds).to_csv(args.results_dir / "par_semaine.csv", index=False)
    missed_families(data.meta_test, y_test, proba, thresholds["fa_1%"]).to_csv(
        args.results_dir / "familles_manquees.csv", index=False)
    pd.DataFrame({"sha256": data.meta_test.sha256, "y": y_test, "proba_malveillant": proba.round(5)}).to_csv(
        args.results_dir / "predictions_test.csv", index=False)
    (args.results_dir / "metrics.json").write_text(json.dumps({
        "dataset": str(args.dataset), "dataset_created": data.info["created"], "lignes_train": len(y),
        "groupes_retires": args.sans, "reglage": best["reglage"], "essais": trials, "test": test,
        "categorical_features": categorical, "sklearn_version": sklearn.__version__},
        indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"Retenu : {best['reglage']}\nTest : AUC {test['auc']:.4f}")
    for name in thresholds:
        print(f"  seuil {test[name]['seuil']:.4f} (visé {name[3:]}) : {100 * test[name]['detection']:.1f} % des malwares "
              f"détectés, {100 * test[name]['fausses_alertes']:.2f} % de fausses alertes")
    print(f"Écrits : {args.model} et {args.results_dir}\nExport vers l'extension :\n  python -m scripts.export_extension "
          f"--model {args.model.as_posix()} --familles sain malveillant --seuil {thresholds['fa_1%']:.4f} "
          "--out extension/data/detecteur.json")


if __name__ == "__main__":
    main()
