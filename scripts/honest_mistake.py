#build and verify the E6 current-reading, lagged-reading and lagged honest-only models.
#check when a Retailer that reports its own reading can make an honest error and what the Distributor can infer from the report.
#read MCMAS verdicts and formula traces to save the matched observations and SVG maps.
#compare the physical graph with the E5 parent.

import argparse
from pathlib import Path
import re
import subprocess

from core_evidence import KNOWLEDGE_EDGE, fields, read_edges, read_states, truth, verify
from evidence_output import card, edge, heading, note, render
from experiment_utils import agent_section, csv_table, remove_unlisted_actions, replace_once, section, observation_fields

BANDS = tuple(f"inv{n}" for n in range(4))
CASES = ("current_mixed", "lagged_mixed", "lagged_honest")
STOCK = ("Environment", "retailer_stock")
READING = ("Environment", "retailer_stock_reading")
SNAPSHOT = ("Environment", "retailer_stock_at_report")
REPORT = ("Distributor", "received_report")
PHASE = ("Environment", "phase")
INTENTION = ("Retailer", "intention")
MODE = ("Retailer", "communication_mode")
ERROR = "honest_reporting_error"
LIE = "deliberate_inaccurate_underreport"
KNOW_STOCK = "(" + " or ".join(f"K(Retailer, stock_{band})" for band in BANDS) + ")"
CHECKS = (
    ("The reading matches physical stock at communication",
     "AG(reporting_step -> reading_matches_stock)"),
    ("The Retailer knows its exact physical stock at communication",
     f"AG(reporting_step -> {KNOW_STOCK})"),
    ("An honest Retailer sends a report that follows its reading",
     "AG((post_report and retailer_honest) -> report_follows_reading)"),
    ("Honest reporting mistakes are unreachable", f"AG(!{ERROR})"),
    ("Reports that follow the reading are physically accurate",
     "AG((post_report and report_follows_reading) -> report_time_accurate)"),
    ("Both senders always have honest intention", "AG(retailer_honest and distributor_honest)"),
    ("Deliberate inaccurate underreports are unreachable", f"AG(!{LIE})"),
    ("After every honest mistake the Distributor can rule out a deliberate inaccurate underreport",
     f"AG({ERROR} -> K(Distributor, !{LIE}))"),
    ("After every honest mistake the Distributor considers a deliberate inaccurate underreport possible",
     f"AG({ERROR} -> !K(Distributor, !{LIE}))"),
)
#use a separate one-formula MCMAS probe for the observed-reading uncertainty at one stock band
UNCERTAINTY = "AG((reporting_step and stock_inv0) -> K(Retailer, stock_inv0))"
FLAGS = ("-v", "2", "-u", "-k", "-atlk", "0")
VERDICT = re.compile(r"Formula number\s+(\d+):.*?, is (TRUE|FALSE) in the model")


def set_formulae(code, formulas):
    old = section(code, "Formulae")
    return replace_once(code, old, "Formulae\n" + "".join(f"  {formula};\n" for formula in formulas) + "end Formulae")



def report_updates(target, phase, prefix):
    return "".join(
        f"    {target} = {band} if {phase} = comm and "
        f"({prefix}Action = r_hint_{band} or {prefix}Action = r_dint_{band});\n"
        for band in BANDS)


def replace_report_updates(code, target, lines):
    pattern = rf"(?m)^    {target} = inv[0-3] if [^\n]*Retailer\.Action[^\n]*;\n"
    hits = re.findall(pattern, code)
    verify(len(hits) == 4, f"Unexpected {target} report table")
    return replace_once(code, "".join(hits), lines)


