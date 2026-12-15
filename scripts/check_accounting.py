#audit observable stock and transit updates in a complete MCMAS export.
#read model.info and model.dot to check stock, dispatch, receipt, shortage and overflow on each distinct transition pair.
#use the extended checks to test phase timing and reporting.
#print the audit counts and failures

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

AGENTS = ("Retailer", "Distributor", "Manufacturer")
STOCK = {f"inv{i}": i for i in range(4)}
SHIP = {"none": 0, "small": 1, "large": 2}
DEMAND = {"low": 1, "medium": 2, "high": 3}


#read state numbers and agent values from model.info in the saved MCMAS graph export
def read_states(path):
    states = {}
    for line in path.read_text().splitlines():
        if line.startswith("-- State "):
            node = int(line.split()[2])
            states[node] = {}
        elif line.startswith("  Agent "):
            agent = line.split()[1]
        elif "=" in line:
            key, value = line.strip().split("=", 1)
            states[node][f"{agent}.{key}"] = value
    return states


#convert the three stock bands and two pending shipments to unit counts for the stock checks
def physical(state):
    return (
        tuple(STOCK[state[f"{agent}.actual_inventory"]] for agent in AGENTS),
        tuple(SHIP[state[f"Environment.pending_to_{link}"]] for link in ("retailer", "distributor")),
    )


