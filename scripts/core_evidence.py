#read the saved core runs and reconstruct evidence used in the report.
#match numbered formula trace states to graph/model.info by their full values and check the transitions against graph/model.dot.
#use ISPL observation declarations for knowledge checks.
#supply the checked rows to the map and workbook scripts.

from collections import Counter, defaultdict
import csv
import re

STATE = re.compile(r"^-- State (\d+) --[ \t]*$", re.MULTILINE)
EDGE = re.compile(r'^\s*(\d+)\s*->\s*(\d+)\[label="(<[^"]+>)"\]')


#read state numbers and their full values from MCMAS model.info or a formula .info file
def read_states(path):
    blocks = STATE.split(path.read_text())
    return {int(i): tuple(body.split()) for i, body in zip(blocks[1::2], blocks[2::2])}


#turn each agent and variable in the state description into a field that can be compared
def fields(block):
    result = {}
    tokens = iter(block)
    for token in tokens:
        if token == "Agent":
            agent = next(tokens)
        elif "=" in token:
            name, value = token.split("=", 1)
            result[agent, name] = value
    return result


#read labelled transitions from model.dot or a formula .dot file, keeping the original joint action
def read_edges(path):
    with path.open() as stream:
        for line in stream:
            if match := EDGE.match(line):
                yield int(match[1]), int(match[2]), match[3]


MODEL_NAMES = {"M1": "Truthful", "M2": "Deceptive", "M3": "Withheld"}
PHASES = {"comm": "Communication", "deliver": "Delivery"}
LINKS = (("Retailer", "Distributor"), ("Distributor", "Manufacturer"))
KNOWLEDGE_EDGE = re.compile(r'^\s*(\d+)\s*->\s*(\d+)\[label="([^"]+)"[^\n]*style=dotted\]')


def truth(value):
    return "TRUE" if value else "FALSE"


def verify(condition, message):
    if not condition:
        raise ValueError(message)


#bring the selected model, its full graph and its saved MCMAS reports together for the evidence scripts
class CoreModel:
    #saved model export and its formula-level MCMAS records

    def __init__(self, run, models, name):
        self.name = name
        self.label = f"{name} {MODEL_NAMES[name]}"
        self.folder = run / name
        self.model = (models / f"{name}_{MODEL_NAMES[name]}_core.ispl").read_text()
        #use all state values from graph/model.info as the lookup key because formula traces assign their own state numbers
        raw = read_states(self.folder / "graph/model.info")
        self.lookup = {body: state for state, body in raw.items()}
        verify(len(self.lookup) == len(raw), f"Duplicate full-graph state values in {name}")
        self.states = {state: fields(body) for state, body in raw.items()}
        self.phase = {state: row["Environment", "phase"] for state, row in self.states.items()}

    #pick the CTL or ATL folder and read the formula .dot and .info files for the requested property
    def trace(self, stage, number):
        path = self.folder / stage / f"formula{number}.dot"
        #look up each formula state by all its values before checking the extracted links
        ids = {i: self.lookup[body] for i, body in read_states(path.with_suffix(".info")).items()}
        transitions = list(read_edges(path))
        #pick up the observation links in the formula graph as well as its time transitions
        dotted = [
            (int(m[1]), int(m[2]), m[3])
            for line in path.read_text().splitlines()
            if (m := KNOWLEDGE_EDGE.match(line))
        ]
        return ids, transitions, dotted

    def graph(self):
        return read_edges(self.folder / "graph/model.dot")

    #filter graph/model.dot to the requested source states for the full outgoing choices
    def outgoing(self, sources):
        return [edge for edge in self.graph() if edge[0] in sources]

    #use the recorded stock at the time of the report and what the receiver got on this link
    def values(self, state, link):
        sender, receiver = LINKS[link]
        row = self.states[state]
        return row[sender, "last_actual_inventory"], row[receiver, "received_report"]

    #read the ISPL observation declarations for comparisons of what a receiver can see
    def observed(self, receiver):
        agent = self.model.split(f"Agent {receiver}\n", 1)[1].split("end Agent", 1)[0]
        env = self.model.split("Agent Environment\n", 1)[1].split("end Agent", 1)[0]
        local = re.search(r"(?ms)^\s*Vars:\n(.*?)^\s*end Vars", agent)[1]
        lobs = re.search(r"Lobsvars\s*=\s*{([^}]+)}", agent)[1].split(",")
        public = re.search(r"(?ms)^\s*Obsvars:\n(.*?)^\s*end Obsvars", env)
        names = r"(?m)^\s*(\w+)\s*:"
        common = re.findall(names, public[1]) if public else []
        return (
            [("Environment", key) for key in dict.fromkeys(common + [x.strip() for x in lobs])]
            + [(receiver, key) for key in re.findall(names, local)]
        )


