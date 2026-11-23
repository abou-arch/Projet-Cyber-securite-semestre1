"""Phase 4 du rôle B : chiffres complémentaires pour le rapport (sections 4 et 5) et les diapositives.

Ce script ne réentraîne rien et n'a pas besoin du jeu de données : il relit seulement les sorties
déjà calculées de ``scripts/train.py`` et ``scripts/evaluate.py`` dans ``results/``. Il répond à
trois questions que la phase 3 laissait ouvertes :

* **la dérive par semaine est-elle réelle ?** Le F1 macro d'une semaine compte toutes les familles
  présentes, même avec un seul fichier : une seule erreur sur un sfone ou un sinowal isolé fait
  chuter le score de la semaine. On recalcule donc le F1 macro de chaque semaine sur les seules
  familles d'au moins ``MIN_FAMILY_WEEK`` fichiers cette semaine-là ;
* **quelle part des erreurs passe par wacatac ?** (étiquette générique, voir rapport, section 2.6) ;
* **les erreurs sont-elles moins sûres que les bonnes réponses ?** (probabilité maximale), et que
  deviennent les 9 sinowal du test.

Lancement, depuis la racine du projet :

    python -m scripts.synthese

Entrées : ``results/predictions_test_proba.csv`` (sha256, first_seen, familles réelle et prédite,
probabilité maximale), ``results/metrics.json``.
Sorties : ``results/synthese.json``, ``results/score_par_semaine_robuste.csv`` et les figures
``results/figures/B_score_par_semaine_robuste.png`` et ``B_f1_selon_effectif_test.png`` (cette
dernière remplace, dans le rapport, ``B_f1_par_famille_effectifs.png`` : toutes les familles ayant
10 000 fichiers d'entraînement, ses points sont superposés).
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import argparse
import json

import matplotlib

matplotlib.use("Agg")  # figures enregistrées dans des fichiers, pas d'écran nécessaire

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, f1_score

from malware_family.figures import GOLD_DARK, NEUTRAL, family_colors, new_figure, save_figure

RESULTS_DIR = ROOT / "results"
MIN_FAMILY_WEEK = 20     # une famille compte dans le F1 d'une semaine si elle y a au moins 20 fichiers
GENERIC_FAMILY = "wacatac"


def weekly_scores(pred, min_family=MIN_FAMILY_WEEK):
    """Par semaine (lundi-dimanche) : F1 macro brut (toutes les familles présentes, comme
    ``evaluate.py``) et F1 macro « robuste » (familles d'au moins ``min_family`` fichiers)."""
    dates = pd.to_datetime(pred.first_seen)
    weeks = dates.dt.to_period("W-SUN").dt.start_time
    rows = []
    for week in sorted(weeks.unique()):
        part = pred[(weeks == week).to_numpy()]
        counts = part.famille_reelle.value_counts()
        present = sorted(counts.index)
        kept = sorted(counts[counts >= min_family].index)
        rare = sorted(counts[counts < min_family].index)
        rows.append({
            "semaine": pd.Timestamp(week).strftime("%Y-%m-%d"),
            "n": int(len(part)),
            "f1_macro": float(f1_score(part.famille_reelle, part.famille_predite, labels=present,
                                       average="macro", zero_division=0)),
            "f1_macro_robuste": float(f1_score(part.famille_reelle, part.famille_predite, labels=kept,
                                               average="macro", zero_division=0)) if kept else float("nan"),
            "n_familles_robuste": len(kept),
            "familles_rares": " ".join(f"{f}({counts[f]})" for f in rare),
            "accuracy": float(accuracy_score(part.famille_reelle, part.famille_predite)),
        })
    return pd.DataFrame(rows)


def slope(values):
    """Pente d'une droite ajustée (points de score par semaine)."""
    values = np.asarray(values, dtype=float)
    values = values[~np.isnan(values)]
    return float(np.polyfit(np.arange(len(values)), values, 1)[0]) if len(values) >= 2 else float("nan")


def error_summary(pred, generic=GENERIC_FAMILY):
    """Erreurs du test : combien, combien passent par la famille générique, et leur confiance."""
    wrong = pred.famille_reelle != pred.famille_predite
    errors = pred[wrong]
    via_generic = (errors.famille_reelle == generic) | (errors.famille_predite == generic)
    pairs = (errors.groupby(["famille_reelle", "famille_predite"]).size()
             .sort_values(ascending=False).head(5))
    return {
        "n_test": int(len(pred)),
        "n_erreurs": int(wrong.sum()),
        f"erreurs_via_{generic}": int(via_generic.sum()),
        f"part_erreurs_via_{generic}": round(float(via_generic.mean()), 4) if len(errors) else None,
        f"erreurs_predites_{generic}": int((errors.famille_predite == generic).sum()),
        f"erreurs_reelles_{generic}": int((errors.famille_reelle == generic).sum()),
        "proba_max_mediane_justes": round(float(pred[~wrong].proba_max.median()), 4),
        "proba_max_mediane_erreurs": round(float(errors.proba_max.median()), 4) if len(errors) else None,
        "paires_principales": [{"famille_reelle": r, "famille_predite": p, "n": int(n)}
                               for (r, p), n in pairs.items()],
    }


def family_detail(pred, family):
    """Prédictions pour les fichiers d'une famille, et fichiers prédits dans cette famille."""
    true_rows = pred[pred.famille_reelle == family]
    predicted = pred[pred.famille_predite == family]
    return {
        "n_test": int(len(true_rows)),
        "predites_comme": {k: int(v) for k, v in true_rows.famille_predite.value_counts().items()},
        "fichiers_predits_dans_la_famille": {k: int(v) for k, v in
                                             predicted.famille_reelle.value_counts().items()},
    }


def plot_weekly(table, figures_dir):
    fig, ax = new_figure()
    x = pd.to_datetime(table.semaine)
    ax.plot(x, table.f1_macro, marker="o", linestyle="--", label="F1 macro (toutes familles présentes)")
    ax.plot(x, table.f1_macro_robuste, marker="o",
            label=f"F1 macro (familles d'au moins {MIN_FAMILY_WEEK} fichiers)")
    ax.plot(x, table.accuracy, marker="s", linestyle=":", color=GOLD_DARK, label="Exactitude")
    ax2 = ax.twinx()
    ax2.bar(x, table.n, width=5, alpha=0.2, color=NEUTRAL)
    ax2.set_ylabel("Fichiers du test")
    ax2.grid(False)
    ax.set_zorder(ax2.get_zorder() + 1)
    ax.patch.set_visible(False)
    ax.set_ylim(0.8, 1.0)
    ax.set_xlabel("Semaine de première soumission")
    ax.set_ylabel("Score")
    ax.set_title("Dérive : les creux viennent de familles à quelques fichiers")
    ax.legend(loc="lower left")
    fig.autofmt_xdate()
    return save_figure(fig, "B_score_par_semaine_robuste", directory=figures_dir)


def plot_f1_by_test_size(per_family, figures_dir):
    """F1 de chaque famille selon son nombre de fichiers dans le test (échelle log). Toutes les
    familles ont 10 000 fichiers d'entraînement : c'est l'effectif du test qui les distingue."""
    fig, ax = new_figure()
    colors = family_colors(list(per_family.index))
    # Position des étiquettes (décalage en points, alignement) : upatre, expiro, cosmu et berbew
    # ont des effectifs et des F1 proches ; les autres familles ont l'étiquette à droite.
    offsets = {"upatre": (-4, 8, "right"), "expiro": (0, -14, "center"), "cosmu": (0, 8, "center"),
               "berbew": (0, 8, "center"), "wacatac": (0, -14, "center"),
               "glupteba": (0, 8, "center"), "flystudio": (0, -14, "center")}
    for family, row in per_family.iterrows():
        dx, dy, ha = offsets.get(family, (7, -3, "left"))
        ax.scatter(row.support, row.f1, s=60, color=colors[family], zorder=3)
        ax.annotate(family, (row.support, row.f1), textcoords="offset points", xytext=(dx, dy),
                    ha=ha, fontsize=8)
    ax.set_xscale("log")
    ax.set_ylim(0.4, 1.05)
    ax.set_xlabel("Fichiers de la famille dans le test (échelle log)")
    ax.set_ylabel("F1 sur le test")
    ax.set_title("F1 par famille selon son nombre de fichiers dans le test")
    return save_figure(fig, "B_f1_selon_effectif_test", directory=figures_dir)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m scripts.synthese",
                                     description="Chiffres complémentaires du rôle B (phase 4), "
                                                 "à partir des sorties déjà calculées dans results/.")
    parser.add_argument("--results-dir", type=Path, default=RESULTS_DIR)
    parser.add_argument("--figures-dir", type=Path, default=None,
                        help="dossier des figures (défaut : <results-dir>/figures)")
    parser.add_argument("--min-famille-semaine", type=int, default=MIN_FAMILY_WEEK)
    args = parser.parse_args(argv)
    results = args.results_dir
    figures_dir = args.figures_dir or results / "figures"

    path = results / "predictions_test_proba.csv"
    if not path.is_file():
        raise SystemExit(f"{path} introuvable : lancez d'abord python -m scripts.evaluate")
    pred = pd.read_csv(path)
    metrics_path = results / "metrics.json"
    metrics = json.loads(metrics_path.read_text(encoding="utf-8")) if metrics_path.is_file() else {}

    table = weekly_scores(pred, args.min_famille_semaine)
    table.to_csv(results / "score_par_semaine_robuste.csv", index=False, encoding="utf-8")
    figure = plot_weekly(table, figures_dir)

    figure_families = None
    per_family = metrics.get("test_per_family")
    if per_family:
        families = [f for f in metrics.get("families", []) if f in per_family]
        table_f = pd.DataFrame({f: {"support": per_family[f]["support"], "f1": per_family[f]["f1-score"]}
                                for f in families}).T
        figure_families = plot_f1_by_test_size(table_f, figures_dir).name

    summary = {
        "source": "predictions_test_proba.csv",
        "modele": metrics.get("selected_model"),
        "validation_f1_macro": metrics.get("validation_f1_macro"),
        "test_f1_macro": metrics.get("test_f1_macro"),
        "test_f1_macro_sans_petites_familles": metrics.get("test_f1_macro_without_small_families"),
        "derive": {
            "min_fichiers_par_famille_et_semaine": args.min_famille_semaine,
            "pente_f1_macro_brut": round(slope(table.f1_macro), 5),
            "pente_f1_macro_robuste": round(slope(table.f1_macro_robuste), 5),
            "pente_exactitude": round(slope(table.accuracy), 5),
            "f1_macro_robuste_min": round(float(table.f1_macro_robuste.min()), 4),
            "f1_macro_robuste_max": round(float(table.f1_macro_robuste.max()), 4),
            "semaines_les_plus_basses_brut": table.nsmallest(3, "f1_macro")[
                ["semaine", "f1_macro", "f1_macro_robuste", "familles_rares"]].round(4).to_dict("records"),
            "fichier": "score_par_semaine_robuste.csv",
            "figure": figure.name,
        },
        "figure_f1_selon_effectif_test": figure_families,
        "erreurs": error_summary(pred),
        "sinowal": family_detail(pred, "sinowal") if (pred.famille_reelle == "sinowal").any() else None,
    }
    (results / "synthese.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
                                           encoding="utf-8")
    d = summary["derive"]
    e = summary["erreurs"]
    print(f"Dérive : pente brute {d['pente_f1_macro_brut']:+.4f}, robuste {d['pente_f1_macro_robuste']:+.4f} "
          f"par semaine (F1 robuste de {d['f1_macro_robuste_min']:.3f} à {d['f1_macro_robuste_max']:.3f})")
    print(f"Erreurs : {e['n_erreurs']} sur {e['n_test']}, dont {e['erreurs_via_wacatac']} "
          f"({e['part_erreurs_via_wacatac']:.0%}) avec wacatac")
    print(f"Écrits : {results / 'synthese.json'}, {results / 'score_par_semaine_robuste.csv'}, {figure}")


if __name__ == "__main__":
    main()