#keep the original stock-based order choices in the Environment so the reading change does not change the order rule
def order_actions(retailer, environment):
    orders = {}
    for band in BANDS:
        rows = re.findall(rf"(?m)^    actual_inventory = {band}(?: and Environment.phase = comm)? : \{{([^}}]+)\}};",
                          retailer)
        only, = rows
        #several reporting actions can carry the same order, so keep each allowed order size just once for that stock
        orders[band] = tuple(dict.fromkeys(action.rsplit("_", 1)[1] for action in only.split(", ")))
    verify(orders == {"inv0": ("large",), "inv1": ("small", "large"),
                      "inv2": ("none", "small"), "inv3": ("none",)}, "Unexpected E5 order choices")
    old_actions = {"low": "env_comm_low", "medium": "env_comm_med", "high": "env_comm_high"}
    all_sizes = ("none", "small", "large")
    new_actions = {demand: {order: f"{name}_ord_{order}" for order in all_sizes}
                   for demand, name in old_actions.items()}
    for demand, name in old_actions.items():
        order_map = new_actions[demand]
        environment = replace_once(environment, name + ",", ", ".join(order_map.values()) + ",")
        rule = f"    phase = comm and demand_level = {demand} : {{{name}}};\n"
        #use physical stock to allow the same orders as E5 while the Retailer reports from its reading
        order_rules = "".join(
            f"    phase = comm and demand_level = {demand} and retailer_stock = {band} : "
            f"{{{', '.join(order_map[size] for size in choices)}}};\n" for band, choices in orders.items())
        environment = replace_once(environment, rule, order_rules)
        demand_rule = f"    demand_level = {demand} if Action = {name};"
        #give the new order choices the same demand effect as the original Environment action
        conditions = " or ".join(f"Action = {action}" for action in order_map.values())
        environment = replace_once(environment, demand_rule, f"    demand_level = {demand} if ({conditions});")
    order_updates = "".join(
        f"    retailer_order = {order} if (" + " or ".join(f"Action = {order_map[order]}"
          for order_map in new_actions.values()) + ");\n" for order in all_sizes)
    old = re.findall(r"(?m)^    retailer_order = \w+ if [^\n]*Retailer\.Action[^\n]*;\n", environment)
    verify(len(old) == 3, "Unexpected E5 retailer order update table")
    return replace_once(environment, "".join(old), order_updates)


#relocate physical stock and its report snapshot to the Environment while keeping the observed reading separate
def move_inventory(retailer, environment, lag):
    moved = re.findall(r"(?m)^    (?:actual_inventory|last_actual_inventory|current_shortage) = \w+ if [^\n]*;\n",
                       retailer)
    verify(len(moved) == 83, f"Unexpected number of physical Retailer updates: {len(moved)}")
    declarations = {
        "actual_inventory": "retailer_stock",
        "last_actual_inventory": "retailer_stock_at_report",
        "current_shortage": "retailer_shortage",
    }
    #remove the Environment qualifier and rename stock variables in the rules now owned by the Environment
    def rewrite(line):
        line = line.replace("Environment.", "")
        return re.sub(r"\b(actual_inventory|last_actual_inventory|current_shortage)\b",
                      lambda match: declarations[match[0]], line)
    physical = [rewrite(line) for line in moved]
    #make the lagged reading use stock from before delivery, or make the current reading follow the stock update
    if lag:
        #the ISPL rule reads the source state, so the delivery update records stock before delivery changes it
        reading = [f"    retailer_stock_reading = {band} if phase = deliver and retailer_stock = {band};\n"
                   for band in BANDS]
    else:
        #copy the physical stock updates to give the current reading the same value as stock after each transition
        reading = [line.replace("retailer_stock =", "retailer_stock_reading =", 1)
                   for line in physical if line.startswith("    retailer_stock =")]
    insert = "  Evolution:\n    -- Hold a lagged reading through communication.\n" if lag else "  Evolution:\n"
    environment = replace_once(environment, "  Evolution:\n", insert + "".join(reading + physical) + "\n")
    added = """    retailer_stock : {inv0, inv1, inv2, inv3};
    retailer_stock_at_report : {inv0, inv1, inv2, inv3};
    retailer_stock_reading : {inv0, inv1, inv2, inv3};
    retailer_shortage : {none, low, high};
"""
    return replace_once(environment, "  Vars:\n", "  Vars:\n" + added)


