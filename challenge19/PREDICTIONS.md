# Challenge 19: predictions (written before any code ran)

**What the metric claims:** if you pick k of the n recorded attempts, this is the
chance that at least one of them passed the frozen rubric.

**Two ways to read "sampling":**
- **I1, without replacement** (the contract): k *distinct* attempts, all C(n,k) subsets
  equally likely. P = 1 - C(n-c,k)/C(n,k).
- **I2, with replacement** (the starter): k independent draws from the pool, so the same
  attempt can come up twice. P = 1 - ((n-c)/n)^k.

**A tiny case where they disagree:** n=4, c=1, k=2 (A passes; B, C, D fail).
- I1: there are 6 pairs and 3 of them include A (AB, AC, AD) -> **1/2**
- I2: 1 - (3/4)^2 -> **7/16** (the 16 ordered draws include AA, BB...)

They agree when k=1 or c is 0 or n. Otherwise I2 is lower, because it wastes draws on repeats.
If k=n and c>=1, I1 must give 1. I2 gives 1 - ((n-c)/n)^n, which is below 1.

**What I expect each run to show:**
- starter `pass_at_k(4,1,2)` -> 7/16; the oracle stops it at the first assert
- starter (4,2,2) -> 1 - 1/4 = 3/4, but the oracle wants 5/6
- repaired version -> 1/2; the oracle passes 168 enumerated cases, 2 examples and 8 invalid inputs
  (168 = sum over n=1..7 of n(n+1) = 2+6+12+20+30+42+56)

**How a high score can still mean a bad experience:** pass@4 = 1 only says a passing
recommendation *exists* among the 4. If the selector shows the user B (which fails), the user gets
a bad recommendation while the benchmark says 100%. The metric measures what was available,
not what was delivered.
