"""SHAP d'un HistGradientBoosting à colonnes catégorielles : exact, et sur les bonnes colonnes."""
from itertools import combinations
from math import factorial

import numpy as np
import pytest
from sklearn.ensemble import HistGradientBoostingClassifier

from malware_family.tree_shap import HGBTrees, hgb_shap_values


@pytest.mark.parametrize("n_classes", [2, 3])
def test_shap_sums_to_the_score_and_uses_the_right_columns(n_classes):
    rng = np.random.default_rng(0)
    X = rng.normal(size=(600, 6)).astype(np.float32)
    X[:, 4] = rng.integers(0, 5, 600) * 7          # catégorielle, loin de la tête
    y = (X[:, 1] > 0).astype(int) + (n_classes == 3) * np.isin(X[:, 4], [7, 21])
    model = HistGradientBoostingClassifier(max_iter=8, categorical_features=[4], random_state=0).fit(X, y)
    test = X[:40].copy()
    test[0, 1], test[1, 4], test[2, 4] = np.nan, np.nan, 999  # manquants et catégorie jamais vue
    trees, raw = HGBTrees(model), model.decision_function(test)
    for k in range(n_classes):
        values, base = trees.shap_values(test, k)
        score = raw[:, k] if n_classes == 3 else raw * (1 if k else -1)
        np.testing.assert_allclose(values.sum(axis=1) + base, score, atol=1e-10)
    importance = np.abs(hgb_shap_values(model, test, 1)).mean(axis=0)
    assert importance.argmax() == 1 and importance[[0, 2, 3, 5]].max() < importance[1] / 5


def test_shap_matches_the_definition_by_coalitions():
    rng = np.random.default_rng(1)
    X = rng.normal(size=(300, 3))
    X[:, 2] = rng.integers(0, 4, 300)
    y = (X[:, 0] * X[:, 1] + (X[:, 2] == 2) > 0).astype(int)
    model = HistGradientBoostingClassifier(max_iter=3, categorical_features=[2]).fit(X, y)
    trees, x = HGBTrees(model), X[:1]

    def expected(tree, left, known, node=0):
        f = tree["feature"][node]
        if f < 0:
            return tree["value"][node]
        a, b = tree["left"][node], tree["right"][node]
        if f in known:
            return expected(tree, left, known, a if left[0, node] else b)
        n = tree["count"]
        return (n[a] * expected(tree, left, known, a) + n[b] * expected(tree, left, known, b)) / n[node]

    def value(known):
        return sum(expected(t, trees.goes_left(t, x), known) for t in trees.trees[0])

    for i in range(3):
        others = [j for j in range(3) if j != i]
        exact = sum(factorial(r) * factorial(2 - r) / 6 * (value({*s, i}) - value(set(s)))
                    for r in range(3) for s in combinations(others, r))
        assert trees.shap_values(x, 1)[0][0, i] == pytest.approx(exact, abs=1e-12)
