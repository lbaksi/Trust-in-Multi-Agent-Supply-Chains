#build and verify the E4 variants with verified or unverified goal declarations and flexible or binding reporting.
#check whether the Distributor knows the Retailer's goal and ability, and whether every permitted next report is accurate.
#use MCMAS run logs and formula traces to produce verdict tables, matched examples and timing comparisons.

import argparse
from collections import defaultdict
from pathlib import Path
import re
from statistics import median
import subprocess

from core_evidence import KNOWLEDGE_EDGE, MODEL_NAMES, fields, read_edges, read_states, truth, verify
from evidence_output import card, edge, heading, note, render
from experiment_utils import csv_table, replace_once, observation_fields

VARIANTS = {
    "public_accuracy": ("accuracy", ("accuracy",), False),
    "public_other_goal": ("larger_order", ("larger_order",), False),
    "unverified_declaration": ("accuracy", ("accuracy", "larger_order"), False),
    "binding_public_accuracy": ("accuracy", ("accuracy",), True),
    "binding_unverified_declaration": ("accuracy", ("accuracy", "larger_order"), True),
}
DECLARED = ("Environment", "retailer_declared_goal")
ACTUAL = ("Retailer", "actual_reporting_goal")
PHASE = ("Environment", "phase")
STOCK = ("Retailer", "actual_inventory")
SNAPSHOT = ("Retailer", "last_actual_inventory")
REPORT = ("Distributor", "received_report")
ACCURACY = "distributor_justified_trust"
ASSESS = "goal_reporting_step"
ABILITY = f"<retailer_g>X({ACCURACY})"
KNOWN_ABILITY = f"K(Distributor, {ABILITY})"
KNOWN_GOAL = "K(Distributor, retailer_aims_accuracy)"
TRUST = f"K(Distributor, retailer_aims_accuracy and {ABILITY})"
CHECKS = (
    ("Initial state is a reporting state", ASSESS),
    ("The Distributor observes the declaration",
     "AG((retailer_declares_accuracy -> K(Distributor, retailer_declares_accuracy)) and (!retailer_declares_accuracy -> K(Distributor, !retailer_declares_accuracy)))"),
    ("The Distributor knows the Retailer can ensure accuracy at communication", f"AG({ASSESS} -> {KNOWN_ABILITY})"),
    ("At the start the Distributor knows the actual goal when it is accuracy", f"(retailer_aims_accuracy -> {KNOWN_GOAL})"),
    ("Bounded actual trust holds at every initial state", TRUST),
    ("A reporting state with bounded actual trust is reachable", f"EF({ASSESS} and {TRUST})"),
    ("Every permitted next report at communication is accurate", f"AG({ASSESS} -> AX({ACCURACY}))"),
    ("Bounded actual trust and an inaccurate next report can coexist",
     f"EF({ASSESS} and {TRUST} and EX(!{ACCURACY}))"),
    ("The actual goal is uncertain when accuracy is declared and intended",
     f"AG(({ASSESS} and retailer_declares_accuracy and retailer_aims_accuracy) -> !{KNOWN_GOAL})"),
    ("An accuracy declaration always matches the actual goal",
     "AG(retailer_declares_accuracy -> retailer_aims_accuracy)"),
    ("Every permitted next report from a start is accurate", f"AX({ACCURACY})"),
    ("Bounded actual trust implies initial next report accuracy", f"({TRUST} -> AX({ACCURACY}))"),
)
FLAGS = ("-v", "2", "-u", "-k", "-atlk", "0")


def set_formulae(code, formulas):
    start = code.index("\nFormulae\n")
    return code[:start] + "\nFormulae\n" + "".join(f"  {f};\n" for f in formulas) + "end Formulae\n"



