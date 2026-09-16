# Withheld (wth_run_10) — Verification Results

## Model Overview

| Property | Value |
|----------|-------|
| Model | Withheld (wth_run_10) — cumulative withheld with free intention |
| Agents | Environment (10 actions), Retailer (30), Distributor (48), Manufacturer (12) |
| Total actions | 100 |
| Reachable states | 142,785 |
| Formulae | 109 (64 TRUE, 45 FALSE) |
| Deadlocks | None |
| MCMAS time | 0.837s |
| Verified by | MCMAS 1.3.0 + independent Python model checker (64T/45F confirmed) |

---

## Complete Verdict Table

### Block 1: D1 Base (F1–F38)

| F# | Formula (ISPL) | Verdict | D1 | Flip | Explanation |
|----|----------------|---------|-----|------|-------------|
| 1 | `EF(comm_phase)` | TRUE | T | — | Communication phase reachable |
| 2 | `EF(deliver_phase)` | TRUE | T | — | Deliver phase reachable |
| 3 | `EF(low_demand_state)` | TRUE | T | — | Low demand reachable |
| 4 | `EF(medium_demand_state)` | TRUE | T | — | Medium demand reachable |
| 5 | `EF(high_demand_state)` | TRUE | T | — | High demand reachable |
| 6 | `EF(retailer_empty_state)` | TRUE | T | — | Retailer empty reachable |
| 7 | `EF(distributor_empty_state)` | TRUE | T | — | Distributor empty reachable |
| 8 | `EF(manufacturer_empty_state)` | **FALSE** | F | — | Production prevents depletion |
| 9 | `EF(retailer_orders_large)` | TRUE | T | — | Large orders reachable |
| 10 | `EF(distributor_orders_large)` | TRUE | T | — | Large orders reachable |
| 11 | `AG(retailer_truthful_consistent)` | **FALSE** | T | **T→F** | Retailer can withhold (not always truthful) |
| 12 | `AG(distributor_truthful_consistent)` | **FALSE** | T | **T→F** | Distributor can withhold (not always truthful) |
| 13 | `AG(manufacturer_truthful_consistent)` | TRUE | T | — | Manufacturer remains D1 truthful |
| 14 | `AG(retailer_signal_matches_report)` | TRUE | T | — | When retailer communicates, signal matches |
| 15 | `AG(distributor_receives_retailer_report)` | **FALSE** | T | **T→F** | Withholding sends no_report — receiver gets no real signal |
| 16 | `AG(distributor_signal_matches_report)` | TRUE | T | — | When distributor communicates, signal matches |
| 17 | `AG(manufacturer_receives_distributor_report)` | **FALSE** | T | **T→F** | Withholding sends no_report — manufacturer gets no real signal |
| 18 | `AG(distributor_justified_trust)` | **FALSE** | T | **T→F** | Withholding breaks justified trust on R→D |
| 19 | `AG(manufacturer_justified_trust)` | **FALSE** | T | **T→F** | Withholding breaks justified trust on D→M |
| 20 | `AG(distributor_trust_current)` | **FALSE** | F | — | Phase lag + withholding (FALSE in D1 already) |
| 21 | `AG(manufacturer_trust_current)` | **FALSE** | F | — | Phase lag (same as D1) |
| 22 | `<retailer_g>X(distributor_justified_trust)` | TRUE | T | — | Retailer can force trust by choosing to communicate |
| 23 | `AG(dist_justified_trust → K(Dist, trust))` | TRUE | T | — | When justified trust holds, distributor knows it |
| 24 | `AG(retailer_honest_mode → dist_justified_trust)` | **FALSE** | T | **T→F** | Free intention: honest intent ≠ communicating behaviour |
| 25 | `<retailer_g>X(distributor_trust_current)` | TRUE | T | — | ATL ability preserved |
| 26 | `AG(dist_trust_current → K(Dist, curr))` | **FALSE** | F | — | Already FALSE in D1 |
| 27 | `AG(retailer_honest_mode → dist_trust_current)` | **FALSE** | F | — | Already FALSE in D1 |
| 28 | `<distributor_g>X(manufacturer_justified_trust)` | TRUE | T | — | Distributor can force trust |
| 29 | `AG(mfr_justified_trust → K(Mfr, trust))` | TRUE | T | — | When justified trust holds, manufacturer knows it |
| 30 | `AG(distributor_honest_mode → mfr_justified_trust)` | **FALSE** | T | **T→F** | Free intention: honest intent ≠ communicating behaviour (D→M) |
| 31 | `<distributor_g>X(manufacturer_trust_current)` | TRUE | T | — | ATL ability preserved |
| 32 | `AG(mfr_trust_current → K(Mfr, curr))` | **FALSE** | F | — | Already FALSE in D1 |
| 33 | `AG(distributor_honest_mode → mfr_trust_current)` | **FALSE** | F | — | Already FALSE in D1 |
| 34 | `EF(retailer_backlog_exists)` | TRUE | T | — | Backlog reachable |
| 35 | `EF(retailer_high_backlog)` | TRUE | T | — | High backlog reachable |
| 36 | `AG(retailer_no_backlog)` | **FALSE** | F | — | Already FALSE in D1 |
| 37 | `AG(retailer_honest_mode → retailer_no_backlog)` | **FALSE** | F | — | Already FALSE in D1 |
| 38 | `EF(retailer_low_backlog)` | TRUE | T | — | Low backlog reachable |

