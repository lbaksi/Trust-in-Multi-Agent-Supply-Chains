#compare an independent physical supply-chain simulator with an MCMAS export.
#simulate stock, demand, orders and shipments from all 18 starts.
#project model.info and model.dot onto the same physical variables.
#check the reachable states, distinct transition pairs and physical successors of each exported state.
#print the comparison as JSON.

import argparse
from collections import Counter, defaultdict, deque
from itertools import product
import json
from pathlib import Path
import re

from check_accounting import read_states

RETAIL_ORDERS = ((2,), (1, 2), (0, 1), (0,))
#choose the Distributor order by its own stock and the stored Retailer order
DIST_ORDERS = (((2,), (2,), (2,)),
               ((1,), (1, 2), (2,)),
               ((0,), (0, 1), (1, 2)),
               ((0,), (0,), (0, 1)))
DEMAND = {"low": 1, "medium": 2, "high": 3}
ORDER = {"none": 0, "small": 1, "large": 2}
STOCK = {f"inv{i}": i for i in range(4)}
NEXT_DEMAND = {1: (1, 2), 2: (1, 2, 3), 3: (2, 3)}


#work out the physical successors from the stock and order rules, separately from the MCMAS export
def successors(s):
    phase, demand, r, d, m, r_order, d_order, arrive_r, arrive_d, short = s
    #in communication, choose the next orders without changing stock or pending shipments
    if phase == "comm":
        for order_r, order_d in product(RETAIL_ORDERS[r], DIST_ORDERS[d][r_order]):
            yield ("deliver", demand, r, d, m, order_r, order_d, arrive_r, arrive_d, short)
        return

    #move ordered units out of the stock pile one at a time until it is empty
    #count units filled against the sender stock before delivery, when existing in-transit goods have yet to arrive
    ship_r = sum(1 for unit in range(r_order) if unit < d)
    ship_d = sum(1 for unit in range(d_order) if unit < m)
    #after dispatch and arrivals, apply demand, production and the stock limit to each possible next demand
    balance = r + arrive_r - demand
    for next_demand in NEXT_DEMAND[demand]:
        yield ("comm", next_demand, sorted((0, balance, 3))[1],
               sorted((0, d - ship_r + arrive_d, 3))[1],
               sorted((0, m - ship_d + 1, 3))[1],
               r_order, d_order, ship_r, ship_d, sorted((0, -balance, 2))[1])


#start with the same 18 physical stock combinations and follow each newly reached physical state
def simulate():
    states = {("comm", 2, r, d, m, 0, 0, 0, 0, 0)
              for r, d, m in product(range(1, 4), range(1, 4), range(2, 4))}
    queue = deque(states)
    edges = set()
    while queue:
        source = queue.popleft()
        for target in successors(source):
            edges.add((source, target))
            if target not in states:
                states.add(target)
                queue.append(target)
    return states, edges


#reduce a state from model.info to the variables that describe stock, orders, deliveries and shortage
def project(s):
    env = "Environment."
    return (s[env + "phase"], DEMAND[s[env + "demand_level"]],
            *(STOCK[s[f"{agent}.actual_inventory"]] for agent in ("Retailer", "Distributor", "Manufacturer")),
            *(ORDER[s[env + key]] for key in ("retailer_order", "distributor_order",
                                             "pending_to_retailer", "pending_to_distributor")),
            {"none": 0, "low": 1, "high": 2}[s["Retailer.current_shortage"]])


#follow the exceptional C21 start and count incoming stock on deliveries that use all Distributor stock
def f7_exception_explanation():
    start = ("comm", 2, 3, 1, 2, 0, 0, 0, 0, 0)
    seen = {start}
    queue = deque(seen)
    full_dispatch_arrivals = Counter()
    while queue:
        source = queue.popleft()
        phase, _, _, stock, _, retailer_order, _, _, arrival, _ = source
        #record incoming units on deliveries where the Distributor is using up all of its source stock
        if phase == "deliver" and retailer_order >= stock:
            full_dispatch_arrivals[arrival] += 1
        for target in successors(source):
            if target not in seen:
                seen.add(target)
                queue.append(target)
    return {"reachable_physical_states": len(seen),
            "distributor_stock_counts": dict(sorted(Counter(s[3] for s in seen).items())),
            "arrivals_on_full_dispatch": dict(sorted(full_dispatch_arrivals.items()))}


#compare the simulated states and edges with model.info and model.dot in the selected graph folder
def compare(export):
    projected = {i: project(s) for i, s in read_states(export / "model.info").items()}
    simulated_states, simulated_edges = simulate()
    observed_edges = set()
    reachable_conflicts = 0
    last_source = -1
    by_action = {}
    by_source = defaultdict(set)
    pattern = re.compile(r'^\s*(\d+) -> (\d+)\[label="(.*)"\]')
    #read each joint action and check whether a source and action ever have two different destinations
    with (export / "model.dot").open() as graph:
        for line in graph:
            match = pattern.match(line)
            if not match:
                if " -> " in line:
                    raise ValueError(f"Unrecognised transition record: {line[:120]}")
                continue
            #read a labelled edge from model.dot while the model.info lookup provides its source and destination values
            source, target = int(match[1]), int(match[2])
            if source < last_source:
                raise ValueError("Expected edges grouped by source")
            if source != last_source:
                by_action.clear()
                last_source = source
            #flag a conflict if the same full state and joint action lead to more than one destination
            if by_action.setdefault(match[3], target) != target:
                reachable_conflicts += 1
            pair = (projected[source], projected[target])
            observed_edges.add(pair)
            by_source[source].add(pair[1])
    actual = set(projected.values())
    #compare the possible physical successors separately for each full MCMAS state
    #check successors for every full state so a mismatch cannot be hidden when the projected pairs are combined
    per_source_differences = sum(set(successors(s)) != by_source[i] for i, s in projected.items())
    return {
        "physical_states": len(simulated_states),
        "physical_edges": len(simulated_edges),
        "missing_states": len(simulated_states - actual),
        "unexpected_states": len(actual - simulated_states),
        "missing_edges": len(simulated_edges - observed_edges),
        "unexpected_edges": len(observed_edges - simulated_edges),
        "full_states_with_different_physical_successors": per_source_differences,
        "reachable_same_source_and_action_conflicts": reachable_conflicts,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description="Compare an independent physical supply-chain simulator with an MCMAS export.")
    cli.add_argument("export", type=Path)
    #print the comparison and the zero-stock exception as JSON for the report validation
    result = compare(cli.parse_args().export)
    result["physical_f7_exception"] = f7_exception_explanation()
    print(json.dumps(result, indent=2))
    raise SystemExit(any(value for key, value in result.items() if not key.startswith("physical_")))