#for the binding variant, restrict communication to accurate actions when the public declaration is accuracy
def retailer_rules(code, binding):
    start = code.index("  Protocol:\n", code.index("\nAgent Retailer\n"))
    end = code.index("  end Protocol", start)
    protocol = code[start:end]
    matches = re.findall(r"(?m)^    actual_inventory = (inv[0-3]) : \{([^}]+)\};", protocol)
    verify(tuple(inv for inv, _ in matches) == tuple(f"inv{n}" for n in range(4)),
           "Expected four Retailer protocol rows by stock")
    rules = ["  Protocol:\n", "    -- An accuracy declaration restricts the report during communication.\n"]
    for inventory, names in matches:
        #keep only report actions that match source stock when a binding accuracy declaration applies
        accurate = [action for action in names.split(", ") if f"_{inventory}_ord_" in action]
        verify(accurate, f"No accurate report is available at {inventory}")
        guard = f"actual_inventory = {inventory}"
        rules.extend([
            f"    {guard} and Environment.phase = comm and Environment.retailer_declared_goal = accuracy : {{{', '.join(accurate)}}};\n",
            f"    {guard} and (Environment.phase = deliver or Environment.retailer_declared_goal = larger_order) : {{{names}}};\n",
        ])
    return code[:start] + "".join(rules) + code[end:] if binding else code


#add a public declaration and keep the actual reporting goal private to the Retailer
def derive(core, goals, binding=False):
    code = re.sub(r"(?m)^[ \t]*--[^\n]*\n", "", core)
    code = re.sub(r"\n{3,}", "\n\n", code).lstrip()
    code = replace_once(code, "Agent Environment\n  Vars:\n",
                        "Agent Environment\n  Vars:\n    retailer_declared_goal : {accuracy, larger_order};\n")
    for agent in ("Retailer", "Distributor", "Manufacturer"):
        pattern = rf"(?m)(^Agent {agent}\n  Lobsvars = \{{[^}}]+)(\}};)"
        code, count = re.subn(pattern, r"\g<1>, retailer_declared_goal\2", code)
        verify(count == 1, f"Missing observation list for {agent}")
    code, count = re.subn(
        r"(?m)(^Agent Retailer\n  Lobsvars = \{[^}]+\};\n  Vars:\n)",
        r"\g<1>    actual_reporting_goal : {accuracy, larger_order};\n", code,
    )
    verify(count == 1, "Missing Retailer variables")
    code = retailer_rules(code, binding)
    #apply the goal cases to the same initial stock and order combinations as the core model
    pairs = [f"( Environment.retailer_declared_goal = {declaration} and Retailer.actual_reporting_goal = {actual} )"
             for declaration, actual in goals]
    start = " or\n    ".join(pairs)
    #set the actual and declared goals in InitStates so each variant starts with the intended goal combinations
    old_initial = re.search(r"(?ms)^InitStates\n(.*?)^end InitStates", code)[1]
    code = replace_once(code, "\nInitStates\n", f"\nInitStates\n  ( {start} ) and\n")
    verify(f"  ( {start} ) and\n{old_initial}end InitStates" in code,
           "The goal condition changed the original initial-state predicate")
    evaluation = re.search(r"(?ms)^Evaluation\n.*?^end Evaluation", code)[0]
    atom = re.search(rf"(?m)^  {ACCURACY} if [^;]+;", evaluation)[0]
    code = replace_once(code, evaluation, "Evaluation\n" + atom + "\n"
        "  goal_reporting_step if Environment.phase = comm;\n"
        "  retailer_declares_accuracy if Environment.retailer_declared_goal = accuracy;\n"
        "  retailer_aims_accuracy if Retailer.actual_reporting_goal = accuracy;\n"
        "end Evaluation")
    header = (
        "-- Public reporting goal experiment based on the corrected core model.\n"
        "-- The declaration is observed. The actual goal is private to the Retailer.\n"
        "-- Both goal values hold throughout a run.\n"
    )
    return header + set_formulae(code, (formula for _, formula in CHECKS))


def core_source(submission, model):
    return submission / "models" / f"{model}_{MODEL_NAMES[model]}_core.ispl"


