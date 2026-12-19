"""Compare pytm's STRIDE view (findings mapped with stride_mapping.json) with the
original hand-made analyses, and write comparison.html.

Original verdicts are read from the analysed Threat Dragon models in
../Output - Threat Dragon (status Open = relevant, NotApplicable = not relevant; titles
containing "consequence" = relevant as a consequence). pytm findings come from
running the models in ../Input. A cell (element, STRIDE category) counts as
"flagged by pytm" when at least one finding has that category as its primary
mapped category.

Usage:  python make_comparison.py      (after make_pytm_reports.py)
"""

import datetime
import html
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODELS = HERE.parent / "Input"
ORIGINALS = HERE.parent / "Output - Threat Dragon"
esc = html.escape

CASES = [  # (stem, short label)
    ("same-zone-1a-separate-processes", "Case 1a"),
    ("same-zone-1b-separate-processes", "Case 1b"),
    ("same-zone-2a-one-process", "Case 2a"),
    ("same-zone-2b-one-process", "Case 2b"),
    ("same-zone-1a-revisited-attacker-in-zone", "Case 1a revisited"),
    ("same-zone-2a-revisited-attacker-in-zone", "Case 2a revisited"),
]
CELLS = [(e, c) for e in ("P1", "P2") for c in "STRIDE"] + [("DF_12", c) for c in "TID"]
NAMES = {"S": "Spoofing", "T": "Tampering", "R": "Repudiation", "I": "Information Disclosure",
         "D": "Denial of Service", "E": "Elevation of Privilege"}
TD_CAT = {"Spoofing": "S", "Tampering": "T", "Repudiation": "R", "Information disclosure": "I",
          "Denial of service": "D", "Elevation of privilege": "E"}
MAP = json.load(open(HERE / "stride_mapping.json", encoding="utf-8"))["map"]
CLASS = {"both": ("Both flag", "agree"), "neither": ("Both silent", "agree"),
         "pytm": ("pytm only", "fp"), "orig": ("Original only", "fn")}

