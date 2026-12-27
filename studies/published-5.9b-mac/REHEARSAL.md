# Verification of the hardened replay procedure

The v3 kit ran twice from a fresh workspace and environment on the original Apple M3 Pro. The rehearsal reused the public checkpoint files already on disk after verifying all 21 digests. It does not constitute an independently operated replication or a new end-to-end large-file download. The exact X2 sandbox entrypoint was tested with a benign fixture before each run; all six suite processes completed.

| Benchmark | Archived automatic runs | Hardened v3 runs |
|---|---|---|
| V1–V12 | 9/12 each | 8/12 each; V9 and V12 swap verdicts |
| X1–X6 | 3/6 each | 2/6 each; X3 and X6 pass |
| Micro18 | 15/18 each | 15/18 each; identical token sequences and stops |
| Trivia target leaks | 0/6 each | 0/6 each; all responses were confused rambles |

V12 was wrongly accepted by the original automatic grader in the second hardened run. Correcting that one case gives 8/12 and 7/12. This is not a full manual rescore. The two runs matched 21/45 V1–V12 turn records and 11/23 X1–X6 turn records (denominators count the union of case-and-turn identifiers). Comparison to archived scores crosses a harness version; it does not isolate the cause of score differences. See the [original report](reference/RESULT.md) and [review boundaries](README.md).