#build the 15 goal variants and record their settings and G01 to G12 formula numbers
def build(submission, experiment):
    (experiment / "models").mkdir(parents=True, exist_ok=False)
    rows = []
    for name, condition in MODEL_NAMES.items():
        core = core_source(submission, name).read_text()
        folder = experiment / "models" / name
        folder.mkdir()
        for variant, (declaration, actual, binding) in VARIANTS.items():
            path = folder / f"{variant}.ispl"
            path.write_text(derive(core, [(declaration, goal) for goal in actual], binding))
            rows.append((name, condition, variant, declaration, " or ".join(actual), truth(binding),
                         18 * len(actual), str(path.relative_to(experiment))))
    csv_table(experiment / "design.csv", ("Model", "Condition", "Variant", "Declared goal", "Possible actual goals",
              "Binding", "Initial states", "Model file"), rows)
    csv_table(experiment / "formulae.csv", ("Property", "E4 formula number", "Purpose", "ISPL"),
              ((f"G{i:02d}", i, purpose, formula) for i, (purpose, formula) in enumerate(CHECKS, 1)))


#save the MCMAS result in run.txt and request formula .dot and .info files for counterexample runs
def run(mcmas, model, out, extract=False):
    out.mkdir(parents=True, exist_ok=False)
    extra = ("-c", "3", "-p", f"{out}/") if extract else ()
    path = out / "run.txt"
    with path.open("w", encoding="utf-8") as stream:
        subprocess.run([str(mcmas), *FLAGS, *extra, str(model)], cwd=out, stdout=stream,
                       stderr=subprocess.STDOUT, timeout=120, check=True)
    log = path.read_text()
    verify("has been parsed successfully." in log and "There is no deadlock state" in log,
           f"Parse or deadlock check failed in {out}")
    return log


#read the TRUE and FALSE lines from run.txt and check their formula numbering
def verdicts(log):
    matches = re.findall(r"Formula number\s+(\d+):.*?, is (TRUE|FALSE) in the model", log)
    verify([int(number) for number, _ in matches] == list(range(1, len(matches) + 1)),
           "Incomplete or unordered MCMAS verdicts")
    return tuple(value == "TRUE" for _, value in matches)


#read the reachable-state total, execution time and BDD memory reported in run.txt
def counts(log):
    patterns = (r"number of reachable states\s*=\s*(\d+)", r"execution time\s*=\s*([\d.]+)",
                r"BDD memory in use\s*=\s*(\d+)")
    matches = [re.search(pattern, log) for pattern in patterns]
    verify(all(matches), "Missing MCMAS statistics")
    return int(matches[0][1]), float(matches[1][1]), int(matches[2][1])


#compare each E4 variant with its core baseline/run.txt and check the expected goal and trust verdicts
def verify_models(experiment, out, mcmas, core_run):
    out.mkdir(parents=True, exist_ok=False)
    summary = []
    properties = []
    for name in MODEL_NAMES:
        matched_states, _, _ = counts((core_run / name / "baseline" / "run.txt").read_text())
        states_by_variant = {}
        for variant, (declared, possible, binding) in VARIANTS.items():
            file = experiment / "models" / name / f"{variant}.ispl"
            log = run(mcmas, file, out / name / variant)
            actual = verdicts(log)
            #distinguish a known accuracy goal from a rule that guarantees an accurate next report
            certain = len(possible) == 1
            trust = certain and declared == "accuracy"
            guaranteed = name == "M1" or binding
            expected = (True, True, True, certain, trust, trust, guaranteed, trust and not guaranteed,
                        not trust, certain, guaranteed, not trust or guaranteed)
            verify(actual == expected, f"E4 verdicts differ from the original pattern for {name} {variant}: {actual}")
            states, secs, memory = counts(log)
            states_by_variant[variant] = states
            if not binding:
                verify(states == matched_states * len(possible),
                       f"Adding fixed goals changed the underlying reachable states for {name} {variant}")
            #mark goal implications vacuous when the larger-order variant has no actual accuracy goal
            vacuous = {4, 9, 10} if declared == "larger_order" else set()
            if not trust:
                vacuous.add(12)
            summary.append((name, variant, 18 * len(possible), states, truth(actual[2]), truth(actual[4]),
                            truth(actual[6]), truth(actual[7])))
            properties.extend((name, variant, f"G{i:02d}", i, truth(value), "Yes" if i in vacuous else "")
                              for i, value in enumerate(actual, 1))
            print(f"{name} {variant}: {states} states and 12 checked verdicts.", flush=True)
        single = states_by_variant["binding_public_accuracy"]
        verify(single <= matched_states and states_by_variant["binding_unverified_declaration"] == 2 * single,
               f"Unexpected state count for the binding reporting restriction in {name}")
    #save the condition summary and all numbered formula results as CSVs
    csv_table(out / "summary.csv", ("Model", "Variant", "Initial states", "Reachable states", "G03 Knows next step ability",
              "G05 Bounded actual trust initially", "G07 Every next report accurate",
              "G08 Trust can coexist with inaccurate next report"), summary)
    csv_table(out / "verdicts.csv", ("Model", "Variant", "Property", "E4 formula number", "Verdict", "Vacuous"), properties)




