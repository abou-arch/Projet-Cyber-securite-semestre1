"""Tests de scripts/synthese.py (phase 4 du rôle B), sur un petit fichier de prédictions inventé."""
import json

import matplotlib
import pandas as pd

matplotlib.use("Agg")  # pas d'écran pendant les tests

from scripts import synthese  # noqa: E402


def _predictions(path):
    """Deux semaines : alpha et beta nombreuses et bien classées ; un gamma isolé mal classé
    en semaine 2, et deux erreurs vers « wacatac »."""
    rows = []
    for day, week_files in (("2024-10-07", 40), ("2024-10-14", 40)):
        for i in range(week_files):
            family = "alpha" if i % 2 else "beta"
            rows.append((day, family, family, 0.99))
    rows += [("2024-10-15", "gamma", "alpha", 0.6),
             ("2024-10-08", "alpha", "wacatac", 0.7), ("2024-10-08", "wacatac", "beta", 0.8)]
    for i in range(25):
        rows.append(("2024-10-09", "wacatac", "wacatac", 0.95))
    pred = pd.DataFrame(rows, columns=["first_seen", "famille_reelle", "famille_predite", "proba_max"])
    pred.insert(0, "sha256", [f"{i:064x}" for i in range(len(pred))])
    pred.to_csv(path / "predictions_test_proba.csv", index=False)
    (path / "metrics.json").write_text(json.dumps({"selected_model": "test", "test_f1_macro": 0.5}),
                                       encoding="utf-8")
    return pred


def test_robust_weekly_f1_ignores_isolated_families(tmp_path):
    pred = _predictions(tmp_path)
    table = synthese.weekly_scores(pred, min_family=20)
    assert list(table.semaine) == ["2024-10-07", "2024-10-14"]
    second = table.iloc[1]
    assert second.f1_macro < 0.7               # gamma (1 fichier, F1 = 0) tire le score brut vers le bas
    # alpha et beta seules : l'erreur sur gamma ne pèse plus que via la précision d'alpha
    assert second.f1_macro_robuste > 0.95
    assert "gamma(1)" in second.familles_rares


def test_main_writes_outputs(tmp_path):
    _predictions(tmp_path)
    synthese.main(["--results-dir", str(tmp_path)])
    summary = json.loads((tmp_path / "synthese.json").read_text(encoding="utf-8"))
    errors = summary["erreurs"]
    assert errors["n_erreurs"] == 3
    assert errors["erreurs_via_wacatac"] == 2
    assert summary["derive"]["figure"] == "B_score_par_semaine_robuste.png"
    assert (tmp_path / "figures" / "B_score_par_semaine_robuste.png").is_file()
    assert (tmp_path / "score_par_semaine_robuste.csv").is_file()
