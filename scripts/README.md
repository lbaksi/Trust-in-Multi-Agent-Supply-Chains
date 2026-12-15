# Python script guide

Start with the MCMAS commands in Appendix D. The audit and evidence scripts below use the saved runs. Choose the row for the result you want to check. The numbers give a reading order.

In the **Uses** column, a number refers to another script in the guide. **A**, **B** and **C** refer to the shared Python files listed below. Python loads these files automatically when you run the numbered script. For example, `counterexample.py` (04) uses **A** to read the MCMAS output and **B** to write the map and tables.

## Shared Python files

| Ref. | File | What the other scripts use |
| --- | --- | --- |
| A | [core_evidence.py](core_evidence.py) | Reads MCMAS logs, state descriptions and transitions. Matches trace states to the complete graph and prepares checked evidence rows. |
| B | [evidence_output.py](evidence_output.py) | Writes CSV and Excel tables and uses Graphviz `dot` to render SVG maps. It also uses A. |
| C | [experiment_utils.py](experiment_utils.py) | Handles shared ISPL edits, observation fields and CSV output for the experiments. It also uses A. |

## Core verification

| No. | Script | What it checks and where to look | Uses |
| --- | --- | --- | --- |
| 01 | [check_accounting.py](check_accounting.py) | Checks stock, dispatch, receipts and shortages against the ISPL rules. The extended audit also checks timing and reporting. Reads `graph/model.info` and `graph/model.dot` for one model. | |
| 02 | [check_physical_simulator.py](check_physical_simulator.py) | Simulates the supply chain from all 18 starts and checks the physical states and transitions against one model's complete export. Run it once per model to compare all three. | 01, for reading the state file |
| 03 | [check_c21.py](check_c21.py) | Matches each model's initial-state conditions to the saved graph and checks which of the 18 starts can reach Distributor `inv0`. Compares the per-start results with `ctl/run.txt`. | A |

## Core maps and tables

The saved inputs are under `results/core/run_core_1`. The formula mapping CSV links the report's core IDs to MCMAS formula numbers. The numbered trace files show selected states and actions. The complete graph files provide the full set of successors.

| No. | Script | What it produces and where to look | Uses |
| --- | --- | --- | --- |
| 04 | [counterexample.py](counterexample.py) | Builds an SVG, CSV tables and an Excel workbook for a false property. Reads the appropriate `ctl` or `atl-counterexample` verdict and trace, then matches states and actions to the complete graph. For C09 and C10, it checks all successors of the failing delivery. | A, B |
| 05 | [strategy.py](strategy.py) | Builds the map and tables for one C07 or C08 example. Uses the witness in `atl-strategy` and checks every outcome of the selected sender action in the complete graph. | A, B |
| 06 | [recovery.py](recovery.py) | Pairs C17 with C19 or C18 with C20. Uses the CTL failure loop, the ATL strategy verdict and the complete graph to show persistence and recovery and check the bound by phase. | A, B |
| 07 | [build_core_workbooks.py](build_core_workbooks.py) | Rebuilds the core appendix tables as CSV and Excel from the saved verdicts, traces and full exports. | A, B |

[Counterexample notebook](counterexample.ipynb) is a Jupyter version of step 04. It reads the same saved inputs and also uses A and B.

## Experiments

Each experiment's models and saved runs are in its folder under `results/experiments`. Several scripts build variants or launch MCMAS as well as analysing results. Use the relevant subcommand and its `--help` to check the inputs.

| No. | Script | Main use | Uses |
| --- | --- | --- | --- |
| 08 | [audit_controlled_reporting.py](audit_controlled_reporting.py) | **E1.** Checks the four report and ordering-policy cases from the combined export and writes the step-by-step outcomes and verdict comparison. | A, C |
| 09 | [goal_prototype.py](goal_prototype.py) | **E2.** Builds the private-goal variants from the E1 model and checks the six saved runs against the E1 export. | A, C and E1 files |
| 10 | [intention_ablation.py](intention_ablation.py) | **E3.** Builds and benchmarks the M2 and M3 variants with intention variables removed, with or without merging actions. Checks the shared verdicts and compares the exported graphs with the core graphs. | A, C |
| 11 | [public_goals.py](public_goals.py) | **E4.** Builds and checks the public-goal variants. Produces verdicts, examples and timing comparisons for goal knowledge, ability and reporting guarantees. | A, B, C |
| 12 | [intention_reporting.py](intention_reporting.py) | **E5.** Builds and checks the rule requiring honest senders to report accurately. Groups exported states by receiver observations and counts when the receiver knows the sender's intention. | A, B, C |
| 13 | [honest_mistake.py](honest_mistake.py) | **E6.** Uses the E5 M2 model to build current-reading and lagged-reading variants. Checks honest mistakes, compares observations and checks the physical graph against the E5 parent export. | A, B, C and E5 files |

## Example from the video

From the repository root, reproduce the M2 C09 map and tables using the saved MCMAS run. Extract the graph archive so the script can read the complete export. This command needs Python 3 and Graphviz `dot` on your path. It writes the evidence to a new temporary folder.

```bash
unzip -n results/graph-exports.zip
OUT="$(mktemp -d)"
python3 -B scripts/counterexample.py \
  --run results/core/run_core_1 --model M2 --formula C09 --out "$OUT"
```

The expected result is a false verdict, failing state 298, 48 joint transitions and three distinct destinations.
