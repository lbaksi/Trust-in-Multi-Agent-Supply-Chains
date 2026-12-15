#build and audit the E5 rule that requires honest senders to report accurately in M2 and M3.
#group saved model.info states by the receiver's observations to check when the remaining possibilities reveal an intention.
#compare verdicts with run.txt and check from model.dot that restricting reports preserves the physical outcomes.
#save counts and examples.

import argparse
from collections import defaultdict
from pathlib import Path
import re
import subprocess

from core_evidence import LINKS, MODEL_NAMES, fields, read_edges, read_states, truth, verify
from evidence_output import card, edge, heading, note, render
from experiment_utils import csv_table, remove_unused_propositions, observation_fields

MODELS = ("M2", "M3")
MODES = ("independent", "honest_reports_accurately")
PHASE = ("Environment", "phase")
SENT = "report_just_sent"
FLAGS = ("-v", "2", "-u", "-k", "-atlk", "0")
VERDICT = re.compile(r"Formula number\s+(\d+):.*?, is (TRUE|FALSE) in the model")



#define the E5 formulas for accurate reports, report failures and what the receiver knows about intention
def checks(sender, receiver, model):
    h = f"{sender.lower()}_intent_honest"
    acc = f"{receiver.lower()}_justified_trust"
    kd = f"K({receiver}, !{h})"
    kh = f"K({receiver}, {h})"
    missing = f"report_missing_at_{receiver.lower()}"
    entries = [
        ("Honest intention always implies report-time accuracy", f"AG({h} -> {acc})"),
        ("After an accurate report the receiver never knows the intention is honest",
         f"AG(({SENT} and {acc}) -> !{kh})"),
        ("After reporting the receiver never knows the intention is deceptive", f"AG({SENT} -> !{kd})"),
        ("Every inaccurate or missing report reveals deceptive intention",
         f"AG(({SENT} and !{acc}) -> {kd})"),
        ("An accurate report is unreachable after communication", f"AG(!({SENT} and {acc}))"),
        ("An inaccurate or missing report is unreachable after communication", f"AG(!({SENT} and !{acc}))"),
    ]
    if model == "M3":
        entries += [
            ("Every missing report reveals deceptive intention", f"AG(({SENT} and {missing}) -> {kd})"),
            ("A missing report is unreachable after communication", f"AG(!({SENT} and {missing}))"),
        ]
    return entries


#decode the reported value from the communication action name; withholding has no stock band
def emitted(action):
    if "_wth_" in action:
        return "no_report"
    stock = int(re.search(r"_inv([0-3])_ord_", action)[1])
    return f"inv{stock - int('_under_' in action)}"


#filter communication choices so an honest action can send only an accurate report
def restrict(code, agent):
    start = code.index("  Protocol:\n", code.index(f"\nAgent {agent}\n"))
    end = code.index("  end Protocol", start)
    rows = re.findall(r"(?m)^    (actual_inventory = (inv[0-3])[^:\n]*) : \{([^}]+)\};", code[start:end])
    verify(len(rows) == (4 if agent == "Retailer" else 10), f"Unexpected protocol for {agent}")
    rewritten = ["  Protocol:\n",
                 "    -- Honest intention permits only a report that matches stock during communication.\n"]
    for guard, stock, names in rows:
        #keep deceptive actions and honest actions with an accurate report; split by phase only if a choice is removed
        allowed = [name for name in names.split(", ") if "_dint_" in name or emitted(name) == stock]
        if ", ".join(allowed) == names:
            rewritten.append(f"    {guard} : {{{names}}};\n")
        else:
            #restrict communication without changing the choices that the same stock guard allows during delivery
            rewritten.extend([
                f"    {guard} and Environment.phase = comm : {{{', '.join(allowed)}}};\n",
                f"    {guard} and Environment.phase = deliver : {{{names}}};\n",
            ])
    return code[:start] + "".join(rewritten) + code[end:]


