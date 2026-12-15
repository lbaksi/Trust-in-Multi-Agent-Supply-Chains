#write checked evidence as CSV, Excel and SVG.
#read the CSV and workbook back to verify their values, and use Graphviz to render a new diagram .dot file as SVG.

import csv
from html import escape
import json
import re
import subprocess

from openpyxl import Workbook, load_workbook

from openpyxl.styles import Alignment, Font, PatternFill
from core_evidence import verify


#write a checked state, action or verdict table to Excel with the same fields as the CSV
def write_table(sheet, title, note, headings, rows, widths, centre=(), verdicts=()):
    sheet.sheet_view.showGridLines = False
    sheet["A1"] = title
    sheet["A1"].font = Font(name="Arial", size=16, bold=True, color="243B50")
    sheet["A2"] = note
    sheet["A2"].font = Font(name="Arial", size=10, color="243B50")
    sheet.row_dimensions[1].height = 24
    sheet.row_dimensions[2].height = 20

    for col, width in enumerate(widths, 1):
        sheet.column_dimensions[sheet.cell(4, col).column_letter].width = width

    for col, heading in enumerate(headings, 1):
        cell = sheet.cell(4, col, heading)
        cell.font = Font(name="Arial", size=10, bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="29445D")
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    sheet.row_dimensions[4].height = 36

    for row_number, values in enumerate(rows, 5):
        sheet.row_dimensions[row_number].height = 28
        for col, value in enumerate(values, 1):
            cell = sheet.cell(row_number, col, value)
            cell.font = Font(name="Arial", size=10, color="202C38", bold=col in verdicts)
            cell.alignment = Alignment(
                horizontal="center" if col in centre else "left",
                vertical="center",
                wrap_text=True,
            )
            if row_number % 2 == 0:
                cell.fill = PatternFill("solid", fgColor="F4F7FA")
            if col in verdicts:
                color = "E1F3E6" if value == "TRUE" else "FFE2E2"
                cell.fill = PatternFill("solid", fgColor=color)



def csv_name(table):
    return re.sub(r"[^a-z0-9]+", "_", table.lower()).strip("_") + ".csv"


#save verified rows such as states.csv and joint_actions.csv, then read them back to check their values
def csv_roundtrip(directory, name, headings, rows):
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / csv_name(name)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(headings)
        writer.writerows(rows)
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.reader(stream)
        verify(tuple(next(reader)) == tuple(headings), f"Unexpected columns in {path}")
        values = list(reader)
    verify(len(values) == len(rows), f"State or action rows are missing from {path}")
    #restore numeric IDs and counts for Excel while keeping stock bands and truth labels as text
    restored = [
        tuple(None if original is None else int(value) if isinstance(original, int) else value
              for value, original in zip(record, source, strict=True))
        for record, source in zip(values, rows, strict=True)
    ]
    verify(restored == [tuple(row) for row in rows], f"CSV values differ from the checked data in {path}")
    return restored


#take table rows from the calling script after it checks MCMAS formula reports or full graph exports
def workbooks(directory, title, tables):
    #Write CSV inputs and reopen the workbook to check its table values.
    book = Workbook()
    book.remove(book.active)
    checked = {}
    for name, (headings, rows, note, colors) in tables.items():
        #read back the CSV before building the Excel sheet, so both formats contain the same evidence
        values = csv_roundtrip(directory, name, headings, rows)
        checked[name] = values
        widths = [
            max(11, min(99 if "action" in heading.lower() else 39,
                        max(int(len(heading) * .65), *(len(str(row[i] or "")) for row in values), 8) + 4))
            for i, heading in enumerate(headings)
        ]
        #centre columns with numeric state IDs or transition counts
        centre = tuple(i + 1 for i in range(len(headings))
                       if any(isinstance(row[i], int) for row in values))
        write_table(book.create_sheet(name), name, note, headings, values, widths,
                    centre=centre + tuple(colors), verdicts=colors)
    destination = directory / f"{title}.xlsx"
    book.save(destination)
    #reopen the saved workbook and compare the cell values with the checked CSV rows
    saved = load_workbook(destination, read_only=True, data_only=True)
    try:
        for name, rows in checked.items():
            verify(list(saved[name].iter_rows(min_row=5, values_only=True)) == rows,
                   f"Excel table differs from the CSV for {name}")
    finally:
        saved.close()
    return destination


