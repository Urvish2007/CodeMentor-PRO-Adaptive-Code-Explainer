"""
Metrics and statistics for the evals. Plain numpy so CI needs nothing heavy.

Everything here is checked against scikit-learn / scipy in tests/test_metrics.py.

Why each piece exists:
- precision / recall / F1      how often a flag is right, how many real bugs we catch
- Wilson interval              CI for a proportion that behaves on small n (n = 16 per class here)
- bootstrap CI                 CI for anything else (F1, accuracy, differences), resampling items
- Cohen's kappa                agreement corrected for chance (judge vs human, human vs human)
- quadratic weighted kappa     same, for 1-5 scores where 4 vs 5 is a smaller miss than 1 vs 5
- Spearman                     rank correlation between two graders' scores
- McNemar exact test           did model/release B really fix more items than A, on the same items?
- flip rate                    how often the verdict changes when we run the same input again
"""
import math
from collections import Counter

import numpy as np


# ------------------------------------------------------------------ basics
def safe_div(a, b):
    return a / b if b else 0.0


def prf(tp: int, fp: int, fn: int) -> dict:
    p = safe_div(tp, tp + fp)
    r = safe_div(tp, tp + fn)
    f1 = safe_div(2 * p * r, p + r)
    return {"precision": p, "recall": r, "f1": f1, "tp": tp, "fp": fp, "fn": fn}


def confusion_matrix(gold, pred, labels):
    idx = {l: i for i, l in enumerate(labels)}
    m = np.zeros((len(labels), len(labels)), dtype=int)
    for g, p in zip(gold, pred):
        m[idx[g], idx[p]] += 1
    return m


def per_class_prf(gold, pred, labels) -> dict:
    """One-vs-rest precision/recall/F1 for single-label predictions."""
    out = {}
    for c in labels:
        tp = sum(1 for g, p in zip(gold, pred) if g == c and p == c)
        fp = sum(1 for g, p in zip(gold, pred) if g != c and p == c)
        fn = sum(1 for g, p in zip(gold, pred) if g == c and p != c)
        out[c] = prf(tp, fp, fn)
    return out


def macro_f1(gold, pred, labels) -> float:
    scores = per_class_prf(gold, pred, labels)
    return float(np.mean([scores[c]["f1"] for c in labels]))


def accuracy(gold, pred) -> float:
    return safe_div(sum(1 for g, p in zip(gold, pred) if g == p), len(gold))


# --------------------------------------------------------- intervals / CIs
def wilson_interval(successes: int, n: int, z: float = 1.959964) -> tuple:
    """95% Wilson score interval. Unlike p +/- 1.96*SE it never leaves [0, 1] and works at p = 0 or 1."""
    if n == 0:
        return (0.0, 0.0)
    p = successes / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def bootstrap_ci(n_items: int, stat_fn, n_boot: int = 2000, seed: int = 7, alpha: float = 0.05) -> tuple:
    """
    Percentile bootstrap over items. stat_fn(indices) -> float is called with a
    resampled array of item indices. Seeded, so the same data gives the same CI.
    """
    if n_items == 0:
        return (0.0, 0.0)
    rng = np.random.default_rng(seed)
    stats = np.empty(n_boot)
    for b in range(n_boot):
        stats[b] = stat_fn(rng.integers(0, n_items, n_items))
    lo, hi = np.quantile(stats, [alpha / 2, 1 - alpha / 2])
    return (float(lo), float(hi))


# --------------------------------------------------------------- agreement
def cohen_kappa(a, b, labels=None, weights=None) -> float:
    """
    Cohen's kappa between two raters. weights=None for nominal labels,
    "quadratic" for ordinal scores (labels must then be sortable numbers).
    """
    labels = sorted(set(a) | set(b)) if labels is None else list(labels)
    k = len(labels)
    if k < 2:
        return 1.0
    obs = confusion_matrix(a, b, labels).astype(float)
    n = obs.sum()
    if n == 0:
        return 0.0
    expected = np.outer(obs.sum(axis=1), obs.sum(axis=0)) / n
    if weights is None:
        w = 1.0 - np.eye(k)
    elif weights == "quadratic":
        i, j = np.meshgrid(np.arange(k), np.arange(k), indexing="ij")
        w = ((i - j) ** 2) / ((k - 1) ** 2)
    elif weights == "linear":
        i, j = np.meshgrid(np.arange(k), np.arange(k), indexing="ij")
        w = np.abs(i - j) / (k - 1)
    else:
        raise ValueError(weights)
    denom = (w * expected).sum()
    return float(1.0 - (w * obs).sum() / denom) if denom else 1.0


def _ranks(x):
    """Average ranks (ties share the mean rank), 1-based."""
    x = np.asarray(x, dtype=float)
    order = np.argsort(x, kind="mergesort")
    ranks = np.empty(len(x))
    i = 0
    while i < len(x):
        j = i
        while j + 1 < len(x) and x[order[j + 1]] == x[order[i]]:
            j += 1
        ranks[order[i:j + 1]] = (i + j) / 2 + 1
        i = j + 1
    return ranks


def spearman(a, b) -> float:
    ra, rb = _ranks(a), _ranks(b)
    if np.std(ra) == 0 or np.std(rb) == 0:
        return float("nan")
    return float(np.corrcoef(ra, rb)[0, 1])


def exact_agreement(a, b) -> float:
    return safe_div(sum(1 for x, y in zip(a, b) if x == y), len(a))


def within_one(a, b) -> float:
    return safe_div(sum(1 for x, y in zip(a, b) if abs(x - y) <= 1), len(a))


# ------------------------------------------------------------ significance
def mcnemar_exact(a_correct, b_correct) -> dict:
    """
    Paired test on the same items. Only items where exactly one system is right
    carry information: b01 = A wrong & B right, b10 = A right & B wrong.
    Two-sided exact binomial p-value on min(b01, b10) with p = 0.5.
    """
    b01 = sum(1 for x, y in zip(a_correct, b_correct) if not x and y)
    b10 = sum(1 for x, y in zip(a_correct, b_correct) if x and not y)
    n = b01 + b10
    if n == 0:
        return {"b01": 0, "b10": 0, "p_value": 1.0}
    k = min(b01, b10)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return {"b01": b01, "b10": b10, "p_value": min(1.0, 2 * tail)}


# --------------------------------------------------------------- stability
def flip_rate(predictions_per_item) -> float:
    """Share of items whose prediction is not identical across repeated runs."""
    items = [p for p in predictions_per_item if len(p) > 1]
    return safe_div(sum(1 for p in items if len(set(p)) > 1), len(items))


def majority(preds):
    counts = Counter(preds)
    top = max(counts.values())
    # ties broken by first appearance so the result is deterministic
    return next(p for p in preds if counts[p] == top)


def percentile(values, q) -> float:
    return float(np.percentile(values, q)) if len(values) else 0.0
