#share ISPL editing helpers and CSV output across the experiment scripts.
#find model sections and observable fields, and remove unused actions or propositions after checking the affected rules.

import csv
import re

from core_evidence import verify

AGENT = re.compile(r"(?ms)^Agent (\w+)\n.*?^end Agent\b")
DECLARATION = re.compile(r"(?m)^  Actions = \{([^}]+)\};")
PROTOCOL = re.compile(r"(?ms)^  Protocol:\n(.*?)^  end Protocol\b")
EVOLUTION = re.compile(r"(?ms)(^  Evolution:\n)(.*?)(^  end Evolution\b)")
ACTION_TEST = r"(?:(?:\w+\.)?Action = \w+)"
ACTION_CHAIN = re.compile(rf"\b{ACTION_TEST}(?: or {ACTION_TEST})*")


#write tables prepared by the experiment scripts, including verdicts and counts extracted from MCMAS run.txt
def csv_table(path, headings, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(headings)
        writer.writerows(rows)


#ensure a model edit matches exactly once so the experiment changes the intended rule only
def replace_once(code, old, new):
    verify(code.count(old) == 1, f"Expected one occurrence of {old[:85]!r}")
    return code.replace(old, new, 1)


#read a named ISPL section such as Formulae or Evaluation before rewriting it
def section(code, name):
    return re.search(rf"(?ms)^{name}\n.*?^end {name}\b", code)[0]


def agent_section(code, name):
    return re.search(rf"(?ms)^Agent {name}\n.*?^end Agent\b", code)[0]



#read the ISPL observation fields used to group states exported in model.info
def observation_fields(code, name):
    #Read local fields and the Environment fields observed by this agent.
    block = agent_section(code, name)
    observed = re.search(r"Lobsvars = \{([^}]+)\}", block)[1].split(", ")
    local = re.search(r"(?ms)^  Vars:\n(.*?)^  end Vars", block)[1]
    verify("Obsvars:" not in code, "Include globally observable Environment fields")
    #combine the agent's own variables with the Environment fields that the agent can observe
    return [("Environment", field) for field in observed] + [
        (name, field) for field in re.findall(r"(?m)^\s*(\w+)\s*:", local)]


#keep the evaluation propositions that the generated experiment formulas actually check
def remove_unused_propositions(code):
    formulae = re.sub(r"--[^\n]*", "", section(code, "Formulae"))
    used = set(re.findall(r"\w+", formulae))
    evaluation = section(code, "Evaluation")
    reduced = re.sub(r"(?ms)^  (\w+) if [^;]*;\n", lambda m: m[0] if m[1] in used else "", evaluation)
    return replace_once(code, evaluation, reduced)


#check whether a positive ISPL guard can still be true when a removed action is impossible
def can_hold(guard):
    #Treat every other predicate as possible and test the positive Boolean guard.
    verify("!" not in guard and " not " not in guard, f"Unexpected negation in {guard}")
    #keep only the parentheses, Boolean operators and impossible-action marker for the guard check
    tokens = re.findall(r"\(|\)|\b(?:or|and|impossible_action)\b", guard)
    #evaluate each parenthesised group before applying the surrounding operators
    #treat each omitted atomic predicate as possibly true
    stack = []
    conjunction = True
    disjunction = False
    for token in tokens:
        if token == "(":
            stack.append((conjunction, disjunction))
            conjunction, disjunction = True, False
        elif token == ")":
            group = disjunction or conjunction
            conjunction, disjunction = stack.pop()
            conjunction = conjunction and group
        elif token == "or":
            disjunction |= conjunction
            conjunction = True
        elif token == "impossible_action":
            conjunction = False
    verify(not stack, f"Parentheses are not balanced in {guard}")
    return disjunction or conjunction


#remove unlisted actions from the generated experiment model before it is passed to MCMAS
def remove_unlisted_actions(code):
    #Remove actions absent from protocol rows and the positive guards they disable.
    disabled = {}
    for agent in AGENT.finditer(code):
        actions = DECLARATION.search(agent[0])[1].split(", ")
        protocol = PROTOCOL.search(agent[0])[1]
        #use protocol choices to determine which actions can be selected at all
        allowed = {action for group in re.findall(r"\{([^}]+)\}", protocol)
                   for action in group.split(", ")}
        verify(allowed <= set(actions), f"Undeclared protocol actions in {agent[1]}")
        disabled[agent[1]] = set(actions) - allowed

    def update_agent(match):
        name = match[1]
        source = match[0]
        declaration = DECLARATION.search(source)
        kept = [action for action in declaration[1].split(", ") if action not in disabled[name]]
        source = replace_once(source, declaration[0], "  Actions = {" + ", ".join(kept) + "};")
        evolution = EVOLUTION.search(source)
        lines = []
        for line in evolution[2].splitlines(keepends=True):
            if " if " not in line or "Action = " not in line or line.lstrip().startswith("--"):
                lines.append(line)
                continue
            rule, guard = line.split(" if ", 1)

            #replace each action test with the remaining legal choices and discard a rule only if its guard cannot hold
            def reduce_chain(chain):
                viable = []
                for test in chain[0].split(" or "):
                    owner, action = test.split(" = ", 1)
                    agent_name = name if owner == "Action" else owner.split(".", 1)[0]
                    if action not in disabled[agent_name]:
                        viable.append(test)
                return " or ".join(viable) or "impossible_action"

            #check that a mixed guard cannot still hold before dropping its evolution rule
            reduced = ACTION_CHAIN.sub(reduce_chain, guard)
            if "impossible_action" in reduced:
                verify(not can_hold(reduced), f"Cannot simplify the mixed guard: {rule} if {guard}")
                continue
            lines.append(rule + " if " + reduced)
        return replace_once(source, evolution[0], evolution[1] + "".join(lines) + evolution[3])

    #review the generated ISPL for leftover references to actions that are no longer declared
    updated = AGENT.sub(update_agent, code)
    for name, removed in disabled.items():
        part = agent_section(updated, name)
        for action in removed:
            verify(not re.search(rf"\b{re.escape(action)}\b", part)
                   and f"{name}.Action = {action}" not in updated, f"Unused action still referenced: {action}")
    return updated