#set the map heading and colour the verdict taken from the saved run report
def heading(label, question, result, result_two=None):
    def coloured(text):
        fill = "#812830" if text.endswith("FALSE") else "#284F35"
        return f'<FONT COLOR="{fill}"><B>{escape(text)}</B></FONT>'

    verdict = coloured(result)
    if result_two:
        verdict += "   " + coloured(result_two)
    return [
        "digraph evidence {",
        '  graph [bgcolor="white", pad=".24", nodesep=".28", ranksep=".40", labelloc=t, labeljust=l, fontname="Helvetica",',
        '    label=<<TABLE BORDER="0" CELLSPACING="0" CELLPADDING="2">'
        f'<TR><TD ALIGN="LEFT"><B><FONT POINT-SIZE="21">{escape(label)}</FONT></B></TD></TR>'
        f'<TR><TD ALIGN="LEFT">{escape(question)}</TD></TR>'
        f'<TR><TD ALIGN="LEFT">{verdict}</TD></TR><TR><TD HEIGHT="7"></TD></TR></TABLE>>];',
        '  node [shape=plain, fontname="Helvetica", fontsize=12, fontcolor="#202F3C"];',
        '  edge [fontname="Helvetica", fontsize=10, color="#647C90", fontcolor="#42596B", arrowsize=.7];',
    ]


#draw a state with its trace or full graph numbers and the stock and report values supplied by the caller
def card(node, title, lines, good, width=205):
    fill = "#E1F3E6" if good else "#FFE2E2"
    border = "#597460" if good else "#9B4047"
    #escape values copied from MCMAS before adding them to Graphviz table labels
    body = '<BR ALIGN="LEFT"/>'.join(escape(line) for line in lines)
    return f"""  {node} [label=<
    <TABLE BORDER="1" CELLBORDER="0" CELLSPACING="0" CELLPADDING="8" COLOR="{border}" BGCOLOR="{fill}">
    <TR><TD WIDTH="{width}" ALIGN="LEFT"><B>{escape(title)}</B></TD></TR><HR/>
    <TR><TD ALIGN="LEFT" BALIGN="LEFT">{body}</TD></TR>
    </TABLE>>];"""


#format a time transition or same-observation link from the checked joint actions and knowledge edges
def edge(source, destination, text, *, style=None, both=False, arrow=True, tooltip=None):
    attributes = [f"label={json.dumps(text, ensure_ascii=False)}"]
    if style:
        attributes.append(f"style={style}")
    if both:
        attributes.append("dir=both")
    elif not arrow:
        attributes.append("dir=none")
    if tooltip:
        attributes.append(f"tooltip={json.dumps(tooltip, ensure_ascii=False)}")
    return f"  {source} -> {destination} [{', '.join(attributes)}];"


#attach the legend explaining how to read the evidence arrows or state groups
def note(graph, anchor, paragraphs):
    lines = "".join(f'<TR><TD ALIGN="LEFT">{escape(line)}</TD></TR>' for line in paragraphs)
    graph.extend([
        '  notes [label=<<TABLE BORDER="0" CELLSPACING="0" CELLPADDING="2">'
        '<TR><TD ALIGN="LEFT"><B>How to read the map</B></TD></TR>'
        + lines + '</TABLE>>, fontsize=10, fontcolor="#42596B"];',
        f"  {anchor} -> notes [style=invis];",
    ])


#write a new evidence .dot file and use Graphviz dot to make the SVG from it
#save the diagram source beside its SVG; the diagram source is separate from the original MCMAS export
def render(directory, title, graph):
    directory.mkdir(parents=True, exist_ok=True)
    dot = directory / f"{title}.dot"
    svg = directory / f"{title}.svg"
    dot.write_text("\n".join([*graph, "}"]) + "\n", encoding="utf-8")
    subprocess.run(["dot", "-Tsvg", str(dot), "-o", str(svg)], check=True)
    return svg


#group original MCMAS joint action labels by source and destination so one arrow can show several actions
def grouped_edges(edges):
    labels = {}
    #put joint actions with the same endpoints on one arrow without losing their individual labels
    for source, destination, action in edges:
        labels.setdefault((source, destination), []).append(action)
    return labels
