#audit the four E1 scenarios from the saved MCMAS export.
#read model.info, model.dot and run.txt to compare the first report under the order-based and signal-based policies.
#check the physical transitions and save the stage outcomes and verdict comparison as CSV.

import argparse
from collections import Counter
from pathlib import Path
import csv
import re
from core_evidence import fields, read_edges, read_states, verify
from experiment_utils import csv_table


#audit E1 using model.info, model.dot and run.txt from the same saved MCMAS run, such as run_e1_2
def audit(run):
    e1 = run.parent
    states = {number: fields(body) for number, body in read_states(run / "model.info").items()}
    edges = list(read_edges(run / "model.dot"))
    log = (run / "run.txt").read_text()
    #check that the MCMAS run log reports no deadlock and that its reachable-state count matches model.info
    verify("There is no deadlock state" in log, 'MCMAS did not report a deadlock-free model')
    verify(int(re.search(r"number of reachable states\s*=\s*(\d+)", log)[1]) == len(states), 'The exported state count differs from the MCMAS log')
    
    #check that each controlled state in model.dot has one outgoing transition
    #expect one successor per state in the controlled E1 export, including the terminal loop
    verify(Counter(a for a, _, _ in edges) == dict.fromkeys(states, 1), 'A controlled E1 state has the wrong number of successors')
    verify(len(set(edges)) == len(edges), 'Duplicate labelled transitions in the export')

    def env(name):
        return "Environment", name

    def stock(agent):
        return agent, "actual_inventory"

    #find the four step 0 configurations and check that they start alike apart from policy and first report
    clock = env("experiment_step")
    inputs = (env("ordering_policy"), env("reporting_scenario"))
    
    #compare the two policies crossed with the two first reports, with all other starting fields equal
    initial = [row for row in states.values() if row[clock] == "step0"]
    verify(len(initial) == len({tuple(row[k] for k in inputs) for row in initial}) == 4, 'The four initial configurations are incomplete')
    verify(len({tuple((k, v) for k, v in row.items() if k not in inputs) for row in initial}) == 1, 'The initial configurations differ in physical or reporting state')
    verify(all(row[env("demand_level")] == "medium" for row in states.values()), 'The experiment demand is not fixed at medium')
    intents = [k for k in states[0] if k[1] == "intention"]
    verify(all(all(row[k] == "honest" for k in intents) for row in states.values()), 'An intention differs between controlled runs')
    units = {"none": 0, "small": 1, "large": 2}
    band = {f"inv{i}": i for i in range(4)}
    orders = {"order_based": (("large","large","large"), ("small","small","large"), ("none","small","large"), ("none","none","small")),
              "signal_based": (("large","large","large","large"), ("large","large","small","small"), ("large","large","small","none"), ("small","small","none","none"))}
    
    #check the selected actions on each exported transition against the fixed stock and reporting rules
    for a, b, label in edges:
        before, after = states[a], states[b]
        verify(all(before[k] == after[k] for k in inputs), 'The experiment configuration changes during a transition')
        verify(after[clock] == "step" + str(min(int(before[clock][-1]) + 1, 7)), 'The experiment clock did not advance correctly')
        _, retail_action, dist_action, mfr_action = label[1:-1].split(";")
        
        #read stock from the source state, before this transition changes shipments or inventory
        r, d, m = (band[before[stock(agent)]] for agent in ("Retailer", "Distributor", "Manufacturer"))
        policy = before[inputs[0]]
        
        #read either the stored report or the stored Retailer order according to the Distributor policy
        index = (band[before[env("retailer_signal")]] if policy == "signal_based"
                 else units[before[env("retailer_order")]])
        expected_order = orders[policy][d][index]
        verify(dist_action == f"d_hint_truth_inv{d}_ord_{expected_order}", 'The Distributor action disagrees with the selected policy')
        report = r - int(r > 0 and before[clock] == "step0" and before[inputs[1]] == "underreport")
        verify(retail_action == f"r_hint_inv{report}_ord_{('large','large','small','none')[r]}", 'The Retailer action disagrees with the experiment settings')
        verify(units[mfr_action.rsplit("_", 1)[1]] == min(m, units[before[env("distributor_order")]]), 'The Manufacturer action disagrees with the distributor order')
        
        #check the stored order and received report after communication, then check shipments and stock after delivery
        if before[env("phase")] == "comm":
            verify(after[env("distributor_order")] == expected_order, 'The stored Distributor order differs from the selected action')
            verify(all(before[stock(agent)] == after[stock(agent)] for agent in ("Retailer", "Distributor", "Manufacturer")), 'Stock changes during communication')
            verify(after["Distributor", "received_report"] == f"inv{report}", 'The received report differs from the selected action')
        else:
            delivery_r = units[before[env("pending_to_retailer")]]
            delivery_d = units[before[env("pending_to_distributor")]]
            dispatch_d = min(d, units[before[env("retailer_order")]])
            dispatch_m = min(m, units[before[env("distributor_order")]])
            verify(units[after[env("pending_to_retailer")]] == dispatch_d, 'The pending Retailer shipment differs from dispatch')
            verify(units[after[env("pending_to_distributor")]] == dispatch_m, 'The pending Distributor shipment differs from dispatch')
            verify(band[after[stock("Retailer")]] == min(3, max(0, r + delivery_r - 2)), 'The Retailer stock update differs from the physical rule')
            verify(band[after[stock("Distributor")]] == min(3, d - dispatch_d + delivery_d), 'The Distributor stock update differs from the physical rule')
            verify(band[after[stock("Manufacturer")]] == min(3, m - dispatch_m + 1), 'The Manufacturer stock update differs from the physical rule')
            verify(after["Retailer", "current_shortage"] == ("none","low","high")[max(0, 2 - r - delivery_r)], 'The Retailer shortage differs from the demand calculation')
            verify(after[env("distributor_order")] == before[env("distributor_order")], 'The Distributor order changes during delivery')
            verify(after["Distributor", "received_report"] == before["Distributor", "received_report"], 'The received report changes during delivery')

    columns = [
        ("Next phase", env("phase")), ("Received report", ("Distributor", "received_report")),
        ("Retailer order", env("retailer_order")), ("Distributor order", env("distributor_order")),
        ("Pending to Retailer", env("pending_to_retailer")), ("Pending to Distributor", env("pending_to_distributor")),
        ("Retailer stock", stock("Retailer")), ("Distributor stock", stock("Distributor")),
        ("Manufacturer stock", stock("Manufacturer")), ("Retailer shortage", ("Retailer", "current_shortage")),
    ]
    #index the measured stages from 0 to 6 using the states in model.info
    keyed = {(row[inputs[0]], row[inputs[1]], int(row[clock][-1])): (number, row)
             for number, row in states.items() if row[clock] != "step7"}
    verify(len(keyed) == sum(row[clock] != "step7" for row in states.values()) == 28, 'A measured stage is missing or repeated')
    verify(set(step for _, _, step in keyed) == set(range(7)), 'The export does not cover steps 0 to 6')
   
    #check whether an underreport changes the physical outcomes when the Distributor uses the stored order
    #leave the received report out of this comparison so we can test whether the other outcomes stay the same
    physical = [k for _, k in columns if k != ("Distributor", "received_report")]
    for step in range(7):
        a = keyed["order_based", "accurate", step][1]
        b = keyed["order_based", "underreport", step][1]
        verify(all(a[k] == b[k] for k in physical), 'The order-based scenarios differ in physical results')

    #save the report, orders, shipments, stock and shortage by stage in stage_results.csv
    csv_table(run / "stage_results.csv", ("Policy", "First report", "Step", "State", *(label for label, _ in columns)),
              ((policy, report, step, number, *(row[k] for _, k in columns))
               for (policy, report, step), (number, row) in sorted(keyed.items())))

    #read the 40 numbered verdicts from run.txt and match them to the E1 formulae.csv register
    verdicts = dict(re.findall(r"Formula number\s+(\d+):.*?, is (TRUE|FALSE) in the model", log))
    checks = list(csv.DictReader((e1 / "formulae.csv").open(newline="")))
    verify(len(verdicts) == len(checks) == 40, 'The E1 formula list or its verdict log is incomplete')
    rows = []
    targets = {
        "exp_order_small": (env("distributor_order"), "small"),
        "distributor_orders_large": (env("distributor_order"), "large"),
        "exp_incoming_small": (env("pending_to_distributor"), "small"),
        "exp_incoming_large": (env("pending_to_distributor"), "large"),
        "exp_distributor_inv0": (stock("Distributor"), "inv0"),
        "exp_distributor_inv1": (stock("Distributor"), "inv1"),
        "exp_distributor_inv2": (stock("Distributor"), "inv2"),
        "exp_manufacturer_inv1": (stock("Manufacturer"), "inv1"),
        "exp_manufacturer_inv2": (stock("Manufacturer"), "inv2"),
        "!retailer_current_shortage_exists": (("Retailer", "current_shortage"), "none"),
    }
    #use the named state and stage in each formula to check what the exported values show
    for item in checks:
        policy, report = item["Configuration"].rsplit("_", 1)
        formula = item["Formula"]
        #use the stage and proposition named in formulae.csv to check the corresponding verdict in run.txt
        stage = int(re.search(r"exp_step([1-6])", formula)[1])
        row = keyed[policy, report, stage][1]
        if "EF(" in formula:
            observed = True
        else:
            target = formula.rsplit("->", 1)[1].strip().removesuffix(");")
            if target == "retailer_behaviour_truthful":
                observed = row["Retailer", "communication_mode"] == "truthful"
            elif target == "retailer_underreports":
                actual = row["Retailer", "last_actual_inventory"]
                sent = row["Retailer", "reported_inventory"]
                observed = band[actual] - band[sent] == 1
            else:
                key, expected = targets[target]
                observed = row[key] == expected
        verdict = verdicts[item["Formula number"]]
        verify(verdict == ("TRUE" if observed else "FALSE"), f'A checked verdict disagrees with the exported state for {item["Property"]}')
        rows.append([*item.values(), "TRUE", verdict])
    
    #write verdict_comparison.csv for the earlier expectation and the corrected MCMAS result
    csv_table(run / "verdict_comparison.csv", (*checks[0], "October verdict", "Corrected verdict"), rows)
    print(f"Verified {len(states)} states, {len(edges)} labelled transitions and all four start configurations.")
    print(f"October expectations rechecked: {Counter(verdicts.values())}.")
    for policy, report in sorted((a, b) for a, b, c in keyed if c == 0):
        rows = [keyed[policy, report, step][1] for step in range(7)]
        print(policy, report, rows[1]["Distributor", "received_report"],
              rows[3][env("distributor_order")], rows[4][env("pending_to_distributor")],
              rows[6][stock("Distributor")], rows[6][stock("Manufacturer")], rows[6]["Retailer", "current_shortage"])



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="MCMAS run folder for the combined E1 model")
    audit(parser.parse_args().run)


if __name__ == "__main__":
    main()