#use ctl/formula3.dot and formula3.info to compare report-time and current accuracy for C03
def current_accuracy(models):
    result = {"Comparison": []}
    for model in models.values():
        ids, transitions, _ = model.trace("ctl", 3)
        outgoing = set(model.outgoing(set(ids.values())))
        verify(all((ids[a], ids[b], label) in outgoing for a, b, label in transitions),
               f"C03 trace edges differ from the {model.name} export")
        rows = []
        for local, state in ids.items():
            snapshot, report = model.values(state, 0)
            stock = model.states[state]["Retailer", "actual_inventory"]
            phase = PHASES[model.phase[state]]
            report_ok, current_ok = truth(snapshot == report), truth(stock == report)
            rows.append([local, state, phase, snapshot, stock, report, report_ok, current_ok])
            result["Comparison"].append([
                model.label, local, state, phase, f"{snapshot} / {stock}", report,
                f"{report_ok} / {current_ok}",
            ])
        result[model.label] = rows
    return result


#use atl-strategy/formula7.dot and formula7.info to identify the fixed sender action for C07
def initial_strategy(model):
    #read the one-step ATL witness to see which Retailer action the strategy fixes
    ids, edges, _ = model.trace("atl-strategy", 7)
    selected, = {label[1:-1].split(";")[1] for _, _, label in edges}
    #check that the saved witness covers all full graph outcomes under that fixed action
    complete = Counter((a,b,label) for a,b,label in model.outgoing({ids[0]})
                       if label[1:-1].split(";")[1] == selected)
    verify(complete == Counter((ids[a], ids[b], label) for a,b,label in edges),
           "C07 witness differs from the fixed-action successors in the export")
    states, actions = [], []
    for local, state in ids.items():
        snapshot, report = model.values(state, 0)
        verify(snapshot == report, f"Inaccurate successor for C07 at {state}")
        states.append([local, state, PHASES[model.phase[state]],
                       model.states[state]["Environment", "demand_level"], snapshot, report, "TRUE"])
    for a,b,label in edges:
        actions.append([a,b,ids[a],ids[b],*label[1:-1].split(";")])
    return selected, {"Strategy states":states, "Joint actions":actions}


#use atl-counterexample/formula9 and formula10 traces to check failed next steps for C09 and C10
def next_step(models, numbers=(9, 10)):
    result = {"C09": [], "C10": [], "Joint actions": []}
    summaries = {"C09": [], "C10": []}
    demand_order = {"low": 0, "medium": 1, "high": 2}
    for model in (models[name] for name in ("M2", "M3") if name in models):
        traces = {num: model.trace("atl-counterexample", num) for num in numbers}
        #scan the full graph for the starting and failing states once for the selected traces
        cached = model.outgoing({ids[i] for ids, _, _ in traces.values() for i in (0, 1)})
        cached_set = set(cached)
        for num, (ids, edges, _) in traces.items():
            link = num - 9
            prop = f"C{num:02d}"
            #match arrival state, departure state and joint action to verify each trace edge in the full export
            verify(all((ids[a],ids[b],act) in cached_set for a,b,act in edges),
                   f"{model.name} {prop} trace differs from the export")
            #at the failing delivery, count outcomes in model.dot and count the smaller set shown by MCMAS
            source = ids[1]
            #count edges by destination separately from the number of available sender actions
            all_edges = [(b,act) for a,b,act in cached if a==source]
            complete = Counter(b for b,_ in all_edges)
            shown = Counter(ids[b] for a,b,_ in edges if a==1)
            local_ids = {state:i for i,state in ids.items()}
            choices = {act[1:-1].split(";")[link+1] for _,act in all_edges}
            summaries[prop].append((model.label,source,len(choices),sum(complete.values()),len(complete)))
            #list successors by demand and identify the ones found only in the full graph
            ordered = sorted(complete, key=lambda s: demand_order[model.states[s]["Environment","demand_level"]])
            for state in [ids[0],source,*ordered]:
                stock,report = model.values(state,link)
                #check that the failed delivery and all its successors keep the inaccurate or missing report
                verify((stock==report)==(state==ids[0]),f"Unexpected accuracy in {prop} at {state}")
                if state not in local_ids:
                    role = "Full graph only"
                elif state == ids[0]:
                    role = "Initial state"
                elif state == source:
                    role = "Failing delivery state"
                else:
                    role = "Shown successor"
                result[prop].append([
                    model.label,local_ids.get(state),state,PHASES[model.phase[state]],
                    model.states[state]["Environment","demand_level"],stock,report,truth(stock==report),
                    shown[state] if state in complete else None,complete.get(state),role,
                ])
            result["Joint actions"].extend(
                [[model.label,prop,a,b,ids[a],ids[b],act] for a,b,act in edges]
            )
    result["Joint actions"].sort(key=lambda row: (row[1],row[0]))
    return summaries, result


