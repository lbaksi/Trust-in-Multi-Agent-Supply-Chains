#build an SVG map and evidence tables for a false core property.
#read the verdict from the saved run.txt and use formula_mapping.csv to find the numbered formula .info and .dot files.
#match trace states and actions to graph/model.info and graph/model.dot.
#for C09 and C10, check all legal successors of the failed delivery.
#save the checked rows in CSV and Excel, and use Graphviz to render the map.


import argparse
from pathlib import Path

#use core_evidence.py to access constants, functions, and classes for processing MCMAS output and generating evidence
from core_evidence import (
    LINKS, MODEL_NAMES, PHASES, formula_record, model_from_run, next_step, truth, verify,
)

#use evidence_output.py to access functions for generating cards, edges, grouped edges, headings, notes, rendering graphs, and creating workbooks
from evidence_output import card, edge, grouped_edges, heading, note, render, workbooks
#read the saved graph exports under the run folder chosen in Terminal
#for M2 C09, read formula9.dot and formula9.info in M2/atl-counterexample
NEXT_HEADERS = (
    "Model", "Trace state", "Full graph state", "Phase", "Demand", "Recorded stock",
    "Received report", "Report-time accuracy", "Shown delivery transitions",
    "Full graph delivery transitions", "Role in the trace",
)
ACTION_HEADERS = (
    "Model", "Core ID", "From trace", "To trace", "From full graph", "To full graph", "Original joint action",
)
STATE_HEADERS = (
    "Trace state", "Full graph state", "Phase", "Demand", "Sender current stock",
    "Sender recorded stock", "Receiver report", "Report-time accuracy", "Current accuracy",
    "Sender intention label", "Reporting mode", "Displayed target",
)

#count shown joint actions for an arrow label
def transition_label(count):
    return f"{count} shown transition" + ("s" if count != 1 else "")

