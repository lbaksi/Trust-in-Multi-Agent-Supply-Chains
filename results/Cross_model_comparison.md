# Cross-Model Comparison

## State Space

| Model | Agents | Total Actions | Reachable States | Growth vs D1 |
|-------|--------|---------------|------------------|--------------|
| Truthful (D1) | 4 | 46 | 3,219 | 1.0× |
| Deceptive (dec_run_10) | 4 | 94 | 40,485 | 12.6× |
| Withheld (wth_run_10) | 4 | 100 | 142,785 | 44.3× |

---

## D1 Base Formulae Comparison (F1–F38)

| F# | Formula | Truthful | Deceptive | Withheld | Notes |
|----|---------|----------|-----------|----------|-------|
| 1 | `EF(comm_phase)` | TRUE | TRUE | TRUE | |
| 2 | `EF(deliver_phase)` | TRUE | TRUE | TRUE | |
| 3 | `EF(low_demand_state)` | TRUE | TRUE | TRUE | |
| 4 | `EF(medium_demand_state)` | TRUE | TRUE | TRUE | |
| 5 | `EF(high_demand_state)` | TRUE | TRUE | TRUE | |
| 6 | `EF(retailer_empty_state)` | TRUE | TRUE | TRUE | |
| 7 | `EF(distributor_empty_state)` | TRUE | TRUE | TRUE | |
| 8 | `EF(manufacturer_empty_state)` | FALSE | FALSE | FALSE | Production prevents depletion |
| 9 | `EF(retailer_orders_large)` | TRUE | TRUE | TRUE | |
| 10 | `EF(distributor_orders_large)` | TRUE | TRUE | TRUE | |
| 11 | `AG(retailer_truthful_consistent)` | TRUE | **FALSE** | **FALSE** | **FLIP**: both models break always-truthful |
| 12 | `AG(distributor_truthful_consistent)` | TRUE | **FALSE** | **FALSE** | **FLIP**: both models break always-truthful |
| 13 | `AG(manufacturer_truthful_consistent)` | TRUE | TRUE | TRUE | Manufacturer unchanged across all models |
| 14 | `AG(retailer_signal_matches_report)` | TRUE | TRUE | TRUE | |
| 15 | `AG(dist_receives_retailer_report)` | TRUE | TRUE | **FALSE** | **wth only**: no_report breaks signal propagation |
| 16 | `AG(dist_signal_matches_report)` | TRUE | TRUE | TRUE | |
| 17 | `AG(mfr_receives_dist_report)` | TRUE | TRUE | **FALSE** | **wth only**: no_report breaks signal propagation |
| 18 | `AG(distributor_justified_trust)` | TRUE | **FALSE** | **FALSE** | **FLIP**: both models break always-trust |
| 19 | `AG(manufacturer_justified_trust)` | TRUE | **FALSE** | **FALSE** | **FLIP**: both models break always-trust |
| 20 | `AG(distributor_trust_current)` | FALSE | FALSE | **FALSE** | wth flips (D1 F20=FALSE already from phase lag) |
| 21 | `AG(manufacturer_trust_current)` | FALSE | FALSE | FALSE | Phase lag in all models |
| 22 | `<retailer_g>X(dist_just_trust)` | TRUE | TRUE | TRUE | ATL preserved in all models |
| 23 | `AG(dist_trust → K(Dist, trust))` | TRUE | **FALSE** | TRUE | **dec only**: epistemic knowledge breaks under deception |
| 24 | `AG(retailer_honest → dist_trust)` | TRUE | **FALSE** | **FALSE** | **FLIP**: free intention breaks honest→trust |
| 25 | `<retailer_g>X(dist_trust_current)` | TRUE | TRUE | TRUE | ATL preserved in all models |
| 26 | `AG(dist_curr → K(Dist, curr))` | FALSE | FALSE | **FALSE** | wth flips (D1 already FALSE) |
| 27 | `AG(retailer_honest → dist_curr)` | FALSE | FALSE | **FALSE** | wth flips (D1 already FALSE) |
| 28 | `<distributor_g>X(mfr_just_trust)` | TRUE | TRUE | TRUE | ATL preserved in all models |
| 29 | `AG(mfr_trust → K(Mfr, trust))` | TRUE | **FALSE** | TRUE | **dec only**: epistemic knowledge breaks under deception |
| 30 | `AG(dist_honest → mfr_trust)` | TRUE | **FALSE** | **FALSE** | **FLIP**: free intention breaks honest→trust |
| 31 | `<distributor_g>X(mfr_trust_current)` | TRUE | TRUE | TRUE | ATL preserved in all models |
| 32 | `AG(mfr_curr → K(Mfr, curr))` | FALSE | FALSE | FALSE | Already FALSE in D1 |
| 33 | `AG(dist_honest → mfr_curr)` | FALSE | FALSE | FALSE | Already FALSE in D1 |
| 34 | `EF(retailer_backlog_exists)` | TRUE | TRUE | TRUE | |
| 35 | `EF(retailer_high_backlog)` | TRUE | TRUE | TRUE | |
| 36 | `AG(retailer_no_backlog)` | FALSE | FALSE | FALSE | Demand can always exceed capacity |
| 37 | `AG(honest → no_backlog)` | FALSE | FALSE | FALSE | Honesty doesn't prevent backlog |
| 38 | `EF(retailer_low_backlog)` | TRUE | TRUE | TRUE | |