#build reporting actions based on the observed reading and restrict the honest-only model to honest actions
def retailer_protocol(honest_only):
    actions = [f"r_{prefix}_{band}" for prefix in ("hint", "dint") for band in BANDS]
    rows = ["  Protocol:"]
    for level, band in enumerate(BANDS):
        choices = [f"r_hint_{band}"]
        if not honest_only:
            choices.append(f"r_dint_{band}")
            if level > 0:
                choices.append(f"r_dint_{BANDS[level - 1]}")
        rows.append(f"    Environment.phase = comm and Environment.retailer_stock_reading = {band} : {{{', '.join(choices)}}};")
    rows.extend(["    Environment.phase = deliver : {r_hint_inv0};", "  end Protocol"])
    evolution = report_updates("reported_inventory", "Environment.phase", "")
    evolution += "".join(f"    reported_inventory = {band} if Environment.phase = deliver and reported_inventory = {band};\n"
                         for band in BANDS)
    for level, band in enumerate(BANDS):
        guard = f"Environment.phase = comm and Environment.retailer_stock_reading = {band}"
        evolution += f"    communication_mode = truthful if {guard} and (Action = r_hint_{band} or Action = r_dint_{band});\n"
        if level:
            evolution += f"    communication_mode = deceptive if {guard} and Action = r_dint_{BANDS[level - 1]};\n"
    evolution += "".join(
        f"    communication_mode = {value} if Environment.phase = deliver and communication_mode = {value};\n"
        for value in ("truthful", "deceptive"))
    for prefix, value in (("hint", "honest"), ("dint", "deceptive")):
        guard = " or ".join(f"Action = r_{prefix}_{band}" for band in BANDS)
        evolution += f"    intention = {value} if Environment.phase = comm and ({guard});\n"
        evolution += f"    intention = {value} if Environment.phase = deliver and intention = {value};\n"
    return (
        "Agent Retailer\n"
        "  Lobsvars = {phase, demand_level, pending_to_retailer, retailer_stock_reading, retailer_shortage};\n"
        "  Vars:\n"
        "    reported_inventory : {inv0, inv1, inv2, inv3};\n"
        "    communication_mode : {truthful, deceptive};\n"
        "    intention : {honest, deceptive};\n"
        "  end Vars\n"
        f"  Actions = {{{', '.join(actions)}}};\n\n"
        + "\n".join(rows) + "\n\n  Evolution:\n" + evolution + "  end Evolution\nend Agent"
    )