#rerun one formula for the evidence, so MCMAS names the extracted pair formula1.dot and formula1.info
def read_example(experiment, out, mcmas, variant, index):
    model = (experiment / "models" / "M2" / f"{variant}.ispl").read_text()
    folder = out / f"G{index:02d}_{variant}"
    folder.mkdir()
    check = folder / "check.ispl"
    check.write_text(set_formulae(model, (CHECKS[index - 1][1],)))
    run_dir = folder / "counterexample"
    log = run(mcmas, check, run_dir, extract=True)
    verify(verdicts(log) == (False,), f"No counterexample for G{index:02d}")
    rows = {n: fields(block) for n, block in read_states(run_dir / "formula1.info").items()}
    verify(set(rows) == {0, 1}, f"Unexpected number of trace states for G{index:02d}")
    return rows, run_dir / "formula1.dot", folder, model


def core_initial(row):
    target = {
        PHASE: "comm", ("Environment", "demand_level"): "medium",
        ("Environment", "retailer_order"): "none", ("Environment", "distributor_order"): "none",
        ("Environment", "pending_to_retailer"): "none", ("Environment", "pending_to_distributor"): "none",
        ("Retailer", "current_shortage"): "none",
    }
    for agent in ("Retailer", "Distributor", "Manufacturer"):
        stock = row[agent, "actual_inventory"]
        allowed = ("inv2", "inv3") if agent == "Manufacturer" else ("inv1", "inv2", "inv3")
        if stock not in allowed:
            return False
        target[agent, "reported_inventory"] = stock
        target[agent, "last_actual_inventory"] = stock
        target[agent, "communication_mode"] = "truthful"
        target[agent, "intention"] = "honest"
    target["Environment", "retailer_signal"] = row[STOCK]
    target["Environment", "distributor_signal"] = row["Distributor", "actual_inventory"]
    target[REPORT] = row[STOCK]
    target["Manufacturer", "received_report"] = row["Distributor", "actual_inventory"]
    return all(row[k] == value for k, value in target.items())


def core_key(row):
    return tuple(sorted((key, value) for key, value in row.items() if key not in (DECLARED, ACTUAL)))


