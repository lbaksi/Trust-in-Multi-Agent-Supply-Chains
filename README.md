# Trust in Multi-Agent Supply Chains

This MSc project uses ISPL and MCMAS to verify reporting properties in a three-tier supply chain. The Retailer and Distributor report stock upstream. Shipments travel downstream. The core models compare truthful reporting, underreporting and withholding using the same physical supply-chain rules. The properties distinguish accuracy when a report was sent, accuracy against current stock, what the receiver knows and what the sender can ensure.

## Download the project

Sign in to GitHub with an account that has access to this repository.

```bash
git clone https://github.com/lbaksi/Trust-in-Multi-Agent-Supply-Chains.git
cd Trust-in-Multi-Agent-Supply-Chains
```

The paths below are relative to the cloned repository. Run the commands from that folder.

## Run the core models

Install [MCMAS 1.3.0](https://sail.doc.ic.ac.uk/software/mcmas/) and set `MCMAS` to the executable on your computer.

```bash
MCMAS="/absolute/path/to/mcmas"

"$MCMAS" -v 2 -u -k models/M1_Truthful_core.ispl
"$MCMAS" -v 2 -u -k models/M2_Deceptive_core.ispl
"$MCMAS" -v 2 -u -k models/M3_Withheld_core.ispl
```

`-v 2` sets the verbosity, `-u` prints BDD statistics and `-k` checks for deadlock. Use the same options when comparing the models.

| Model | Reporting condition | Properties | Reachable states |
| --- | --- | ---: | ---: |
| M1 | Truthful | 21 | 1,505 |
| M2 | Deceptive | 27 | 16,818 |
| M3 | Withheld | 27 | 23,810 |

Appendix D of the report gives the commands for generating the CTL traces, ATL witnesses and counterexamples, vacuity probe results and complete exports. The [formula register](results/core/run_core_1/formula_mapping.csv) links the core property IDs to the numbered MCMAS verdicts.

## Reuse the saved MCMAS output

The repository includes the logs, formula traces and evidence tables. The complete state and transition exports are in `results/graph-exports.zip`. Extract it from the repository root to restore each `model.dot` and `model.info` alongside its run log.

```bash
unzip -n results/graph-exports.zip
```

The Python scripts use Python 3.10 or later. Excel output uses the bundled `openpyxl` and `et_xmlfile` packages. SVG output also needs [Graphviz](https://graphviz.org/download/) with `dot` available on your path.

For example, reproduce the M2 C09 map and evidence tables from the saved run.

```bash
python3 -B scripts/counterexample.py \
  --run results/core/run_core_1 --model M2 --formula C09 \
  --out results/core/rebuilt_maps/M2_C09
```

This command rebuilds all six core evidence workbooks.

```bash
python3 -B scripts/build_core_workbooks.py \
  results/core/run_core_1 results/core/rebuilt_tables
```

The [Python script guide](scripts/README.md) lists each script, its inputs and the shared files it uses.

## Repository folders

| Folder | Contents |
| --- | --- |
| `models/` | Core ISPL models for M1, M2 and M3 |
| `scripts/` | Python verification and evidence scripts, guide and notebook |
| `results/core/run_core_1/` | Core logs, traces, vacuity probes, formula register, maps and tables |
| `results/experiments/` | E1 to E6 models, logs and evidence |
| `z_Full_Models/` | Full ISPL models retained for reference |

## Saved experiment evidence

| Experiment | Saved results |
| --- | --- |
| E1 | [Controlled reporting](results/experiments/E1/run_e1_2) |
| E2 | [Private reporting goals](results/experiments/E2/run_e2_2) |
| E3 | [Intention ablation benchmarks](results/experiments/E3/run_e3_1) and [graph checks](results/experiments/E3/graphs) |
| E4 | [Public goal verdicts](results/experiments/E4/run_e4_1), [examples](results/experiments/E4/evidence) and [timing results](results/experiments/E4/benchmark) |
| E5 | [Constrained reporting and intention inference](results/experiments/E5/run_e5_2) |
| E6 | [Honest mistakes and lagged stock readings](results/experiments/E6/run_e6_2) |

The E5 audit reuses the two restricted graph exports restored to `results/experiments/E5/run_e5_1/`. The E6 physical check uses the restricted M2 export from that folder.

## Reuse

The project models and analysis are part of an MSc thesis. Contact the author before reusing or redistributing them. The bundled Python libraries include their own licences.