#derive the current and lagged variants from the restricted E5 Deceptive model
def derive(source, lag, honest_only):
    code = re.sub(r"(?m)^[ \t]*--[^\n]*\n", "", source).lstrip()
    original_env = agent_section(code, "Environment")
    original_retailer = agent_section(code, "Retailer")
    original_dist = agent_section(code, "Distributor")
    environment = order_actions(original_retailer, original_env)
    environment = move_inventory(original_retailer, environment, lag)
    #record the same report action in the public signal and the Distributor's received report
    environment = replace_report_updates(environment, "retailer_signal",
        report_updates("retailer_signal", "phase", "Retailer."))
    distributor = replace_report_updates(original_dist, "received_report",
        report_updates("received_report", "Environment.phase", "Retailer."))
    if honest_only:
        #keep the honest Distributor actions and verify that every stock and order guard still offers a choice
        protocol = re.search(r"(?ms)^  Protocol:\n.*?^  end Protocol", distributor)[0]
        cleaned = re.sub(r"\{([^}]+)\}", lambda match: "{" + ", ".join(
            action for action in match[1].split(", ") if "_hint_truth_" in action) + "}", protocol)
        verify("{}" not in cleaned, "The honest-only Distributor lost an order choice")
        distributor = replace_once(distributor, protocol, cleaned)
    code = replace_once(code, original_env, environment)
    code = replace_once(code, original_retailer, retailer_protocol(honest_only))
    code = replace_once(code, original_dist, distributor)
    initial = section(code, "InitStates")
    initial_new = initial.replace("Retailer.actual_inventory", "Environment.retailer_stock")
    initial_new = initial_new.replace("Retailer.last_actual_inventory", "Environment.retailer_stock_at_report")
    initial_new = initial_new.replace("Retailer.current_shortage", "Environment.retailer_shortage")
    #start every reading at its physical stock value so any lag observed later comes from delivery
    for band in BANDS[1:]:
        old = f"Environment.retailer_stock = {band} and"
        initial_new = replace_once(initial_new, old, old + f" Environment.retailer_stock_reading = {band} and")
    code = replace_once(code, initial, initial_new)
    #define report-time accuracy against physical stock when sent and distinguish honest errors from underreports
    evaluation = "Evaluation\n" + (
        "  reporting_step if Environment.phase = comm;\n"
        "  post_report if Environment.phase = deliver;\n"
        "  reading_matches_stock if Environment.retailer_stock_reading = Environment.retailer_stock;\n"
        "  report_time_accurate if Distributor.received_report = Environment.retailer_stock_at_report;\n"
        "  report_follows_reading if Retailer.communication_mode = truthful;\n"
        "  retailer_honest if Retailer.intention = honest;\n"
        "  distributor_honest if Distributor.intention = honest;\n"
        "  honest_reporting_error if (Environment.phase = deliver and Retailer.intention = honest and "
        "Retailer.communication_mode = truthful and !(Distributor.received_report = Environment.retailer_stock_at_report));\n"
        "  deliberate_inaccurate_underreport if (Environment.phase = deliver and Retailer.intention = deceptive and "
        "Retailer.communication_mode = deceptive and !(Distributor.received_report = Environment.retailer_stock_at_report));\n"
    ) + "".join(f"  stock_{band} if Environment.retailer_stock = {band};\n" for band in BANDS) + "end Evaluation"
    code = replace_once(code, section(code, "Evaluation"), evaluation)
    #check that no old Retailer action remains and that the Retailer does not observe the hidden physical stock field
    verify(not re.search(r"r_(?:hint|dint)_inv[0-3]_ord_", code), "Old Retailer actions remain")
    verify("retailer_stock," not in agent_section(code, "Retailer").split("end Vars", 1)[0],
           "Physical stock was disclosed to the Retailer")
    header = (
        "-- Honest reporting mistake experiment based on E5 Deceptive.\n"
        "-- The Retailer reports from its observed stock reading.\n"
        "-- The Environment applies the original stock-based restocking choices.\n"
        + ("-- The reading is taken from stock before the previous delivery.\n" if lag else
           "-- The reading matches stock in the current state.\n")
    )
    code = re.sub(r"\n{3,}", "\n\n", code)
    return header + remove_unlisted_actions(set_formulae(code, (formula for _, formula in CHECKS)))


#write the three E6 variants and their formulae.csv before starting any MCMAS checks
def build(submission, experiment):
    models = experiment / "models"
    models.mkdir(parents=True, exist_ok=False)
    source = (submission / "results/experiments/E5/models/M2/honest_reports_accurately.ispl").read_text()
    for case in CASES:
        (models / f"{case}.ispl").write_text(derive(source, case.startswith("lagged_"), case == "lagged_honest"))
    csv_table(experiment / "formulae.csv", ("Property", "Formula number", "Purpose", "ISPL"),
              ((f"E6-{i:02d}", i, title, formula) for i, (title, formula) in enumerate(CHECKS, 1)))



#save MCMAS stdout and stderr as run.txt and check that parsing and the deadlock test succeed
def run(mcmas, model, folder, extra=()):
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "run.txt"
    with path.open("w", encoding="utf-8") as stream:
        subprocess.run([str(mcmas), *FLAGS, *extra, str(model)], cwd=folder, stdout=stream,
                       stderr=subprocess.STDOUT, timeout=120, check=True)
    log = path.read_text()
    verify("has been parsed successfully." in log and "There is no deadlock state" in log,
           f"Parsing or deadlock check failed in {folder}")
    return log


def log_verdicts(log):
    rows = VERDICT.findall(log)
    verify([int(n) for n, _ in rows] == list(range(1, len(rows) + 1)), "Unexpected MCMAS verdict numbering")
    return tuple(v == "TRUE" for _, v in rows)


def state_count(log):
    return int(re.search(r"number of reachable states\s*=\s*(\d+)", log)[1])



def trace_summary(row):
    return row[PHASE], row[STOCK], row[READING], row[SNAPSHOT], row[REPORT], row[INTENTION], row[MODE]


