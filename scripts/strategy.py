#build an SVG map and evidence tables for a saved C07 or C08 next-step strategy.
#read the ATL witness and use graph/model.dot to check every legal outcome when the sender fixes the selected action.
#record the joint actions and distinct destination states in CSV and Excel.

import argparse
from collections import defaultdict
from pathlib import Path

from core_evidence import LINKS, MODEL_NAMES, PHASES, formula_record, model_from_run, truth, verify
from evidence_output import card, edge, heading, note, render, workbooks


#check the C07 or C08 witness in atl-strategy/run.txt and read its formula .dot and .info files
def build(run, name, prop, directory):
    run = run.resolve()
    record = formula_record(run, name, prop, "atl-strategy")
    verify(record["verdict"] == "TRUE", f"{name} {prop} has no TRUE strategy result.")
    number = int(record["mcmas_position"])
    link = number - 7
    sender, receiver = LINKS[link]
    model = model_from_run(run, name)
    #match the witness state values to graph/model.info so the trace start can be found in the full export
    local_ids, shown, _ = model.trace("atl-strategy", number)
    source = local_ids[0]
    verify(bool(shown) and all(a == 0 for a, _, _ in shown),
           "Expected a single-source next-step strategy witness.")
    #check that one sender action is fixed throughout the next-step witness
    #split each exported joint action to isolate the sender choice fixed by the strategy
    sender_choices = {action[1:-1].split(";")[link+1] for _, _, action in shown}
    verify(len(sender_choices) == 1, "The strategy witness does not fix one sender action.")
    selected = sender_choices.pop()
    #hold the sender choice fixed in graph/model.dot and collect every legal choice by the other agents, including actions absent from the witness
    complete = [
        (a, b, label) for a, b, label in model.outgoing({source})
        if label[1:-1].split(";")[link+1] == selected
    ]
    matched = {(a, b, label) for a, b, label in complete}
    shown_edges = {(local_ids[a], local_ids[b], label) for a, b, label in shown}
    verify(shown_edges <= matched, "A strategy transition is missing from the full graph.")
    #count distinct resulting states separately from the labelled joint actions that reach them
    destinations = sorted({b for _, b, _ in complete})
    trace_id = {state: local for local, state in local_ids.items()}
    state_rows = []
    groups = defaultdict(list)
    #confirm each possible successor has an accurate report and group states with the same displayed values
    for sid in [source, *destinations]:
        snapshot, report = model.values(sid, link)
        current = model.states[sid][sender, "actual_inventory"]
        phase = PHASES[model.phase[sid]]
        demand = model.states[sid]["Environment", "demand_level"]
        if sid != source:
            verify(snapshot == report, f"The fixed {sender} action fails in state {sid}.")
            groups[phase, demand, snapshot, report].append(sid)
        state_rows.append([trace_id.get(sid), sid, phase, demand, current, snapshot, report, truth(snapshot == report)])
    #keep the original joint action and record whether it appeared in the saved witness
    joint_rows = [
        [trace_id.get(a), trace_id.get(b), a, b, label, truth((a, b, label) in shown_edges)]
        for a, b, label in complete
    ]
    graph = heading(f"{model.label}, {prop}", f"One {sender} strategy from an initial state", "Verdict: TRUE")
    row = state_rows[0]
    graph.append(card("start", f"State 0 (full graph {source})", [
        f"{row[2]}, {row[3]} demand", f"{sender} recorded stock = {row[5]}",
        f"{receiver} received = {row[6]}", f"Report-time accuracy = {row[7]}"
    ], row[7] == "TRUE"))
    destination_nodes = []
    #combine destinations only when their displayed values agree, and keep the full graph IDs in the labels
    for n, ((phase, demand, snapshot, report), members) in enumerate(groups.items(), 1):
        node = f"g{n}"
        destination_nodes.append(node)
        shown_ids = [trace_id[m] for m in members if m in trace_id]
        full_ids = ", ".join(str(m) for m in members)
        lines = [f"Full graph states {full_ids}", f"{phase}, {demand} demand",
                 f"{sender} recorded stock = {snapshot}", f"{receiver} received = {report}",
                 "Report-time accuracy = TRUE"]
        if shown_ids:
            lines.insert(0, "Trace states " + ", ".join(map(str, sorted(shown_ids))))
        count = sum(b in members for _, b, _ in complete)
        graph.append(card(node, f"{len(members)} destination state" + ("s" if len(members) != 1 else ""), lines, True, 262))
        graph.append(edge("start", node, f"{sender} sends {report}\n{count} joint action" + ("s" if count != 1 else "")))
    #explain which start the map shows and how the run.txt verdict covers all starts
    note(graph, destination_nodes[-1], [
        f"The {sender} fixes {selected}. The arrow counts all joint actions under that choice.",
        "Grouped states share the displayed values. The witness illustrates one initial state.",
        "The saved TRUE MCMAS verdict applies to every initial state.",
    ])
    #save the strategy SVG and the state and joint-action CSV and Excel tables
    title = f"{name} {prop} Strategy"
    render(directory, title, graph)
    workbooks(directory, f"{title} Evidence", {
        "States": (("Trace state", "Full graph state", "Phase", "Demand", "Current stock", "Recorded stock",
                    "Received report", "Report-time accuracy"), state_rows, "Checked state values.", (8,)),
        "Joint actions": (("From trace", "To trace", "From full graph", "To full graph", "Original joint action",
                           "Shown by MCMAS"), joint_rows, "Every joint action under the fixed sender choice.", (6,)),
    })
    print(f"{name} {prop}: TRUE. Fixed action {selected}, {len(complete)} joint actions, {len(destinations)} successors.")


def main():
    parser = argparse.ArgumentParser(description="Build an initial next-step strategy map and tables from a saved ATL witness.")
    parser.add_argument("--run", required=True, type=Path)
    parser.add_argument("--model", required=True, choices=tuple(MODEL_NAMES))
    parser.add_argument("--formula", required=True, choices=("C07", "C08"))
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    build(args.run, args.model, args.formula, args.out)


if __name__ == "__main__":
    main()
