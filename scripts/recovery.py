#compare inevitable and strategic recovery for one reporting link.
#read the CTL failure loop and ATL strategy verdict, then use graph/model.dot to check every outcome of a truthful alternative.
#save the map, state and action tables, and recovery bounds by phase.

import argparse
from pathlib import Path

from core_evidence import LINKS, formula_record, model_from_run, recovery as recovery_rows, verify
from evidence_output import card, edge, heading, note, render, workbooks


#pair failure to recover inevitably with the restoring strategy on the same supply-chain link
PAIRS = {"C17": "C19", "C18": "C20"}

HEADINGS = {
    "Recovery checks": ("Model", "Formula pair", "Link", "Inevitable recovery", "Strategic recovery",
                        "Failed communication states", "Failed delivery states", "Bound from communication",
                        "Bound from delivery"),
    "States": ("Model", "Formula pair", "Role", "Trace state", "Full graph state", "Phase",
               "Sender recorded stock", "Receiver report", "Report-time accuracy"),
    "Choices": ("Model", "Formula pair", "Full graph source", "Choice", "Sender action", "Joint actions counted",
                "Distinct destinations", "Accuracy at destination"),
    "Joint actions": ("Model", "Formula pair", "Role", "From full graph", "To full graph", "Original joint action"),
}


#confirm the false CTL and true ATL strategy verdicts from ctl/run.txt and atl-strategy/run.txt
def build(run, name, inevitable, strategic, directory):
    run = run.resolve()
    verify(PAIRS.get(inevitable) == strategic, "Use C17 with C19 or C18 with C20.")
    #read the CTL verdict for inevitable recovery and the ATL verdict for strategic recovery from their own run.txt files
    verify(formula_record(run, name, inevitable, "ctl")["verdict"] == "FALSE",
           f"The saved {inevitable} verdict does not supply a failure cycle.")
    verify(formula_record(run, name, strategic, "atl-strategy")["verdict"] == "TRUE",
           f"The saved {strategic} verdict is not TRUE.")
    #use the CTL formula17 or formula18 loop and the full graph export to check the truthful alternative
    model = model_from_run(run, name)
    pair = f"{inevitable} / {strategic}"
    #select the rows for this formula pair from the shared audit of the saved traces and full graph
    data = {
        key: [row for row in rows if row[1] == pair]
        for key, rows in recovery_rows({name: model}).items()
    }
    #separate the failure loop states from successors that restore accuracy
    comm, deliver, *restored = data["States"]
    verify(comm[5] == "Communication" and deliver[5] == "Delivery", "Expected a communication and delivery loop.")
    link = int(inevitable[1:]) - 17
    sender, receiver = LINKS[link]
    _, safe = data["Choices"]
    title = f"{name} {inevitable}-{strategic} Recovery"
    graph = heading(f"{model.label}, {inevitable} and {strategic}",
                    f"{sender} to {receiver}. Can failure persist, and can the sender restore accuracy?",
                    f"{inevitable} inevitable recovery = FALSE",
                    f"{strategic} strategic recovery = TRUE")
    for node, row in (("comm", comm), ("deliver", deliver)):
        graph.append(card(node, f"State {row[3]} (full graph {row[4]})",
            [f"{row[5]} phase", f"{sender} recorded stock = {row[6]}",
             f"{receiver} received = {row[7]}", "Report-time accuracy = FALSE"], False, 232))
    #group the restored states because their displayed phase, stock and report agree
    report = restored[0][7]
    #check that the recovered states agree on the fields displayed in the map before combining them
    verify(all(row[5:9] == restored[0][5:9] for row in restored), "The recovered states differ on displayed values.")
    ids = [str(row[4]) for row in restored]
    state_lines = ["Full graph states " + ", ".join(ids[:4])]
    state_lines.extend(", ".join(ids[i:i+4]) for i in range(4, len(ids), 4))
    graph.append(card("restored", f"{len(restored)} recovered states", [
        *state_lines, f"{restored[0][5]} phase", f"{sender} recorded stock = {restored[0][6]}",
        f"{receiver} received = {report}", "Report-time accuracy = TRUE",
    ], True, 255))
    #draw one repeating failure choice and all the joint actions under the fixed truthful choice
    repeat = "Withholds" if comm[7] == "no_report" else f"Reports {comm[7]}"
    graph.append(edge("comm", "deliver", repeat + " in communication\nReport held in delivery\n1 selected joint action each",
                      both=True))
    graph.append(edge("comm", "restored", f"{sender} reports {report}\n{safe[5]} joint actions"))
    graph.append("  { rank=same; deliver; restored; }")
    graph.append("  deliver -> restored [style=invis, weight=10];")
    note(graph, "restored", [
        f"The double-headed arrow is the repeating {inevitable} counterexample segment.",
        "The recovery arrow includes all joint actions under the same fixed truthful choice.",
        "The green box lists all states that share the displayed outcome.",
    ])
    #record the loop actions from the CTL trace and the recovery actions from graph/model.dot in the tables
    notes = {
        "Recovery checks": "Failure counts are reachable states. Recovery bounds count transitions.",
        "States": "Cycle states use trace and full-graph IDs. Recovery successors use full-graph IDs.",
        "Choices": "The loop illustrates one joint action. Recovery checks every opposing choice.",
        "Joint actions": "Loop actions come from the CTL trace. Recovery actions come from the full graph.",
    }
    verdicts = {"Recovery checks": (4,5), "States": (9,), "Choices": (8,)}
    #write the recovery CSVs and workbook and render the SVG
    #save the underlying states and joint actions so the two branches can be checked separately
    workbooks(directory, f"{title} Evidence", {
        key: (HEADINGS[key], rows, notes[key], verdicts.get(key, ())) for key, rows in data.items()
    })
    render(directory, title, graph)
    print(f"{name} {inevitable}: FALSE. {strategic}: TRUE. Verified a two-state loop and {safe[5]} recovery transitions.")


def main():
    parser = argparse.ArgumentParser(description="Compare inevitable and strategic recovery on one supply-chain link.")
    parser.add_argument("--run", required=True, type=Path)
    parser.add_argument("--model", required=True, choices=("M2", "M3"))
    parser.add_argument("--inevitable", required=True, choices=tuple(PAIRS))
    parser.add_argument("--strategic", required=True, choices=tuple(PAIRS.values()))
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    build(args.run, args.model, args.inevitable, args.strategic, args.out)


if __name__ == "__main__":
    main()
