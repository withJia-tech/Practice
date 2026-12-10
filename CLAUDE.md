# Practice repository

Python 3.10+, standard library only. Run the tests with `python -m unittest -v`.

## Evaluation splits

- Every train/test split must match the claim in `docs/evaluation-claim.md`: name its group unit, and never split at random within a group. If the claim allows seen groups, split each group by time.
- A split function must take its group unit or its test groups as a required argument. Follow `split_cases(rows, test_sessions)` in `split_cases.py`.
- Test membership is frozen in `data/test_sessions.txt`. Do not edit it. Any change is a new evaluation: a person must approve it, and `docs/evaluation-claim.md` must be rewritten to say what changed.
- Report every result with its claim beside it, for example "session-disjoint; users may overlap". The current claim is in `docs/evaluation-claim.md`.
- You may propose a split unit, write checks and report gaps such as overlap at another level (users, time, near-duplicates). A person decides the unit and signs off in `docs/evaluation-claim.md`.

## Public repository

- This repository is public. Never commit names, email addresses, credentials, access tokens or keys, local paths from a personal machine, or real customer data. Data here is synthetic.
- Sign-offs are recorded as "Project owner", never a personal name.
- Record a sign-off only after the project owner approves in conversation; until then it stays "Pending: project owner".
