#rebuild the core evidence tables from saved MCMAS runs.
#use the numbered formula traces, run logs and full graph exports to check the evidence for each property group.
#write CSV tables and Excel workbooks, then check that the saved sheets contain the same values.

import argparse
from pathlib import Path
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

from core_evidence import (
    CoreModel, MODEL_NAMES, current_accuracy, failure_knowledge, initial_strategy,
    intention, next_step, recovery, verify,
)


from evidence_output import csv_roundtrip


C03_MODEL = (
    "Trace state|Full graph state|Phase|Snapshot|Current stock|Received report|Report-time accuracy|Current accuracy"
)
NEXT_STATE = (
    "Model|Trace state|Full graph state|Phase|Demand|Recorded stock|Received report|Report-time accuracy|"
    "Shown delivery transitions|Full graph delivery transitions|Role in the trace"
)
SCHEMAS = {
    "C03": {
        "Comparison": "Model|Trace state|Full graph state|Phase|Snapshot / current stock|Received report|Report-time / current accuracy",
        **{f"{model} {name}": C03_MODEL for model, name in MODEL_NAMES.items()},
    },
    "C07": {
        "Strategy states": "Trace state|Full graph state|Phase|Demand|Retailer recorded stock|Distributor’s report|Report-time accuracy",
        "Joint actions": "From trace|To trace|From full graph|To full graph|Environment action|Retailer action|Distributor action|Manufacturer action",
    },
    "C09-C10": {
        "C09": NEXT_STATE,
        "C10": NEXT_STATE,
        "Joint actions": "Model|Core ID|From trace|To trace|From full graph|To full graph|Original joint action",
    },
    "C15-C16": {
        "Comparison": "Core ID|Model|Link|Verdict|Reachable states|Failure states|Failures receiver cannot recognise|Result",
        "M2 state pairs": "Core ID|Role|Trace state|Full graph state|Phase|Sender recorded stock|Receiver’s report|Report-time accuracy",
        "Shared observations": "Core ID|Receiver|Agent or Environment|Variable|Failure state value|Alternative state value",
    },
    "C17-C20": {
        "Recovery checks": "Model|Formula pair|Link|Inevitable recovery|Strategic recovery|Failed communication states|Failed delivery states|Bound from communication|Bound from delivery",
        "States": "Model|Formula pair|Role|Trace state|Full graph state|Phase|Sender recorded stock|Receiver’s report|Report-time accuracy",
        "Choices": "Model|Formula pair|Full graph source|Choice|Sender action|Joint actions counted|Distinct destinations|Accuracy at destination",
        "Joint actions": "Model|Formula pair|Role|From full graph|To full graph|Original joint action",
    },
    "I01-I06": {
        "Verdicts": "Model|Core ID|MCMAS position|Full-model ID|Link|Condition|States meeting condition|Consequent holds|Consequent fails|Verdict",
        "Intention and behaviour": "Model|Link|Intention label|Reporting mode|Accurate states|Inaccurate states|Total states",
        "Map states": "Model|Core ID|Role|Trace state|Full graph state|Phase|Sender intention|Reporting mode|Recorded stock|Received report|Report-time accuracy",
        "Shared observations": "Model|Core ID|Receiver|Agent or Environment|Variable|Honest-label state|Alternative state",
        "Original trace links": "Model|Core ID|Relation|From trace|To trace|From full graph|To full graph|Joint action or receiver",
    },
}
FILENAMES = {
    "C03": "C03 Counterexample Tables.xlsx",
    "C07": "M3 C07 Strategy Tables.xlsx",
    "C09-C10": "C09 and C10 Counterexample Tables.xlsx",
    "C15-C16": "C15 and C16 Failure Recognition Tables.xlsx",
    "C17-C20": "C17 to C20 Recovery Evidence.xlsx",
    "I01-I06": "I01 to I06 Intention Evidence.xlsx",
}
SOURCE_NOTE = {
    "C03": "C03 is formula 3 in the saved CTL runs. Current accuracy compares the report to current stock.",
    "C07": "The saved ATL strategy illustrates one start. The MCMAS TRUE verdict covers all starts.",
    "C09-C10": "Delivery counts compare the extracted counterexample with all transitions in the full graph.",
    "C15-C16": "Failure counts are distinct reachable states. M1 has no report-time failure states.",
    "C17-C20": "C17–C18 ask whether recovery is inevitable. C19–C20 ask whether the sender can ensure it.",
    "I01-I06": "Counts are distinct reachable states. I01–I04 check accuracy and I05–I06 check knowledge of intention.",
}