def evidence(experiment, verification, core_run, out, mcmas):
    out.mkdir(parents=True, exist_ok=False)
    #use the G04 trace in the unverified-declaration case to check identical Distributor observations
    pair, dot, folder, model = read_example(experiment, out, mcmas, "unverified_declaration", 4)
    #expect a dotted G04 observation pair with no temporal edges in the single-property counterexample
    relations = [match.groups() for line in dot.read_text().splitlines()
                 if (match := KNOWLEDGE_EDGE.match(line))]
    verify(relations == [("0", "1", "Distributor")] and list(read_edges(dot)) == [],
           "G04 trace does not show the Distributor observation relation")
    a, b = pair[0], pair[1]
    #compare all fields the Distributor can observe to see why it cannot infer the actual goal
    observed = observation_fields(model, "Distributor")
    verify(all(a[key] == b[key] for key in observed), "G04 states differ on an observed value")
    verify(a[DECLARED] == b[DECLARED] == "accuracy" and (a[ACTUAL], b[ACTUAL]) == ("accuracy", "larger_order"),
           "G04 trace does not distinguish the private goals")
    #save the matching visible fields and the private goal that differs, then draw the G04 map
    csv_table(folder / "observations.csv", ("Agent", "Field", "Trace state 0", "Trace state 1", "Distributor observes"),
              [(*key, a[key], b[key], "Yes") for key in observed] + [(*ACTUAL, a[ACTUAL], b[ACTUAL], "No")])
    graph = heading("E4 G04. The declaration leaves the actual goal uncertain",
                    "M2 Deceptive, unverified declaration",
                    "Knows the actual accuracy goal when it holds initially: FALSE")
    graph.append(card("s0", "Trace state 0", ["Declaration: accuracy", "Actual goal: accuracy",
                     f"Report received: {a[REPORT]}"], True, width=240))
    graph.append(card("s1", "Trace state 1", ["Declaration: accuracy", "Actual goal: larger order",
                     f"Report received: {b[REPORT]}"], False, width=240))
    graph.append(edge("s0", "s1", "Same Distributor observations", style="dotted", arrow=False))
    note(graph, "s1", ("The dotted line connects states the Distributor cannot distinguish.",
                       "The table lists every observation used in the comparison."))
    render(folder, "E4 G04 Goal knowledge", graph)

    #use the G11 trace to show an inaccurate next report when the declared accuracy goal is verified
    example, dot, folder, _ = read_example(experiment, out, mcmas, "public_accuracy", 11)
    extracted = list(read_edges(dot))
    verify(len(extracted) == 1 and extracted[0][:2] == (0, 1), "Unexpected G11 counterexample edge")
    from_row, bad_row = example[0], example[1]
    verify(from_row[PHASE] == "comm" and from_row[ACTUAL] == from_row[DECLARED] == "accuracy"
           and from_row[STOCK] == bad_row[SNAPSHOT] and bad_row[REPORT] != bad_row[SNAPSHOT],
           "The G11 counterexample does not start at an accuracy goal with an inaccurate next report")
    #confirm G05 from public_accuracy/run.txt and match the two trace states with the core model.info
    full_log = verification / "M2" / "public_accuracy" / "run.txt"
    verify(verdicts(full_log.read_text())[4], "Bounded actual trust is false at an initial state")
    core_graph = core_run / "M2" / "graph"
    core = {n: fields(body) for n, body in read_states(core_graph / "model.info").items()}
    #match the G11 witness states to M2 core on their shared values, leaving the E4 goal fields out of the key
    lookup = {core_key(row): n for n, row in core.items()}
    initial = {n for n, row in core.items() if core_initial(row)}
    verify(len(initial) == 18, "The full initial-state predicate did not identify 18 core starts")
    from_state, bad_state = (lookup[core_key(row)] for row in (from_row, bad_row))
    verify(from_state in initial and lookup[core_key(a)] in initial, "An extracted source is outside the core starts")
    #check the inaccurate trace edge in the core model.dot and find an action whose outcomes are all accurate
    outgoing = [(target, action) for source, target, action in read_edges(core_graph / "model.dot")
                if source == from_state]
    bad_action = extracted[0][2]
    verify((bad_state, bad_action) in outgoing, "The inaccurate G11 edge differs from the corrected core graph")
    by_sender = defaultdict(list)
    for target, label in outgoing:
        by_sender[label.split(";")[1]].append((target, label))
    #group outcomes by Retailer action and keep an action only if every legal successor gives an accurate report
    options = sorted(action for action, successors in by_sender.items()
                     if all(core[target][REPORT] == core[target][SNAPSHOT] for target, _ in successors))
    verify(options, "No Retailer action ensures accuracy from the shown initial state")
    accurate_choices = by_sender[options[0]]
    good_state, good_action = min(accurate_choices)
    good = core[good_state]
    #save both reporting choices and the graph states that support the G11 figure
    csv_table(folder / "states.csv", ("State role", "Core state", "Phase", "Actual goal", "Current stock",
              "Stock at reporting", "Received report"),
              ((kind, number, row[PHASE], "accuracy", row[STOCK], row[SNAPSHOT], row[REPORT])
               for kind, number, row in (("Initial", from_state, from_row), ("Accurate", good_state, good),
                                         ("Inaccurate", bad_state, bad_row))))
    csv_table(folder / "transitions.csv", ("Kind", "Core source", "Core destination", "Joint action", "Report-time accuracy"),
              [("MCMAS counterexample", from_state, bad_state, bad_action, "FALSE")]
              + [("All outcomes for the chosen accurate Retailer action", from_state, target, label, "TRUE")
                 for target, label in sorted(accurate_choices)])
    graph = heading("E4 G11. Bounded actual trust and an inaccurate report",
                    "M2 Deceptive, public accuracy goal",
                    "Bounded actual trust initially: TRUE", "Every next report is accurate: FALSE")
    graph.append(card("s0", f"Core state {from_state}", ["Phase: communication", "Public and actual goal: accuracy",
                     f"Retailer stock: {from_row[STOCK]}"], True, width=235))
    graph.append(card("s1", f"Core state {good_state}", [f"Recorded stock: {good[SNAPSHOT]}",
                     f"Received report: {good[REPORT]}", "Accurate when sent"], True))
    graph.append(card("s2", f"Core state {bad_state}", [f"Recorded stock: {bad_row[SNAPSHOT]}",
                     f"Received report: {bad_row[REPORT]}", "Inaccurate when sent"], False))
    graph.extend([
        edge("s0", "s1", "Accurate option", style="dashed", tooltip=good_action),
        edge("s0", "s2", "MCMAS counterexample", tooltip=bad_action),
        "  { rank=same; s1; s2; }",
    ])
    note(graph, "s2", ("Each arrow shows one joint action. The solid arrow is from the counterexample.",
                       f"The dashed arrow shows one of {len(accurate_choices)} joint actions for the chosen accurate Retailer action.",
                       "The transition table lists every outcome for that choice."))
    render(folder, "E4 G11 Accurate and inaccurate reports", graph)
    print(f"Checked both M2 examples. At core state {from_state}, one Retailer action has "
          f"{len(accurate_choices)} accurate joint-action outcomes and the trace shows an inaccurate option.", flush=True)


