"""Compare pytm's STRIDE view (findings mapped with stride_mapping.json) with the
original hand-made analyses of the Browser example, and write comparison.html.

Original verdicts are read from the analysed Threat Dragon models in
../Output - Threat Dragon (<stem>-analysed.json): status Open = relevant (a
description starting "Relevant, as a consequence" = relevant as a consequence),
NotApplicable = not relevant, Mitigated = not relevant because a named mechanism
defeats the threat. The cells compared are exactly the (element, STRIDE category)
pairs the original analyses cover. pytm findings come from running the models in
../Input; a cell counts as "flagged by pytm" when at least one finding has that
category as its primary mapped category.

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
    ("01-chrome-original", "Stage 1 - cookies in the clear"),
    ("02-dpapi-user-bound", "Stage 2 - user-scoped DPAPI"),
    ("03-app-bound-encryption", "Stage 3 - app-bound encryption"),
]
NAMES = {"S": "Spoofing", "T": "Tampering", "R": "Repudiation", "I": "Information Disclosure",
         "D": "Denial of Service", "E": "Elevation of Privilege"}
TD_CAT = {"Spoofing": "S", "Tampering": "T", "Repudiation": "R", "Information disclosure": "I",
          "Denial of service": "D", "Elevation of privilege": "E"}
VERDICT = {"rel": "Relevant", "cons": "Relevant (consequence)", "no": "Not relevant",
           "mit": "Not relevant (mitigated)"}
SHORT = {"rel": "relevant", "cons": "consequence", "no": "not rel.", "mit": "mitigated"}
MAP = json.load(open(HERE / "stride_mapping.json", encoding="utf-8"))["map"]
CLASS = {"both": ("Both flag", "agree"), "neither": ("Both silent", "agree"),
         "pytm": ("pytm only", "fp"), "orig": ("Original only", "fn")}

# --- Root causes of the verdicts each analysis singles out as decisive, checked
# --- against the pytm findings in the same cell.  Hand-written (Claude), from the
# --- scenario text, the original analyses and pytm's rule conditions.
ROOT = [
    ("1", "Cookies DB (plaintext)", "I", "Cookie values sit in the 'value' column in the clear: copying the file and reading one column yields live session cookies (bearer tokens).",
     "CR05 Encryption Brute Forcing on the store; DR01 Unprotected Sensitive Data on the flows 'writes plaintext' and 'copies plaintext'.", "partly",
     "CR05 fires only because no encryption algorithm is declared, and describes brute-forcing ciphertext. DR01 does describe unprotected credentials, but on the flows, and it also fires on 'writes DPAPI blob', which carries an encrypted blob: pytm cannot tell a blob from plaintext on an unencrypted local flow."),
    ("1", "Login Data (DPAPI)", "I", "The passwords are encrypted, but the unprotect call succeeds for any program of the account.",
     "CR05 Encryption Brute Forcing.", "no", "CR05 points at breaking the cipher; the cause is that the key service answers any caller."),
    ("1, 2", "DPAPI (user scope)", "S", "CryptUnprotectData in user scope decrypts for any process of the account; nothing in the call conveys which executable is asking.",
     "AA01 Authentication Abuse/ByPass, AA02 Principal Spoof and five session/password entries.", "partly",
     "Authentication bypass is the right family, but exactly the same seven entries fire on every process of every stage, including DPAPI (SYSTEM scope) in stage 3, where the original judges Spoofing mitigated. No pytm attribute says 'serves any caller of the account'."),
    ("1, 2, 3", "Chrome", "I", "Cookie values and keys are in the browser's memory in the clear; a process of the same account can read it.",
     "None.", "no", "No entry is about reading another process's memory; no Information Disclosure entry fires on any process."),
    ("1, 2, 3", "Chrome", "T", "A process of the same account loads a library into the browser or patches its memory (in stage 3 this defeats app-bound encryption, since Chrome is the trusted caller).",
     "13 input-handling entries (INP14, INP25, XSS variants...).", "no",
     "pytm's tampering entries are about malformed input to the process, not about another process injecting code into it."),
    ("1", "logs in", "I", "A keyboard hook installed by a program of the account reads what the user types.",
     "DE01 Interception, DE03 Sniffing Attacks, DR01, AC23.", "partly",
     "Interception describes monitoring a data stream; the four entries fire because the flow is unencrypted and carries credentials, as on almost every local flow."),
    ("1, 2, 3", "Web site", "S", "A program of the account adds a root certificate to the user's store and proxies the browser.",
     "None.", "no", "No rule fires on the Actor or ExternalEntity elements of these models."),
    ("1, 2, 3", "User, Chrome, DPAPI / Elevation service", "R", "No element keeps a record the account cannot edit; DPAPI calls are not logged; in stage 3 the service logs only one warning line on a path mismatch.",
     "None.", "no", "No Repudiation entry applies to processes or actors. DE04 Audit Log Manipulation fires instead on the data stores, which hold no logs."),
    ("2", "Local State", "I", "The wrapped master key is readable, and user-scoped DPAPI unwraps it for any caller.",
     "CR05 Encryption Brute Forcing.", "no", "Same as Login Data in stage 1: the rule points at the cipher, not at the key service."),
    ("2", "Cookies DB", "I", "The ciphertext is readable and the key can be obtained through DPAPI, so the values can be decrypted.",
     "None.", "no", "With AES declared, CR05 no longer fires, and nothing links the store to the key service that protects its key."),
    ("3", "Chrome", "E", "The browser now holds a capability the attacker cannot reproduce (it is the caller the service trusts), so taking it over pays off.",
     "The same 12 entries (AC12, AC13, INP26...) as in stages 1 and 2.", "no",
     "pytm flags these 12 entries in all three stages, including stages 1 and 2 where the original judges the row not relevant: it cannot see when compromising the browser starts to buy something."),
    ("3", "Elevation service", "S", "The service checks the directory the caller runs from, not the caller's identity.",
     "AA01 Authentication Abuse/ByPass, AA02 Principal Spoof and five session/password entries.", "partly",
     "AA01 (a flaw in the authentication scheme's implementation) fits, but the same seven entries fire on every process; declaring authorizesSource changed nothing."),
    ("3", "Elevation service", "E", "A SYSTEM interface is reachable by every program the user runs.",
     "AC12 Privilege Escalation, AC13 Hijacking a privileged process and ten other entries.", "partly",
     "AC13 fits well, but the same 12 entries fire on user-level processes too; pytm has no notion of the privilege level a process runs at."),
]


def originals(stem):
    d = json.load(open(ORIGINALS / f"{stem}-analysed.json", encoding="utf-8"))
    out = {}
    for cell in d["detail"]["diagrams"][0]["cells"]:
        for t in cell["data"].get("threats") or []:
            desc = t.get("description", "")
            v = {"Open": "cons" if desc.lower().startswith("relevant, as a consequence") else "rel",
                 "NotApplicable": "no", "Mitigated": "mit"}[t["status"]]
            why = re.split(r"\s*\*?Relies on:?\*?", desc)[0].strip()
            out[(cell["data"]["name"], TD_CAT[t["type"]])] = (v, why)
    return out


def run_pytm(stem):
    tmp = HERE / f".{stem}.cmp.json"
    subprocess.run([sys.executable, f"{stem}.py", "--json", str(tmp)], cwd=MODELS, check=True)
    data = json.loads(tmp.read_text(encoding="utf-8"))
    tmp.unlink()
    order = [e["name"] for k in ("actors", "assets", "flows") for e in data[k] if e.get("inScope", True)]
    prim, sec = defaultdict(set), defaultdict(set)
    for f in data["findings"]:
        m = MAP.get(f["threat_id"], {"primary": "?", "secondary": []})
        prim[(f["target"], m["primary"])].add(f["threat_id"])
        for s in m["secondary"]:
            sec[(f["target"], s)].add(f["threat_id"])
    return order, prim, sec


def sort_ids(ids):
    return sorted(ids, key=lambda s: (re.match(r"[A-Z]+", s).group(0), int(re.sub(r"\D", "", s) or 0)))


def classify(v, n):
    return ("both" if n else "orig") if v in ("rel", "cons") else ("pytm" if n else "neither")


CSS = """
:root{--fg:#1d2330;--mut:#5b6474;--bd:#d9dde5;--bg:#f6f7f9;--acc:#2456a6}
*{box-sizing:border-box}body{font:15px/1.55 system-ui,Segoe UI,Arial,sans-serif;color:var(--fg);margin:0}
header{background:var(--bg);border-bottom:1px solid var(--bd);padding:18px 28px}header h1{margin:0 0 4px;font-size:21px}
header p{margin:0;color:var(--mut);font-size:13px}nav{position:sticky;top:0;background:#fff;border-bottom:1px solid var(--bd);padding:8px 28px;z-index:5;font-size:14px}
nav a{margin-right:16px;color:var(--acc);text-decoration:none}main{padding:6px 28px 60px;max-width:1250px}
h2{font-size:18px;margin:30px 0 10px;padding-bottom:4px;border-bottom:2px solid var(--bd)}h3{font-size:16px;margin:22px 0 6px}
table{border-collapse:collapse;font-size:13.5px;margin:6px 0}th,td{border:1px solid var(--bd);padding:5px 9px;text-align:left;vertical-align:top}
th{background:var(--bg)}td.n{text-align:center}code,.ids{font:12px Consolas,monospace}.ids{color:var(--mut)}
.agree{background:#e6f4ea}.fp{background:#fff4d6}.fn{background:#fde2e1}.na{color:#aaa;text-align:center}
.g td.c{text-align:center;font-size:12.5px;min-width:96px}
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
        orig = originals(stem)
        order, prim, sec = run_pytm(stem)
        cells = sorted(orig, key=lambda k: (order.index(k[0]) if k[0] in order else 999, "STRIDE".index(k[1])))
        data[stem] = dict(label=label, orig=orig, order=order, prim=prim, sec=sec, cells=cells)

    # summary
    summ, tot = "", Counter()
    for stem, _ in CASES:
        x = data[stem]
        c = Counter(classify(x["orig"][k][0], len(x["prim"][k])) for k in x["cells"])
        tot.update(c)
        n = len(x["cells"])
        summ += (f'<tr><td><a href="#{stem}">{esc(x["label"])}</a></td><td class="n">{n}</td>'
                 f'<td class="n">{sum(1 for k in x["cells"] if x["orig"][k][0] in ("rel", "cons"))}</td>'
                 f'<td class="n">{sum(1 for k in x["cells"] if x["prim"][k])}</td>'
                 + "".join(f'<td class="n {CLASS[y][1]}">{c[y]}</td>' for y in ("both", "neither", "pytm", "orig"))
                 + f'<td class="n"><b>{c["both"] + c["neither"]} / {n}</b></td></tr>')
    total_cells = sum(len(data[s]["cells"]) for s, _ in CASES)
    summ += ("<tr><th>All</th><th class='n'>" + str(total_cells) + "</th><th></th><th></th>"
             + "".join(f'<th class="n">{tot[y]}</th>' for y in ("both", "neither", "pytm", "orig"))
             + f'<th class="n">{tot["both"] + tot["neither"]} / {total_cells}</th></tr>')

    # pytm profile per element: identical across element types and stages?
    profiles = defaultdict(set)
    for stem, _ in CASES:
        x = data[stem]
        for el in {k[0] for k in x["cells"]}:
            cats = [k[1] for k in x["cells"] if k[0] == el]
            profiles[tuple(cats)].add(tuple(len(x["prim"][(el, c)]) for c in cats))

    # grid: rows = (element, category) in first-seen order, columns = stages
    rows = []
    for stem, _ in CASES:
        for k in data[stem]["cells"]:
            if k not in rows:
                rows.append(k)
    grid = ("<tr><th>Element</th><th>STRIDE</th>"
            + "".join(f'<th>{esc(data[s]["label"])}<br><span class="note">original / pytm #</span></th>' for s, _ in CASES) + "</tr>")
    for k in rows:
        grid += f"<tr><td><b>{esc(k[0])}</b></td><td>{k[1]} &ndash; {NAMES[k[1]]}</td>"
        for stem, _ in CASES:
            x = data[stem]
            if k not in x["orig"]:
                grid += '<td class="c na">&mdash;</td>'
                continue
            v = x["orig"][k][0]
            n = len(x["prim"][k])
            grid += f'<td class="c {CLASS[classify(v, n)][1]}">{SHORT[v]} / {n or "&ndash;"}</td>'
        grid += "</tr>"

    # findings outside the analysed cells
    outside = ""
    for stem, _ in CASES:
        x = data[stem]
        for (el, cat), ids in sorted(x["prim"].items()):
            if (el, cat) not in x["orig"] and ids:
                outside += (f"<tr><td>{esc(x['label'])}</td><td><b>{esc(el)}</b></td><td>{NAMES.get(cat, cat)}</td>"
                            f"<td><span class='ids'>{' '.join(sort_ids(ids))}</span></td></tr>")

    # per-stage detail
    detail = ""
    for stem, _ in CASES:
        x = data[stem]
        rows_html = ""
        for k in x["cells"]:
            v, why = x["orig"][k]
            name, css = CLASS[classify(v, len(x["prim"][k]))]
            ids = " ".join(sort_ids(x["prim"][k])) or "&ndash;"
            sids = " ".join(sort_ids(x["sec"][k] - x["prim"][k]))
            rows_html += (f'<tr class="{css}"><td><b>{esc(k[0])}</b></td><td>{NAMES[k[1]]}</td><td>{VERDICT[v]}</td>'
                          f'<td>{esc(why)}</td><td class="n">{len(x["prim"][k]) or ""}</td><td><span class="ids">{ids}</span>'
                          + (f'<br><span class="note">secondary: </span><span class="ids">{sids}</span>' if sids else "")
                          + f'</td><td><span class="tag {css}">{name}</span></td></tr>')
        detail += (f'<h3 id="{stem}">{esc(x["label"])} &mdash; <a href="{stem}-pytm-report.html#stride">pytm report</a></h3>'
                   "<table><tr><th>Element</th><th>Category</th><th>Original verdict</th><th>Original reasoning (summary line)</th>"
                   "<th>pytm #</th><th>pytm findings (primary category)</th><th>Comparison</th></tr>" + rows_html + "</table>")

    root = ""
    for stage, el, cat, cause, pf, verdict, note in ROOT:
        root += (f'<tr><td>{stage}</td><td><b>{esc(el)}</b></td><td>{NAMES[cat]}</td><td>{esc(cause)}</td><td>{esc(pf)}</td>'
                 f'<td class="{verdict}"><b>{verdict}</b></td><td>{esc(note)}</td></tr>')
    rc = Counter(r[5] for r in ROOT)

    s1, s2, s3 = (data[s] for s, _ in CASES)
    proc_profiles = profiles[tuple("STRIDE")]
    rel_R = sum(1 for s, _ in CASES for k in data[s]["cells"] if k[1] == "R" and data[s]["orig"][k][0] in ("rel", "cons"))
    rel_procI = sum(1 for s, _ in CASES for k in data[s]["cells"] if k[1] == "I" and len([c for c in data[s]["cells"] if c[0] == k[0]]) == 6
                    and data[s]["orig"][k][0] in ("rel", "cons"))
    rel_flowD = sum(1 for s, _ in CASES for k in data[s]["cells"] if k[1] == "D" and len([c for c in data[s]["cells"] if c[0] == k[0]]) == 3
                    and k[0] not in ("Cookies DB", "Cookies DB (plaintext)", "Login Data (DPAPI)", "Local State")
                    and data[s]["orig"][k][0] in ("rel", "cons"))
    rel_actor = sum(1 for s, _ in CASES for k in data[s]["cells"] if k[0] in ("User", "Web site") and data[s]["orig"][k][0] in ("rel", "cons"))
    sysdpapi = sum(len(s3["prim"][("DPAPI (SYSTEM scope)", c)]) for c in "STRIDE")
    userdpapi = sum(len(s1["prim"][("DPAPI (user scope)", c)]) for c in "STRIDE")

    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>pytm vs original analyses - Browser</title><style>{CSS}</style></head><body>
<header><h1>pytm STRIDE view vs the original analyses &mdash; Browser scenarios</h1>
<p>Generated {stamp}. Original verdicts: the analysed Threat Dragon models in <code>Output - Threat Dragon/</code>.
pytm: the models in <code>Input/</code>, findings mapped to STRIDE with <code>stride_mapping.json</code> (mapping by Claude, not pytm).</p></header>
<nav><a href="index.html">&larr; pytm reports</a><a href="#findings">Main findings</a><a href="#summary">Agreement</a><a href="#grid">Pattern</a>
<a href="#outside">Outside the cells</a><a href="#root">Root causes</a><a href="#why">Why</a><a href="#detail">Cell by cell</a><a href="#method">Method</a></nav>
<main>
<h2 id="findings">Main findings</h2>
<ul class="k">
<li><b>Every process gets the same STRIDE profile in every stage</b>
({"S T R I D E = " + " / ".join(" ".join(str(n) for n in p) for p in sorted(proc_profiles))}):
Chrome, DPAPI (user scope), Other local process, the Elevation service and DPAPI (SYSTEM scope) alike. pytm gives user-scoped DPAPI, the
central weakness of stages 1 and 2, the same {userdpapi} findings as SYSTEM-scoped DPAPI in stage 3 ({sysdpapi}), where the original judges every
row mitigated or not applicable.</li>
<li><b>The stages differ in pytm only where a flag changed:</b> the encrypted flows lose DR01, and the AES-encrypted cookie store loses CR05.
The move the original analyses turn on &mdash; taking the key out of the user's account into a SYSTEM service that checks its caller &mdash;
leaves pytm's output unchanged.</li>
<li><b>Agreement:</b> {tot["both"] + tot["neither"]} of {total_cells} cells, about half. "Both flag" comes mostly from Spoofing, Tampering,
Denial of Service and Elevation on processes, and T/I on flows, which pytm flags on every process and almost every flow; the {tot["neither"]}
"both silent" cells are cells the original judges not relevant or mitigated in categories pytm never flags there (Repudiation and Information
Disclosure on processes, Tampering on stores, Denial of Service on flows), plus the AES-encrypted Cookies DB in stage 3.</li>
<li><b>Systematic blind spots:</b> pytm never flags Repudiation ({rel_R} relevant cells in the originals), Information Disclosure on processes
({rel_procI}), Denial of Service on data flows ({rel_flowD}), or anything on the User and Web site ({rel_actor}), nor Tampering on any data store.</li>
<li><b>Root causes:</b> of the {len(ROOT)} decisive verdicts checked, pytm has a finding naming the cause in {rc["yes"]}, a related but generic one in
{rc["partly"]}, and nothing in {rc["no"]}.</li>
<li><b>Attacker model:</b> the original analyses put the attacker inside the account from the start. pytm has no notion of that: in-account attacks
(reading another process's memory, injecting into it, calling the same API as the browser) have no library entry, and the malware drawn in
stages 2 and 3 is out of scope in both analyses.</li>
</ul>

<h2 id="summary">Agreement per stage</h2>
<p class="note">Cells are the (element, STRIDE category) pairs the original analyses cover: S, R for external entities; all six for processes;
T, I, D for data stores and data flows. A cell is flagged by pytm when at least one finding maps to that category as primary.
"Not relevant" includes the verdicts recorded as Mitigated.</p>
<table><tr><th>Stage</th><th>Cells</th><th>Relevant in original</th><th>Flagged by pytm</th>
<th class="agree">Both flag</th><th class="agree">Both silent</th><th class="fp">pytm only</th><th class="fn">Original only</th><th>Agreement</th></tr>{summ}</table>

<h2 id="grid">Pattern: original verdict and pytm count, cell by cell</h2>
<p class="note">Each cell: the original verdict / the number of pytm findings with that primary category. Green: agreement. Yellow: pytm flags,
original judged not relevant. Red: original judged relevant, pytm silent. &mdash;: element not in that stage.</p>
<table class="g">{grid}</table>

<h2 id="outside">pytm findings outside the analysed cells</h2>
<p class="note">Findings whose primary category is not one STRIDE-per-element examines for that element type (the original analyses note that
no store holds audit records, so no store takes a Repudiation row).</p>
<table><tr><th>Stage</th><th>Element</th><th>Category</th><th>pytm findings</th></tr>{outside}</table>

<h2 id="root">Root causes: does pytm name what the original found?</h2>
<p class="callout">Hand-written by Claude for the verdicts each analysis singles out as decisive (its summary and "what changed" sections), not for
all {tot["both"] + tot["orig"]} relevant cells. It compares the cause given in the original analysis with the pytm findings in the same cell and the
rule that made them fire. <b>yes</b>: a finding describes the cause; <b>partly</b>: a related, generic finding; <b>no</b>: nothing related.</p>
<table><tr><th>Stage</th><th>Element</th><th>Category</th><th>Cause in the original analysis</th><th>Closest pytm finding(s)</th><th>Captured?</th><th>Why</th></tr>{root}</table>

<h2 id="why">Why the two analyses differ</h2>
<ul class="k">
<li><b>The attacker is inside the account.</b> Every stage's analysis is about what a program running as the user can do to other programs and
files of the same account. pytm's library is mostly about input sent to an element from outside; same-account process attacks
(memory reading, code injection, hooking an API, adding a root certificate) have no entry.</li>
<li><b>No attribute for the decisive design facts.</b> "Serves any caller of the account", "runs as SYSTEM", "checks the caller's directory",
"integrity level" have no pytm attribute, so the stage-3 design looks to pytm like stage 2 with one more process. Declaring
<code>authorizesSource</code> on the Elevation service changed none of its findings.</li>
<li><b>Rules on flags and data labels.</b> DR01 and AC23 fire on any unencrypted flow that carries data marked as credentials, so they appear on
almost every local flow; CR05 fires on any store without a declared RSA or AES algorithm, including a plaintext one; DE04 fires on every store,
log or not.</li>
<li><b>Element types without rules.</b> No rule fired on the User (Actor) or the Web site (ExternalEntity) in these models, so the Spoofing and
Repudiation rows of the original have no counterpart.</li>
<li><b>No propagation.</b> The original records threats "as a consequence" of another element's weakness (DPAPI's lack of caller identity makes
the stores readable); pytm judges each element on its own attributes.</li>
</ul>

<h2 id="detail">Cell by cell</h2>
{detail}

<h2 id="method">Method and caveats</h2>
<ul class="note">
<li>Original verdicts: Threat Dragon status <i>Open</i> = relevant, <i>NotApplicable</i> and <i>Mitigated</i> = not relevant; "consequence" taken
from the threat description. The reasoning column is the first part of each description, without its "Relies on" list.</li>
<li>pytm: run on the models in <code>Input/</code> (scenario and attacker model only), pytm's built-in library, no exclusions. The attacker
('Infostealer malware') and its flows are out of scope in the pytm models, as in the original analyses.</li>
<li>The STRIDE category of each pytm finding comes from <code>stride_mapping.json</code>, written by Claude; changing it changes these tables.</li>
<li>The model files set pytm attributes only where the scenario states the fact; everything else is pytm's default.</li>
</ul>
</main></body></html>
"""
    (HERE / "comparison.html").write_text(page, encoding="utf-8")
    print("comparison.html", dict(tot), "of", total_cells, "| process profiles:", sorted(proc_profiles))


if __name__ == "__main__":
    main()