# --- Root causes of the "relevant" verdicts in Cases 1b and 2b, checked against
# --- the pytm findings in the same cell.  Hand-written (Claude), from the
# --- scenario text, the original analyses and pytm's rule conditions.
ROOT = [
    ("Case 1b", "P1", "T", "Consequence of P2's code execution: same account, so P1's files and memory are reachable.",
     "Generic input-handling entries on P1 (INP13, INP14, INP2x...).", "no",
     "pytm has no notion of one element's compromise propagating to another under the same account."),
    ("Case 1b", "P1", "R", "P1 forwards a user_id copied from a request header: actions are not bound to an authenticated user.",
     "None.", "no", "No library entry for processes deals with audit or attribution of actions."),
    ("Case 1b", "P1", "I", "P1 relays P2's database error text to A.",
     "None.", "no", "The error-related entries (DS04, INP18) apply only to the Server element type."),
    ("Case 1b", "P1", "D", "P1 waits on DF_12 with no timeout; connections pile up when P2 is slow.",
     "DO01 Flooding, DO02 Excessive Allocation.", "partly",
     "Resource exhaustion is flagged because handlesResourceConsumption is false, but not the waiting/back-pressure cause. No denial-of-service rule uses definesConnectionTimeout (only the session entries AC18 and AC20 do)."),
    ("Case 1b", "P1", "E", "Consequence: code running as svc-orders reads /proc/&lt;P1&gt;/environ and takes the session-signing key.",
     "Generic privilege entries (AC01, AC12, AC13, AC14...).", "no", "Same as P1 Tampering: no propagation between elements."),
    ("Case 1b", "P2", "T", "SQL injection: promo_code is pasted into P2's SQL query on D_app.",
     "INP13 Command Delimiters, INP14 Input Data Manipulation and other generic injection entries.", "partly",
     "Injection is flagged because validatesInput and usesParameterizedInput are false. The SQL-injection entries (INP05, INP06) apply only to the Server element type, so no finding names SQL injection."),
    ("Case 1b", "P2", "R", "Audit entries carry the unverified user_id; P2's role can update and delete audit rows.",
     "None.", "no", "DE04 Audit Log Manipulation targets data stores, and D_audit is out of scope."),
    ("Case 1b", "P2", "I", "Error paths copy payment details into D_audit, readable by a wider team; injection reads D_app.",
     "None.", "no", "No library entry for processes is about disclosure or leaks; the interception and sniffing entries apply to data flows."),
    ("Case 1b", "P2", "D", "Pricing cost grows with the number of line items: a few requests keep P2's CPU busy.",
     "DO02 Excessive Allocation.", "yes",
     "Matches the pattern; it fires because handlesResourceConsumption is false (as for any process lacking that flag)."),
    ("Case 1b", "P2", "E", "Polymorphic JSON deserialization of A's note gives code execution as svc-orders.",
     "INP26 Code Injection, INP31 Command Injection, AC12 Privilege Escalation...", "partly",
     "Code execution is flagged generically; the library has no entry for unsafe deserialization."),
    ("Case 1b", "DF_12", "D", "No flow control beyond the socket buffer: P1's writes block when P2 slows down.",
     "None.", "no", "The only denial-of-service entries for data flows (DO03, DO04) need XML data."),
    ("Case 2b", "P1", "T", "Memory corruption in P2's native decoder can overwrite P1's state: the modules share memory.",
     "Generic input-handling entries on P1.", "no", "pytm does not model shared memory between elements."),
    ("Case 2b", "P1", "I", "P1 returns the decoder's error messages (paths, library version) to A.",
     "None.", "no", "The error-related entries apply only to the Server element type."),
    ("Case 2b", "P1", "D", "A decompression bomb exhausts the process's memory; P1 dies with it (shared fate).",
     "DO01 Flooding, DO02 Excessive Allocation.", "partly",
     "Resource exhaustion on P1 is flagged from P1's own flags, not from shared fate."),
    ("Case 2b", "P1", "E", "Code execution in P2 exposes everything P1 holds, including the session-signing key.",
     "Generic privilege entries.", "no", "No propagation between elements."),
    ("Case 2b", "P2", "T", "A crafted image corrupts memory in the native C decoder and changes what P2 writes.",
     "INP02 Overflow Buffers, INP07 Buffer Manipulation, INP24 Filter Failure through Buffer Overflow.", "partly",
     "Right class of attack, but triggered only by checksInputBounds being false. Native code plays no role: INP02 also fires on Case 2a's P1, written in a memory-safe language."),
    ("Case 2b", "P2", "R", "Consequence: code running in P2 writes false audit entries or skips real ones.",
     "None.", "no", "No library entry for processes deals with audit; DE04 targets data stores and D_audit is out of scope."),
    ("Case 2b", "P2", "I", "Thumbnails keep EXIF metadata, including GPS location, and are published.",
     "None.", "no", "No library entry deals with metadata in published content."),
    ("Case 2b", "P2", "D", "Decompression bomb: a small file makes the decoder allocate gigabytes.",
     "DO02 Excessive Allocation.", "yes", "Matches the pattern; fires because handlesResourceConsumption is false."),
    ("Case 2b", "P2", "E", "Memory-corruption bug in the native decoder gives code execution in the process.",
     "INP02 Overflow Buffers, INP12 Client-side Injection-induced Buffer Overflow, INP26 Code Injection.", "partly",
     "Same caveat as P2 Tampering: the trigger is the missing bounds-check flag, not native code."),
]


def originals(stem):
    d = json.load(open(ORIGINALS / f"{stem}.json", encoding="utf-8"))
    out = {}
    for cell in d["detail"]["diagrams"][0]["cells"]:
        for t in cell["data"].get("threats") or []:
            v = ("cons" if "consequence" in t["title"] else "rel") if t["status"] == "Open" else "no"
            why = re.split(r"\s*\*?Relies on:?\*?", t.get("description", ""))[0].strip()
            out[(cell["data"]["name"], TD_CAT[t["type"]])] = (v, why)
    return out


def pytm_cells(stem):
    tmp = HERE / f".{stem}.cmp.json"
    subprocess.run([sys.executable, f"{stem}.py", "--json", str(tmp)], cwd=MODELS, check=True)
    findings = json.loads(tmp.read_text(encoding="utf-8"))["findings"]
    tmp.unlink()
    prim, sec = defaultdict(set), defaultdict(set)
    for f in findings:
        m = MAP.get(f["threat_id"], {"primary": "?", "secondary": []})
        prim[(f["target"], m["primary"])].add(f["threat_id"])
        for s in m["secondary"]:
            sec[(f["target"], s)].add(f["threat_id"])
    return prim, sec


def sort_ids(ids):
    return sorted(ids, key=lambda s: (re.match(r"[A-Z]+", s).group(0), int(re.sub(r"\D", "", s) or 0)))


def classify(v, n):
    return ("both" if n else "orig") if v != "no" else ("pytm" if n else "neither")


VERDICT = {"rel": "Relevant", "cons": "Relevant (consequence)", "no": "Not relevant"}