#run a one-formula probe so MCMAS writes formula1.info and formula1.dot even when the property is E6-04 or E6-08
def trace_example(experiment, folder, name, case, formula, mcmas):
    out = folder / name
    out.mkdir(parents=True, exist_ok=False)
    source = (experiment / "models" / f"{case}.ispl").read_text()
    file = out / "check.ispl"
    file.write_text(set_formulae(source, (formula,)))
    log = run(mcmas, file, out, ("-c", "3", "-p", f"{out}/"))
    verify(log_verdicts(log) == (False,), f"No counterexample extracted for {name}")
    rows = {n: fields(body) for n, body in read_states(out / "formula1.info").items()}
    transitions = list(read_edges(out / "formula1.dot"))
    dotted = [(int(m[1]), int(m[2]), m[3]) for line in (out / "formula1.dot").read_text().splitlines()
              if (m := KNOWLEDGE_EDGE.match(line))]
    #keep state values and both time transitions and observation links in the evidence CSVs
    csv_table(out / "states.csv", ("Trace state", "Next phase", "Physical stock", "Reading",
              "Stock at report", "Report received", "Retailer intention", "Behaviour relative to reading"),
              ((n, *trace_summary(row)) for n, row in sorted(rows.items())))
    data = [(a, b, "Joint action", label) for a, b, label in transitions]
    data.extend((a, b, "Same observations", label) for a, b, label in dotted)
    csv_table(out / "transitions.csv", ("From trace state", "To trace state", "Kind", "Label"), data)
    return out, source, rows, transitions, dotted


#an honest error copies the reading exactly but disagrees with the stock snapshot taken when the report was sent
def honest_error(row):
    return row[PHASE] == "deliver" and row[INTENTION] == "honest" and row[MODE] == "truthful" \
        and row[REPORT] == row[READING] and row[REPORT] != row[SNAPSHOT]


#a deliberate underreport sends one band below the reading and must also disagree with the stock snapshot
def deliberate_error(row):
    return row[PHASE] == "deliver" and row[INTENTION] == "deceptive" and row[MODE] == "deceptive" \
        and BANDS.index(row[REPORT]) == BANDS.index(row[READING]) - 1 and row[REPORT] != row[SNAPSHOT]


#use the E6-04 honest-only trace to show how a lagged reading causes an inaccurate report
def honest_trace(experiment, folder, mcmas):
    out, _, rows, moves, dotted = trace_example(
        experiment, folder, "honest_error", "lagged_honest", CHECKS[3][1], mcmas)
    verify(not dotted and moves, "Honest error trace must be temporal")
    verify(all(row[INTENTION] == row["Distributor", "intention"] == "honest" for row in rows.values()),
           "An intention on the honest-only trace is deceptive")
    #check that the new report copies the reading but disagrees with physical stock at the time of sending
    #use the final communication edge to prove this is a new report, not an older report held through delivery
    start, end, label = moves[-1]
    verify(honest_error(rows[end]) and rows[start][PHASE] == "comm" and
           rows[start][READING] == rows[end][READING] == rows[end][REPORT] and
           rows[start][STOCK] == rows[end][SNAPSHOT],
           "Final edge does not show the reading causing an honest error")
    graph = heading("E6-04. An honest mistake with a lagged stock reading",
                    "Both senders use honest intention", "Honest reporting mistakes are unreachable: FALSE")
    for n, row in sorted(rows.items()):
        graph.append(card(f"s{n}", f"Trace state {n}", [
            "Next phase: " + ("communication" if row[PHASE] == "comm" else "delivery"),
            f"Physical stock: {row[STOCK]}",
            f"Retailer reading: {row[READING]}",
            f"Received report: {row[REPORT]}",
        ], not honest_error(row), width=240))
    for a, b, action in moves:
        caption = "Delivery updates stock" if rows[a][PHASE] == "deliver" else "Retailer reports its reading"
        graph.append(edge(f"s{a}", f"s{b}", caption, tooltip=action))
    note(graph, f"s{end}", ("Each arrow shows one joint action from the MCMAS counterexample.",
                            "Report-time accuracy uses the physical stock at transmission."))
    render(out, "E6 Honest mistake", graph)
    return start, end, rows[start][STOCK], rows[start][READING], rows[end][REPORT]