#build the independent and honest_reports_accurately variants for M2 and M3
def build(submission, experiment):
    (experiment / "models").mkdir(parents=True, exist_ok=False)
    mapping = []
    for model in MODELS:
        source = submission / "models" / f"{model}_{MODEL_NAMES[model]}_core.ispl"
        original = source.read_text()
        atoms = [f"  {SENT} if Environment.phase = deliver;"]
        for _, receiver in LINKS:
            if model == "M3":
                atoms.append(f"  report_missing_at_{receiver.lower()} if {receiver}.received_report = no_report;")
        additions = "\n".join(atoms)
        start = original.index("\nFormulae\n")
        code = original[:start].replace("end Evaluation", additions + "\nend Evaluation", 1)
        code = re.sub(r"\n-- C identifies a core property.*\Z", "\n", code, flags=re.S)
        rows = []
        #map the two reporting links to E5-R and E5-D IDs and record their formula positions
        for link, (sender, receiver) in enumerate(LINKS, 1):
            for i, (purpose, formula) in enumerate(checks(sender, receiver, model), 1):
                name = f"E5-{'R' if link == 1 else 'D'}{i:02d}"
                rows.append(f"  -- {name}\n  {formula};\n")
                mapping.append((model, name, len(rows), sender, receiver, purpose, formula))
        code += "\nFormulae\n" + "".join(rows) + "end Formulae\n"
        code = remove_unused_propositions(code)
        folder = experiment / "models" / model
        folder.mkdir()
        for mode in MODES:
            text = code
            if mode == MODES[1]:
                for sender, _ in LINKS:
                    text = restrict(text, sender)
            #check that the restriction changes only the reporting protocols before saving the variants
            mask = r"(?ms)^  Protocol:\n.*?^  end Protocol"
            verify(re.sub(mask, "", code) == re.sub(mask, "", text),
                   f"The {model} intervention changed code outside the protocols")
            header = (
                "-- Intention and reporting experiment based on the corrected core model.\n"
                "-- The prefix records the intention of the report sent during communication.\n"
                "-- The intention and report hold during delivery.\n"
            )
            (folder / f"{mode}.ispl").write_text(header + text)
    csv_table(experiment / "formulae.csv", ("Model", "Property", "Formula number", "Sender", "Receiver",
                                          "Purpose", "ISPL"), mapping)


#write run.txt for each MCMAS check and export model.info and model.dot for the restricted variants when requested
def run_models(experiment, out, mcmas, export_graphs=True):
    out.mkdir(parents=True, exist_ok=False)
    for model in MODELS:
        for mode in MODES:
            folder = out / model / mode
            folder.mkdir(parents=True)
            source = experiment / "models" / model / f"{mode}.ispl"
            options = ("-exportmodel", "-p", f"{folder}/") if mode == MODES[1] and export_graphs else ()
            with (folder / "run.txt").open("w", encoding="utf-8") as stream:
                subprocess.run([str(mcmas), *FLAGS, *options, str(source)], cwd=folder,
                               stdout=stream, stderr=subprocess.STDOUT, timeout=180, check=True)
            print(f"Ran {model} {mode}.", flush=True)



def graph_states(folder):
    return {n: fields(data) for n, data in read_states(folder / "model.info").items()}


#group exported states by the fields visible to the receiver and collect the possible intention values
def possible_intentions(states, observable, sender):
    classes = defaultdict(set)
    signatures = {}
    #give states the same key when every receiver-visible value agrees, even if the actual intention differs
    for n, row in states.items():
        signatures[n] = tuple(row[key] for key in observable)
        classes[signatures[n]].add(row[sender, "intention"])
    return signatures, classes


#count what the receiver can know just after reporting, using delivery-phase states from model.info
def analyse_link(model, states, sender, receiver, observable):
    signatures, classes = possible_intentions(states, observable, sender)
    h_violation = []
    known_h = []
    known_d = []
    failures = []
    ambiguous = []
    withheld = []
    unknown_w = []
    accurate_reports = []
    for n, row in states.items():
        actual = row[sender, "intention"]
        report = row[receiver, "received_report"]
        #test the report against the sender snapshot at reporting time rather than the stock in the current state
        accurate = report == row[sender, "last_actual_inventory"]
        options = classes[signatures[n]]
        #check honest reporting accuracy across all states before limiting the knowledge counts to post-report states
        if actual == "honest" and not accurate:
            h_violation.append(n)
        if row[PHASE] != "deliver":
            continue
        #the receiver knows the intention is deceptive only when no state in its observation class has an honest label
        if options == {"deceptive"}:
            known_d.append(n)
        if accurate:
            accurate_reports.append(n)
            if options == {"honest"}:
                known_h.append(n)
        else:
            failures.append(n)
            #count a post-report failure as ambiguous if honesty is still possible under the same observations
            if options != {"deceptive"}:
                ambiguous.append(n)
        if report == "no_report":
            withheld.append(n)
            if options != {"deceptive"}:
                unknown_w.append(n)
    #turn each counterexample count into a verdict by checking whether there are any states that violate the property
    verdicts = [not h_violation, not known_h, not known_d, not ambiguous, not accurate_reports, not failures]
    if model == "M3":
        verdicts.extend([not unknown_w, not withheld])
    counts = (len(accurate_reports), len(failures), len(known_h), len(known_d), len(ambiguous),
              len(withheld), len(unknown_w))
    return verdicts, counts, known_d, ambiguous, signatures, classes


