# Deceptive (dec_run_10) — Verification Results

## Model Overview

| Property | Value |
|----------|-------|
| Model | Deceptive (dec_run_10) — cumulative deceptive with free intention |
| Agents | Environment (10 actions), Retailer (24), Distributor (48), Manufacturer (12) |
| Total actions | 94 |
| Reachable states | 40,485 |
| Formulae | 109 (77 TRUE, 32 FALSE) |
| Deadlocks | None |
| BDD variables | 109 (depth 28) |
| MCMAS time | 1.56s |
| Verified by | MCMAS 1.3.0 + independent Python model checker (109/109 match) |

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
| 11 | `AG(retailer_truthful_consistent)` | **FALSE** | T | **T→F** | Retailer can now lie (choice mechanism) |
| 12 | `AG(distributor_truthful_consistent)` | **FALSE** | T | **T→F** | Distributor can now lie (choice mechanism) |
| 13 | `AG(manufacturer_truthful_consistent)` | TRUE | T | — | Manufacturer remains D1 truthful |
| 14 | `AG(retailer_signal_matches_report)` | TRUE | T | — | Signal encoding faithful |
| 15 | `AG(distributor_receives_retailer_report)` | TRUE | T | — | Signal propagation intact (deception relabels, doesn't suppress) |
| 16 | `AG(distributor_signal_matches_report)` | TRUE | T | — | Signal encoding faithful |
| 17 | `AG(manufacturer_receives_distributor_report)` | TRUE | T | — | Signal propagation intact |
| 18 | `AG(distributor_justified_trust)` | **FALSE** | T | **T→F** | Retailer lying breaks trust on R→D |
| 19 | `AG(manufacturer_justified_trust)` | **FALSE** | T | **T→F** | Distributor lying breaks trust on D→M |
| 20 | `AG(distributor_trust_current)` | **FALSE** | F | — | Phase lag (same as D1) |
| 21 | `AG(manufacturer_trust_current)` | **FALSE** | F | — | Phase lag (same as D1) |
| 22 | `<retailer_g>X(distributor_justified_trust)` | TRUE | T | — | Retailer can still force trust |
| 23 | `AG(dist_justified_trust → K(Dist, trust))` | **FALSE** | F | — | Already FALSE in D1 |
| 24 | `AG(retailer_honest_mode → dist_justified_trust)` | **FALSE** | T | **T→F** | Free intention: honest intent ≠ truthful behaviour (R→D) |
| 25 | `<retailer_g>X(distributor_trust_current)` | TRUE | T | — | ATL ability preserved |
| 26 | `AG(dist_trust_current → K(Dist, curr))` | **FALSE** | F | — | Already FALSE in D1 |
| 27 | `AG(retailer_honest_mode → dist_trust_current)` | **FALSE** | F | — | Already FALSE in D1 |
| 28 | `<distributor_g>X(manufacturer_justified_trust)` | TRUE | T | — | Distributor can force trust |
| 29 | `AG(mfr_justified_trust → K(Mfr, trust))` | **FALSE** | F | — | Already FALSE in D1 |
| 30 | `AG(distributor_honest_mode → mfr_justified_trust)` | **FALSE** | T | **T→F** | Free intention: honest intent ≠ truthful behaviour (D→M) |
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
| 39 | `EF(retailer_truthful_mode)` | TRUE | Truthful mode reachable |
| 40 | `EF(retailer_deceptive_mode)` | TRUE | Deceptive mode reachable |
| 41 | `AG(truthful_mode → truthful_consistent)` | TRUE | Truthful mode guarantees truthful reporting |
| 42 | `AG((deceptive_mode ∧ can_underreport) → underreports)` | TRUE | Deceptive mode under-reports when possible |
| 43 | `EF(truthful ∧ EX deceptive)` | TRUE | Can switch truthful→deceptive |
| 44 | `EF(deceptive ∧ EX truthful)` | TRUE | Can switch deceptive→truthful |
| 45 | `<retailer_g>X(dist_justified_trust)` | TRUE | ATL: retailer can force trust |
| 46 | `AG(underreports → ¬dist_justified_trust)` | TRUE | Under-reporting always breaks trust |
| 47 | `AG(underreports → dist_receives_false_report)` | TRUE | Under-reporting delivers false signal |
| 48 | `EF(underreports ∧ dist_trust_current)` | **FALSE** | Under-reporting never achieves current trust |
| 49 | `<retailer_g>X(dist_trust_current)` | TRUE | ATL: retailer can force current trust |

### Block 3: Distributor Choice (F50–F60)

| F# | Formula (ISPL) | Verdict | Explanation |
|----|----------------|---------|-------------|
| 50 | `EF(distributor_truthful_mode)` | TRUE | Truthful mode reachable |
| 51 | `EF(distributor_deceptive_mode)` | TRUE | Deceptive mode reachable |
| 52 | `AG(truthful_mode → truthful_consistent)` | TRUE | Truthful mode guarantees truthful reporting |
| 53 | `AG((deceptive_mode ∧ can_underreport) → underreports)` | TRUE | Deceptive mode under-reports when possible |
| 54 | `EF(truthful ∧ EX deceptive)` | TRUE | Can switch truthful→deceptive |
| 55 | `EF(deceptive ∧ EX truthful)` | TRUE | Can switch deceptive→truthful |
| 56 | `<distributor_g>X(mfr_justified_trust)` | TRUE | ATL: distributor can force trust |
| 57 | `AG(underreports → ¬mfr_justified_trust)` | TRUE | Under-reporting always breaks trust |
| 58 | `AG(underreports → mfr_receives_false_report)` | TRUE | Under-reporting delivers false signal |
| 59 | `EF(underreports ∧ mfr_trust_current)` | TRUE | Under-reporting can coincide with current trust (phase lag) |
| 60 | `<distributor_g>X(mfr_trust_current)` | TRUE | ATL: distributor can force current trust |

### Block 4: Cross-Link Interaction (F61–F67)

| F# | Formula (ISPL) | Verdict | Explanation |
|----|----------------|---------|-------------|
| 61 | `EF(r_deceptive ∧ d_deceptive)` | TRUE | Both deceptive simultaneously reachable |
| 62 | `EF(r_truthful ∧ d_deceptive)` | TRUE | Mixed mode reachable |
| 63 | `EF(r_deceptive ∧ d_truthful)` | TRUE | Mixed mode reachable |
| 64 | `EF(r_underreports ∧ d_underreports)` | TRUE | Both under-reporting simultaneously reachable |
| 65 | `<supply_chain>X(both_trust)` | TRUE | Coalition can achieve both-link trust |
| 66 | `AG((r_deceptive ∧ d_truthful) → mfr_trust)` | TRUE | Retailer lie contained — doesn't break D→M trust |
| 67 | `AG((r_truthful ∧ d_deceptive) → dist_trust)` | TRUE | Distributor lie contained — doesn't break R→D trust |

### Block 5: Deep Cross-Link Epistemic (F68–F77)

| F# | Formula (ISPL) | Verdict | Explanation |
|----|----------------|---------|-------------|
| 68 | `AG(r_underreports → ¬mfr_trust)` | **FALSE** | Retailer lie doesn't always propagate to manufacturer trust failure |
| 69 | `AG((r_underreports ∧ d_underreports) → ¬mfr_trust)` | TRUE | Both lying guarantees manufacturer trust fails |
| 70 | `EF(r_underreports ∧ mfr_trust)` | TRUE | Retailer lying while manufacturer trust holds (lie containment) |
| 71 | `EF(d_underreports ∧ dist_trust)` | TRUE | Distributor lying while distributor trust holds (phase lag) |
| 72 | `<supply_chain>F(both_trust)` | TRUE | Coalition can eventually achieve both-link trust |
| 73 | `AG((r_deceptive ∧ d_deceptive) → ¬both_trust)` | TRUE | Both deceptive mode always breaks joint trust |
| 74 | `EF(r_deceptive ∧ d_deceptive ∧ current_trust)` | TRUE | Both deceptive but current trust holds (phase lag) |
| 75 | `AG((r_honest ∧ d_honest) → both_just_trust)` | **FALSE** | Joint honest INTENTION ≠ joint trust under free intention |
| 76 | `AG((r_honest ∧ d_honest) → both_current_trust)` | **FALSE** | Phase lag defeats current accuracy even under honest intent |
| 77 | `EF(r_deceptive ∧ d_truthful ∧ mfr_current_trust)` | TRUE | Deceptive retailer + truthful distributor can coexist with mfr current trust |

### Block 6: Retailer Intention-Commitment (F78–F88)

| F# | Formula (ISPL) | Verdict | Explanation |
|----|----------------|---------|-------------|
| 78 | `EF(r_intent_honest ∧ r_behav_deceptive)` | TRUE | Honest intent + deceptive behaviour reachable |
| 79 | `EF(r_intent_deceptive ∧ r_behav_truthful)` | TRUE | Deceptive intent + truthful behaviour reachable |
| 80 | `EF(r_intent_honest ∧ r_behav_truthful)` | TRUE | Aligned honest reachable |
| 81 | `EF(r_intent_deceptive ∧ r_behav_deceptive)` | TRUE | Aligned deceptive reachable |
| 82 | `AG(r_intent_honest → dist_just_trust)` | **FALSE** | Honest INTENTION does not guarantee trust |
| 83 | `AG(r_behav_truthful → dist_just_trust)` | TRUE | Truthful BEHAVIOUR does guarantee trust |
| 84 | `AG(r_intent_honest → r_truthful_consistent)` | **FALSE** | Intent doesn't constrain action |
| 85 | `AG(r_intent_deceptive → r_underreports)` | **FALSE** | Deceptive intent doesn't force under-reporting |
| 86 | `AG(r_intent_honest → K(Dist, r_intent_honest))` | **FALSE** | Distributor cannot observe retailer intention |
| 87 | `AG((r_intent_honest ∧ r_behav_deceptive) → ¬trust)` | TRUE | Honest-but-lying always breaks trust |
| 88 | `AG((r_intent_deceptive ∧ r_behav_truthful) → trust)` | TRUE | Deceptive-but-truthful still earns trust |

### Block 7: Distributor Intention-Commitment (F89–F99)

| F# | Formula (ISPL) | Verdict | R-link mirror | Explanation |
|----|----------------|---------|---------------|-------------|
| 89 | `EF(d_intent_honest ∧ d_behav_deceptive)` | TRUE | = F78 | Honest intent + deceptive behaviour reachable |
| 90 | `EF(d_intent_deceptive ∧ d_behav_truthful)` | TRUE | = F79 | Deceptive intent + truthful behaviour reachable |
| 91 | `EF(d_intent_honest ∧ d_behav_truthful)` | TRUE | = F80 | Aligned honest reachable |
| 92 | `EF(d_intent_deceptive ∧ d_behav_deceptive)` | TRUE | = F81 | Aligned deceptive reachable |
| 93 | `AG(d_intent_honest → mfr_just_trust)` | **FALSE** | = F82 | Honest intention ≠ trust (D→M link) |
| 94 | `AG(d_behav_truthful → mfr_just_trust)` | TRUE | = F83 | Truthful behaviour = trust (D→M link) |
| 95 | `AG(d_intent_honest → d_truthful_consistent)` | **FALSE** | = F84 | Intent doesn't constrain action |
| 96 | `AG(d_intent_deceptive → d_underreports)` | **FALSE** | = F85 | Deceptive intent doesn't force under-reporting |
| 97 | `AG(d_intent_honest → K(Mfr, d_intent_honest))` | **FALSE** | = F86 | Manufacturer cannot observe distributor intention |
| 98 | `AG((d_intent_honest ∧ d_behav_deceptive) → ¬trust)` | TRUE | = F87 | Honest-but-lying breaks trust |
| 99 | `AG((d_intent_deceptive ∧ d_behav_truthful) → trust)` | TRUE | = F88 | Deceptive-but-truthful earns trust |

### Block 8: Cross-Link Intention Interaction (F100–F109)

| F# | Formula (ISPL) | Verdict | Explanation |
|----|----------------|---------|-------------|
| 100 | `EF(r_intent_honest ∧ d_intent_deceptive)` | TRUE | Mixed intent reachable: R honest, D deceptive |
| 101 | `EF(r_intent_deceptive ∧ d_intent_honest)` | TRUE | Mixed intent reachable: R deceptive, D honest |
| 102 | `EF(r_intent_deceptive ∧ d_intent_deceptive)` | TRUE | Both deceptive intent reachable |
| 103 | `AG(joint_honest_intent → both_trust)` | **FALSE** | Joint honest INTENTION ≠ joint trust |
| 104 | `AG(joint_truthful_behaviour → both_trust)` | TRUE | Joint truthful BEHAVIOUR = joint trust |
| 105 | `AG(joint_honest_intent → both_truthful_reports)` | **FALSE** | Intention doesn't constrain reports |
| 106 | `EF(r_honest+lying ∧ d_deceptive+truthful)` | TRUE | Cross-misalignment reachable |
| 107 | `EF(r_deceptive+truthful ∧ d_honest+lying)` | TRUE | Reverse cross-misalignment reachable |
| 108 | `AG(r_truthful ∧ d_deceptive_intent+truthful_act → dist_trust)` | TRUE | Behaviour determines trust regardless of intent |
| 109 | `AG(joint_honest_intent → both_current_accuracy)` | **FALSE** | Phase lag defeats accuracy even under honest intent |

---

## Complete FALSE Set

**32 FALSE formulae**: {8, 11, 12, 18, 19, 20, 21, 23, 24, 26, 27, 29, 30, 32, 33, 36, 37, 48, 68, 75, 76, 82, 84, 85, 86, 93, 95, 96, 97, 103, 105, 109}

77 TRUE + 32 FALSE = 109. ✓

---

## Flip Analysis vs Truthful Baseline

### D1 FALSE set (9 formulae)

{8, 20, 21, 26, 27, 32, 33, 36, 37}

### dec_10 base flips F1–F38 (6 formulae flip TRUE→FALSE)

| Formula | D1 | dec_10 | Mechanism |
|---------|-----|--------|-----------|
| F11 | T | F | Retailer choice: not always truthful |
| F12 | T | F | Distributor choice: not always truthful |
| F18 | T | F | Retailer choice: lying breaks trust on R→D |
| F19 | T | F | Distributor choice: lying breaks trust on D→M |
| F24 | T | F | Free intention: honest intent ≠ truthful behaviour (R→D) |
| F30 | T | F | Free intention: honest intent ≠ truthful behaviour (D→M) |

- F11/F12: truthfulness breaks — agents can now lie
- F18/F19: trust breaks — lying breaks justified trust
- F24: honest intention ≠ trust — free intention means intent doesn't constrain behaviour
- F30: same as F24 for the distributor→manufacturer link

---

## Key Findings

1. **Trust depends on BEHAVIOUR, not INTENTION.** F82 FALSE (honest intent ≠ trust) vs F83 TRUE (truthful behaviour = trust). This generalises to both links (F93/F94) and cross-link (F103/F104).

2. **Intention is invisible to receivers.** F86, F97 FALSE — the downstream agent cannot observe the upstream agent's intention through the signal channel.

3. **All four intent × behaviour combinations are reachable** on both links: F78-F81 (retailer), F89-F92 (distributor) all TRUE. The model permits every combination of intent and action.

4. **Lies are contained within their link.** F66, F67 TRUE — deception on one link doesn't break trust on the other. The supply chain has modular trust boundaries.

5. **F75 flips TRUE→FALSE.** Joint honest intention no longer guarantees joint trust under free intention. In action-aligned models (dec_07), honest intention implied honest behaviour, so this held. With free intention, it fails.