CSS = """
:root{--fg:#1d2330;--mut:#5b6474;--bd:#d9dde5;--bg:#f6f7f9;--acc:#2456a6}
*{box-sizing:border-box}body{font:15px/1.55 system-ui,Segoe UI,Arial,sans-serif;color:var(--fg);margin:0}
header{background:var(--bg);border-bottom:1px solid var(--bd);padding:18px 28px}header h1{margin:0 0 4px;font-size:21px}
header p{margin:0;color:var(--mut);font-size:13px}nav{position:sticky;top:0;background:#fff;border-bottom:1px solid var(--bd);padding:8px 28px;z-index:5;font-size:14px}
nav a{margin-right:16px;color:var(--acc);text-decoration:none}main{padding:6px 28px 60px;max-width:1250px}
h2{font-size:18px;margin:30px 0 10px;padding-bottom:4px;border-bottom:2px solid var(--bd)}h3{font-size:16px;margin:22px 0 6px}
table{border-collapse:collapse;font-size:13.5px;margin:6px 0}th,td{border:1px solid var(--bd);padding:5px 9px;text-align:left;vertical-align:top}
th{background:var(--bg)}td.n{text-align:center}code,.ids{font:12px Consolas,monospace}.ids{color:var(--mut)}
.agree{background:#e6f4ea}.fp{background:#fff4d6}.fn{background:#fde2e1}
.g td.c{text-align:center;font-size:12.5px;min-width:70px}.g td.c.on{font-weight:600}
.tag{display:inline-block;border-radius:10px;padding:0 8px;font-size:12px;font-weight:600}
.tag.agree{color:#1e6b34}.tag.fp{color:#8a5a00}.tag.fn{color:#a11}
.yes{background:#e6f4ea}.partly{background:#fff4d6}.no{background:#fde2e1}
.callout{border-left:4px solid #b15928;background:#fdf3ec;padding:8px 12px;font-size:13.5px;margin:8px 0}
ul.k li{margin:5px 0}.note{color:var(--mut);font-size:13px}
"""


def main():
    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    data = {}
    for stem, label in CASES:
        data[stem] = (label, originals(stem), *pytm_cells(stem))

    # does pytm flag the same cells in every scenario?
    patterns = {stem: tuple(bool(data[stem][2][c]) for c in CELLS) for stem, _ in CASES}
    constant = len(set(patterns.values())) == 1

    # summary
    summ, tot = "", Counter()
    for stem, label in CASES:
        _, orig, prim, _ = data[stem]
        c = Counter(classify(orig[k][0], len(prim[k])) for k in CELLS)
        tot.update(c)
        summ += (f'<tr><td><a href="#{stem}">{label}</a></td>'
                 f'<td class="n">{sum(1 for k in CELLS if orig[k][0] != "no")}</td>'
                 f'<td class="n">{sum(1 for k in CELLS if prim[k])}</td>'
                 + "".join(f'<td class="n {CLASS[x][1]}">{c[x]}</td>' for x in ("both", "neither", "pytm", "orig"))
                 + f'<td class="n"><b>{c["both"] + c["neither"]} / {len(CELLS)}</b></td></tr>')
    summ += ("<tr><th>All</th><th></th><th></th>" + "".join(f'<th class="n">{tot[x]}</th>' for x in ("both", "neither", "pytm", "orig"))
             + f'<th class="n">{tot["both"] + tot["neither"]} / {len(CELLS) * len(CASES)}</th></tr>')

    # grid
    grid = ("<tr><th>Element</th><th>STRIDE</th><th>pytm<br>(every scenario)</th>"
            + "".join(f"<th>{esc(l)}<br><span class='note'>original</span></th>" for _, l in CASES) + "</tr>")
    first = CASES[0][0]
    for k in CELLS:
        e, c = k
        on = bool(data[first][2][k])
        grid += (f"<tr><td><b>{e}</b></td><td>{c} &ndash; {NAMES[c]}</td>"
                 f'<td class="c {"on" if on else ""}">{"flagged" if on else "&ndash;"}</td>')
        for stem, _ in CASES:
            v = data[stem][1][k][0]
            cls = CLASS[classify(v, len(data[stem][2][k]))][1]
            grid += f'<td class="c {cls}">{ {"rel": "relevant", "cons": "consequence", "no": "not rel."}[v]}</td>'
        grid += "</tr>"

    # per-scenario detail
    detail = ""
    for stem, label in CASES:
        _, orig, prim, sec = data[stem]
        rows = ""
        for k in CELLS:
            v, why = orig[k]
            cl = classify(v, len(prim[k]))
            name, css = CLASS[cl]
            ids = " ".join(sort_ids(prim[k])) or "&ndash;"
            sids = " ".join(sort_ids(sec[k] - prim[k]))
            rows += (f'<tr class="{css}"><td><b>{k[0]}</b></td><td>{NAMES[k[1]]}</td><td>{VERDICT[v]}</td>'
                     f'<td>{esc(why)}</td><td class="n">{len(prim[k]) or ""}</td><td><span class="ids">{ids}</span>'
                     + (f'<br><span class="note">secondary: </span><span class="ids">{sids}</span>' if sids else "")
                     + f'</td><td><span class="tag {css}">{name}</span></td></tr>')
        detail += (f'<h3 id="{stem}">{esc(label)} &mdash; <a href="{stem}-pytm-report.html#stride">pytm report</a></h3>'
                   "<table><tr><th>Element</th><th>Category</th><th>Original verdict</th><th>Original reasoning (summary line)</th>"
                   "<th>pytm #</th><th>pytm findings (primary category)</th><th>Comparison</th></tr>" + rows + "</table>")

    root = ""
    for case, el, cat, cause, pf, verdict, note in ROOT:
        root += (f'<tr><td>{case}</td><td><b>{el}</b></td><td>{NAMES[cat]}</td><td>{cause}</td><td>{esc(pf)}</td>'
                 f'<td class="{verdict}"><b>{verdict}</b></td><td>{esc(note)}</td></tr>')
    rc = Counter(r[5] for r in ROOT)

    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>pytm vs original analyses - Same zone</title><style>{CSS}</style></head><body>