def physical(row):
    return (
        *(row["Environment", variable] for variable in ("phase", "demand_level", "retailer_order",
          "distributor_order", "pending_to_retailer", "pending_to_distributor")),
        *(row[agent, "actual_inventory"] for agent in ("Retailer", "Distributor", "Manufacturer")),
        row["Retailer", "current_shortage"],
    )


#match the restricted model.info states to the core by value, then compare their model.dot transitions
def transition_audit(core, revised, before, after):
    #sort all fields before matching E5 states to core states because export numbering and field order can differ
    state_pairs = {tuple(sorted(row.items())): n for n, row in before.items()}
    counterpart = {n: state_pairs[tuple(sorted(row.items()))] for n, row in after.items()}
    kept_states = set(counterpart.values())
    #rewrite E5 source and destination IDs using the core numbering, keeping the exact joint action label
    pending = {(counterpart[a], counterpart[b], act) for a, b, act in read_edges(revised / "model.dot")}
    revised_count = len(pending)
    core_physical = {n: physical(row) for n, row in before.items()}
    new_physical = {core_physical[n] for n in kept_states}
    verify(new_physical == set(core_physical.values()), "The physical reachable states changed")
    physical_edges = set()
    retained_physical = set()
    count = 0
    #walk the core edges, excluding those removed by the honest reporting restriction or from states no longer reached
    for a, b, act in read_edges(core / "model.dot"):
        #collect physical source and destination pairs from the entire core export before filtering any edges
        physical_edge = (core_physical[a], core_physical[b])
        physical_edges.add(physical_edge)
        count += 1
        if a not in kept_states:
            continue
        #read the Retailer and Distributor actions after the Environment action in the joint label
        send_actions = act[1:-1].split(";")[1:3]
        communication = before[a][PHASE] == "comm"
        #at communication, drop an edge if either honest sender reports something other than its source stock
        if communication and any(
            "_hint_" in action and before[a][sender, "actual_inventory"] != before[b][receiver, "received_report"]
            for (sender, receiver), action in zip(LINKS, send_actions, strict=True)
        ):
            continue
        #remove each expected E5 edge from the set so missing edges fail here and extra ones fail at the end
        verify((a, b, act) in pending, "A permitted corrected-core transition is missing from E5")
        pending.remove((a, b, act))
        retained_physical.add(physical_edge)
        #check the label is recorded from the action during communication and that label and report are held during delivery
        for (sender, receiver), action in zip(LINKS, send_actions, strict=True):
            if communication:
                verify(before[b][sender, "intention"] == ("honest" if "_hint_" in action else "deceptive"),
                       "The sender intention does not match its communication action")
            else:
                verify(before[a][sender, "intention"] == before[b][sender, "intention"]
                       and before[a][receiver, "received_report"] == before[b][receiver, "received_report"],
                       "An intention or report changes during delivery")
    #check that the restricted graph adds no transitions and keeps the same physical outcomes
    verify(not pending, "An E5 transition is outside the filtered corrected core graph")
    #compare the physical successor pairs after omitting report, mode and intention fields
    verify(physical_edges == retained_physical, "The physical successor relation changed")
    return count, revised_count, len(new_physical), len(physical_edges)