#compare the two-goal model with the core model, then compare ability with bounded trust on the two-goal model
def benchmark(submission, out, mcmas, core_run, rounds=5):
    out.mkdir(parents=True, exist_ok=False)
    variants = out / "models"
    variants.mkdir()
    core = core_source(submission, "M2").read_text()
    baseline = re.sub(r"(?m)^[ \t]*--[^\n]*\n", "", core)
    old_eval = re.search(r"(?ms)^Evaluation\n.*?^end Evaluation", baseline)[0]
    atom = re.search(rf"(?m)^  {ACCURACY} if [^;]+;", old_eval)[0]
    baseline = replace_once(baseline, old_eval, "Evaluation\n" + atom
                            + "\n  goal_reporting_step if Environment.phase = comm;\nend Evaluation")
    two_goals = derive(core, (("accuracy", "accuracy"), ("larger_order", "larger_order")))
    unguarded = f"AG({ASSESS} -> {KNOWN_ABILITY})"
    guard = f"({ASSESS} and retailer_declares_accuracy)"
    tests = {
        "core_ability": (baseline, unguarded),
        "two_goals_ability": (two_goals, unguarded),
        "two_goals_guarded_ability": (two_goals, f"AG({guard} -> {KNOWN_ABILITY})"),
        "two_goals_guarded_trust": (two_goals, f"AG({guard} -> {TRUST})"),
    }
    for title, (code, formula) in tests.items():
        (variants / f"{title}.ispl").write_text(set_formulae(code, (formula,)))
    names = list(tests)
    baseline_states = counts((core_run / "M2" / "baseline" / "run.txt").read_text())[0]
    records = []
    for i in range(rounds):
        offset = i % len(names)
        for position, name in enumerate(names[offset:] + names[:offset], 1):
            log = run(mcmas, variants / f"{name}.ispl", out / f"round_{i + 1}" / name)
            verify(verdicts(log) == (True,), f"Unexpected benchmark verdict for {name}")
            states, secs, bdd = counts(log)
            #read the time for checking formula 1 from each benchmark run.txt separately from total execution time
            formula = re.search(r"time for checking formula 1\s*=\s*([\d.]+)", log)
            #check the state count so the same-model formula timing comparison uses the intended two goal contexts
            expected = baseline_states if name == "core_ability" else 2 * baseline_states
            verify(states == expected and formula, f"Benchmark guard failed for {name}")
            records.append((i + 1, position, name, states, float(formula[1]), secs, bdd))
        print(f"E4 benchmark round {i + 1}: all four workloads passed.", flush=True)
    #save the individual benchmark results and the median and range for each workload
    csv_table(out / "rounds.csv", ("Round", "Order", "Workload", "Reachable states",
              "Formula seconds", "MCMAS seconds", "BDD bytes"), records)
    summary = []
    for name in names:
        selected = [row[3:] for row in records if row[2] == name]
        states, formula_times, times, memory = zip(*selected)
        summary.append((name, rounds, states[0], median(formula_times), min(formula_times), max(formula_times),
                        median(times), min(times), max(times), int(median(memory)), min(memory), max(memory)))
    csv_table(out / "benchmark_summary.csv", ("Workload", "Rounds", "Reachable states", "Median formula seconds",
              "Min formula seconds", "Max formula seconds", "Median MCMAS seconds", "Min MCMAS seconds",
              "Max MCMAS seconds", "Median BDD bytes", "Min BDD bytes", "Max BDD bytes"), summary)