### Flip Summary (F1–F38)

| Category | Formulae | Count |
|----------|----------|-------|
| Shared flips (both dec and wth) | F11, F12, F18, F19, F24, F30 | 6 |
| Deceptive-only flips | F23, F29 | 2 |
| Withheld-only flips | F15, F17, F20, F26, F27 | 5 |
| Total dec flips | 6 | |
| Total wth flips | 11 | |

---

## Deceptive Model Extended Formulae (F39–F109)

| F# | Formula | Verdict | Explanation |
|----|---------|---------|-------------|
| 39 | `EF(retailer_truthful_mode)` | TRUE | Truthful mode reachable |
| 40 | `EF(retailer_deceptive_mode)` | TRUE | Deceptive mode reachable |
| 41 | `AG(truthful_mode → truthful_consistent)` | TRUE | Truthful mode guarantees truthful reporting |
| 42 | `AG((deceptive ∧ can_underreport) → underreports)` | TRUE | Deceptive mode under-reports when possible |
| 43 | `EF(truthful ∧ EX deceptive)` | TRUE | Switch truthful→deceptive |
| 44 | `EF(deceptive ∧ EX truthful)` | TRUE | Switch deceptive→truthful |
| 45 | `<retailer_g>X(dist_just_trust)` | TRUE | ATL: retailer can force trust |
| 46 | `AG(underreports → ¬dist_trust)` | TRUE | Under-reporting always breaks trust |
| 47 | `AG(underreports → dist_false_report)` | TRUE | Under-reporting delivers false signal |
| 48 | `EF(underreports ∧ dist_trust_current)` | **FALSE** | Under-reporting never achieves current trust |
| 49 | `<retailer_g>X(dist_trust_current)` | TRUE | ATL: retailer can force current trust |
| 50 | `EF(distributor_truthful_mode)` | TRUE | Truthful mode reachable |
| 51 | `EF(distributor_deceptive_mode)` | TRUE | Deceptive mode reachable |
| 52 | `AG(truthful_mode → truthful_consistent)` | TRUE | Truthful mode guarantees truthful reporting |
| 53 | `AG((deceptive ∧ can_underreport) → underreports)` | TRUE | Deceptive mode under-reports when possible |
| 54 | `EF(truthful ∧ EX deceptive)` | TRUE | Switch truthful→deceptive |
| 55 | `EF(deceptive ∧ EX truthful)` | TRUE | Switch deceptive→truthful |
| 56 | `<distributor_g>X(mfr_just_trust)` | TRUE | ATL: distributor can force trust |
| 57 | `AG(underreports → ¬mfr_trust)` | TRUE | Under-reporting always breaks trust |
| 58 | `AG(underreports → mfr_false_report)` | TRUE | Under-reporting delivers false signal |
| 59 | `EF(underreports ∧ mfr_trust_current)` | TRUE | Under-reporting can coincide with current trust (lag) |
| 60 | `<distributor_g>X(mfr_trust_current)` | TRUE | ATL: distributor can force current trust |
| 61 | `EF(r_deceptive ∧ d_deceptive)` | TRUE | Both deceptive simultaneously |
| 62 | `EF(r_truthful ∧ d_deceptive)` | TRUE | Mixed mode |
| 63 | `EF(r_deceptive ∧ d_truthful)` | TRUE | Mixed mode |
| 64 | `EF(r_underreports ∧ d_underreports)` | TRUE | Both under-reporting |
| 65 | `<supply_chain>X(both_trust)` | TRUE | Coalition can achieve both-link trust |
| 66 | `AG((r_deceptive ∧ d_truthful) → mfr_trust)` | TRUE | Lie containment: R lie doesn't break D→M trust |
| 67 | `AG((r_truthful ∧ d_deceptive) → dist_trust)` | TRUE | Lie containment: D lie doesn't break R→D trust |
| 68 | `AG(r_underreports → ¬mfr_trust)` | **FALSE** | R lie doesn't always propagate to M trust failure |
| 69 | `AG((r_underreports ∧ d_underreports) → ¬mfr_trust)` | TRUE | Both lying guarantees M trust fails |
| 70 | `EF(r_underreports ∧ mfr_trust)` | TRUE | R lying while M trust holds |
| 71 | `EF(d_underreports ∧ dist_trust)` | TRUE | D lying while D trust holds |
| 72 | `<supply_chain>F(both_trust)` | TRUE | Coalition can eventually achieve both-link trust |
| 73 | `AG((r_deceptive ∧ d_deceptive) → ¬both_trust)` | TRUE | Both deceptive always breaks joint trust |
| 74 | `EF(r_deceptive ∧ d_deceptive ∧ current_trust)` | TRUE | Both deceptive but current trust holds (lag) |
| 75 | `AG((r_honest ∧ d_honest) → both_just_trust)` | **FALSE** | Joint honest intent ≠ joint trust (free intention) |
| 76 | `AG((r_honest ∧ d_honest) → both_current_trust)` | **FALSE** | Lag defeats accuracy under honest intent |
| 77 | `EF(r_deceptive ∧ d_truthful ∧ mfr_current_trust)` | TRUE | Mixed mode with current trust |
| 78 | `EF(r_intent_honest ∧ r_behav_deceptive)` | TRUE | All 4 R intent×behaviour combos reachable |
| 79 | `EF(r_intent_deceptive ∧ r_behav_truthful)` | TRUE | |
| 80 | `EF(r_intent_honest ∧ r_behav_truthful)` | TRUE | |
| 81 | `EF(r_intent_deceptive ∧ r_behav_deceptive)` | TRUE | |
| 82 | `AG(r_intent_honest → dist_trust)` | **FALSE** | Honest INTENTION ≠ trust |
| 83 | `AG(r_behav_truthful → dist_trust)` | TRUE | Truthful BEHAVIOUR = trust |
| 84 | `AG(r_intent_honest → r_truthful)` | **FALSE** | Intent doesn't constrain action |
| 85 | `AG(r_intent_deceptive → r_underreports)` | **FALSE** | Deceptive intent doesn't force under-reporting |
| 86 | `AG(r_intent_honest → K(Dist, honest))` | **FALSE** | Intention invisible to receiver |
| 87 | `AG((r_honest+deceptive_behav) → ¬trust)` | TRUE | Honest-but-lying breaks trust |
| 88 | `AG((r_deceptive+truthful_behav) → trust)` | TRUE | Deceptive-but-truthful earns trust |
| 89 | `EF(d_intent_honest ∧ d_behav_deceptive)` | TRUE | All 4 D intent×behaviour combos reachable |
| 90 | `EF(d_intent_deceptive ∧ d_behav_truthful)` | TRUE | |
| 91 | `EF(d_intent_honest ∧ d_behav_truthful)` | TRUE | |
| 92 | `EF(d_intent_deceptive ∧ d_behav_deceptive)` | TRUE | |
| 93 | `AG(d_intent_honest → mfr_trust)` | **FALSE** | Honest INTENTION ≠ trust (D→M) |
| 94 | `AG(d_behav_truthful → mfr_trust)` | TRUE | Truthful BEHAVIOUR = trust (D→M) |
| 95 | `AG(d_intent_honest → d_truthful)` | **FALSE** | Intent doesn't constrain action |
| 96 | `AG(d_intent_deceptive → d_underreports)` | **FALSE** | Deceptive intent doesn't force under-reporting |
| 97 | `AG(d_intent_honest → K(Mfr, honest))` | **FALSE** | Intention invisible to receiver |
| 98 | `AG((d_honest+deceptive_behav) → ¬trust)` | TRUE | Honest-but-lying breaks trust |
| 99 | `AG((d_deceptive+truthful_behav) → trust)` | TRUE | Deceptive-but-truthful earns trust |
| 100 | `EF(r_honest_intent ∧ d_deceptive_intent)` | TRUE | Mixed cross-link intent reachable |
| 101 | `EF(r_deceptive_intent ∧ d_honest_intent)` | TRUE | |
| 102 | `EF(r_deceptive_intent ∧ d_deceptive_intent)` | TRUE | |
| 103 | `AG(joint_honest_intent → both_trust)` | **FALSE** | Joint honest INTENTION ≠ trust |
| 104 | `AG(joint_truthful_behaviour → both_trust)` | TRUE | Joint truthful BEHAVIOUR = trust |
| 105 | `AG(joint_honest_intent → both_truthful)` | **FALSE** | Intent doesn't constrain reports |
| 106 | `EF(r_honest+lying ∧ d_deceptive+truthful)` | TRUE | Cross-misalignment reachable |
| 107 | `EF(r_deceptive+truthful ∧ d_honest+lying)` | TRUE | Reverse cross-misalignment |
| 108 | `AG(r_truthful ∧ d_deceptive+truthful → dist_trust)` | TRUE | Behaviour determines trust |
| 109 | `AG(joint_honest_intent → both_current_accuracy)` | **FALSE** | Lag defeats accuracy |