#choose which saved CTL or ATL trace and full graph tables to rebuild for each group
def evidence(group, models, run):
    notes = {}
    
    #use ctl/formula3.dot and formula3.info for the current-stock comparison in all three models
    if group == "C03":
        tables = current_accuracy(models)
    
    #use the M3 atl-strategy/formula7 report and check all outcomes of the fixed action
    elif group == "C07":
        action, tables = initial_strategy(models["M3"])
        notes["Strategy states"] = (f"Fixed Retailer action at the illustrated start is {action}.",)
    
    #use the formula9 and formula10 ATL counterexamples and compare them with graph/model.dot
    elif group == "C09-C10":
        checks, tables = next_step(models)
        for key, cases in checks.items():
            notes[key] = tuple(
                f"{model} state {state}. {actions} sender actions, {edges} full-graph transitions and {outcomes} destinations."
                for model,state,actions,edges,outcomes in cases
            )
    
    #count C15 and C16 failures from full graph states and show the M2 CTL observation pairs
    elif group == "C15-C16":
        tables = failure_knowledge(models)
    
    #use the C17 and C18 CTL loops and the full graph to check the recovery choices and bounds
    elif group == "C17-C20":
        tables = recovery(models)
        notes["Recovery checks"] = ("Bounds give the number of transitions from a failure state.",)
        notes["Choices"] = ("The loop row is one selected joint action. The recovery row includes all opposing choices.",)
    
    #use the intention formula mapping, full graph states and the selected saved CTL traces
    else:
        tables = intention(models, run)
    return tables, notes


def width_for(column, title):
    longest = max((len(str(value)) for value in column if value is not None), default=0)
    if "joint action" in title.lower() and longest > 45:
        return min(109, longest + 9)
    return max(11, min(38, max(longest, len(title) * .62) + 4))


#put the evidence notes, column headings and data rows on a worksheet for this property group
def write_sheet(book, name, title, notes, headings, body):
    sheet = book.create_sheet(name)
    sheet.sheet_view.showGridLines = False
    sheet["A1"] = title
    sheet["A1"].font = Font(name="Arial", bold=True, size=16, color="243B50")
    sheet.row_dimensions[1].height = 26
    for row_number, note in enumerate(notes, 2):
        cell = sheet.cell(row_number, 1, note)
        cell.font = Font(name="Arial", size=10, color="243B50")
        sheet.row_dimensions[row_number].height = 17

    first = len(notes) + 3
    for index, (heading,column) in enumerate(zip(headings,zip(*body)),1):
        cell = sheet.cell(first,index,heading)
        cell.font = Font(name="Arial", size=10, bold=True,color="FFFFFF")
        cell.fill = PatternFill("solid",fgColor="29445D")
        cell.alignment = Alignment(horizontal="center",vertical="center",wrap_text=True)
        sheet.column_dimensions[cell.column_letter].width = width_for(column,heading)
    sheet.row_dimensions[first].height = 37

    for number,row in enumerate(body, first+1):
        verify(len(row)==len(headings),f"Wrong number of columns in {name}")
        sheet.row_dimensions[number].height = 27
        for index,value in enumerate(row,1):
            cell = sheet.cell(number,index,value)
            is_verdict = value in ("TRUE","FALSE","TRUE / TRUE","TRUE / FALSE")
            cell.font = Font(name="Arial",size=10,bold=is_verdict,color="202C38")
            cell.alignment = Alignment(
                horizontal="center" if isinstance(value,int) or is_verdict else "left",
                vertical="center",wrap_text=True,
            )
            if number%2==0:
                cell.fill = PatternFill("solid",fgColor="F4F7FA")
            if is_verdict:
                cell.fill = PatternFill("solid",fgColor="FFE2E2" if "FALSE" in value else "E1F3E6")
    if len(body)>15:
        sheet.freeze_panes=f"A{first+1}"
    return first


#write the analysis CSVs and workbook, such as comparison.csv for C15 and C16
#build each workbook from the checked rows for one formula group, with the same data in CSV
def write_book(group, tables, extra_notes, output):
    workbook = Workbook()
    workbook.remove(workbook.active)
    positions = {}
    for name,spec in SCHEMAS[group].items():
        headings=spec.split("|")
        verify(bool(tables[name]),f"No records for {group} / {name}")
        rows=csv_roundtrip(output/group,name,headings,tables[name])
        notes = (SOURCE_NOTE[group], *extra_notes.get(name,()))
        head = write_sheet(workbook,name,f"{group}  {name}",notes,headings,rows)
        positions[name]=(head,[tuple(headings),*(tuple(row) for row in rows)])
    destination=output/group/FILENAMES[group]
    destination.parent.mkdir(parents=True,exist_ok=True)
    workbook.save(destination)
    
    #reopen the workbook and check its values against the verified rows written from the MCMAS evidence
    with destination.open("rb") as file:
        
        #open the written workbook again and compare its header and data cells against the CSV values
        saved=load_workbook(file,read_only=True,data_only=True)
        try:
            for name,(first,expected) in positions.items():
                actual=list(saved[name].iter_rows(min_row=first,values_only=True))
                verify(actual==expected,f"The saved {name} sheet differs from the input")
        finally:
            saved.close()
    print(destination)


#read the saved mcmas run and output folder and rebuild one formula group or all six groups
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run",type=Path,help="Saved results/core/run_core_1 folder")
    parser.add_argument("output",type=Path,help="Directory for the rebuilt workbooks")
    parser.add_argument("--group",choices=tuple(SCHEMAS),help="One formula group. Omit to build all six.")
    args=parser.parse_args()
    run=args.run.resolve()
    model_dir=run.parents[2]/"models"
    #load the full graph once per selected model so the tables can match local MCMAS trace IDs to full graph states
    models={name:CoreModel(run,model_dir,name) for name in MODEL_NAMES}
    for group in (args.group,) if args.group else SCHEMAS:
        tables, notes=evidence(group,models,run)
        write_book(group,tables,notes,args.output)


if __name__=="__main__":
    main()
