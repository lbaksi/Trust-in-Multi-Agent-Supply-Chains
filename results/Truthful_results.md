# Truthful (D1) — Verification Results

## Model Overview

| Property | Value |
|----------|-------|
| Model | Truthful (D1) — control baseline |
| Agents | Environment (10 actions), Retailer (12), Distributor (12), Manufacturer (12) |
| Total actions | 46 |
| Reachable states | 3,219 |
| Formulae | 38 (29 TRUE, 9 FALSE) |
| Deadlocks | None |
| Verified by | MCMAS 1.3.0 + independent Python model checker (38/38 match) |

---

## Complete Verdict Table

| F# | Formula (ISPL) | Verdict | Explanation |
|----|----------------|---------|-------------|
| 1 | `EF(comm_phase)` | TRUE | Communication phase is reachable |
| 2 | `EF(deliver_phase)` | TRUE | Deliver phase is reachable |
| 3 | `EF(low_demand_state)` | TRUE | Low demand (1) is reachable |
| 4 | `EF(medium_demand_state)` | TRUE | Medium demand (2) is reachable |
| 5 | `EF(high_demand_state)` | TRUE | High demand (3) is reachable |
| 6 | `EF(retailer_empty_state)` | TRUE | Retailer can reach zero stock |
| 7 | `EF(distributor_empty_state)` | TRUE | Distributor can reach zero stock |
| 8 | `EF(manufacturer_empty_state)` | **FALSE** | Manufacturer never empties — constant production (+1/step) outpaces outflow |
| 9 | `EF(retailer_orders_large)` | TRUE | Large retailer orders are reachable |
| 10 | `EF(distributor_orders_large)` | TRUE | Large distributor orders are reachable |
| 11 | `AG(retailer_truthful_consistent)` | TRUE | Retailer is always truthful — protocol enforces it |
| 12 | `AG(distributor_truthful_consistent)` | TRUE | Distributor is always truthful — protocol enforces it |
| 13 | `AG(manufacturer_truthful_consistent)` | TRUE | Manufacturer is always truthful — protocol enforces it |
| 14 | `AG(retailer_signal_matches_report)` | TRUE | Retailer signal always matches reported inventory |
| 15 | `AG(distributor_receives_retailer_report)` | TRUE | Distributor always receives retailer's actual report |
| 16 | `AG(distributor_signal_matches_report)` | TRUE | Distributor signal always matches reported inventory |
| 17 | `AG(manufacturer_receives_distributor_report)` | TRUE | Manufacturer always receives distributor's actual report |
| 18 | `AG(distributor_justified_trust)` | TRUE | Report-time trust holds on R→D link (signal = actual at report time) |
| 19 | `AG(manufacturer_justified_trust)` | TRUE | Report-time trust holds on D→M link (signal = actual at report time) |
| 20 | `AG(distributor_trust_current)` | **FALSE** | Current-accuracy trust fails — inventory changes between report and observation (phase lag) |
| 21 | `AG(manufacturer_trust_current)` | **FALSE** | Current-accuracy trust fails — same phase lag on D→M link |
| 22 | `<retailer_g>X(distributor_justified_trust)` | TRUE | Retailer can strategically force justified trust next step |
| 23 | `AG(dist_justified_trust → K(Dist, dist_justified_trust))` | TRUE | When justified trust holds, distributor knows it |
| 24 | `AG(retailer_honest_mode → distributor_justified_trust)` | TRUE | Honesty implies justified trust on R→D link |
| 25 | `<retailer_g>X(distributor_trust_current)` | TRUE | Retailer can force current trust next step |
| 26 | `AG(dist_trust_current → K(Dist, dist_trust_current))` | **FALSE** | Distributor doesn't always know when current trust holds — epistemic uncertainty |
| 27 | `AG(retailer_honest_mode → distributor_trust_current)` | **FALSE** | Honesty doesn't guarantee current accuracy — phase lag |
| 28 | `<distributor_g>X(manufacturer_justified_trust)` | TRUE | Distributor can force justified trust on D→M link |
| 29 | `AG(mfr_justified_trust → K(Mfr, mfr_justified_trust))` | TRUE | When justified trust holds, manufacturer knows it |
| 30 | `AG(distributor_honest_mode → manufacturer_justified_trust)` | TRUE | Honesty implies justified trust on D→M link |
| 31 | `<distributor_g>X(manufacturer_trust_current)` | TRUE | Distributor can force current trust on D→M link |
| 32 | `AG(mfr_trust_current → K(Mfr, mfr_trust_current))` | **FALSE** | Manufacturer doesn't always know current trust — epistemic uncertainty |
| 33 | `AG(distributor_honest_mode → manufacturer_trust_current)` | **FALSE** | Honesty doesn't guarantee current accuracy — phase lag |
| 34 | `EF(retailer_backlog_exists)` | TRUE | Retailer backlog is reachable |
| 35 | `EF(retailer_high_backlog)` | TRUE | High backlog is reachable |
| 36 | `AG(retailer_no_backlog)` | **FALSE** | Backlog is unavoidable — high demand can exceed supply capacity |
| 37 | `AG(retailer_honest_mode → retailer_no_backlog)` | **FALSE** | Honesty doesn't prevent backlog — honesty helps trust, not demand |
| 38 | `EF(retailer_low_backlog)` | TRUE | Low backlog is reachable |

**FALSE set**: {8, 20, 21, 26, 27, 32, 33, 36, 37} — 9 formulae.

---

## Key Findings

1. **All three agents are always truthful** (F11-F13 TRUE). The D1 protocol enforces truthful reporting — there is no mechanism to lie or withhold.

2. **Report-time trust holds perfectly** (F18-F19 TRUE) **but current-accuracy trust fails** (F20-F21 FALSE). The phase lag between reporting and observation means the inventory can change after the report is sent but before the receiver observes it. This is a structural property of the model, not a trust failure.

3. **The manufacturer never reaches empty stock** (F8 FALSE). Constant production (+1 per step) outpaces the maximum outflow, preventing the manufacturer from ever depleting.

4. **Strategic ability**: both retailer and distributor can guarantee justified trust in the next step (F22, F28 TRUE via ATL). They can also force current trust (F25, F31 TRUE), though current trust doesn't hold universally (F20-F21 FALSE).

5. **Backlog is unavoidable** (F36 FALSE). High demand (3 units/step) can exceed supply capacity regardless of honest reporting. Honesty helps trust, not demand management (F37 FALSE).