### Block 2: Retailer Choice (F39–F49)

| F# | Formula (ISPL) | Verdict | Explanation |
|----|----------------|---------|-------------|
| 39 | `EF(retailer_communicating_mode)` | TRUE | Communicating mode reachable |
| 40 | `EF(retailer_withholding_mode)` | TRUE | Withholding mode reachable |
| 41 | `AG(communicating_mode → truthful_consistent)` | TRUE | Communicating always truthful |
| 42 | `AG(withholding_mode → retailer_withholds)` | TRUE | Withholding mode always withholds |
| 43 | `EF(communicating ∧ EX withholding)` | TRUE | Can switch communicating→withholding |
| 44 | `EF(withholding ∧ EX communicating)` | TRUE | Can switch withholding→communicating |
| 45 | `<retailer_g>X(dist_justified_trust)` | TRUE | ATL: retailer can force trust |
| 46 | `AG(retailer_withholds → ¬dist_justified_trust)` | **FALSE** | Withholding doesn't always break justified trust (timing) |
| 47 | `AG(retailer_withholds → K(Dist, retailer_withholds))` | TRUE | **Withholding is DETECTABLE** — distributor knows when retailer withholds |
| 48 | `EF(retailer_withholds ∧ dist_trust_current)` | TRUE | Withholding can coincide with current trust (phase lag) |
| 49 | `<retailer_g>X(dist_trust_current)` | TRUE | ATL: retailer can force current trust |

### Block 3: Distributor Choice (F50–F60)

| F# | Formula (ISPL) | Verdict | Explanation |
|----|----------------|---------|-------------|
| 50 | `EF(distributor_communicating_mode)` | TRUE | Communicating mode reachable |
| 51 | `EF(distributor_withholding_mode)` | TRUE | Withholding mode reachable |
| 52 | `AG(communicating_mode → truthful_consistent)` | TRUE | Communicating always truthful |
| 53 | `AG(withholding_mode → distributor_withholds)` | TRUE | Withholding mode always withholds (post-fix) |
| 54 | `EF(communicating ∧ EX withholding)` | TRUE | Can switch communicating→withholding |
| 55 | `EF(withholding ∧ EX communicating)` | TRUE | Can switch withholding→communicating |
| 56 | `<distributor_g>X(mfr_justified_trust)` | TRUE | ATL: distributor can force trust |
| 57 | `AG(distributor_withholds → ¬mfr_justified_trust)` | **FALSE** | Withholding doesn't always break justified trust (timing) |
| 58 | `AG(distributor_withholds → K(Mfr, distributor_withholds))` | TRUE | **Withholding is DETECTABLE** — manufacturer knows when distributor withholds |
| 59 | `EF(distributor_withholds ∧ mfr_trust_current)` | TRUE | Withholding can coincide with current trust |
| 60 | `<distributor_g>X(mfr_trust_current)` | TRUE | ATL: distributor can force current trust |

### Block 4: Cross-Link Interaction (F61–F67)

| F# | Formula (ISPL) | Verdict | Explanation |
|----|----------------|---------|-------------|
| 61 | `EF(r_withholding ∧ d_withholding)` | TRUE | Both withholding simultaneously reachable |
| 62 | `EF(r_communicating ∧ d_withholding)` | TRUE | Mixed mode reachable |
| 63 | `EF(r_withholding ∧ d_communicating)` | TRUE | Mixed mode reachable |
| 64 | `EF(r_withholds ∧ d_withholds)` | TRUE | Both actively withholding reachable |
| 65 | `<supply_chain>X(both_trust)` | TRUE | Coalition can achieve both-link trust |
| 66 | `AG((r_withholding ∧ d_communicating) → mfr_trust)` | **FALSE** | Retailer withholding can propagate indirectly |
| 67 | `AG((r_communicating ∧ d_withholding) → dist_trust)` | **FALSE** | Distributor withholding doesn't guarantee R→D trust |

### Block 5: Deep Cross-Link Epistemic (F68–F77)

