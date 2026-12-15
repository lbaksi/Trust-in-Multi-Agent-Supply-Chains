#build and benchmark the E3 variants of M2 and M3 with intention variables removed, with or without merging actions.
#check that the 23 shared verdicts agree across variants, then record MCMAS state counts, runtime and BDD memory.
#compare the exported model.info states and model.dot transitions with the projected core graphs.

import argparse
import csv
from pathlib import Path
import re
from statistics import median
import subprocess

from core_evidence import MODEL_NAMES, fields, read_edges, read_states, verify
from experiment_utils import csv_table

MODELS = ("M2", "M3")
VARIANTS = ("full", "state_ablated", "state_and_action_ablated")
PROPERTIES = tuple(f"C{i:02d}" for i in range(1, 22)) + ("I03", "I04")
VERDICT = re.compile(r"Formula number\s+(\d+):\s*(.*?), is (TRUE|FALSE) in the model")
FORMULA_COMMENT = re.compile(r"\s*-- ([CI]\d{2}) \| original (F\d+)\n\s*([^;]+);")
ACTION = re.compile(r"\b([rd])_(?:hint|dint)_")
EQUALITY_CHAIN = re.compile(r"\b(?:(?:\w+\.)?Action = \w+ or )+(?:\w+\.)?Action = \w+")


def section(code, name):
    return re.search(rf"(?ms)^{name}\n(.*?)^end {name}\b", code)[1]


def replace_section(code, name, content):
    old = section(code, name)
    return code.replace(f"{name}\n{old}end {name}", f"{name}\n{content}end {name}", 1)



#remove the private intention state and the propositions that refer to it from the derived ISPL variant
def remove_state(code):
    state = re.sub(r"(?m)^    intention (?:=|:)[^;\n]*;\n", "", code)
    #remove the initial conditions and atomic propositions that referred to the deleted intention values
    conditions = section(state, "InitStates")
    conditions, count = re.subn(r"(?m)^  \( \w+\.intention = \w+ \)(?: and|;)\n", "", conditions)
    verify(count == 3, "Expected three intention values in the initial-state predicate")
    conditions, count = re.subn(r" and\n\s*\Z", ";\n", conditions)
    verify(count == 1, "Unexpected final condition in the initial-state predicate")
    state = replace_section(state, "InitStates", conditions)
    evaluation = section(state, "Evaluation")
    clauses = [line.strip() for line in evaluation.split(";") if line.strip()]
    kept = [clause for clause in clauses if ".intention" not in clause]
    verify(len(kept) == len(clauses) - 2, "Expected two intention propositions")
    state = replace_section(state, "Evaluation", "".join(f"  {clause};\n" for clause in kept))
    verify(not re.search(r"\bintention\b", state), "An intention state variable is still referenced")
    return state


#merge action names that differ only in the intention prefix and check for redundant rules
def merge_actions(state):
    #replace both intention prefixes with the same action name, keeping report and order details
    collapsed = ACTION.sub(r"\1_choice_", state)
    collapsed = re.sub(r"\{([^{}]*\b[rd]_choice_[^{}]+)\}", lambda match:
        "{" + ", ".join(dict.fromkeys(match[1].split(", "))) + "}", collapsed)
    collapsed = EQUALITY_CHAIN.sub(lambda match:
        " or ".join(dict.fromkeys(match[0].split(" or "))), collapsed)
    #merge rules that use different intention labels but have the same effects
    for agent in ("Environment", "Retailer", "Distributor", "Manufacturer"):
        block = re.search(rf"(?ms)^Agent {agent}\n.*?^end Agent\b", collapsed)[0]
        part = re.search(r"(?ms)^  Evolution:\n(.*?)^  end Evolution", block)[1]
        #remove duplicate evolution rows created when two actions were given the same name
        seen = set()
        lines = []
        for line in part.splitlines(keepends=True):
            rule = line.strip()
            if not rule or rule not in seen:
                lines.append(line)
            seen.add(rule)
        collapsed = collapsed.replace(block, block.replace(part, "".join(lines), 1), 1)
    verify(not ACTION.search(collapsed), "An intention-prefixed action remains")
    return collapsed