#group states from model.info by what the receiver observes and count accuracy, labels and behaviour
def model_observation_counts(model, link):
    sender, receiver = LINKS[link]
    keys = model.observed(receiver)
    outcomes = defaultdict(Counter)
    labels = defaultdict(Counter)
    #collect counts by intention and reporting mode separately from the receiver observation classes
    combinations = defaultdict(Counter)
    for state, row in model.states.items():
        #build the class key only from fields the receiver can see, then count hidden values within that class
        key = tuple(row[k] for k in keys)
        intention = row[sender, "intention"]
        mode = row[sender, "communication_mode"]
        snapshot, report = model.values(state, link)
        accurate = snapshot == report
        outcomes[key][accurate] += 1
        labels[key][intention] += 1
        combinations[intention,mode][accurate] += 1
    return keys, outcomes, labels, combinations


def check_pair(model, ids, edge, keys):
    a,b,_ = edge
    left,right = model.states[ids[a]],model.states[ids[b]]
    verify(all(left[key]==right[key] for key in keys),f"States {ids[a]} and {ids[b]} have different observations")
    return left,right


#count hidden failures over the full graph for C15 and C16, then read the M2 CTL observation pairs
def failure_knowledge(models):
    result = {"Comparison": [], "M2 state pairs": [], "Shared observations": []}
    for link,(sender,receiver) in enumerate(LINKS):
        number=15+link
        prop=f"C{number}"
        for model in models.values():
            keys,outcomes,_,_=model_observation_counts(model,link)
            #a failure is hidden when its observation class also contains at least one accurate report
            failures=sum(group[False] for group in outcomes.values())
            hidden=sum(group[False] for group in outcomes.values() if group[True])
            explanation={"M1":"Failure is unreachable","M2":"An inventory report can hide failure",
                         "M3":"All failures have no_report"}[model.name]
            if model.name=="M1":
                verify(failures==0,"M1 has a reachable report-time failure")
            if model.name=="M3":
                verify(all((s!=r)==(r=="no_report") for s,r in
                           (model.values(n,link) for n in model.states)),"M3 failure and no_report differ")
            result["Comparison"].append(
                [prop,model.label,f"{sender} → {receiver}",truth(hidden==0),len(model.states),failures,hidden,explanation]
            )
            if model.name!="M2":
                continue
            #use ctl/formula15 or formula16 to show two states the receiver cannot separate by its observations
            ids,_,dotted=model.trace("ctl",number)
            edge,=dotted
            left,right=check_pair(model,ids,edge,keys)
            for a,role in zip(edge[:2],("Reachable failure","Indistinguishable alternative")):
                state=ids[a]
                stock,report=model.values(state,link)
                result["M2 state pairs"].append(
                    [prop,role,a,state,PHASES[model.phase[state]],stock,report,truth(stock==report)]
                )
            result["Shared observations"].extend(
                [[prop,receiver,agent,key,left[agent,key],right[agent,key]] for agent,key in keys]
            )
    return result


#recognise a truthful reporting action for this link from the action name in model.dot
def recovery_choice(model, link, act, stock):
    prefix="r" if link==0 else "d"
    mode="truth_" if model.name=="M2" and link==1 else ""
    return any(act.startswith(f"{prefix}_{intent}_{mode}{stock}_ord_") for intent in ("hint","dint"))