#audit the graph folder selected in Terminal, for example results/core/run_core_1/M1/graph
def main():
    cli = argparse.ArgumentParser(description="Audit observable stock and transit updates in a complete MCMAS export.")
    cli.add_argument("export", type=Path)
    cli.add_argument("model", type=Path)
    cli.add_argument("--extended", action="store_true", help="Include timing and reporting rules")
    cli.add_argument("--balance-discard-mutant", action="store_true",
                     help="Use the balancing residual as the claimed discard and check it against the cap")
    args = cli.parse_args()
    info, dot = (args.export / name for name in ("model.info", "model.dot"))
    states = read_states(info)
    #read model.dot and check each distinct source and destination pair once, even if many actions lead there
    edge_pattern = re.compile(r"^\s*(\d+) -> (\d+)\[")
    with dot.open() as graph:
        #count each source and destination pair once, even if model.dot shows several joint actions between them
        edges = {tuple(map(int, match.groups())) for line in graph if (match := edge_pattern.match(line))}
    if not edges or {s for s, _ in edges} != set(states) or any(t not in states for _, t in edges):
        raise ValueError("Export does not cover every state with a valid outgoing edge")
    checked, failed, discarded_edges = Counter(), Counter(), Counter()
    first = {}
    reporting_cases = Counter()

    #keep the first failing graph edge for each rule so it can be inspected later
    def check(rule, valid, edge):
        checked[rule] += 1
        if not valid:
            failed[rule] += 1
            first.setdefault(rule, edge)

    #compare the state before the transition with the state after it
    for edge in sorted(edges):
        s, t = (states[node] for node in edge)
        phase = s["Environment.phase"]
        stock, arrivals = physical(s)
        #pending shipments in the source state arrive now, while those in the destination state were just dispatched
        next_stock, dispatch = physical(t)
        check("A1", (phase, t["Environment.phase"]) in {("comm", "deliver"), ("deliver", "comm")}, edge)
        for agent in AGENTS:
            check("G2", t[f"{agent}.last_actual_inventory"] == s[f"{agent}.actual_inventory"], edge)
        #when the extended audit is selected, check demand, shortage, messages and orders in the matching phase
        if args.extended:
            shift = abs(DEMAND[s["Environment.demand_level"]] - DEMAND[t["Environment.demand_level"]])
            check("B2", shift == 0 if phase == "comm" else shift <= 1, edge)
            check("C4", t["Retailer.current_shortage"] == "none" or next_stock[0] == 0, edge)
            for sender, receiver in zip(AGENTS, AGENTS[1:]):
                report = f"{sender}.reported_inventory"
                signal = f"Environment.{sender.lower()}_signal"
                received = f"{receiver}.received_report"
                check("G3", t[report] == t[signal] == t[received], edge)
                if phase == "deliver":
                    check("G1_retention", t[report] == s[report], edge)
                    check("G3_delivery_retention", t[signal] == s[signal] and t[received] == s[received], edge)
                    check("mode_intention_retention", all(
                        t[f"{sender}.{key}"] == s[f"{sender}.{key}"]
                        for key in ("communication_mode", "intention")), edge)
                #in communication, reconstruct the expected report from the source stock and the chosen reporting mode
                else:
                    mode = t[f"{sender}.communication_mode"]
                    actual = s[f"{sender}.actual_inventory"]
                    expected = {"truthful": actual, "communicating": actual, "withholding": "no_report"}.get(mode)
                    if mode == "deceptive" and STOCK[actual] > 0:
                        expected = f"inv{STOCK[actual] - 1}"
                    check("report_matches_mode", expected is not None and t[report] == expected, edge)
                    reporting_cases[f"{sender}:{actual}:{t[f'{sender}.intention']}:{mode}"] += 1
            if phase == "deliver":
                for agent in ("retailer", "distributor"):
                    key = f"Environment.{agent}_order"
                    check("F1_retention", s[key] == t[key], edge)
        #count stock plus goods in transit on both sides so a shipment is neither lost nor counted twice
        change = sum(next_stock) + sum(dispatch) - sum(stock) - sum(arrivals)
        if phase == "comm":
            check("A2", stock == next_stock and arrivals == dispatch and
                  s["Environment.demand_level"] == t["Environment.demand_level"], edge)
            check("C2_retention", t["Retailer.current_shortage"] == s["Retailer.current_shortage"], edge)
            check("L4", change == 0, edge)
            continue
        #at delivery, check that the amount sent cannot exceed the outstanding order or stock on hand
        retail, dist, mfr = stock
        demand = DEMAND[s["Environment.demand_level"]]
        consumption = min(demand, retail + arrivals[0])
        out_dist = min(dist, SHIP[s["Environment.retailer_order"]])
        out_mfr = min(mfr, SHIP[s["Environment.distributor_order"]])
        check("D1", dispatch[0] == out_dist, edge)
        check("D2", dispatch[0] <= dist, edge)
        check("E1", dispatch[1] == out_mfr, edge)
        check("E2", dispatch[1] <= mfr, edge)
        shortage = ("none", "low", "high")[min(2, demand - consumption)]
        check("C2_delivery", t["Retailer.current_shortage"] == shortage, edge)
        #work out stock after arrivals, dispatch, sales and production, then apply the capacity limit of three
        available = (retail + arrivals[0] - consumption, dist + arrivals[1] - dispatch[0], mfr + 1 - dispatch[1])
        overflow = tuple(max(0, quantity - 3) for quantity in available)
        for i, agent in enumerate(AGENTS):
            #in the negative control, test whether the apparent discard inferred from final stock agrees with the independently calculated overflow
            if args.balance_discard_mutant:
                claimed = available[i] - next_stock[i]
                check("L3_discard_independent_cap", claimed == overflow[i], edge)
            discarded_edges[agent] += overflow[i] > 0
            check(("C1", "D3_D5", "E3_debit_E4")[i],
                  available[i] >= 0 and next_stock[i] == available[i] - overflow[i], edge)
        check("L4", change == 1 - consumption - sum(overflow), edge)

    #print the checked counts, failures and input fingerprints as JSON so the audit can be traced to its export
    print(json.dumps(dict(
        model_sha256=hashlib.sha256(args.model.read_bytes()).hexdigest(),
        export_sha256={file.name: hashlib.sha256(file.read_bytes()).hexdigest() for file in (dot, info)},
        states=len(states), distinct_edges=len(edges), checks=checked, failures=failed,
        first_failing_edge=first, discarded_edges=discarded_edges,
        **({"reporting_cases": reporting_cases} if args.extended else {}),
    ), indent=2))
    raise SystemExit(bool(failed))


if __name__ == "__main__":
    main()