#build matching full, state-ablated and action-merged variants for both M2 and M3
def build(submission, output):
    core_run = submission / "results" / "core" / "run_core_1"
    workload = []
    for model in MODELS:
        core = submission / "models" / f"{model}_{MODEL_NAMES[model]}_core.ispl"
        text = core.read_text()
        props = FORMULA_COMMENT.findall(section(text, "Formulae"))
        #read the saved baseline/run.txt for each core model so the E3 workload retains the original verdicts
        baseline = VERDICT.findall((core_run / model / "baseline" / "run.txt").read_text())
        verify(len(props) == len(baseline) == 27, f"Wrong core formula count for {model}")
        formulas = []
        for (prop, full_id, formula), (position, expression, verdict) in zip(props, baseline, strict=True):
            if prop in PROPERTIES:
                number = len(formulas) + 1
                formulas.append((prop, formula.strip()))
                workload.append((model, number, prop, position, full_id, verdict, expression))
        verify(tuple(prop for prop, _ in formulas) == PROPERTIES, f"Incomplete workload for {model}")
        clean = re.sub(r"(?m)[ \t]*--[^\n]*", "", text)
        clean = re.sub(r"\n{3,}", "\n\n", clean).lstrip()
        #use the same 23 formulas and order in all three variants of each model
        body = "".join(f"  -- {prop}\n  {formula};\n" for prop, formula in formulas)
        full = replace_section(clean, "Formulae", body)
        #build the state-only variant first, then merge its action labels for the second ablation
        state = remove_state(full)
        collapsed = merge_actions(state)
        verify(all(section(model_text, "Formulae") == body for model_text in (full, state, collapsed)),
               f"Workload differs by variant for {model}")
        variants = output / "models" / model
        variants.mkdir(parents=True, exist_ok=False)
        headers = (
            "-- Corrected core model with the shared E3 formulae.\n",
            "-- Private intention variables removed. Both action labels are kept.\n",
            "-- Private intention variables removed. Paired action labels are merged.\n",
        )
        for name, code, header in zip(VARIANTS, (full, state, collapsed), headers, strict=True):
            (variants / f"{name}.ispl").write_text(header + code)
    csv_table(output / "formulae.csv",
              ("Model", "E3 formula number", "Core ID", "Core formula number",
               "Original full ID", "Core verdict", "MCMAS expression"), workload)


#write one MCMAS run.txt and request model.info and model.dot only for the graph audit
def run_mcmas(mcmas, model, folder, graph=False):
    folder.mkdir(parents=True, exist_ok=False)
    options = ("-exportmodel", "-p", f"{folder}/") if graph else ()
    log = folder / "run.txt"
    with log.open("w", encoding="utf-8") as stream:
        subprocess.run([str(mcmas), "-v", "2", "-u", "-k", *options, str(model)],
                       cwd=folder, stdout=stream, stderr=subprocess.STDOUT, check=True, timeout=120)
    return log.read_text()


#check the logged verdicts and extract reachable states, total runtime and BDD memory from run.txt
def check_run(log, workload, context):
    found = VERDICT.findall(log)
    result = [(row["E3 formula number"], row["MCMAS expression"], row["Core verdict"]) for row in workload]
    differences = [f"{row['Core ID']}: expected {want}, found {got}"
                   for row, want, got in zip(workload, result, found) if want != got]
    verify(found == result, f"{context}: {len(found)} logged formulae. " + "\n".join(differences))
    verify("There is no deadlock state" in log, f"No deadlock-free result in {context}")
    patterns = (r"number of reachable states\s*=\s*(\d+)", r"execution time\s*=\s*([\d.]+)",
                r"BDD memory in use\s*=\s*(\d+)")
    numbers = [re.search(pattern, log) for pattern in patterns]
    verify(all(numbers), f"Missing MCMAS statistics in {context}")
    states, seconds, bdd = (match[1] for match in numbers)
    return int(states), float(seconds), int(bdd)


#read the common formula register and run the variants in a different order each round
def benchmark(experiment, run, mcmas, rounds):
    with (experiment / "formulae.csv").open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    #use the matching property and expected verdict list for each model in every timing round
    workloads = {model: [row for row in rows if row["Model"] == model] for model in MODELS}
    verify(all(tuple(row["Core ID"] for row in workload) == PROPERTIES for workload in workloads.values()),
           "E3 formula mapping differs from the benchmark workload")
    run.mkdir(parents=True, exist_ok=False)
    observations = []
    for round_number in range(1, rounds + 1):
        offset = (round_number - 1) % len(VARIANTS)
        sequence = VARIANTS[offset:] + VARIANTS[:offset]
        order = MODELS if round_number % 2 else MODELS[::-1]
        for name in order:
            for position, variant in enumerate(sequence, 1):
                model = experiment / "models" / name / f"{variant}.ispl"
                folder = run / f"round_{round_number}" / name / variant
                log = run_mcmas(mcmas, model, folder)
                states, seconds, bdd = check_run(log, workloads[name], folder)
                observations.append((round_number, name, position, variant, states, seconds, bdd, 23))
        print(f"Round {round_number}: all six runs match the corrected core verdicts.", flush=True)
    #save the individual measurements in rounds.csv and the medians and ranges in benchmark_summary.csv
    csv_table(run / "rounds.csv", ("Round", "Model", "Order in model", "Variant", "Reachable states",
               "MCMAS seconds", "BDD bytes", "Matching verdicts"), observations)
    summary = []
    for name in MODELS:
        for variant in VARIANTS:
            measures = [record[4:7] for record in observations if record[1] == name and record[3] == variant]
            states, times, memory = zip(*measures)
            verify(len(set(states)) == 1, f"State count varies across rounds for {name} {variant}")
            summary.append((name, variant, rounds, states[0], median(times), min(times), max(times),
                            int(median(memory)), min(memory), max(memory)))
    csv_table(run / "benchmark_summary.csv",
              ("Model", "Variant", "Rounds", "Reachable states", "Median MCMAS seconds",
               "Min MCMAS seconds", "Max MCMAS seconds", "Median BDD bytes", "Min BDD bytes", "Max BDD bytes"),
              summary)