<header><h1>pytm STRIDE view vs the original analyses &mdash; Same zone scenarios</h1>
<p>Generated {stamp}. Original verdicts: the analysed Threat Dragon models in <code>Output - Threat Dragon/</code>.
pytm: the models in <code>Input/</code>, findings mapped to STRIDE with <code>stride_mapping.json</code> (mapping by Claude, not pytm).</p></header>
<nav><a href="index.html">&larr; pytm reports</a><a href="#findings">Main findings</a><a href="#summary">Agreement</a><a href="#grid">Pattern</a>
<a href="#root">Root causes</a><a href="#why">Why</a><a href="#detail">Cell by cell</a><a href="#method">Method</a></nav>
<main>
<h2 id="findings">Main findings</h2>
<ul class="k">
<li><b>pytm flags the same STRIDE cells in every scenario{"" if constant else " (almost)"}.</b> On P1 and P2: Spoofing, Tampering,
Denial of Service and Elevation of Privilege, never Repudiation or Information Disclosure; on DF_12: Tampering and Information Disclosure,
never Denial of Service. Only the number of findings per cell changes. At the level of "does this category apply?",
pytm does not tell the well-designed cases (1a, 2a) from the flawed ones (1b, 2b).</li>
<li><b>Agreement is therefore mostly coincidental.</b> Overall {tot["both"] + tot["neither"]} of {len(CELLS) * len(CASES)} cells agree.
pytm agrees most with the "revisited" cases (10/15 each), where the original judges every cell relevant, and least with
Cases 1a and 2a (5/15), where the original judges nothing relevant.</li>
<li><b>Attacker model: no effect.</b> The revisited cases produce exactly the same pytm findings as Cases 1a and 2a, while the original
analysis turns all 15 verdicts from "not relevant" to "relevant".</li>
<li><b>Systematic blind spots:</b> Repudiation (relevant {sum(1 for s, _ in CASES for e in ("P1", "P2") if data[s][1][(e, "R")][0] != "no")} times in the originals),
Information Disclosure on processes ({sum(1 for s, _ in CASES for e in ("P1", "P2") if data[s][1][(e, "I")][0] != "no")} times) and Denial of Service on DF_12
({sum(1 for s, _ in CASES if data[s][1][("DF_12", "D")][0] != "no")} times) are never flagged by pytm.</li>
<li><b>Root causes:</b> of the {len(ROOT)} "relevant" verdicts in Cases 1b and 2b, pytm has a finding that names the actual cause in
{rc["yes"]}, a related but generic finding in {rc["partly"]}, and nothing in {rc["no"]}.</li>
<li><b>What pytm reacts to</b> is the boolean control flags: the differences between 1a/1b and 2a/2b in pytm's counts come only from
flags such as <code>validatesInput</code>, <code>checksInputBounds</code> and <code>handlesResourceConsumption</code>, not from the
design facts the original reasoning relies on (closed channel, shared memory, native code, same OS account).</li>
</ul>