#draw a matched receiver observation example and save the fields that support the disclosure
def disclosure_map(out, model, rows, original, observable, signature, signatures_before, classes_before,
                   classes_after, witness):
    receiver = "Distributor"
    data = rows[witness]
    alternatives = classes_after[signature]
    prior = classes_before[signature]
    #look for a core state with the same receiver observations that still has an honest explanation
    matches = sorted(n for n, key in signatures_before.items() if signature == key
                     and original[n]["Retailer", "intention"] == "honest")
    verify(alternatives == {"deceptive"} and prior == {"honest", "deceptive"} and matches,
           f"No matched before and after example for {model}")
    number = matches[0]
    title = f"E5 {model} Intention disclosure"
    graph = heading(f"E5 {model}. The received report can reveal intention",
                    "Retailer to Distributor, after communication",
                    "Intention known to be deceptive in the restricted case: TRUE")
    values = [f"Received report: {data[receiver, 'received_report']}",
              f"Stored Retailer order: {data['Environment', 'retailer_order']}"]
    graph.append(card("before", f"Core example state {number}",
                     [*values, "Possible intentions: honest or deceptive"], False, width=260))
    graph.append(card("after", f"E5 example state {witness}",
                     [*values, "Possible intention: deceptive"], True, width=260))
    graph.append(edge("before", "after", "Same Distributor observations", arrow=False, style="dotted"))
    note(graph, "after", ("The dotted line matches observations across two models.",
                        "The table lists the matching observations and the states behind the comparison."))
    render(out, title, graph)
    csv_table(out / f"{model}_observation_comparison.csv", ("Agent", "Field", "Core state", "Core value",
              "E5 state", "E5 value", "Distributor observes"),
              [(*key, number, original[number][key], witness, data[key], "Yes") for key in observable]
              + [("Retailer", "last_actual_inventory", number, original[number]["Retailer", "last_actual_inventory"],
                  witness, data["Retailer", "last_actual_inventory"], "No"),
                 ("Retailer", "intention", number, original[number]["Retailer", "intention"],
                  witness, data["Retailer", "intention"], "No")])
    csv_table(out / f"{model}_possible_intentions.csv", ("Control", "Received report", "Stored Retailer order",
              "Possible intentions", "Honest example state", "Deceptive example state"),
              [
                  ("Independent", data[receiver, "received_report"], data["Environment", "retailer_order"],
                   "honest or deceptive", number,
                   min(n for n, key in signatures_before.items() if key == signature
                       and original[n]["Retailer", "intention"] == "deceptive")),
                  ("Honest reports accurately", data[receiver, "received_report"], data["Environment", "retailer_order"],
                   "deceptive", "", witness),
              ])