#use ctl/formula17 and formula18 for the failure loops and the full graph to check truthful recovery
def recovery(models):
    result = {"Recovery checks": [], "States": [], "Choices": [], "Joint actions": []}
    for model in (models[name] for name in ("M2", "M3") if name in models):
        cases=[]
        for link,(sender,receiver) in enumerate(LINKS):
            #find the two-state loop in the saved CTL trace and pick an accurate alternative at communication
            ids, edges, _=model.trace("ctl",17+link)
            #identify the branch that returns to a failed state, since it can repeat without reporting accurately
            return_to=edges[-1][1]
            cycle=[(ids[a],ids[b],act) for a,b,act in edges if a>=return_to]
            verify(len(cycle)==2 and cycle[-1][1]==cycle[0][0],"Expected a two-state recovery counterexample loop")
            ends=[ids[a] for a in range(return_to,max(ids)+1)]
            comm,= [i for i in ends if model.phase[i]=="comm"]
            delivery,= [i for i in ends if model.phase[i]=="deliver"]
            selected,=(act[1:-1].split(";")[link+1] for a,b,act in cycle if a==comm)
            stock=model.states[comm][sender,"actual_inventory"]
            if link==0:
                accurate=re.sub(r"_(?:inv[0-3]|wth)_ord_",f"_{stock}_ord_",selected)
            else:
                accurate=selected.replace("_under_","_truth_") if model.name=="M2" else selected.replace("_wth_","_")
            cases.append((ids,cycle,comm,delivery,selected,accurate))
        accurate_edges=[set(),set()]
        examples=[[],[]]
        cycles={edge for case in cases for edge in case[1]}
        targets=[{n:stock==report for n in model.states for stock,report in [model.values(n,k)]}
                 for k in range(2)]
        sources=set()
        #check every legal outcome under a truthful action and check that failure holds through delivery
        for start,end,act in model.graph():
            sources.add(start)
            cycles.discard((start,end,act))
            verify(model.phase[start]!=model.phase[end],"Phase did not alternate")
            actions=act[1:-1].split(";")
            for k,(sender,_) in enumerate(LINKS):
                if model.phase[start]=="comm":
                    stock=model.states[start][sender,"actual_inventory"]
                    #for each fixed truthful action, check the accuracy of every outcome permitted by the other agents
                    if recovery_choice(model,k,actions[k+1],stock):
                        verify(targets[k][end],f"Accurate reporting did not restore the target at {end}")
                        accurate_edges[k].add(start)
                    if start==cases[k][2] and actions[k+1]==cases[k][5]:
                        examples[k].append((start,end,act))
                elif not targets[k][start]:
                    verify(not targets[k][end],"Report-time failure recovered during delivery")
        verify(sources==set(model.states),"A reachable state has no outgoing transition in the export")
        verify(not cycles,"An extracted recovery cycle is absent from the full graph")
        comm_states={i for i,phase in model.phase.items() if phase=="comm"}
        for k,(ids,cycle,comm,delivery,selected,accurate) in enumerate(cases):
            verify(accurate_edges[k]==comm_states,"A communication state has no verified truthful action")
            verify(all(not targets[k][i] for i in (comm,delivery)),"The cycle contains an accurate state")
            verify(bool(examples[k]),"The selected recovery action has no successors")
            sender,receiver=LINKS[k]
            pair=f"C{17+k} / C{19+k}"
            dests=sorted({b for _,b,_ in examples[k]})
            #a failure can be replaced in one transition at communication, or in two if delivery must finish first
            totals=Counter(model.phase[i] for i,value in targets[k].items() if not value)
            result["Recovery checks"].append(
                [model.label,pair,f"{sender} → {receiver}","FALSE","TRUE",totals["comm"],totals["deliver"],1,2]
            )
            local={state:i for i,state in ids.items()}
            for state in [comm,delivery,*dests]:
                stock,report=model.values(state,k)
                loop=state in (comm,delivery)
                result["States"].append(
                    [model.label,pair,"Failure loop" if loop else "Recovered successor",
                     local[state] if loop else None,state,PHASES[model.phase[state]],stock,report,truth(stock==report)]
                )
            result["Choices"].extend([
                [model.label,pair,comm,"Loop example",selected,1,1,"FALSE"],
                [model.label,pair,comm,"Truthful choice fixed",accurate,len(examples[k]),len(dests),"TRUE"],
            ])
            for name, edges in (("Cycle edge",cycle),("Truthful choice fixed",examples[k])):
                result["Joint actions"].extend([[model.label,pair,name,a,b,act] for a,b,act in edges])
    return result


