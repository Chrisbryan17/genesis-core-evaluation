# Genesis — finite experiment-to-proof feasibility evaluation

Genesis V0 is a standalone, synthetic AI-scientist feasibility experiment. Python generates finite executable laws, selects resettable controlled interventions, eliminates incompatible hypotheses, searches for a bounded action program, and independently audits certificates. Lean 4 checks generic soundness and representative concrete certificates. No model serving, Aether infrastructure, production orchestration or real-world execution is included.

## Reproduce the V0 experiment
Python 3 standard library only. Run from a writable checkout:
```sh
python genesis.py
python audit.py
lean -o Genesis.olean Genesis.lean
LEAN_PATH=. lean Receipts.lean
```
Original Lean pin: 4.29.0-rc8. A fresh local recheck also compiled the source and representatives on Lean 4.29.0 stable. Running Python creates training receipts locally; they are generated synthetic data and not prepackaged. For original methodology see PREREGISTRATION.md and V0-ORIGINAL-README.md.

## What was demonstrated
- 72 generated training-only worlds across three finite grammars, four compared methods, 288/288 verified receipts; 1,728 deliberately corrupted receipts rejected.
- All methods solved all these training worlds: no learned-policy performance claim, no held-out result, and no RL improvement claim in V0.
- Lean generic conditional soundness/safety/goal results and three representative kernel-decided full-class certificates; standard axioms only in the recorded checks.
- Historical R13 synthetic scheduling robustness evidence is provided separately as an aggregate, not as V0 performance. Exact Genesis-only R13/R14 source is available for historical inspection under historical-reference/, but is deliberately not runnable without omitted unrelated Forge and policy/model dependencies. Four frozen candidate-bank combinations over 3,072 distinct worlds and 49,152 policy episodes were archived; score digests and all paired statistics were checked. R14 transferred the frozen policies to 1,024 worlds from four unseen disturbance families. Pooled lower bounds remained positive but both variants failed two per-family gates. All 130 paired statistics were independently recomputed exactly. The failure is retained; no broad transfer claim.

The claims are conditional on exhaustive declared finite hypothesis grammars, consistency assumptions, resettable observations and the chosen evaluation protocol. They do not establish arbitrary world knowledge, real-world safety, general scientific intelligence or novelty. No wider rights are granted; see LICENSE and NOTICE.