#read the core and restricted graph exports and the saved independent and restricted run.txt files
def audit(experiment, out, core_run, graph_run=None):
    #allow the newer verdict run to use the saved graph export from the earlier run when it covers the same model
    graph_run = graph_run or out
    results = []
    summary = []
    graphs = []
    evidence = out / "maps"
    evidence.mkdir(exist_ok=True)
    for model in MODELS:
        core_folder = core_run / model / "graph"
        revised_folder = graph_run / model / MODES[1]
        before = graph_states(core_folder)
        after = graph_states(revised_folder)
        for mode, states in zip(MODES, (before, after), strict=True):
            #check the MCMAS state count and deadlock result against the model.info used for this case
            log = (out / model / mode / "run.txt").read_text()
            num = re.search(r"number of reachable states\s*=\s*(\d+)", log)
            verify(num and int(num[1]) == len(states) and "There is no deadlock state" in log,
                   f"State count or deadlock discrepancy in {model} {mode}")
            code = (experiment / "models" / model / f"{mode}.ispl").read_text()
            predicted = []
            for link, (sender, receiver) in enumerate(LINKS):
                #use the receiving agent observations from ISPL to recompute the verdicts on each link
                keys = observation_fields(code, receiver)
                verdicts, counts, known_d, ambiguous, signatures, classes = analyse_link(
                    model, states, sender, receiver, keys)
                summary.append((model, mode, sender, receiver, len(states), *counts))
                predicted.extend(verdicts)
                #mark implication checks as vacuous when there are no qualifying post-report states in the export
                vacuous = {
                    2: counts[0] == 0,
                    4: counts[1] == 0,
                    7: counts[5] == 0,
                }
                results.extend((model, mode, f"E5-{'R' if link == 0 else 'D'}{i:02d}", truth(value),
                                "Yes" if vacuous.get(i, False) and value else "")
                               for i, value in enumerate(verdicts, 1))
                #select a disclosure example for the Retailer link and save an ambiguous pair if there is one
                if mode == MODES[1] and link == 0:
                    verify(known_d, f"No intention disclosure in {model}")
                    desired = "inv0" if model == "M2" else "no_report"
                    #prefer inv0 with a small order in M2 and a missing report in M3 to illustrate disclosure
                    matching = [n for n in known_d if states[n][receiver, "received_report"] == desired
                                and (model == "M3" or states[n]["Environment", "retailer_order"] == "small")]
                    witness = min(matching or known_d)
                    sig = signatures[witness]
                    base_signatures, base_classes = possible_intentions(before, keys, sender)
                    disclosure_map(evidence, model, states, before, keys, sig, base_signatures, base_classes,
                                   classes, witness)
                    if ambiguous:
                        #also save a state whose observations still admit an honest alternative after the rule change
                        n = min(ambiguous)
                        other = min(i for i, key in signatures.items() if key == signatures[n]
                                    and states[i][sender, "intention"] == "honest")
                        csv_table(evidence / f"{model}_ambiguous_underreport.csv",
                                  ("Agent", "Field", "Underreport state", "Underreport value",
                                   "Honest state", "Honest value"),
                                  [(*key, n, states[n][key], other, states[other][key]) for key in keys
                                   + [(sender, "last_actual_inventory"), (sender, "intention")]])
                    print(f"{model} witness: state {witness}, report {states[witness][receiver, 'received_report']}, "
                          f"stored order {states[witness]['Environment', 'retailer_order']}."
                          f" Ambiguous inaccurate states: {len(ambiguous)}.", flush=True)
            #check that every computed verdict agrees with the numbered verdict in run.txt
            actual = [(int(i), verdict) for i, verdict in VERDICT.findall(log)]
            expected = [(i, truth(value)) for i, value in enumerate(predicted, 1)]
            verify(actual == expected, f"Graph checks differ from MCMAS in {model} {mode}")
        graphs.append((model, len(before), len(after), *transition_audit(core_folder, revised_folder, before, after)))
        print(f"{model}: both verdict sets and the exact filtered graph agree. Physical outcomes match.", flush=True)
    #save the E5 formula verdicts, knowledge counts and graph checks as separate CSVs
    csv_table(out / "verdicts.csv", ("Model", "Mode", "Property", "Verdict", "Vacuous"), results)
    csv_table(out / "knowledge_counts.csv", ("Model", "Mode", "Sender", "Receiver", "Reachable states",
              "Accurate post-report states", "Inaccurate or missing post-report states",
              "Accurate post-report states with known honest intention", "Post-report states with known deceptive intention",
              "Inaccurate or missing states without known deceptive intention", "Missing post-report states",
              "Missing post-report states without known deceptive intention"), summary)
    csv_table(out / "graph_checks.csv", ("Model", "Core states", "E5 states", "Core labelled transitions",
              "E5 labelled transitions", "Shared physical states", "Shared physical source and destination pairs"), graphs)


def main():
    parser = argparse.ArgumentParser(description="Test which private intentions are revealed when honest senders must report accurately.")
    commands = parser.add_subparsers(dest="command", required=True)
    prepare = commands.add_parser("build")
    prepare.add_argument("submission", type=Path)
    prepare.add_argument("experiment", type=Path)
    run = commands.add_parser("run")
    run.add_argument("experiment", type=Path)
    run.add_argument("output", type=Path)
    run.add_argument("--mcmas", required=True, type=Path)
    run.add_argument("--verdicts-only", action="store_true", help="Check formulae without exporting graphs")
    check = commands.add_parser("audit")
    check.add_argument("experiment", type=Path)
    check.add_argument("output", type=Path)
    check.add_argument("core", type=Path)
    check.add_argument("--graphs", type=Path, help="Reuse a saved restricted export of the same graph")
    args = parser.parse_args()
    if args.command == "build":
        build(args.submission.resolve(), args.experiment.resolve())
    elif args.command == "run":
        run_models(args.experiment.resolve(), args.output.resolve(), args.mcmas.resolve(),
                   export_graphs=not args.verdicts_only)
    else:
        audit(args.experiment.resolve(), args.output.resolve(), args.core.resolve(),
              args.graphs.resolve() if args.graphs else None)


if __name__ == "__main__":
    main()

