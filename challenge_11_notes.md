# Challenge 11 — valid response, wrong carbon estimate

## First attempt (written before running anything)

**Claim about units.** `energy_kwh` must be kilowatt-hours:
kW × h × PUE (dimensionless). `carbon_g` must be grams CO2e:
kWh × g/kWh. So `carbon_g / energy_kwh` should always equal
`intensity_g_kwh`, and the reference case 1000 W × 3600 s × PUE 1
must give exactly 1 kWh and 400 g.

**Two explanations for a plausible-looking but wrong estimate**

- **H1, time not converted.** Seconds are multiplied in as if they
  were hours. Every result is 3600× too large.
- **H2, power not converted.** The `/1000` is really doing some other
  job, and watts are multiplied in as if they were kW. Every result
  is 1000× too large.

(If the carbon step itself were wrong, say g vs kg, energy would be
right and only `carbon_g` would be off. The carbon/energy ratio
separates that case from both H1 and H2.)

**Discriminating input and prediction.** Use the reference case
`power_w=1000, duration_s=3600, pue=1, intensity_g_kwh=400`
(the correct answer is 1 kWh / 400 g).

| Hypothesis | Predicted `energy_kwh` | Predicted `carbon_g` |
|---|---|---|
| H1, s treated as h | 3600.0 | 1 440 000.0 |
| H2, W treated as kW | 1000.0 | 400 000.0 |

My expectation from reading `power_w * duration_s * pue / 1000` is
H1: the `/1000` converts W to kW, and nothing converts s to h.
