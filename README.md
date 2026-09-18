# Trust in Multi-Agent Supply Chains

Formal verification of trust properties in a three-tier supply chain using ISPL and MCMAS.

## Overview

This repository contains the ISPL models developed for a master's thesis examining how communication behaviour — truthful, deceptive, and withheld — affects trust in a multi-agent supply chain. The supply chain has three agents (Retailer, Distributor, Manufacturer) that exchange inventory reports upstream and goods downstream. Trust is formally verified using temporal, epistemic, and strategic (ATLK) logic via the [MCMAS](https://vas.doc.ic.ac.uk/software/mcmas/) model checker.

The models address three research questions:

1. How can actual trust, understood in terms of ability, knowledge, and intention, be formalised in a tiered supply-chain multi-agent system?
2. Under what conditions can one supply-chain agent justifiably trust another when communicated information may be truthful, withheld, or deceptive?
3. How does including intention in the model affect both the meaning and the tractability of trust verification in the supply-chain setting?

Trust is formalised in two ways, following the ability–knowledge–intention framework from Akintunde et al. (2024):

- **Report-time trust (justified trust):** the received report matches the sender's actual inventory at the moment of reporting. This captures whether the communication was accurate when sent.
- **Current-accuracy trust:** the received report matches the sender's current inventory at the time of observation. This captures whether the information is still accurate after time has passed — and is expected to fail even under truthful communication, because inventory changes between reports (information lag).

## Models

All models are in the `models/` directory. Each is a self-contained ISPL file that can be run independently with MCMAS.

| Model | Description |
|-------|-------------|
| `Truthful_trust_model.ispl` | **Baseline.** All agents report truthfully. No deception or withholding actions exist. This is the control against which the other models are compared. 38 formulae. |
| `Deceptive_trust_model.ispl` | **Deceptive (epistemic).** Both the retailer and distributor can independently choose to under-report inventory by one band at each communication step. Each agent also has a free intention variable (honest/deceptive) independent of its actual reporting behaviour. The lie changes the information channel but not physical goods flow. 109 formulae. |
| `Withheld_trust_model.ispl` | **Withheld (epistemic).** Both agents can choose to withhold their report entirely (sending `no_report` instead of an inventory band). The receiver always knows when a report is withheld — unlike deception, withholding is syntactically detectable. 109 formulae. |
| `Deceptive_trust_operational_model.ispl` | **Deceptive (operational).** Same as the epistemic deceptive model, but the distributor's ordering logic can also act on the received (potentially false) signal. The lie now moves physical goods, not just information. 109 formulae. |
| `Withheld_trust_operational_model.ispl` | **Withheld (operational).** Same as the epistemic withheld model, but the distributor can order based on the received signal. When the retailer withholds (`no_report`), the distributor falls back to nondeterministic ordering. 109 formulae. |

### Model structure

Each model uses a two-phase cycle:
- **Comm phase:** agents report their inventory and place orders.
- **Deliver phase:** goods ship downstream, inventory updates, demand transitions nondeterministically.

Inventory is abstracted into four bands (`inv0`–`inv3`). Demand consumes 1/2/3 units for low/medium/high. Orders and shipments are `none`/`small`/`large`. All inventory dynamics follow convention A (pooled): `new_inv = clamp(current + delivery − outflow, 0, 3)`.

### Key concepts

- **Report-time trust (justified trust):** the received report matches the sender's actual inventory at the moment of reporting. This is the primary trust measure — it captures whether the sender was honest when they communicated.
- **Current-accuracy trust:** the received report matches the sender's *current* inventory. This is expected to fail even under truthful communication, because inventory changes between report cycles (information lag). The separation between these two trust notions is central to the thesis — it distinguishes trust failures caused by deception from those caused by the passage of time.
- **Intention vs behaviour:** in the deceptive and withheld models, each agent's intention (honest/deceptive) is independent of its actual communication behaviour. An honest-intending agent can lie; a deceptive-intending agent can tell the truth. This decoupling is the mechanism that tests whether trust tracks intention or behaviour.

## Running the models

### Clone the repository

```bash
git clone https://github.com/lbaksi/Trust-in-Multi-Agent-Supply-Chains.git
cd Trust-in-Multi-Agent-Supply-Chains
```

### Requirements

- **MCMAS v1.3.0** — available from [https://vas.doc.ic.ac.uk/software/mcmas/](https://vas.doc.ic.ac.uk/software/mcmas/)
- macOS or Linux (MCMAS is a compiled binary)
- No other dependencies — each `.ispl` file is self-contained

### Command

From the cloned repository directory, run MCMAS with the path to the model file:

```bash
/path/to/mcmas -v 2 -u -k "models/Truthful_trust_model.ispl"
```

Replace `/path/to/mcmas` with the actual location of the MCMAS binary on your system. For example, if you downloaded MCMAS to your Downloads folder on macOS:

```bash
~/Downloads/mcmas-1.3.0/mcmas -v 2 -u -k "models/Truthful_trust_model.ispl"
```

Replace the model filename with any of the five models.

Flags:
- `-v 2` — verbosity level 2 (prints each formula verdict)
- `-u` — print BDD statistics
- `-k` — enable epistemic model checking (required for `K` operator formulae)

Keep flags identical across models for like-for-like comparison.

### Expected output

MCMAS will parse the model, build the state space, and check each formula. The output reports whether each formula is `TRUE` or `FALSE` in the model, followed by summary statistics (reachable states, BDD variables, depth).

Typical run times are under 2 seconds for the truthful model and under 10 seconds for the larger deceptive/withheld models on a standard laptop.

## Formulae overview

The truthful baseline checks 38 properties across reachability, truthfulness, signal propagation, report-time trust, current-accuracy trust, strategic ability (ATL), epistemic knowledge, and shortage dynamics.

The deceptive and withheld models extend to 109 formulae, adding blocks for:
- Per-step choice (can agents switch modes?)
- Cross-link interaction (does a lie on one link break trust on the other?)
- Deep epistemic analysis (lie cascade, joint honesty, joint deception)
- Intention-commitment (does honest intention guarantee trust?)
- Cross-link intention (does joint honest intention guarantee joint trust?)

Formula numbers are consistent across models — F1–F38 in every model correspond to the same properties, allowing direct verdict comparison.

## References

- Akintunde, M. E., Lomuscio, A., Maganti, L., & Pirovano, E. (2024). Verification of multi-agent systems with knowledge and abilities. *Artificial Intelligence*, 329.
- Alur, R., Henzinger, T. A., & Kupferman, O. (2002). Alternating-time temporal logic. *Journal of the ACM*, 49(5), 672–713.
- Lomuscio, A., Qu, H., & Raimondi, F. (2017). MCMAS: An open-source model checker for the verification of multi-agent systems. *International Journal on Software Tools for Technology Transfer*, 19(1), 9–30.

## Licence

This work is part of an MSc thesis. Please contact the author before reusing or redistributing the models.