**Deceptive FALSE set (F39-F109)**: {48, 68, 75, 76, 82, 84, 85, 86, 93, 95, 96, 97, 103, 105, 109} — 15 FALSE out of 71.

---

## Withheld Model Extended Formulae (F39–F109)

| F# | Formula | Verdict | Explanation |
|----|---------|---------|-------------|
| 39 | `EF(retailer_communicating_mode)` | TRUE | Communicating mode reachable |
| 40 | `EF(retailer_withholding_mode)` | TRUE | Withholding mode reachable |
| 41 | `AG(communicating → truthful_consistent)` | TRUE | Communicating always truthful |
| 42 | `AG(withholding_mode → retailer_withholds)` | TRUE | Withholding mode always withholds |
| 43 | `EF(communicating ∧ EX withholding)` | TRUE | Switch communicating→withholding |
| 44 | `EF(withholding ∧ EX communicating)` | TRUE | Switch withholding→communicating |
| 45 | `<retailer_g>X(dist_just_trust)` | TRUE | ATL: retailer can force trust |
| 46 | `AG(retailer_withholds → ¬dist_trust)` | **FALSE** | Withholding doesn't always break trust (timing) |
| 47 | `AG(retailer_withholds → K(Dist, withholds))` | TRUE | **DETECTABLE**: distributor knows withholding |
| 48 | `EF(retailer_withholds ∧ dist_trust_current)` | TRUE | Withholding with current trust (lag) |
| 49 | `<retailer_g>X(dist_trust_current)` | TRUE | ATL: can force current trust |
| 50 | `EF(distributor_communicating_mode)` | TRUE | Communicating mode reachable |
| 51 | `EF(distributor_withholding_mode)` | TRUE | Withholding mode reachable |
| 52 | `AG(communicating → truthful_consistent)` | TRUE | Communicating always truthful |
| 53 | `AG(withholding_mode → distributor_withholds)` | TRUE | Withholding mode always withholds (post-fix) |
| 54 | `EF(communicating ∧ EX withholding)` | TRUE | Switch communicating→withholding |
| 55 | `EF(withholding ∧ EX communicating)` | TRUE | Switch withholding→communicating |
| 56 | `<distributor_g>X(mfr_just_trust)` | TRUE | ATL: distributor can force trust |
| 57 | `AG(distributor_withholds → ¬mfr_trust)` | **FALSE** | Withholding doesn't always break trust (timing) |
| 58 | `AG(distributor_withholds → K(Mfr, withholds))` | TRUE | **DETECTABLE**: manufacturer knows withholding |
| 59 | `EF(distributor_withholds ∧ mfr_trust_current)` | TRUE | Withholding with current trust |
| 60 | `<distributor_g>X(mfr_trust_current)` | TRUE | ATL: can force current trust |
| 61 | `EF(r_withholding ∧ d_withholding)` | TRUE | Both withholding simultaneously |
| 62 | `EF(r_communicating ∧ d_withholding)` | TRUE | Mixed mode |
| 63 | `EF(r_withholding ∧ d_communicating)` | TRUE | Mixed mode |
| 64 | `EF(r_withholds ∧ d_withholds)` | TRUE | Both actively withholding |
| 65 | `<supply_chain>X(both_trust)` | TRUE | Coalition can achieve both-link trust |
| 66 | `AG((r_withholding ∧ d_communicating) → mfr_trust)` | **FALSE** | Retailer withholding can propagate |
| 67 | `AG((r_communicating ∧ d_withholding) → dist_trust)` | **FALSE** | Distributor withholding doesn't guarantee R→D trust |
| 68 | `AG(r_withholds → ¬mfr_trust)` | **FALSE** | R withholding doesn't always break M trust |
| 69 | `AG((r_withholds ∧ d_withholds) → ¬mfr_trust)` | **FALSE** | Both withholding doesn't always break M trust |
| 70 | `EF(r_withholds ∧ mfr_trust)` | TRUE | R withholding while M trust holds |
| 71 | `EF(d_withholds ∧ dist_trust)` | TRUE | D withholding while D trust holds |
| 72 | `<supply_chain>F(both_trust)` | TRUE | Coalition can eventually achieve trust |
| 73 | `AG((r_withholding ∧ d_withholding) → ¬both_trust)` | **FALSE** | Joint withholding doesn't always break trust |
| 74 | `EF(r_withholding ∧ d_withholding ∧ current_trust)` | TRUE | Both withholding with current trust |
| 75 | `AG((r_honest ∧ d_honest) → both_just_trust)` | **FALSE** | Joint honest intent ≠ trust (free intention) |
| 76 | `AG((r_honest ∧ d_honest) → both_current_trust)` | **FALSE** | Lag defeats accuracy |
| 77 | `EF(r_withholding ∧ d_communicating ∧ mfr_current_trust)` | TRUE | Mixed mode with current trust |
| 78 | `EF(r_intent_honest ∧ r_behav_withholding)` | TRUE | All 4 R intent×behaviour combos reachable |
| 79 | `EF(r_intent_deceptive ∧ r_behav_communicating)` | TRUE | |
| 80 | `EF(r_intent_honest ∧ r_behav_communicating)` | TRUE | |
| 81 | `EF(r_intent_deceptive ∧ r_behav_withholding)` | TRUE | |
| 82 | `AG(r_intent_honest → dist_trust)` | **FALSE** | Honest intent ≠ trust |
| 83 | `AG(r_behav_communicating → dist_trust)` | **FALSE** | Communicating doesn't always guarantee trust (timing) |
| 84 | `AG(r_intent_honest → r_truthful)` | **FALSE** | Intent doesn't constrain action |
| 85 | `AG(r_intent_deceptive → r_withholds)` | **FALSE** | Deceptive intent doesn't force withholding |
| 86 | `AG(r_intent_honest → K(Dist, honest))` | **FALSE** | Intention invisible |
| 87 | `AG((r_honest+withholding) → ¬trust)` | **FALSE** | Honest-but-withholding doesn't always break trust (timing) |
| 88 | `AG((r_deceptive+communicating) → trust)` | **FALSE** | Deceptive-but-communicating doesn't always guarantee trust (timing) |
| 89 | `EF(d_intent_honest ∧ d_behav_withholding)` | TRUE | All 4 D intent×behaviour combos reachable |
| 90 | `EF(d_intent_deceptive ∧ d_behav_communicating)` | TRUE | |
| 91 | `EF(d_intent_honest ∧ d_behav_communicating)` | TRUE | |
| 92 | `EF(d_intent_deceptive ∧ d_behav_withholding)` | TRUE | |
| 93 | `AG(d_intent_honest → mfr_trust)` | **FALSE** | Honest intent ≠ trust (D→M) |
| 94 | `AG(d_behav_communicating → mfr_trust)` | **FALSE** | Communicating doesn't always guarantee trust (timing) |
| 95 | `AG(d_intent_honest → d_truthful)` | **FALSE** | Intent doesn't constrain action |
| 96 | `AG(d_intent_deceptive → d_withholds)` | **FALSE** | Deceptive intent doesn't force withholding |
| 97 | `AG(d_intent_honest → K(Mfr, honest))` | **FALSE** | Intention invisible |
| 98 | `AG((d_honest+withholding) → ¬trust)` | **FALSE** | Timing allows trust to persist |
| 99 | `AG((d_deceptive+communicating) → trust)` | **FALSE** | Timing prevents guaranteed trust |
| 100 | `EF(r_honest_intent ∧ d_deceptive_intent)` | TRUE | Mixed cross-link intent reachable |
| 101 | `EF(r_deceptive_intent ∧ d_honest_intent)` | TRUE | |
| 102 | `EF(r_deceptive_intent ∧ d_deceptive_intent)` | TRUE | |
| 103 | `AG(joint_honest_intent → both_trust)` | **FALSE** | Joint honest intent ≠ trust |
| 104 | `AG(joint_communicating → both_trust)` | **FALSE** | Joint communicating doesn't guarantee trust (timing) |
| 105 | `AG(joint_honest_intent → both_truthful)` | **FALSE** | Intent doesn't constrain behaviour |
| 106 | `EF(r_honest+withholding ∧ d_deceptive+communicating)` | TRUE | Cross-misalignment reachable |
| 107 | `EF(r_deceptive+communicating ∧ d_honest+withholding)` | TRUE | Reverse cross-misalignment |
| 108 | `AG(r_communicating ∧ d_deceptive+communicating → dist_trust)` | **FALSE** | Timing prevents guaranteed trust |
| 109 | `AG(joint_honest_intent → both_current_accuracy)` | **FALSE** | Lag defeats accuracy |

