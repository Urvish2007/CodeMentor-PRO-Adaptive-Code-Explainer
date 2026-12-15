# Error-detector eval: offline-python

- model: `None`  |  temperature override: `None`  |  prompt hardening: `True`  |  offline: `True`
- dataset: `evals/dataset/bugs.jsonl` (sha256 `c2dd1d26153c`)  |  git: `3bb415e-dirty`  |  repeats: 1
- items: 24  |  verified by real execution: 100.0%  |  items with LLM errors: 0

> Offline run: the LLM was switched off, so only the execution layer (syntax, runtime, TLE) is being measured. Logic rows and anything that depends on them say nothing about the model.

## Bugs caught, by type (95% Wilson CI)

| bug type | layer | n | caught | recall | 95% CI |
|---|---|---|---|---|---|
| syntax | execution | 4 | 4 | 100.0% | [51.0, 100.0] |
| runtime | execution | 4 | 4 | 100.0% | [51.0, 100.0] |
| tle | execution | 4 | 4 | 100.0% | [51.0, 100.0] |
| logic | LLM | 8 | 0 | 0.0% | [0.0, 32.4] |

## False alarms on correct programs

| flag raised | clean programs | flagged | rate | 95% CI |
|---|---|---|---|---|
| syntax | 4 | 0 | 0.0% | [0.0, 49.0] |
| runtime | 4 | 0 | 0.0% | [0.0, 49.0] |
| tle | 4 | 0 | 0.0% | [0.0, 49.0] |
| logic | 4 | 0 | 0.0% | [0.0, 49.0] |
| any | 4 | 0 | 0.0% | [0.0, 49.0] |

## Overall

- bug vs no bug: precision 100.0%, recall 60.0%, F1 75.0% (95% bootstrap CI [55.2, 89.5])
- exact bug type: accuracy 66.7% [45.8, 83.3], macro-F1 70.0% [51.2, 75.2], Cohen's kappa vs gold 0.600
- logic bugs found: 0; pointed within 1 line of the real bug: 0 (0.0%, CI [0.0, 0.0]); gave no line at all: 0
- latency per item: p50 0.0s, p95 5.0s

## Confusion matrix (rows = gold, columns = prediction)

| gold \ pred | clean | syntax | runtime | tle | logic |
|---|---|---|---|---|---|
| **clean** | 4 | 0 | 0 | 0 | 0 |
| **syntax** | 0 | 4 | 0 | 0 | 0 |
| **runtime** | 0 | 0 | 4 | 0 | 0 |
| **tle** | 0 | 0 | 0 | 4 | 0 |
| **logic** | 8 | 0 | 0 | 0 | 0 |

## Per class (single-label view)

| class | precision | recall | F1 |
|---|---|---|---|
| clean | 33.3% | 100.0% | 50.0% |
| syntax | 100.0% | 100.0% | 100.0% |
| runtime | 100.0% | 100.0% | 100.0% |
| tle | 100.0% | 100.0% | 100.0% |
| logic | 0.0% | 0.0% | 0.0% |

## By language

| language | n | accuracy | logic recall | real execution |
|---|---|---|---|---|
| python | 24 | 66.7% | 0.0% | 100.0% |

## Misses (8)

- `python/arrays/logic-1` gold **logic**, predicted **clean**
- `python/arrays/logic-2` gold **logic**, predicted **clean**
- `python/binary_search/logic-1` gold **logic**, predicted **clean**
- `python/binary_search/logic-2` gold **logic**, predicted **clean**
- `python/math/logic-1` gold **logic**, predicted **clean**
- `python/math/logic-2` gold **logic**, predicted **clean**
- `python/strings/logic-1` gold **logic**, predicted **clean**
- `python/strings/logic-2` gold **logic**, predicted **clean**
