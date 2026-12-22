"""Entraînement du détecteur et mesure par groupe, de bout en bout sur de fausses archives."""
import json

import joblib
import numpy as np
import pandas as pd
import pytest

from malware_family import prepare_detector
from malware_family.dataset import load_dataset, without_groups
from scripts import ablation_portable, train_detector
from synthetic_ember import make_samples
from test_pipeline import _write_archive


def test_threshold_never_exceeds_the_false_alarm_rate():
    rng = np.random.default_rng(0)
    for scores in (rng.random(1000), np.repeat([0.1, 0.9], [980, 20])):  # avec et sans ex æquo
        for rate in (0.01, 0.001):
            assert (scores > train_detector.threshold_at(scores, rate)).mean() <= rate


@pytest.fixture(scope="module")
def dataset(tmp_path_factory):
    root = tmp_path_factory.mktemp("detecteur")
    samples = make_samples(400, seed=3)
    for sample in samples:  # un signal net : les malwares ont une entropie forte
        sample["general"]["entropy"] = 7.5 if sample["label"] else 3.0
    raw = root / "raw"
    raw.mkdir()
    _write_archive(raw / "Win32_train.zip", samples[:300])
    _write_archive(raw / "Win32_test.zip", samples[300:])
    prepare_detector.main(["--data-dir", str(raw), "--out-dir", str(root / "jeu"), "--jobs", "1"])
    return root / "jeu"


def test_train_then_ablation(dataset, tmp_path, monkeypatch, capsys):
    model, results = tmp_path / "detecteur.joblib", tmp_path / "results"
    common = ["--dataset", str(dataset), "--model", str(model), "--results-dir", str(results)]
    train_detector.main([*common, "--reglages", "hgb_lr0.1_leaves31", "--sans", "strings"])
    metrics = json.loads((results / "metrics.json").read_text(encoding="utf-8"))
    assert metrics["test"]["auc"] > 0.95 and metrics["groupes_retires"] == ["strings"]
    assert {"par_semaine.csv", "familles_manquees.csv", "predictions_test.csv"} <= {p.name for p in results.iterdir()}
    assert list(joblib.load(model).classes_) == [0, 1]
    assert "--seuil" in capsys.readouterr().out

    monkeypatch.setattr(ablation_portable, "VARIANTS", {"complet": (), "sans strings": ("strings",)})
    ablation_portable.main(["detecteur", *common])
    assert list(pd.read_csv(results / "ablation_detecteur.csv").variante) == ["complet", "sans strings"]
    capsys.readouterr()
    ablation_portable.main(["detecteur", *common])  # relancé : rien n'est recalculé
    assert capsys.readouterr().out.count("déjà calculé") == 2


def test_without_groups_only_clears_the_group(dataset):
    data = load_dataset(dataset)
    cleared = without_groups(data.X_test, data.feature_names, ["strings"])
    strings = np.array([name.startswith("strings_") for name in data.feature_names])
    assert not cleared[:, strings].any()
    np.testing.assert_array_equal(cleared[:, ~strings], data.X_test[:, ~strings])