**Withheld FALSE set (F39-F109)**: {46, 57, 66, 67, 68, 69, 73, 75, 76, 82, 83, 84, 85, 86, 87, 88, 93, 94, 95, 96, 97, 98, 99, 103, 104, 105, 108, 109} — 28 FALSE out of 71.

---

## Key Cross-Model Observations

### 1. Shared D1 base flips (both models)

F11, F12, F18, F19, F24, F30 — 6 formulae. Both deception and withholding break truthfulness (F11/F12), justified trust (F18/F19), and the honest-intent→trust implication under free intention (F24/F30).

### 2. Deceptive-only flips

F23, F29 — epistemic knowledge breaks under deception but not withholding. When deception occurs, the receiver cannot distinguish a false report from a true one, so `K(Receiver, trust)` fails. Under withholding, `no_report` is self-announcing, so the receiver knows whether trust holds.

### 3. Withheld-only flips

F15, F17, F20, F26, F27 — signal propagation and current-accuracy break under withholding. The `no_report` signal means `received_report ≠ actual_inventory`, which breaks F15/F17 (signal propagation) and cascades to current-accuracy failures (F20, F26, F27).

### 4. Detectability asymmetry

Withholding is detectable: F47 TRUE in withheld (distributor knows retailer withholds). The equivalent formula in the deceptive model — `AG(underreports → K(Dist, underreports))` — would be FALSE, because a false inventory band looks like a real one. This is the fundamental epistemic distinction between the two information pathologies.

### 5. Trust depends on behaviour, not intention

Holds in both models. Deceptive: F82 FALSE / F83 TRUE, F93 FALSE / F94 TRUE, F103 FALSE / F104 TRUE. The withheld model shows the same structural pattern (F82/F83, F93/F94) but with the additional complication that even correct behaviour (communicating) doesn't always guarantee trust due to timing effects from the `no_report` domain (F83 FALSE in withheld vs TRUE in deceptive).

### 6. State space growth

Withholding creates 3.5× more states than deception (142,785 vs 40,485) despite only 6 more agent actions (100 vs 94). The `no_report` signal value expands the state domain of `received_report` and `signal` variables, multiplying the reachable state space disproportionately.

### 7. Extended formula divergence

The withheld model has 28 FALSE formulae in F39-F109 vs 15 for the deceptive model. The additional FALSE verdicts concentrate in Blocks 6-8 (intention-commitment and cross-link), where the `no_report` timing effects defeat trust guarantees that hold cleanly in the deceptive model.