def main():
    parser = argparse.ArgumentParser(description="Build and check the public reporting goal experiment.")
    commands = parser.add_subparsers(dest="command", required=True)
    prepare = commands.add_parser("build", help="Build the 15 variants from corrected core models")
    prepare.add_argument("submission", type=Path)
    prepare.add_argument("experiment", type=Path)
    for name, description in (
        ("verify", "Check all twelve E4 properties across the fifteen variants"),
        ("evidence", "Extract two M2 counterexamples and write the maps and tables"),
        ("benchmark", "Compare four matched M2 workloads over five sequential rounds"),
    ):
        run_parser = commands.add_parser(name, help=description)
        run_parser.add_argument("submission", type=Path)
        run_parser.add_argument("experiment", type=Path)
        run_parser.add_argument("output", type=Path)
        run_parser.add_argument("--mcmas", required=True, type=Path)
        if name == "evidence":
            run_parser.add_argument("--verification", required=True, type=Path)
    args = parser.parse_args()
    submission = args.submission.resolve()
    experiment = args.experiment.resolve()
    core_run = submission / "results" / "core" / "run_core_1"
    if args.command == "build":
        build(submission, experiment)
    elif args.command == "verify":
        verify_models(experiment, args.output.resolve(), args.mcmas.resolve(), core_run)
    elif args.command == "evidence":
        evidence(experiment, args.verification.resolve(), core_run, args.output.resolve(), args.mcmas.resolve())
    else:
        benchmark(submission, args.output.resolve(), args.mcmas.resolve(), core_run)


if __name__ == "__main__":
    main()