<h2 id="summary">Agreement per scenario</h2>
<p class="note">15 cells per scenario: 6 STRIDE categories for each process, and T, I, D for the data flow (STRIDE-per-element).
A cell is flagged by pytm when at least one finding maps to that category as primary.</p>
<table><tr><th>Scenario</th><th>Relevant in original</th><th>Flagged by pytm</th>
<th class="agree">Both flag</th><th class="agree">Both silent</th><th class="fp">pytm only</th><th class="fn">Original only</th><th>Agreement</th></tr>{summ}</table>

<h2 id="grid">Pattern: pytm vs original, cell by cell</h2>
<p class="note">Green: agreement. Yellow: pytm flags, original judged not relevant. Red: original judged relevant, pytm silent.
{"The pytm column is the same for all six scenarios." if constant else "Warning: the pytm pattern differs between scenarios; the column shows Case 1a."}</p>
<table class="g">{grid}</table>

<h2 id="root">Root causes: does pytm name what the original found?</h2>
<p class="callout">Hand-written by Claude for the 20 "relevant" verdicts of Cases 1b and 2b, comparing the cause given in the original analysis
with the pytm findings in the same cell and the rule (condition) that made them fire. <b>yes</b>: a finding describes the cause;
<b>partly</b>: a related, generic finding; <b>no</b>: nothing related. The revisited cases are left out: their pytm findings are
identical to Cases 1a and 2a, so no finding can reflect the attacker running code in the zone.</p>
<table><tr><th>Case</th><th>Element</th><th>Category</th><th>Cause in the original analysis</th><th>Closest pytm finding(s)</th><th>Captured?</th><th>Why</th></tr>{root}</table>

<h2 id="why">Why the two analyses differ</h2>
<ul class="k">
<li><b>Different question.</b> The original asks, for each element and STRIDE category, whether a threat applies given the design and the
attacker model, and records the conditions behind each "not relevant". pytm reports every library entry whose rule matches the element's
attributes; it cannot conclude that a category does not apply.</li>
<li><b>No attacker model.</b> pytm stores the attacker model as text (an assumption) and never uses it.</li>
<li><b>Rules on flags, not on design facts.</b> Rules test booleans such as <code>controls.validatesInput</code>. A closed socketpair, shared
memory between modules, native code or a shared OS account have no attribute, so they cannot switch a rule on or off.
<code>codeType</code> exists but is not used by INP02 (buffer overflow), which fires on memory-safe code too.</li>
<li><b>Element type selects the library.</b> SQL-injection (INP05, INP06) and error-message entries (DS04, INP18) apply only to <code>Server</code>,
not to <code>Process</code>; modelling P1 and P2 as Servers would change the findings without changing the design.</li>
<li><b>Flags are read with pytm's meaning.</b> In Case 1a, <code>controls.definesConnectionTimeout</code> was set because P1 waits
for P2 with a timeout. pytm uses that flag only in the session-hijacking entries AC18 and AC20, which it switches off: an inter-process timeout
suppresses two Spoofing findings about user sessions. That is why P1 has 4 Spoofing findings in Case 1a and 6 in Case 1b.</li>
<li><b>Gaps in the library.</b> No entry for unsafe deserialization, metadata leaks, or Repudiation by processes; the only
data-flow denial-of-service entries need XML data.</li>
<li><b>Scope.</b> DE04 Audit Log Manipulation targets data stores; D_audit is out of scope in both analyses, so it does not fire. This one matches
the original, which also leaves the stores to a separate analysis.</li>
<li><b>No propagation.</b> The original records threats "as a consequence" of another element's compromise (same account, shared memory).
pytm analyses each element on its own attributes.</li>
</ul>

<h2 id="detail">Cell by cell</h2>
{detail}

<h2 id="method">Method and caveats</h2>
<ul class="note">
<li>Original verdicts: Threat Dragon status <i>Open</i> = relevant, <i>NotApplicable</i> = not relevant; "consequence" taken from the threat title.
The reasoning column is the first part of each threat's description, without its "Relies on" list.</li>
<li>pytm: run on the models in <code>Input/</code> (scenario and attacker model only), pytm's built-in library, no exclusions.</li>
<li>The STRIDE category of each pytm finding comes from <code>stride_mapping.json</code>, written by Claude; changing it changes these tables.
Counting secondary categories too would also flag Information Disclosure on every process (in every scenario), which leaves the
main finding, a constant pattern, unchanged.</li>
<li>The model files set pytm control flags only where the scenario states the fact; everything else is pytm's default (false).</li>
</ul>
</main></body></html>
"""
    (HERE / "comparison.html").write_text(page, encoding="utf-8")
    print("comparison.html", dict(tot), "constant pattern:", constant)


if __name__ == "__main__":
    main()
