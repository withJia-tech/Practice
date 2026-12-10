# Practice repository

Python 3.10+, standard library only. Run the tests with `python -m unittest -v`.

## Evaluation splits

- Every train/test split must name its group unit and pass the contract tests; never use a row-level split for session data.
- A split function must take its group unit or its test groups as a required argument. Follow `split_cases(rows, test_sessions)` in `split_cases.py`.
- Test membership is frozen in `data/test_sessions.txt`. Do not edit it. Any change is a new evaluation: a person must approve it, and `docs/evaluation-claim.md` must be rewritten to say what changed.
- Report every result with its claim beside it, for example "session-disjoint; users may overlap". The current claim is in `docs/evaluation-claim.md`.
- You may propose a split unit, write checks and report gaps such as overlap at another level (users, time, near-duplicates). A person decides the unit and signs off in `docs/evaluation-claim.md`.
