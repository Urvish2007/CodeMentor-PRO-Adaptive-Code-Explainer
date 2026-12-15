"""The stats code is checked against scikit-learn and scipy, not against itself."""
import random

import numpy as np
import pytest

from evals import metrics as M

sk = pytest.importorskip("sklearn.metrics")
stats = pytest.importorskip("scipy.stats")

LABELS = ["clean", "syntax", "runtime", "tle", "logic"]


def _random_labels(n, seed):
    rng = random.Random(seed)
    gold = [rng.choice(LABELS) for _ in range(n)]
    pred = [g if rng.random() < 0.7 else rng.choice(LABELS) for g in gold]
    return gold, pred


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_per_class_and_macro_f1_match_sklearn(seed):
    gold, pred = _random_labels(200, seed)
    mine = M.per_class_prf(gold, pred, LABELS)
    p, r, f, _ = sk.precision_recall_fscore_support(gold, pred, labels=LABELS, average=None, zero_division=0)
    for k, c in enumerate(LABELS):
        assert mine[c]["precision"] == pytest.approx(p[k])
        assert mine[c]["recall"] == pytest.approx(r[k])
        assert mine[c]["f1"] == pytest.approx(f[k])
    assert M.macro_f1(gold, pred, LABELS) == pytest.approx(sk.f1_score(gold, pred, labels=LABELS, average="macro"))
    assert M.accuracy(gold, pred) == pytest.approx(sk.accuracy_score(gold, pred))
    assert (M.confusion_matrix(gold, pred, LABELS) == sk.confusion_matrix(gold, pred, labels=LABELS)).all()


@pytest.mark.parametrize("seed", [4, 5])
def test_kappa_matches_sklearn(seed):
    gold, pred = _random_labels(150, seed)
    assert M.cohen_kappa(gold, pred, LABELS) == pytest.approx(sk.cohen_kappa_score(gold, pred, labels=LABELS))
    rng = random.Random(seed)
    a = [rng.randint(1, 5) for _ in range(120)]
    b = [min(5, max(1, x + rng.choice([-1, 0, 0, 1, 2]))) for x in a]
    for w in ("quadratic", "linear"):
        assert M.cohen_kappa(a, b, [1, 2, 3, 4, 5], weights=w) == pytest.approx(
            sk.cohen_kappa_score(a, b, labels=[1, 2, 3, 4, 5], weights=w))


def test_spearman_matches_scipy_with_ties():
    rng = random.Random(9)
    a = [rng.randint(1, 5) for _ in range(80)]
    b = [x + rng.randint(-2, 2) for x in a]
    assert M.spearman(a, b) == pytest.approx(stats.spearmanr(a, b).statistic)


def test_mcnemar_matches_exact_binomial():
    a = [True] * 30 + [False] * 10 + [True] * 3 + [False] * 7
    b = [True] * 30 + [True] * 10 + [False] * 3 + [False] * 7
    res = M.mcnemar_exact(a, b)
    assert (res["b01"], res["b10"]) == (10, 3)
    assert res["p_value"] == pytest.approx(stats.binomtest(3, 13, 0.5).pvalue)
    assert M.mcnemar_exact([True, False], [True, False])["p_value"] == 1.0


def test_wilson_known_values():
    # 16/16 and 0/16 are the edge cases this benchmark hits most
    lo, hi = M.wilson_interval(16, 16)
    assert hi == pytest.approx(1.0) and lo == pytest.approx(0.8064, abs=1e-3)
    lo, hi = M.wilson_interval(0, 16)
    assert lo == pytest.approx(0.0) and hi == pytest.approx(0.1936, abs=1e-3)
    lo, hi = M.wilson_interval(8, 16)
    assert (lo, hi) == pytest.approx((0.28, 0.72), abs=0.01)


def test_bootstrap_is_seeded_and_brackets_the_estimate():
    data = np.array([1] * 70 + [0] * 30)
    f = lambda idx: data[idx].mean()
    assert M.bootstrap_ci(len(data), f) == M.bootstrap_ci(len(data), f)
    lo, hi = M.bootstrap_ci(len(data), f)
    assert lo < 0.7 < hi and hi - lo < 0.25


def test_flip_rate_and_majority():
    assert M.flip_rate([["a", "a"], ["a", "b"], ["c", "c", "c"], ["x"]]) == pytest.approx(1 / 3)
    assert M.majority(["logic", "clean", "logic"]) == "logic"
    assert M.majority(["clean", "logic"]) == "clean"   # tie -> first seen, deterministic