#project model.info onto the shared fields by leaving out intention values
def observed_states(folder):
    return {number: tuple(sorted((key, value) for key, value in fields(body).items() if key[1] != "intention"))
            for number, body in read_states(folder / "model.info").items()}


#compare the new variant graph exports with the saved M2 and M3 graph folders
def graph_audit(experiment, core_run, out, mcmas):
    out.mkdir(parents=True, exist_ok=False)
    records = []
    for model in MODELS:
        original = core_run / model / "graph"
        full_states = observed_states(original)
        runs = {}
        lookup = {}
        expected = {}
        for variant in VARIANTS[1:]:
            runs[variant] = out / model / variant
            code = experiment / "models" / model / f"{variant}.ispl"
            run_mcmas(mcmas, code, runs[variant], graph=True)
            derived_states = observed_states(runs[variant])
            #match each projected core valuation to the ID assigned to it in the derived model.info
            invert = {values: n for n, values in derived_states.items()}
            verify(len(invert) == len(derived_states) and set(invert) == set(full_states.values()),
                   f"State projection differs for {model} {variant}")
            lookup[variant] = {n: invert[values] for n, values in full_states.items()}
            expected[variant] = set()
        state_ids, merged_ids = (lookup[variant] for variant in VARIANTS[1:])
        state_expected, merged_expected = (expected[variant] for variant in VARIANTS[1:])
        count = 0
        #project each labelled edge from the core model.dot and rename the action for the merged variant
        for a, b, label in read_edges(original / "model.dot"):
            state_expected.add((state_ids[a], state_ids[b], label))
            merged_expected.add((merged_ids[a], merged_ids[b], ACTION.sub(r"\1_choice_", label)))
            count += 1
        verify(count > 0, f"No original edges for {model}")
        #compare labelled edges as well as endpoint pairs so we can see what action merging changes
        for variant in VARIANTS[1:]:
            found = set(read_edges(runs[variant] / "model.dot"))
            verify(found == expected[variant], f"Labelled transition projection differs for {model} {variant}")
            records.append((model, variant, len(full_states), len(set(lookup[variant].values())),
                            count, len(found), len({(a, b) for a, b, _ in found})))
        print(f"{model}: both ablated graphs match the projected states and labelled edges.", flush=True)
    csv_table(out / "transition_projection.csv",
              ("Model", "Variant", "Core states", "Projected states", "Core labelled transitions",
               "Projected labelled transitions", "Distinct source and destination pairs"), records)


#choose whether to build models, benchmark the formulas or audit the complete graph exports
def main():
    parser = argparse.ArgumentParser(description="Build and benchmark the private intention ablation from the corrected core models.")
    commands = parser.add_subparsers(dest="command", required=True)
    prepare = commands.add_parser("build", help="Prepare the six models and shared formula mapping")
    prepare.add_argument("submission", type=Path, help="Submission directory with the corrected models and core runs")
    prepare.add_argument("experiment", type=Path, help="E3 experiment directory")
    run = commands.add_parser("benchmark", help="Run matching property checks and sequential benchmark rounds")
    run.add_argument("experiment", type=Path, help="E3 experiment directory")
    run.add_argument("run", type=Path, help="New benchmark output directory")
    run.add_argument("--mcmas", type=Path, required=True, help="MCMAS executable")
    run.add_argument("--rounds", type=int, default=5)
    graph = commands.add_parser("audit-graphs", help="Compare the ablated graphs with the saved core exports")
    graph.add_argument("experiment", type=Path, help="E3 experiment directory")
    graph.add_argument("core_run", type=Path, help="Saved core run directory")
    graph.add_argument("out", type=Path, help="New graph output directory")
    graph.add_argument("--mcmas", type=Path, required=True, help="MCMAS executable")
    args = parser.parse_args()
    if args.command == "build":
        build(args.submission, args.experiment)
    elif args.command == "benchmark":
        if args.rounds < 1:
            run.error("--rounds must be positive")
        benchmark(args.experiment.resolve(), args.run.resolve(), args.mcmas.resolve(), args.rounds)
    else:
        graph_audit(args.experiment.resolve(), args.core_run.resolve(), args.out.resolve(), args.mcmas.resolve())


if __name__ == "__main__":
    main()

