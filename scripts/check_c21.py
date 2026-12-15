#check C21 from each ISPL initial state against the saved core exports.

#identify all 18 starts from InitStates and use graph/model.dot to search for a path to zero Distributor stock from each start.
#compare the per-start results with the overall C21 verdict in ctl/run.txt and print the paths as CSV.

import argparse
from collections import deque
import csv
from pathlib import Path
import re
import sys

from core_evidence import CoreModel, MODEL_NAMES, verify

EQUALITY = r"([A-Za-z_]\w*)\.([A-Za-z_]\w*)\s*=\s*([A-Za-z_]\w*)"
STOCKS = (("Retailer", "actual_inventory"), ("Distributor", "actual_inventory"),
          ("Manufacturer", "actual_inventory"))


#turn the equality and logical tests from InitStates and Evaluation into checks on exported state values
def predicate(text):
    #Compile the equality, and, or subset used by the core ISPL predicates.
    text = text.strip().removesuffix(";").strip()
    if not re.fullmatch(rf"(?:{EQUALITY}|\band\b|\bor\b|[()\s])+", text):
        raise ValueError(f"Unsupported ISPL predicate: {text}")
    source = re.sub(EQUALITY, lambda match: f"state[{(match[1], match[2])!r}] == {match[3]!r}",
                    text)
    #compile the ISPL conditions so each exported state can be checked against the same predicate
    code = compile(" ".join(source.split()), "<ISPL predicate>", "eval")
    return lambda state: eval(code, {"__builtins__": {}}, {"state": state})


#search the full model.dot edges from one start and record the shortest path to zero Distributor stock
def shortest_path(start, targets, edges):
    parent = {start: None}
    queue = deque([start])
    while queue:
        node = queue.popleft()
        #save a parent for each discovered state so the first path to zero stock can be reconstructed
        if node in targets:
            path = []
            while node is not None:
                path.append(node)
                node = parent[node]
            return path[::-1]
        for target in edges[node]:
            if target not in parent:
                parent[target] = node
                queue.append(target)
    return []


#check C21 separately for each start using model.info, model.dot and the saved CTL run log
def check(model):
    #take the starting condition and the target of formula 21 from the core ISPL model
    initial = predicate(re.search(r"(?ms)^InitStates\s+(.*?)^end InitStates", model.model)[1])
    formula = re.search(r"(?m)^\s*-- C21 \|[^\n]*\n\s*EF\((\w+)\);", model.model)[1]
    target = predicate(re.search(rf"(?m)^\s*{re.escape(formula)} if ([^;]+);", model.model)[1])
    #use the full initial-state predicate to find the 18 starts in model.info
    starts = sorted((tuple(values[key] for key in STOCKS), state)
                    for state, values in model.states.items() if initial(values))
    verify(len(starts) == len({stocks for stocks, _ in starts}) == 18,
           f"{model.name}: expected one graph state for each of 18 stock combinations")
    targets = {state for state, values in model.states.items() if target(values)}
    verify(targets == {state for state, values in model.states.items()
                       if values["Distributor", "actual_inventory"] == "inv0"},
           f"{model.name}: C21 does not test whether Distributor stock is inv0")
    #make an adjacency list from model.dot, keeping each destination once per source
    #build the reachability graph from model.dot without repeating edges that have different joint action labels
    successors = {state: set() for state in model.states}
    for source, destination, _ in model.graph():
        verify(destination in successors, f"{model.name}: missing successor {destination}")
        successors[source].add(destination)
    verify(all(successors.values()), f"{model.name}: export has states without outgoing transitions")
    edges = {state: sorted(children) for state, children in successors.items()}

    #find out which starts can reach Distributor inv0, then check the combined result against ctl/run.txt
    checks = [(stocks, state, shortest_path(state, targets, edges)) for stocks, state in starts]
    log = (model.folder / "ctl/run.txt").read_text()
    verdicts = re.findall(r"(?m)^\s*Formula number 21:[^\n]*is (TRUE|FALSE) in the model", log)
    #a single start with no path to inv0 makes C21 false, even if all the other starts can reach it
    calculated = "TRUE" if all(path for _, _, path in checks) else "FALSE"
    verify(verdicts == [calculated], f"{model.name}: graph result differs from saved MCMAS C21")
    return [
        (model.name, *stocks, start, "TRUE" if path else "FALSE",
         len(path) - 1 if path else "", ", ".join(map(str, path)))
        for stocks, start, path in checks
    ]


def main():
    parser = argparse.ArgumentParser(description="Check C21 from each ISPL initial state against the saved core exports.")
    parser.add_argument("run", type=Path, help="Directory containing the three saved core exports")
    parser.add_argument("models", type=Path, help="Directory containing the three core ISPL models")
    args = parser.parse_args()

    #print one CSV row per model and start, including the full graph state numbers along the path
    rows = [row for name in MODEL_NAMES for row in check(CoreModel(args.run, args.models, name))]
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("Model", "Retailer stock", "Distributor stock", "Manufacturer stock",
                     "Initial graph state", "Distributor inv0 reachable", "Shortest path length",
                     "Shortest path (graph states)"))
    writer.writerows(rows)


if __name__ == "__main__":
    main()