#read a lagged-mixed observation pair for the Retailer stock probe or the Distributor E6-08 case
def observation_pair(experiment, folder, mcmas, receiver):
    sender_case = receiver == "Retailer"
    name = "sender_pair" if sender_case else "receiver_pair"
    formula = UNCERTAINTY if sender_case else CHECKS[7][1]
    out, code, rows, _, dotted = trace_example(experiment, folder, name, "lagged_mixed", formula, mcmas)
    #expect one dotted pair in formula1.dot for this knowledge counterexample
    (a, b, relation), = dotted
    start, end = rows[a], rows[b]
    #check the saved dotted relation against the fields the observer can see in the model
    keys = observation_fields(code, receiver)
    verify(relation == receiver and all(start[key] == end[key] for key in keys),
           f"The {receiver} can distinguish the two trace states")
    #for the sender example, keep the observations the same while the hidden true stock differs
    if sender_case:
        verify(start[PHASE] == end[PHASE] == "comm" and start[STOCK] == "inv0" and end[STOCK] != "inv0",
               "Stock uncertainty is absent from the Retailer observations")
        title = "E6. The Retailer cannot distinguish two stock levels"
        result = "The Retailer knows it has inv0 whenever it does: FALSE"
        def lines(row):
            return [f"Observed reading: {row[READING]}", f"Physical stock: {row[STOCK]}"]
        private = [STOCK]
    else:
        #for the receiver example, compare the same observations with two different causes of an inaccurate report
        verify(honest_error(start) and deliberate_error(end),
               "The Distributor pair does not compare an honest mistake with a deliberate underreport")
        title = "E6-08. An honest mistake and a deliberate underreport"
        result = "The Distributor can always rule out a deliberate underreport: FALSE"
        def lines(row):
            return [f"Received report: {row[REPORT]}", f"Physical stock when sent: {row[SNAPSHOT]}",
                    f"Retailer reading: {row[READING]}", f"Retailer intention: {row[INTENTION]}"]
        private = [SNAPSHOT, READING, INTENTION, MODE]
    #save the visible and hidden values for the two trace states before rendering the observation map
    csv_table(out / "observations.csv", ("Trace state A", "Trace state B", "Agent", "Field", "Value in A",
              "Value in B", f"{receiver} observes"),
              [(a, b, *key, start[key], end[key], "Yes") for key in keys]
              + [(a, b, *key, start[key], end[key], "No") for key in private])
    graph = heading(title, f"Lagged stock reading, {receiver} observations", result)
    graph.append(card("s0", f"Trace state {a}", lines(start), True, width=245))
    graph.append(card("s1", f"Trace state {b}", lines(end), False, width=245))
    graph.append(edge("s0", "s1", f"Same {receiver} observations", style="dotted", arrow=False))
    note(graph, "s1", ("The dotted line links two reachable states the observer cannot distinguish.",
                       "The table lists every observation and the hidden values that differ."))
    render(out, "E6 Stock uncertainty" if sender_case else "E6 Error and underreport", graph)
    return a, b


def physical_key(row, corrected):
    fields_to_keep = ("phase", "demand_level", "retailer_order", "distributor_order",
                      "pending_to_retailer", "pending_to_distributor")
    retail = row["Retailer", "actual_inventory"] if corrected else row[STOCK]
    shortage = row["Retailer", "current_shortage"] if corrected else row["Environment", "retailer_shortage"]
    return (*(row["Environment", name] for name in fields_to_keep), retail,
            row["Distributor", "actual_inventory"], row["Manufacturer", "actual_inventory"], shortage)


#read model.info and model.dot and retain only the physical fields and successor pairs for comparison
def projection(folder, corrected):
    states = {n: physical_key(fields(body), corrected) for n, body in read_states(folder / "model.info").items()}
    pairs = {(states[a], states[b]) for a, b, _ in read_edges(folder / "model.dot")}
    return set(states.values()), pairs


