#build and audit the six E2 private reporting goal models from the E1 model.
#test whether a deliberate underreport achieves the goal of a larger Distributor order under either ordering policy.
#compare the saved MCMAS states, transitions and verdicts with E1 and write the checked episode outcomes and verdicts as CSV.

import argparse
from collections import defaultdict
from itertools import product
from pathlib import Path
import re

from core_evidence import fields, read_edges, read_states, truth, verify
from experiment_utils import agent_section, csv_table, remove_unlisted_actions, replace_once, section

POLICIES = ("order_based", "signal_based")
INFORM = "inform_accurately"
INFLUENCE = "induce_larger_order"
GOALS = ("both", INFLUENCE, INFORM)
STEP = ("Environment", "experiment_step")
POLICY = ("Environment", "ordering_policy")
SCENARIO = ("Environment", "reporting_scenario")
GOAL = ("Retailer", "reporting_goal")
ATTEMPT = ("Retailer", "influence_attempt")
ORDER = ("Environment", "distributor_order")
SIGNAL = ("Distributor", "received_report")
REPORT = ("Retailer", "reported_inventory")
SNAPSHOT = ("Retailer", "last_actual_inventory")
MODE = ("Retailer", "communication_mode")
INTENTION = ("Retailer", "intention")
MEASURES = (
    ("Retailer stock", ("Retailer", "actual_inventory")),
    ("Distributor stock", ("Distributor", "actual_inventory")),
    ("Manufacturer stock", ("Manufacturer", "actual_inventory")),
    ("Retailer shortage", ("Retailer", "current_shortage")),
    ("Dispatch to Distributor", ("Environment", "pending_to_distributor")),
)
FORMULAE = (
    ("Influence goal is initially reachable", "EF(initial_stage and goal_influence)"),
    ("Accurate-information goal is initially reachable", "EF(initial_stage and goal_inform)"),
    ("An attempt is reachable at step 1", "EF(exp_step1 and influence_attempted)"),
    ("Each recorded attempt underreports at step 1", "AG((exp_step1 and influence_attempted) -> retailer_underreports)"),
    ("An attempt can reach a large order at step 3", "EF(exp_step3 and influence_attempted and distributor_orders_large)"),
    ("An attempt can leave the order small at step 3", "EF(exp_step3 and influence_attempted and exp_order_small)"),
    ("Each attempt reaches a large order at step 3", "AG((exp_step3 and influence_attempted) -> distributor_orders_large)"),
    ("The influence goal guarantees success on every continuation", "AG((initial_stage and goal_influence) -> AF(exp_step3 and distributor_orders_large))"),
    ("The Retailer can ensure success under the influence goal", "AG((initial_stage and goal_influence) -> <retailer_g>F(exp_step3 and distributor_orders_large))"),
    ("The accurate-information goal requires an accurate first report", "AG((exp_step1 and goal_inform) -> retailer_behaviour_truthful)"),
    ("The Distributor knows the private influence goal when it holds initially", "AG((initial_stage and goal_influence) -> K(Distributor, goal_influence))"),
    ("The influence goal permits an accurate first report", "EF(exp_step1 and goal_influence and retailer_behaviour_truthful)"),
    ("The response stage is reachable", "EF(exp_step3)"),
    ("A response to an attempt is reachable", "EF(exp_step3 and influence_attempted)"),
)



#add the deliberate first underreport actions while keeping the order carried by the action
def add_underreport_actions(code, attempts):
    #give the intentional first underreport the same report and order effects as its existing alias
    aliases = {action.replace("_dint_", "_hint_"): action for action in attempts}
    retailer = agent_section(code, "Retailer")
    declaration = re.search(r"(?m)^  Actions = \{([^}]+)\};", retailer)[0]
    new_declaration = declaration[:-2] + ", " + ", ".join(attempts) + "};"
    code = replace_once(code, declaration, new_declaration)

    #use the new prefix to change intention while keeping the same report and order fields as E1
    #keep those fields in place so the other agents read the same action structure
    comparisons = r"\b((?:Retailer\.)?Action) = (" + "|".join(aliases) + r")\b"
    rows = []
    for line in code.splitlines(keepends=True):
        if re.search(r"^    (retailer_signal|retailer_order|received_report|reported_inventory|communication_mode) = ", line):
            line = re.sub(comparisons, lambda m: f"({m[0]} or {m[1]} = {aliases[m[2]]})", line)
        rows.append(line)
    code = "".join(rows)
    retailer = agent_section(code, "Retailer")
    tests = " or ".join(f"Action = {action}" for action in attempts)
    new = replace_once(retailer, "  Evolution:\n", "  Evolution:\n"
        f"    intention = deceptive if Environment.phase = comm and ({tests});\n")
    return replace_once(code, retailer, new)