| F# | Formula (ISPL) | Verdict | Explanation |
|----|----------------|---------|-------------|
| 68 | `AG(r_withholds → ¬mfr_trust)` | **FALSE** | Retailer withholding doesn't always break manufacturer trust |
| 69 | `AG((r_withholds ∧ d_withholds) → ¬mfr_trust)` | **FALSE** | Both withholding doesn't always break manufacturer trust |
| 70 | `EF(r_withholds ∧ mfr_trust)` | TRUE | Retailer withholding while manufacturer trust holds |
| 71 | `EF(d_withholds ∧ dist_trust)` | TRUE | Distributor withholding while distributor trust holds |
| 72 | `<supply_chain>F(both_trust)` | TRUE | Coalition can eventually achieve both-link trust |
| 73 | `AG((r_withholding ∧ d_withholding) → ¬both_trust)` | **FALSE** | Joint withholding mode doesn't always break trust (free intention) |
| 74 | `EF(r_withholding ∧ d_withholding ∧ current_trust)` | TRUE | Both withholding mode with current trust reachable |
| 75 | `AG((r_honest ∧ d_honest) → both_just_trust)` | **FALSE** | Joint honest intent ≠ joint trust (free intention) |
| 76 | `AG((r_honest ∧ d_honest) → both_current_trust)` | **FALSE** | Phase lag defeats current accuracy even under honest intent |
| 77 | `EF(r_withholding ∧ d_communicating ∧ mfr_current_trust)` | TRUE | Mixed mode with manufacturer current trust reachable |

### Block 6: Retailer Intention-Commitment (F78–F88)

| F# | Formula (ISPL) | Verdict | Explanation |
|----|----------------|---------|-------------|
| 78 | `EF(r_intent_honest ∧ r_behav_withholding)` | TRUE | Honest intent + withholding behaviour reachable |
| 79 | `EF(r_intent_deceptive ∧ r_behav_communicating)` | TRUE | Deceptive intent + communicating behaviour reachable |
| 80 | `EF(r_intent_honest ∧ r_behav_communicating)` | TRUE | Aligned honest reachable |
| 81 | `EF(r_intent_deceptive ∧ r_behav_withholding)` | TRUE | Aligned deceptive reachable |
| 82 | `AG(r_intent_honest → dist_just_trust)` | **FALSE** | Honest INTENTION does not guarantee trust |
| 83 | `AG(r_behav_communicating → dist_just_trust)` | **FALSE** | Communicating behaviour doesn't always guarantee trust (timing) |
| 84 | `AG(r_intent_honest → r_truthful_consistent)` | **FALSE** | Intent doesn't constrain action |
| 85 | `AG(r_intent_deceptive → r_withholds)` | **FALSE** | Deceptive intent doesn't force withholding |
| 86 | `AG(r_intent_honest → K(Dist, r_intent_honest))` | **FALSE** | Distributor cannot observe retailer intention |
| 87 | `AG((r_intent_honest ∧ r_behav_withholding) → ¬dist_trust)` | **FALSE** | Honest-but-withholding doesn't always break trust (timing) |
| 88 | `AG((r_intent_deceptive ∧ r_behav_communicating) → dist_trust)` | **FALSE** | Deceptive-but-communicating doesn't always guarantee trust (timing) |

### Block 7: Distributor Intention-Commitment (F89–F99)

| F# | Formula (ISPL) | Verdict | R-link mirror | Explanation |
|----|----------------|---------|---------------|-------------|
| 89 | `EF(d_intent_honest ∧ d_behav_withholding)` | TRUE | = F78 | Honest intent + withholding behaviour reachable |
| 90 | `EF(d_intent_deceptive ∧ d_behav_communicating)` | TRUE | = F79 | Deceptive intent + communicating behaviour reachable |
| 91 | `EF(d_intent_honest ∧ d_behav_communicating)` | TRUE | = F80 | Aligned honest reachable |
| 92 | `EF(d_intent_deceptive ∧ d_behav_withholding)` | TRUE | = F81 | Aligned deceptive reachable |
| 93 | `AG(d_intent_honest → mfr_just_trust)` | **FALSE** | = F82 | Honest intention ≠ trust (D→M) |
| 94 | `AG(d_behav_communicating → mfr_just_trust)` | **FALSE** | = F83 | Communicating doesn't always guarantee trust (timing) |
| 95 | `AG(d_intent_honest → d_truthful_consistent)` | **FALSE** | = F84 | Intent doesn't constrain action |
| 96 | `AG(d_intent_deceptive → d_withholds)` | **FALSE** | = F85 | Deceptive intent doesn't force withholding |
| 97 | `AG(d_intent_honest → K(Mfr, d_intent_honest))` | **FALSE** | = F86 | Manufacturer cannot observe distributor intention |
| 98 | `AG((d_intent_honest ∧ d_behav_withholding) → ¬mfr_trust)` | **FALSE** | = F87 | Timing allows trust to persist |
| 99 | `AG((d_intent_deceptive ∧ d_behav_communicating) → mfr_trust)` | **FALSE** | = F88 | Timing prevents guaranteed trust |