#check next-step accuracy from every reachable state for C09 and C10
#in M2 C09 the failed delivery is state 1 in the extracted trace and state 298 in the full graph
#use graph/model.dot to find all legal successors of the failed delivery
#use the saved trace to build a map of the failing state and its successors
def next_step_map(model, prop, number, directory):
    summaries, tables = next_step({model.name: model}, numbers=(number,))  
    #state rows for this property
    rows = tables[prop]  
    #original joint actions from the saved trace
    actions = tables["Joint actions"]
    #failing state, sender choices, joint transitions and destinations
    _, failure, choices, transitions, destinations = summaries[prop][0]  
    #use the first reporting link for C09 and the second for C10
    sender, receiver = LINKS[number - 9]  
    title = f"{model.name} {prop} Counterexample"
    graph = heading(f"{model.label}, {prop}",
                    f"Can the {sender} ensure next-step report-time accuracy from every reachable state?",
                    "Verdict: FALSE")
    for _, local, state, phase, demand, stock, report, accuracy, shown, complete, role in rows:
        #show both state numbers where possible
        label = (f"State {local} (full graph {state})" if local is not None  
                 else f"Full graph state {state} (full graph only)")
        graph.append(card(f"s{state}", label, [
            f"{phase}, {demand} demand", f"{sender} recorded stock = {stock}",
            f"{receiver} received = {report}", f"Report-time accuracy = {accuracy}"
        ], accuracy == "TRUE"))
    #group labels by full-graph source and destination
    by_edge = grouped_edges([(r[4], r[5], r[6]) for r in actions])  
    first = rows[0][2] 
    #the first row is the trace start, the second gives the stock snapshot and report at the failure
    failed_stock, failed_report = rows[1][5:7]  
    message = (f"{sender} withholds its report" if failed_report == "no_report"
               else f"{sender} reports {failed_report} for {failed_stock} stock")
    graph.append(edge(f"s{first}", f"s{failure}", message,
                      tooltip=" | ".join(by_edge[first, failure])))
    successors = []  
    for row in rows[2:]:
        #rows[2:] are the successor states, shown counts trace actions and total counts full graph actions
        destination, shown, total = row[2], row[8], row[9]  
        successors.append(f"s{destination}")
        if shown:  
            #solid arrow for a destination shown by MCMAS
            graph.append(edge(f"s{failure}", f"s{destination}", transition_label(shown),
                              tooltip=" | ".join(by_edge[failure, destination])))
        else:  
            #dashed arrow for a destination found only in the full graph
            graph.append(edge(f"s{failure}", f"s{destination}", f"{total} full-graph transitions",
                              style="dashed"))
    graph.append("  { rank=same; " + "; ".join(successors) + "; }") 
    graph.append("  " + " -> ".join(successors) + " [style=invis, weight=10];")  
    #count the shown delivery actions across all destinations for the map note
    shown_total = sum(row[8] for row in rows[2:])  
    notes = ["One shown transition is one joint action recorded in the MCMAS counterexample."]
    if any(row[8] == 0 for row in rows[2:]):
        notes.append("A dashed arrow adds a destination from the full graph.")
    notes.append(f"MCMAS shows {shown_total} delivery transitions. The full graph has {transitions} from state {failure}.")
    note(graph, successors[len(successors)//2], notes)
    table_notes = (f"Failing state {failure}. Its {choices} sender actions produce {transitions} joint "
                   f"transitions to {destinations} destinations.")
    #write CSVs and an excel workbook - to be used in the report and for further analysis
    workbooks(directory, f"{model.name} {prop} Evidence", { 
        "States": (NEXT_HEADERS, rows, table_notes, (8,)),
        "Joint actions": (ACTION_HEADERS, actions, "Original labels from the MCMAS counterexample.", ()),
    })
    render(directory, title, graph)  
    print(table_notes)


#choose the variable/check to highlight on the map
def property_target(prop):
    if prop in ("C03", "C04", "C05", "C06"):
        return "Current accuracy"
    if prop in ("I05", "I06"):
        return "Honest intention label"
    return "Report-time accuracy"

#build evidence rows from the matched full-graph states
#compare the received report with stock when sent and with current stock
def witness_rows(model, prop, ids, link):
    sender, receiver = LINKS[link]
    rows = []
    target = property_target(prop)
    for local, state in ids.items():
        values = model.states[state]
        snapshot, report = model.values(state, link)
        #current stock can change after sending
        current = values[sender, "actual_inventory"]  
        #use the snapshot below to tell whether the report matched when it was sent
        #accuracy against the snapshot when sent
        accurate = snapshot == report  
        #use the current stock below to tell whether the same report is still accurate now
        #accuracy against stock in the current state
        current_ok = current == report  
        #pick the value that colours the node for this property
        intention = values[sender, "intention"]
        checked = (current_ok if target == "Current accuracy"
                   else intention == "honest" if target == "Honest intention label" else accurate)
        rows.append([local, state, PHASES[model.phase[state]],
                     values["Environment", "demand_level"], current, snapshot, report,
                     truth(accurate), truth(current_ok), intention,
                     values[sender, "communication_mode"], truth(checked)])
    return rows


#check each labelled trace transition against graph/model.dot
#for dotted edges, use the ISPL declarations to check that the observations agree
def check_trace(model, ids, transitions, dotted):
    checked = set(model.outgoing({ids[a] for a, _, _ in transitions})) if transitions else set()
    verify(all((ids[a], ids[b], act) in checked for a, b, act in transitions),
           "A counterexample transition is missing from the full graph.")
    #record the fields that make an observation pair match
    observations = []  
    for a, b, agent in dotted:
        first, alternative = model.states[ids[a]], model.states[ids[b]]
        for owner, key in model.observed(agent):
            value, other = first[owner, key], alternative[owner, key]
            verify(value == other, f"State {ids[a]} and state {ids[b]} disagree on {owner}.{key}.")
            observations.append([a, b, agent, owner, key, value, other])
    return observations


#write the actual question behind each selected core property
def question_for(prop, sender, receiver):
    if prop in ("C01", "C02"):
        return f"Does the {receiver}'s received report always match the {sender} stock at report time?"
    if prop in ("C03", "C04"):
        return f"Does the {receiver}'s received report always match the {sender}'s current stock?"
    if prop in ("C05", "C06"):
        return f"Does the {receiver} know whenever its received report matches current stock?"
    if prop in ("C13", "C14"):
        return "Can report-time failure be reached from every initial state?"
    if prop in ("C15", "C16"):
        return f"Does the {receiver} know whenever report-time accuracy fails?"
    if prop in ("C17", "C18"):
        return "Must report-time accuracy recover after a failure?"
    if prop in ("I01", "I02"):
        return f"Does an honest {sender} intention label guarantee report-time accuracy?"
    if prop in ("I05", "I06"):
        return f"Does the {receiver} know whenever the {sender} has an honest intention label?"
    return "Extracted counterexample from the saved MCMAS run."
    #for example, C03 in M1 uses ctl/formula3.info for state values and ctl/formula3.dot for the broken path
#build a map from a saved CTL or knowledge counterexample
#match formulaN.info to graph/model.info by all state values
def temporal_or_knowledge(model, prop, number, stage, directory):
    #read state values from .info and edges from .dot
    ids, transitions, dotted = model.trace(stage, number)  
    #verify temporal and dotted edges before drawing
    observations = check_trace(model, ids, transitions, dotted)  
    title = f"{model.name} {prop} Counterexample"
    if prop == "C21":
        question = "Can the Distributor reach zero stock from every initial state?"
    else:
        link = (int(prop[1:]) - 1) % 2
        sender, receiver = LINKS[link]
        question = question_for(prop, sender, receiver)
    graph = heading(f"{model.label}, {prop}", question, "Verdict: FALSE")
    #the C21 export shows a starting state; the separate C21 check searches the full graph from each start
    #for C21 the saved trace has no transitions, show the Distributor stock
    if prop == "C21":  
        rows = [
            [local, state, PHASES[model.phase[state]], model.states[state]["Distributor", "actual_inventory"]]
            for local, state in ids.items()
        ]
        headings = ("Trace state", "Full graph state", "Phase", "Distributor stock")
        for local, state, phase, stock in rows:
            graph.append(card(f"s{local}", f"State {local} (full graph {state})",
                              [f"{phase} phase", f"Distributor stock = {stock}"], stock == "inv0"))
        captions = ["The extracted graph contains no transitions. The verdict is read from the saved run log."]
        displayed = set(ids)
        verdict_columns = ()
    else:
        target = property_target(prop)  
        rows = witness_rows(model, prop, ids, link)
        headings = STATE_HEADERS
        verdict_columns = (8, 9, 12)
        if dotted:  
            a, b, observer = dotted[-1]
            displayed = {a, b}
            captions = [
                f"The dotted line connects states that look the same to the {observer}.",
                "The CSV and Excel tables retain the full trace and all checked observations.",
            ]
            graph.append(f"  {{ rank=same; s{a}; s{b}; }}")
            #the dotted pair shows where knowledge fails; its matching observations are saved separately
        #for I01 and I02= show the final reporting transition
        elif prop in ("I01", "I02") and transitions:  
            displayed = set(transitions[-1][:2])
            captions = ["The map shows the final reporting transition. The tables retain the full trace."]
            #the display selection changes the SVG only; the evidence tables keep all trace rows
        #use the whole saved trace for the other maps
        else:
            displayed = set(ids)  
            captions = ["Each solid arrow groups the joint actions recorded by MCMAS between its two states."]
        for row in rows:
            local, state, phase, demand, current, snapshot, report, accurate, current_ok, intention, mode, checked = row
            if local not in displayed:  
                continue
            phase_label = f"{phase} phase" if dotted else f"{phase}, {demand} demand"
            lines = [phase_label, f"{sender} recorded stock = {snapshot}",
                     f"{receiver} received = {report}"]
            if target == "Current accuracy":  
                lines.extend([f"{sender} current stock = {current}", f"Report-time accuracy = {accurate}"])
            if prop.startswith("I"):  
                lines.extend([f"{sender} intention label = {intention}", f"Reporting mode = {mode}"])
            if target == "Honest intention label":
                lines.append(f"Report-time accuracy = {accurate}")
            lines.append(f"{target} = {checked}")
            graph.append(card(f"s{local}", f"State {local} (full graph {state})", lines, checked=="TRUE"))
    by_state = {row[0]: row for row in rows}  
    for (a, b), labels in grouped_edges(transitions).items():
        if a not in displayed or b not in displayed:
            continue
        caption = transition_label(len(labels))
        #use the source phase to tell a newly sent report from a report that is being held
        #for C03 and C04, label the new report or show that stock changed while the report stayed the same
        if prop in ("C03", "C04"):  
            before, after = by_state[a], by_state[b]
            if before[2] == "Communication":
                caption = f"{sender} reports {after[6]}\n" + caption
            elif before[4] != after[4] and before[6] == after[6]:
                caption = f"Stock changes from {before[4]} to {after[4]}\nReport held\n" + caption
        graph.append(edge(f"s{a}", f"s{b}", caption, tooltip=" | ".join(labels)))
    for a, b, observer in dotted:  
        if a in displayed and b in displayed:
            graph.append(edge(f"s{a}", f"s{b}", f"Same {observer} observations", style="dotted", arrow=False))
    note(graph, f"s{max(displayed)}", captions)
    tables = {"States": (headings, rows, "State IDs are matched by their complete values.", verdict_columns)}
    #keep the full trace in the tables even when the map shows selected states
    #keep all joint actions in the evidence tables
    if transitions:  
        tables["Joint actions"] = (
            ("From trace", "To trace", "From full graph", "To full graph", "Original joint action"),
            [[a, b, ids[a], ids[b], label] for a, b, label in transitions],
            "Original labels and matching full-graph states.", (),
        )
    #save the observation checks for dotted links
    if dotted:  
        tables["Shared observations"] = (
            ("From trace", "To trace", "Receiver", "Observed by", "Field", "From value", "To value"),
            observations, "All values observable by the named receiver.", (),
        )
    #write the CSV and Excel tables and then render the finished map with graphviz
    workbooks(directory, f"{model.name} {prop} Evidence", tables)  
    render(directory, title, graph)  


#use atl-counterexample by default for C09 and C10, ctl for the other properties
#formula_mapping.csv maps the core ID to its MCMAS formula number
def build(run, name, prop, directory, stage=None):
    run = run.resolve()
    stage = stage or ("atl-counterexample" if prop in ("C09", "C10") else "ctl")
    #confirm the verdict in the selected run.txt
    record = formula_record(run, name, prop, stage)  
    verify(record["verdict"] == "FALSE", f"{name} {prop} is TRUE. This command expects a FALSE verdict.")
    number = int(record["mcmas_position"])
    #the C09 row maps to position 9, so the ATL counterexample files are formula9.info and formula9.dot
    #load the ISPL model and index graph/model.info by state values
    model = model_from_run(run, name)  
    print(f"{name} {prop}, MCMAS formula {number}: FALSE")
    #route C09 and C10 through the full successor check because the extracted graph shows only some joint actions
    #follow every legal successor for C09 and C10
    if prop in ("C09", "C10"):  
        verify(stage == "atl-counterexample", f"Use --stage atl-counterexample for {prop}.")
        next_step_map(model, prop, number, directory)
    #draw the relevant states and edges from the CTL trace
    else:  
        temporal_or_knowledge(model, prop, number, stage, directory)
    print(f"Saved SVG, CSV and Excel evidence in {directory}")

#read the model, core ID, saved run type and output folder from Terminal

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", required=True, type=Path, help="Saved core run folder")
    parser.add_argument("--model", required=True, choices=tuple(MODEL_NAMES))
    parser.add_argument("--formula", required=True, help="Core ID, for example C03 or I05")
    parser.add_argument("--stage", choices=("ctl", "atl-counterexample"))
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    build(args.run, args.model, args.formula.upper(), args.out, args.stage)

#when run from Terminal, main reads the arguments and calls build
if __name__ == "__main__":
    main()