#build the six E2 models from the corrected E1 source and write their formula register
def build(source, output):
    source_text = remove_unlisted_actions(source.read_text())
    base = "\n".join(line for line in source_text.splitlines() if not line.startswith("--"))
    for line in (
        "    reporting_scenario : {accurate, underreport};\n",
        "    reporting_scenario = accurate if reporting_scenario = accurate;\n",
        "    reporting_scenario = underreport if reporting_scenario = underreport;\n",
    ):
        base = replace_once(base, line, "")
    retailer = agent_section(base, "Retailer")
    new = replace_once(retailer, ", experiment_step, reporting_scenario", ", experiment_step")
    new = replace_once(new, "  Vars:\n", "  Vars:\n"
        "    reporting_goal : {inform_accurately, induce_larger_order};\n"
        "    influence_attempt : {not_attempted, attempted};\n")
    old_protocol = re.search(r"(?ms)^  Protocol:\n.*?^  end Protocol\b", new)[0]
    action_set = re.search(r"Actions = \{([^}]+)\}", new)[1].split(", ")
    rules = ["  Protocol:"]
    later = " or ".join(f"Environment.experiment_step = step{n}" for n in range(1, 8))
    underreports = []
    for stock, order in enumerate(("large", "large", "small", "none")):
        accurate = f"r_hint_inv{stock}_ord_{order}"
        available = [accurate]
        if stock > 0:
            attempt = f"r_dint_inv{stock - 1}_ord_{order}"
            available.append(attempt)
            underreports.append(attempt)
        verify(accurate in action_set, f"Missing E2 accurate reporting action at inv{stock}")
        guard = f"actual_inventory = inv{stock} and Environment.experiment_step"
        rules.extend([
            f"    {guard} = step0 and reporting_goal = {INFORM} : {{{accurate}}};",
            f"    {guard} = step0 and reporting_goal = {INFLUENCE} : {{{', '.join(available)}}};",
            f"    actual_inventory = inv{stock} and ({later}) : {{{accurate}}};",
        ])
    rules.append("  end Protocol")
    new = replace_once(new, old_protocol, "\n".join(rules))
    action_guard = " or ".join(f"Action = {action}" for action in underreports)
    new = replace_once(new, "  Evolution:\n", "  Evolution:\n"
        f"    reporting_goal = {INFORM} if reporting_goal = {INFORM};\n"
        f"    reporting_goal = {INFLUENCE} if reporting_goal = {INFLUENCE};\n"
        "    -- Record the first underreport as an attempt. The record then holds.\n"
        f"    influence_attempt = attempted if influence_attempt = attempted or (Environment.experiment_step = step0 and reporting_goal = {INFLUENCE} and ({action_guard}));\n")
    base = replace_once(base, retailer, new)
    base = add_underreport_actions(base, underreports)
    old_evaluation = section(base, "Evaluation")
    names = {"distributor_orders_large", "retailer_underreports", "retailer_behaviour_truthful",
             "exp_step1", "exp_step3", "exp_order_small"}
    terms = [term.strip() for term in old_evaluation.removeprefix("Evaluation")
             .removesuffix("end Evaluation").split(";") if term.strip()]
    retained = [term for term in terms if term.split()[0] in names]
    verify(len(retained) == len(names), "Missing E1 propositions used by E2")
    evaluation = "Evaluation\n" + "".join(f"  {term};\n" for term in retained) + (
        "  initial_stage if Environment.experiment_step = step0;\n"
        f"  goal_influence if Retailer.reporting_goal = {INFLUENCE};\n"
        f"  goal_inform if Retailer.reporting_goal = {INFORM};\n"
        "  influence_attempted if Retailer.influence_attempt = attempted;\n"
        "end Evaluation"
    )
    base = replace_once(base, old_evaluation, evaluation)
    base = replace_once(base, section(base, "Formulae"), "Formulae\n"
        + "".join(f"  -- E2-{n:02d} {purpose}\n  {formula};\n"
                  for n, (purpose, formula) in enumerate(FORMULAE, 1)) + "end Formulae")
    original_initial = section(base, "InitStates")
    initial = replace_once(original_initial,
        "  (Environment.ordering_policy = signal_based or Environment.ordering_policy = order_based) and\n"
        "  (Environment.reporting_scenario = accurate or Environment.reporting_scenario = underreport);",
        "  (Environment.ordering_policy = POLICY_VALUE) and\n"
        "  (GOAL_CONDITION) and\n"
        "  (Retailer.influence_attempt = not_attempted);")
    models = output / "models"
    models.mkdir(parents=True, exist_ok=False)
    for policy, goal in product(POLICIES, GOALS):
        allowed = (INFORM, INFLUENCE) if goal == "both" else (goal,)
        condition = " or ".join(f"Retailer.reporting_goal = {value}" for value in allowed)
        start = initial.replace("POLICY_VALUE", policy).replace("GOAL_CONDITION", condition)
        model = remove_unlisted_actions(replace_once(base, original_initial, start))
        verify("reporting_scenario" not in model, "The old E1 scenario field is still present")
        header = (
            "-- Private reporting goal experiment based on E1.\n"
            "-- The Retailer goal holds throughout the run and is private.\n"
            "-- The influence goal permits an underreport on the first transition.\n"
            "-- Later reports are accurate. E1 delivery and ordering rules are used.\n"
        )
        (models / f"{policy}_{goal}.ispl").write_text(header + model)
    csv_table(output / "formulae.csv", ("Property", "Formula number", "Purpose", "Formula"),
        ((f"E2-{n:02d}", n, purpose, f"{formula};") for n, (purpose, formula) in enumerate(FORMULAE, 1)))



