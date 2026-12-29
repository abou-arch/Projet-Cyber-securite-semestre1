"""L'extension Chrome doit calculer exactement comme le Python (vectorisation, probabilités, SHAP)."""
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest
from sklearn.ensemble import HistGradientBoostingClassifier

from app import core
from malware_family.ember_features import vectorize
from malware_family.tree_shap import hgb_shap_values
from scripts.export_extension import export_model, vectorizer_config

ROOT = Path(__file__).resolve().parents[1]
needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="Node.js absent")


def run(payload):
    done = subprocess.run(["node", str(ROOT / "tests" / "js" / "run_extension.mjs")], input=json.dumps(payload),
                          capture_output=True, text=True, encoding="utf-8", check=True)
    return json.loads(done.stdout)


@needs_node
def test_vectorizer_matches_python_on_real_lines():
    lines = [json.loads(line) for path in (core.FAMOUS, core.EXAMPLE)
             for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    vectors = np.array(run({"model": {"vectorizer": vectorizer_config()}, "lines": lines})["vectors"])
    np.testing.assert_allclose(vectors, np.array([vectorize(line) for line in lines]), rtol=5e-7, atol=0)


@needs_node
@pytest.mark.parametrize("n_classes", [2, 3])  # 2 : le futur détecteur sain / malveillant
def test_model_and_shap_match_python(n_classes):
    rng = np.random.default_rng(0)
    X = rng.normal(size=(500, 5)).astype(np.float32)
    X[:, 3] = rng.integers(0, 6, 500) * 9
    y = (X[:, 0] > 0).astype(int) + (n_classes == 3) * np.isin(X[:, 3], [9, 27])
    model = HistGradientBoostingClassifier(max_iter=10, categorical_features=[3], random_state=0).fit(X, y)
    test = X[:30].copy()
    test[0, 0], test[1, 3], test[2, 3] = np.nan, np.nan, 1000
    out = run({"model": export_model(model, [str(k) for k in range(n_classes)]),
               "X": [[None if np.isnan(v) else float(v) for v in x] for x in test]})
    np.testing.assert_allclose(out["proba"], model.predict_proba(test), atol=1e-12)
    np.testing.assert_allclose(out["shap"], hgb_shap_values(model, test, 1), atol=1e-12)


def test_manifest_is_minimal_and_files_exist():
    folder = ROOT / "extension"
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["manifest_version"] == 3 and manifest["permissions"] == ["sidePanel"]
    assert "host_permissions" not in manifest and "content_scripts" not in manifest
    files = [manifest["background"]["service_worker"], manifest["side_panel"]["default_path"], *manifest["icons"].values()]
    assert all((folder / name).is_file() for name in files)
    # Chrome interdit le code distant, et rien ne doit quitter la machine.
    for path in [*folder.rglob("*.js"), *folder.rglob("*.html"), *folder.rglob("*.css")]:
        if path.name == "tables.js":  # motifs cherchés dans les programmes, dont « http:// » : aucune adresse
            continue
        assert "http://" not in (text := path.read_text(encoding="utf-8")) and "https://" not in text, path