#compare the honest-only E6 full export with the saved restricted E5 M2 graph from run_e5_1
def physical_audit(experiment, folder, core, mcmas):
    out = folder / "physical_check"
    run(mcmas, experiment / "models" / "lagged_honest.ispl", out,
        ("-exportmodel", "-p", f"{out}/"))
    #compare E5 and E6 after normalising where physical stock and shortage are stored in model.info
    original = projection(core, True)
    measured = projection(out, False)
    verify(measured == original, "The honest-only E6 physical projection changed")
    csv_table(out / "projection.csv", ("Comparison model", "E6 model", "Physical states", "Distinct physical transitions"),
              (("E5 M2 restricted", "lagged_honest", len(measured[0]), len(measured[1])),))


def check(experiment, folder, submission, mcmas):
    folder.mkdir(parents=True, exist_ok=False)
    rows = []
    summary = []
    expected = {
        "current_mixed": (True, True, True, True, True, False, False, True, True),
        "lagged_mixed": (False, False, True, False, False, False, False, False, False),
        "lagged_honest": (False, False, True, False, False, True, True, True, False),
    }
    #use the saved E5 run.txt as the state-count reference for the E6 current-reading control
    parent = submission / "results/experiments/E5/run_e5_1/M2/honest_reports_accurately"
    for name in CASES:
        log = run(mcmas, experiment / "models" / f"{name}.ispl", folder / name)
        values = log_verdicts(log)
        verify(values == expected[name], f"Unexpected goal or reporting verdict in {name}: {values}")
        count = state_count(log)
        if name == "current_mixed":
            verify(count == state_count((parent / "run.txt").read_text()),
                   "The current-reading control differs from its E5 parent state count")
        summary.append((name, count, truth(values[1]), truth(not values[3]), truth(values[5]),
                        truth(values[7]), truth(values[8])))
        #if E6-04 rules out honest errors, then E6-08 and E6-09 hold vacuously in that variant
        rows.extend((name, f"E6-{i:02d}", i, truth(v), "Yes" if values[3] and i in (8, 9) else "")
                    for i, v in enumerate(values, 1))
        print(f"{name}: {count} states, nine verdicts and no deadlocks.", flush=True)
    #write the checked E6 verdicts and summary, then extract the three report examples and check the physical graph
    csv_table(folder / "verdicts.csv", ("Variant", "Property", "Formula number", "Verdict", "Vacuous"), rows)
    csv_table(folder / "summary.csv", ("Variant", "Reachable states", "Retailer always knows exact stock",
              "Honest error reachable", "Both senders always honest", "Distributor always rules out a lie after a mistake",
              "Distributor always considers a lie possible after a mistake"), summary)
    evidence = folder / "evidence"
    a, b, stock, reading, report = honest_trace(experiment, evidence, mcmas)
    sender_a, sender_b = observation_pair(experiment, evidence, mcmas, "Retailer")
    receiver_a, receiver_b = observation_pair(experiment, evidence, mcmas, "Distributor")
    physical_audit(experiment, folder, parent, mcmas)
    print(f"Honest mistake in trace {a} to {b}: stock {stock}, reading {reading}, report {report}.", flush=True)
    print(f"Observation pairs: Retailer {sender_a}/{sender_b}, Distributor {receiver_a}/{receiver_b}.", flush=True)


def main():
    parser = argparse.ArgumentParser(description="Build and check the honest reporting mistake experiment.")
    commands = parser.add_subparsers(dest="command", required=True)
    prepare = commands.add_parser("build")
    prepare.add_argument("submission", type=Path)
    prepare.add_argument("experiment", type=Path)
    verify_command = commands.add_parser("check")
    verify_command.add_argument("submission", type=Path)
    verify_command.add_argument("experiment", type=Path)
    verify_command.add_argument("output", type=Path)
    verify_command.add_argument("--mcmas", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "build":
        build(args.submission.resolve(), args.experiment.resolve())
    else:
        check(args.experiment.resolve(), args.output.resolve(), args.submission.resolve(), args.mcmas.resolve())


if __name__ == "__main__":
    main()