#compare the I01 to I06 verdicts in formula_mapping.csv with the full graph counts
def intention(models, run):
    result={"Verdicts":[],"Intention and behaviour":[],"Map states":[],"Shared observations":[],"Original trace links":[]}
    with (run/"formula_mapping.csv").open(newline="") as mapping:
        map_rows={(row["model"],row["core_id"]):row for row in csv.DictReader(mapping)}
    for model in (models["M2"],models["M3"]):
        data=[model_observation_counts(model,k) for k in range(2)]
        for k,(sender,receiver) in enumerate(LINKS):
            for (intent,mode),counts in sorted(data[k][3].items()):
                result["Intention and behaviour"].append(
                    [model.label,f"{sender} → {receiver}",intent,mode,counts[True],counts[False],sum(counts.values())]
                )
        for i in range(1,7):
            core=f"I{i:02d}"
            link=(i-1)%2
            sender,receiver=LINKS[link]
            keys,_,classes,combination=data[link]
            mode="truthful" if model.name=="M2" else "communicating"
            #check reporting behaviour for I03 and I04 and the honest intention label for I01 and I02
            if i in (3,4):
                condition=mode.capitalize()+" behaviour"
                counts=[(sum(c.values()),c[False]) for (_,m),c in combination.items() if m==mode]
            else:
                condition="Honest intention label"
                counts=[(sum(c.values()),c[False]) for (intent,_),c in combination.items() if intent=="honest"]
            holds=sum(n for n,_ in counts)
            #for I05 and I06, an honest label is unknown if the same observations also occur with a deceptive label
            fails=sum(n for _,n in counts) if i<5 else sum(c["honest"] for c in classes.values() if c["deceptive"])
            record=map_rows[model.name,core]
            verify(truth(fails==0)==record["verdict"],f"Graph check disagrees with MCMAS for {model.name} {core}")
            result["Verdicts"].append([
                model.label,core,int(record["mcmas_position"]),record["original_full_id"],
                f"{sender} → {receiver}",condition,holds,holds-fails,fails,record["verdict"],
            ])
            if i in (3,4):
                continue
            #use the saved CTL traces for the false intention properties to show a failure or observation pair
            ids,edges,dotted=model.trace("ctl",21+i)
            #a reporting failure uses a temporal edge; a failure to know the label uses a dotted observation link
            if i<=2:
                a,b,_=edges[-1]
                roles=("Before reporting","Honest label and reporting failure")
                stock,report=model.values(ids[b],link)
                verify(stock!=report and model.states[ids[b]][sender,"intention"]=="honest",
                       f"Expected an honest-label reporting failure for {core}")
            else:
                edge,=dotted
                a,b,_=edge
                roles=("Honest intention label","Indistinguishable alternative")
                left,right=check_pair(model,ids,edge,keys)
                verify((left[sender,"intention"],right[sender,"intention"])==("honest","deceptive"),
                       f"Expected different sender intention labels for {core}")
                result["Shared observations"].extend(
                    [[model.label,core,receiver,agent,key,left[agent,key],right[agent,key]] for agent,key in keys]
                )
            for local,role in zip((a,b),roles):
                state=ids[local]
                row=model.states[state]
                stock,report=model.values(state,link)
                result["Map states"].append(
                    [model.label,core,role,local,state,PHASES[model.phase[state]],row[sender,"intention"],
                     row[sender,"communication_mode"],stock,report,truth(stock==report)]
                )
            for relation, group in (("Transition",edges),("Same observations",dotted)):
                result["Original trace links"].extend(
                    [[model.label,core,relation,a,b,ids[a],ids[b],label] for a,b,label in group]
                )
    return result


#look up the formula number in formula_mapping.csv and confirm the verdict in the selected stage run.txt
def formula_record(run, model, core_id, stage):
    #Resolve the core ID and verify the selected saved MCMAS verdict.
    with (run / "formula_mapping.csv").open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            if row["model"] == model and row["core_id"] == core_id:
                break
        else:
            raise ValueError(f"{core_id} is not in the {model} core formula list.")
    number = int(row["mcmas_position"])
    log = (run / model / stage / "run.txt").read_text()
    match = re.search(rf"^\s*Formula number {number}: .*?, is (TRUE|FALSE) in the model\s*$", log, re.M)
    verify(match and match[1] == row["verdict"], f"The {stage} log does not match the mapping for {core_id}.")
    return row


def model_from_run(run, model):
    return CoreModel(run, run.parents[2] / "models", model)