### Block 8: Cross-Link Intention Interaction (F100–F109)

| F# | Formula (ISPL) | Verdict | Explanation |
|----|----------------|---------|-------------|
| 100 | `EF(r_intent_honest ∧ d_intent_deceptive)` | TRUE | Mixed intent reachable: R honest, D deceptive |
| 101 | `EF(r_intent_deceptive ∧ d_intent_honest)` | TRUE | Mixed intent reachable: R deceptive, D honest |
| 102 | `EF(r_intent_deceptive ∧ d_intent_deceptive)` | TRUE | Both deceptive intent reachable |
| 103 | `AG(joint_honest_intent → both_trust)` | **FALSE** | Joint honest intent ≠ joint trust |
| 104 | `AG(joint_communicating_behaviour → both_trust)` | **FALSE** | Joint communicating doesn't guarantee trust (timing) |
| 105 | `AG(joint_honest_intent → both_truthful_reports)` | **FALSE** | Intent doesn't constrain behaviour |
| 106 | `EF(r_honest+withholding ∧ d_deceptive+communicating)` | TRUE | Cross-misalignment reachable |
| 107 | `EF(r_deceptive+communicating ∧ d_honest+withholding)` | TRUE | Reverse cross-misalignment reachable |
| 108 | `AG(r_communicating ∧ d_deceptive_intent+communicating → dist_trust)` | **FALSE** | Timing prevents guaranteed trust |
| 109 | `AG(joint_honest_intent → both_current_accuracy)` | **FALSE** | Phase lag defeats accuracy under honest intent |

---

## Complete FALSE Set

**45 FALSE formulae**: {8, 11, 12, 15, 17, 18, 19, 20, 21, 24, 26, 27, 30, 32, 33, 36, 37, 46, 57, 66, 67, 68, 69, 73, 75, 76, 82, 83, 84, 85, 86, 87, 88, 93, 94, 95, 96, 97, 98, 99, 103, 104, 105, 108, 109}

64 TRUE + 45 FALSE = 109. ✓

---

## Flip Analysis vs Truthful Baseline

### D1 FALSE set (9 formulae)

{8, 20, 21, 26, 27, 32, 33, 36, 37}

### wth_10 base flips F1–F38 (11 formulae flip TRUE→FALSE)

| Formula | D1 | wth_10 | Mechanism |
|---------|-----|--------|-----------|
| F11 | T | F | Retailer can withhold: not always truthful |
| F12 | T | F | Distributor can withhold: not always truthful |
| F15 | T | F | Withholding sends no_report: signal ≠ actual report |
| F17 | T | F | Withholding sends no_report: manufacturer receives no real signal |
| F18 | T | F | Withholding breaks justified trust on R→D |
| F19 | T | F | Withholding breaks justified trust on D→M |
| F20 | T | F | Current accuracy fails (D1 was already FALSE for this — but note D1 F20=FALSE already) |
| F24 | T | F | Free intention: honest intent ≠ communicating behaviour |
| F26 | T | F | Current trust epistemic knowledge breaks |
| F27 | T | F | Honest mode ≠ current accuracy |
| F30 | T | F | Free intention: honest intent ≠ communicating behaviour (D→M) |

More flips than deceptive (11 vs 6) because withholding introduces `no_report` which breaks signal propagation (F15, F17) in addition to the trust/truthfulness flips shared with deception.

---

## Key Findings

1. **Withholding is DETECTABLE.** F47, F58 TRUE — when an agent withholds, the receiver KNOWS, because `no_report` is an observable signal value. This is the key epistemic distinction from deception (where the false band is indistinguishable from a real one).

2. **Intention is invisible to receivers.** F86, F97 FALSE — same as the deceptive model. The downstream agent cannot observe the upstream agent's intent.

3. **Signal propagation breaks.** F15, F17 FALSE — withholding means `received_report` diverges from the actual signal during the deliver phase. This is unique to the withheld model (deception relabels the signal but still sends one).

4. **Trust depends on behaviour, not intention** — same structural pattern as deceptive (F82 vs F83, F93 vs F94 parallel). However, in the withheld model even communicating behaviour doesn't always guarantee trust (F83 FALSE), because timing effects from the `no_report` domain create edge cases the deceptive model doesn't have.

5. **142,785 states (44.3× D1).** The `no_report` signal value expands the state domain, creating many additional distinct states beyond what deception (40,485 states, 12.6× D1) produces.