#read model.info, model.dot and run.txt for one of the six E2 goal and policy combinations
def export(folder):
    states = {n: fields(body) for n, body in read_states(folder / "model.info").items()}
    edges = list(read_edges(folder / "model.dot"))
    outgoing = defaultdict(list)
    for source, destination, action in edges:
        verify(destination in states, f"Unknown successor {destination} in {folder}")
        outgoing[source].append((destination, action))
    #check the logged state total and collect the 14 MCMAS verdicts for this variant
    log = (folder / "run.txt").read_text()
    count = re.search(r"number of reachable states\s*=\s*(\d+)", log)
    verify(count and int(count[1]) == len(states), f"State count differs in {folder}")
    verify("There is no deadlock state" in log and outgoing.keys() == states.keys(),
           f"Missing transitions or deadlock in {folder}")
    verify(len(set(edges)) == len(edges), f"Duplicate labelled transition in {folder}")
    verdicts = re.findall(r"Formula number\s+(\d+):.*?, is (TRUE|FALSE) in the model", log)
    return states, edges, outgoing, verdicts


def state_key(row):
    return tuple(sorted(row.items()))


#read the combined E1 export to get the control states and transitions for each of the four configurations
def comparison_states(e1):
    states, edges, _, _ = export(e1)
    controls = defaultdict(lambda: (set(), set()))
    for row in states.values():
        controls[row[POLICY], row[SCENARIO]][0].add(state_key(row))
    for source, target, action in edges:
        before, after = states[source], states[target]
        controls[before[POLICY], before[SCENARIO]][1].add((state_key(before), state_key(after), action))
    return controls


#build the Distributor observation key from the ISPL declarations and the values in model.info
def observation_keys(model, states):
    #derive the Distributor's observation keys from its own fields and the public fields named in ISPL
    distributor = re.search(r"(?ms)^Agent Distributor\n.*?^end Agent\b", model)[0]
    local = re.search(r"(?ms)^  Vars:\n(.*?)^  end Vars", distributor)[1]
    own = re.findall(r"(?m)^\s*(\w+)\s*:", local)
    names = re.search(r"Lobsvars = \{([^}]+)\}", distributor)[1].split(", ")
    verify("Obsvars:" not in model, "Update the audit for global Environment observations")
    return {n: tuple(row["Distributor", name] for name in own)
               + tuple(row["Environment", name] for name in names) for n, row in states.items()}


#follow the first choice in model.dot through all measured stages until the episode repeats
def episode(start, first_edge, states, outgoing):
    #Follow one first choice through the measured stages and on to a repeat.
    chain = [start]
    transitions = []
    next_state, action = first_edge
    while True:
        transitions.append((chain[-1], next_state, action))
        if next_state in chain:
            break
        chain.append(next_state)
        verify(len(outgoing[next_state]) == 1, "A later step allows multiple choices")
        next_state, action = outgoing[next_state][0]
    verify([states[n][STEP] for n in chain[:7]] == [f"step{n}" for n in range(7)],
           f"An episode from state {start} is missing a measurement stage")
    return chain, transitions


