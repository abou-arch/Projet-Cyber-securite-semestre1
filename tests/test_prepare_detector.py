"""Jeu sain / malveillant, sur de fausses archives EMBER2024."""
import json

import numpy as np
import pytest

from malware_family import prepare_detector
from malware_family.dataset import load_dataset
from malware_family.ember_features import vectorize
from synthetic_ember import make_samples
from test_pipeline import _write_archive


@pytest.fixture
def raw(tmp_path):
    samples = make_samples(300, seed=0)
    train, test = samples[:240], samples[240:]
    train = train + [train[0], {**train[3], "first_submission_date": train[200]["first_submission_date"]}]
    repeated = {**train[5], "first_submission_date": test[0]["first_submission_date"]}
    folder = tmp_path / "raw"
    folder.mkdir()
    _write_archive(folder / "Win32_train.zip", train)
    _write_archive(folder / "Win32_test.zip", test + [repeated])
    return folder, {s["sha256"]: s for s in samples}


def _run(folder, out, *extra):
    prepare_detector.main(["--data-dir", str(folder), "--out-dir", str(out), "--jobs", "1", *extra])
    return load_dataset(out)  # vérifie aussi l'absence de doublons et de fuite train / test


def test_all_files_once_with_the_right_label_and_features(raw, tmp_path):
    folder, samples = raw
    data = _run(folder, tmp_path / "tout", "--train-per-class", "5000", "--test-per-class", "5000")
    assert data.families == ["sain", "malveillant"]
    assert len(data.y_train) == 240 and len(data.y_test) == 60
    assert data.info["test_files_seen_before"] == 1
    for X, y, meta in ((data.X_train, data.y_train, data.meta_train), (data.X_test, data.y_test, data.meta_test)):
        assert meta.first_seen.is_monotonic_increasing
        for x, label, sha256 in zip(X, y, meta.sha256):
            assert label == samples[sha256]["label"]
            np.testing.assert_array_equal(x, vectorize(samples[sha256]))


def test_draw_is_balanced_spread_over_weeks_and_reproducible(raw, tmp_path):
    folder, _ = raw
    options = ("--train-per-class", "24", "--test-per-class", "6")
    data = _run(folder, tmp_path / "a", *options)
    assert data.meta_train.member.nunique() > 20
    assert data.meta_train.groupby(["member", "y"]).size().max() == 1
    again = _run(folder, tmp_path / "b", *options)
    assert list(again.meta_train.sha256) == list(data.meta_train.sha256)
    info = json.loads((tmp_path / "a" / "dataset_info.json").read_text(encoding="utf-8"))
    assert info["n_samples"]["train"] == len(data.y_train)