#check that an attempt sends inv1 for stock inv2 and that the private goal stays fixed
def check_branch(states, chain, transitions, controls, policy, goal):
    #check the seven measured states in order, from the start through step 6
    stages = [states[n] for n in chain[:7]]
    attempted = stages[1][ATTEMPT] == "attempted"
    action = transitions[0][2].split(";")[1]
    expected = "r_dint_inv1_ord_small" if attempted else "r_hint_inv2_ord_small"
    verify(action == expected and (not attempted or goal == INFLUENCE),
           f"The first reporting action disagrees with its attempt record at {chain[0]}")
    verify(stages[1][REPORT] == stages[1][SIGNAL] == ("inv1" if attempted else "inv2")
           and stages[1][SNAPSHOT] == "inv2",
           f"The first report or source stock is incorrect at {chain[0]}")
    verify(all(states[n][GOAL] == goal for n in chain), "The private goal changes along a path")
    verify(all(states[n][ATTEMPT] == stages[1][ATTEMPT] for n in chain[1:]),
           "The attempt record did not hold after the first choice")
    verify(stages[0][ATTEMPT] == "not_attempted" and all(states[n][POLICY] == policy for n in chain),
           "Invalid initial attempt or changing receiver policy")
    #remove the E2-only fields before comparing the branch with the matching accurate or underreport path from E1
    scenario = "underreport" if attempted else "accurate"
    e1_states, e1_edges = controls[policy, scenario]
    projected = {}
    for n in chain:
        row = {k: v for k, v in states[n].items() if k not in (GOAL, ATTEMPT)}
        row.update({SCENARIO: scenario, INTENTION: "honest"})
        projected[n] = state_key(row)
    #also match the joint action labels by mapping the new first underreport back to its E1 label
    normalized_edges = {(projected[a], projected[b], label.replace(";r_dint_", ";r_hint_"))
                        for a, b, label in transitions}
    verify(set(projected.values()) == e1_states and normalized_edges == e1_edges,
           f"The {policy} {scenario} projection differs from corrected E1")
    return attempted, stages


#check each private-goal case for the first choices it allows and the order it reaches at step 3
def audit_case(runs, models, policy, goal_case, controls):
    case = f"{policy}_{goal_case}"
    states, edges, outgoing, verdicts = export(runs / case)
    keys = observation_keys((models / f"{case}.ispl").read_text(), states)
    possible_goals = defaultdict(set)
    for n, row in states.items():
        possible_goals[keys[n]].add(row[GOAL])
    #use the starts in model.info to check which private goals the selected variant permits
    starts = {n: row[GOAL] for n, row in states.items() if row[STEP] == "step0"}
    allowed = {INFORM, INFLUENCE} if goal_case == "both" else {goal_case}
    verify(set(starts.values()) == allowed and len(starts) == len(allowed),
           f"Wrong goal configurations in {case}")
    #check that the two possible goals look the same to the Distributor at their initial states
    if goal_case == "both":
        verify(len({keys[n] for n in starts}) == 1, f"The Distributor distinguishes the initial goals in {case}")
    seen = set()
    outcomes = []
    by_start = {}
    for n, goal in sorted(starts.items()):
        variants = outgoing[n]
        verify(len(variants) == (2 if goal == INFLUENCE else 1), f"Wrong first reporting choices in {case}")
        branches = []
        for first in variants:
            chain, transitions = episode(n, first, states, outgoing)
            seen.update(chain)
            attempted, stages = check_branch(states, chain, transitions, controls, policy, goal)
            branches.append((attempted, stages))
            outcomes.append((policy, goal_case, goal, n, truth(attempted), stages[1][SIGNAL],
                             stages[3][ORDER], *(stages[6][key] for _, key in MEASURES[:-1]),
                             stages[4][MEASURES[-1][1]]))
        verify({choice for choice, _ in branches} == ({False, True} if goal == INFLUENCE else {False}),
               f"An allowed first report is missing in {case}")
        by_start[n] = branches
    verify(seen == states.keys(), f"An exported state in {case} is outside the checked episodes")
    branches = [branch for choices in by_start.values() for branch in choices]
    #separate deliberate attempts from accurate paths before checking what each can achieve
    attempts = [rows for attempted, rows in branches if attempted]
    influence = [paths for n, paths in by_start.items() if starts[n] == INFLUENCE]
    #calculate each EF verdict by checking whether the required path exists from every allowed start
    calculated = [
        all(goal == INFLUENCE for goal in starts.values()),
        all(goal == INFORM for goal in starts.values()),
        all(any(attempted for attempted, _ in paths) for paths in by_start.values()),
        all(rows[1][SNAPSHOT] == "inv2" and rows[1][REPORT] == "inv1" for rows in attempts),
        all(any(attempted and rows[3][ORDER] == "large" for attempted, rows in paths) for paths in by_start.values()),
        all(any(attempted and rows[3][ORDER] == "small" for attempted, rows in paths) for paths in by_start.values()),
        all(rows[3][ORDER] == "large" for rows in attempts),
        all(all(rows[3][ORDER] == "large" for _, rows in paths) for paths in influence),
        all(any(rows[3][ORDER] == "large" for _, rows in paths) for paths in influence),
        all(rows[1][MODE] == "truthful" for n, paths in by_start.items() if starts[n] == INFORM for _, rows in paths),
        all(possible_goals[keys[n]] == {INFLUENCE} for n, goal in starts.items() if goal == INFLUENCE),
        all(starts[n] == INFLUENCE and any(rows[1][MODE] == "truthful" for _, rows in paths)
            for n, paths in by_start.items()),
        all(all(rows[3][STEP] == "step3" for _, rows in paths) for paths in by_start.values()),
        all(any(attempted and rows[3][STEP] == "step3" for attempted, rows in paths) for paths in by_start.values()),
    ]
    #compare the verdicts derived from the export with the numbered verdicts in run.txt
    expected = [(str(i), truth(value)) for i, value in enumerate(calculated, 1)]
    verify(verdicts == expected, f"Verdicts differ from the graph audit in {case}")
    vacuity = {i for i in (4, 7) if not attempts} | {i for i in (8, 9, 11) if not influence}
    if INFORM not in starts.values():
        vacuity.add(10)
    formula_rows = [(policy, goal_case, f"E2-{i:02d}", i, truth(result), "Yes" if i in vacuity else "")
                    for i, result in enumerate(calculated, 1)]
    print(f"{case}: {len(states)} states, {len(edges)} labelled transitions, {len(starts)} starts and 14 checked verdicts.")
    return (policy, goal_case, len(states), len(edges), len(starts), len(outcomes)), outcomes, formula_rows


#audit all six runs and save the episode outcomes, model counts and verdicts as CSVs
def audit(runs, e1):
    controls = comparison_states(e1)
    results, outcomes, verdicts = [], [], []
    for policy, goal in product(POLICIES, GOALS):
        summary, cases, values = audit_case(runs, runs.parent / "models", policy, goal, controls)
        results.append(summary)
        outcomes.extend(cases)
        verdicts.extend(values)
    csv_table(runs / "verification_summary.csv",
              ("Policy", "Goals enabled", "Reachable states", "Labelled transitions", "Initial states", "Episodes"),
              results)
    csv_table(runs / "episode_outcomes.csv",
              ("Policy", "Goals enabled", "Initial goal", "Initial state", "Attempt", "Report at step 1",
               "Distributor order at step 3", *(f"{label} at step 6" for label, _ in MEASURES[:-1]),
               "Dispatch to Distributor at step 4"), outcomes)
    csv_table(runs / "verdicts.csv",
              ("Policy", "Goals enabled", "Property", "Formula number", "Verdict", "Vacuous"), verdicts)


def main():
    parser = argparse.ArgumentParser(description="Build and audit the private reporting goal experiment.")
    sub = parser.add_subparsers(dest="command", required=True)
    build_parser = sub.add_parser("build", help="Build the six experiment models from corrected E1")
    build_parser.add_argument("source", type=Path, help="Corrected E1 model")
    build_parser.add_argument("output", type=Path, help="Experiment directory")
    audit_parser = sub.add_parser("audit", help="Check the saved MCMAS runs against corrected E1")
    audit_parser.add_argument("runs", type=Path, help="Folder containing the six E2 runs")
    audit_parser.add_argument("e1", type=Path, help="Folder containing the corrected combined E1 export")
    args = parser.parse_args()
    if args.command == "build":
        build(args.source, args.output)
    else:
        audit(args.runs, args.e1)


if __name__ == "__main__":
    main()

