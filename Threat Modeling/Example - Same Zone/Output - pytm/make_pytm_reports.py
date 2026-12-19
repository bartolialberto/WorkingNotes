"""Run OWASP pytm on every scenario model in ../Input and write one browsable
HTML report per scenario plus an index.html into this folder.

The reports show pytm's own output only: the findings come from pytm's
built-in threat library, matched against the attributes set in each model.
Nothing is added, removed or reworded. The only addition is a STRIDE
category per finding, read from stride_mapping.json: that mapping is NOT part
of pytm (its library has no STRIDE categories) and is labelled as such.

Usage:  python make_pytm_reports.py
Needs:  pytm (pip install pytm) and Graphviz's dot (on PATH or in the default
        install folder).
"""

import datetime
import html
import importlib.metadata
import json
import re
import shutil
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pytm

HERE = Path(__file__).resolve().parent
MODELS = HERE.parent / "Input"
EXAMPLE = re.sub(r"^Example - ", "", HERE.parent.name)
DOT = shutil.which("dot") or r"C:\Program Files\Graphviz\bin\dot.exe"
LIB = Path(pytm.__file__).parent / "threatlib" / "threats.json"
PYTM_VERSION = importlib.metadata.version("pytm")
SEV_ORDER = ["Very High", "High", "Medium", "Low", "Very Low", "Info", ""]
SEV_CLASS = {"Very High": "vh", "High": "h", "Medium": "m", "Low": "l", "Very Low": "vl"}

library = {t["SID"]: t for t in json.load(open(LIB, encoding="utf-8"))}
STRIDE_FILE = json.load(open(HERE / "stride_mapping.json", encoding="utf-8"))
STRIDE = STRIDE_FILE["map"]
STRIDE_NAMES = {"S": "Spoofing", "T": "Tampering", "R": "Repudiation",
                "I": "Information Disclosure", "D": "Denial of Service",
                "E": "Elevation of Privilege"}
STRIDE_ORDER = list(STRIDE_NAMES)
MAPPING_NOTE = ("STRIDE categories are <b>not pytm output</b>: pytm's library has none. They come from "
                "a separate mapping written by Claude (<code>stride_mapping.json</code>), one primary "
                "category per pytm threat plus any secondary ones, by the main effect of the attack "
                "pattern. Review it before relying on it.")
esc = html.escape


def stride_of(sid):
    m = STRIDE.get(sid)
    return (m["primary"], m.get("secondary", []), m.get("why", "")) if m else ("?", [], "")


def stride_badge(sid):
    p, sec, _ = stride_of(sid)
    title = STRIDE_NAMES.get(p, "not mapped") + (
        " (also: " + ", ".join(STRIDE_NAMES[x] for x in sec) + ")" if sec else "")
    extra = f'<span class="sec">+{"".join(sec)}</span>' if sec else ""
    return f'<span class="st st{p}" title="{esc(title)}">{esc(p)}{extra}</span>'


def stride_table(findings, targets):
    """Element x STRIDE table (primary category), listing the pytm IDs in each cell."""
    cell = defaultdict(list)
    for f in findings:
        cell[(f["target"], stride_of(f["threat_id"])[0])].append(f["threat_id"])
    cats = STRIDE_ORDER + (["?"] if any(k[1] == "?" for k in cell) else [])
    out = "<tr><th>Element</th>" + "".join(
        f'<th title="{STRIDE_NAMES.get(c, "not mapped")}">{c} &ndash; {STRIDE_NAMES.get(c, "not mapped")}</th>'
        for c in cats) + "</tr>"
    for t in targets:
        out += f"<tr><td><b>{esc(t)}</b></td>"
        for c in cats:
            ids = sorted(set(cell[(t, c)]), key=lambda s: (family(s), int(re.sub(r"\D", "", s) or 0)))
            out += (f'<td class="sx"><b>{len(cell[(t, c)])}</b><br><span class="ids">{" ".join(ids)}</span></td>'
                    if ids else '<td class="sx e">&ndash;</td>')
        out += "</tr>"
    return out


def element_order(data):
    """In-scope element names in model order: actors, assets, then flows."""
    return [e["name"] for k in ("actors", "assets", "flows") for e in data[k] if e.get("inScope", True)]


def short_label(name):
    """'Same zone, Case 1a - separate OS processes' -> 'Case 1a'."""
    return re.sub(r"^(Same zone|Chrome on Windows), ", "", name).split(" - ")[0]


def sev_rank(s):
    return SEV_ORDER.index(s) if s in SEV_ORDER else len(SEV_ORDER)


def run_pytm(model):
    """Return (pytm JSON export, SVG of the colour-mapped DFD)."""
    tmp = HERE / f".{model.stem}.json"
    subprocess.run([sys.executable, model.name, "--json", str(tmp)], cwd=MODELS, check=True)
    data = json.loads(tmp.read_text(encoding="utf-8"))
    tmp.unlink()
    dot_src = subprocess.run([sys.executable, model.name, "--dfd", "--colormap"], cwd=MODELS,
                             check=True, capture_output=True, text=True).stdout
    svg = subprocess.run([DOT, "-Tsvg"], input=dot_src, check=True, capture_output=True,
                         text=True, encoding="utf-8").stdout
    svg = svg[svg.find("<svg"):]                       # drop XML prolog / doctype
    return data, svg


def linkify(refs):
    out = []
    for r in [x.strip() for x in (refs or "").split(",") if x.strip()]:
        out.append(f'<a href="{esc(r)}" target="_blank" rel="noopener">{esc(r)}</a>'
                   if r.startswith("http") else esc(r))
    return "<br>".join(out)


def model_elements(data):
    """Rows (kind, name, in scope, boundary, attributes that differ from defaults)."""
    rows = []
    groups = [("Actor", data["actors"]), ("Asset", data["assets"]), ("Data flow", data["flows"])]
    for kind, items in groups:
        for e in items:
            k = e.get("__class__", kind)
            facts = [f"controls.{c}" for c, v in (e.get("controls") or {}).items() if v is True]
            for attr in ("OS", "codeType", "protocol", "isSQL", "storesLogData",
                         "storesSensitiveData", "storesPII", "note"):
                v = e.get(attr)
                if attr == "codeType" and v == "Unmanaged":
                    continue
                if v not in (None, "", False, -1):
                    facts.append(f"{attr} = {v}")
            if kind == "Data flow":
                k = "Dataflow"
                src, snk = e.get("source"), e.get("sink")
                facts.insert(0, f"{src} &rarr; {snk}" if src and snk else "")
            b = e.get("inBoundary")
            rows.append((k, e["name"], e.get("inScope", True),
                         b if isinstance(b, str) else (b or {}).get("name", "") if b else "",
                         [f for f in facts if f]))
    return rows


CSS = """
:root{--fg:#1d2330;--mut:#5b6474;--bd:#d9dde5;--bg:#f6f7f9;--acc:#2456a6}
*{box-sizing:border-box}body{font:15px/1.5 system-ui,Segoe UI,Arial,sans-serif;color:var(--fg);margin:0;background:#fff}
header{background:var(--bg);border-bottom:1px solid var(--bd);padding:18px 28px}
header h1{margin:0 0 4px;font-size:21px}header p{margin:0;color:var(--mut);font-size:13px}
nav.toc{position:sticky;top:0;background:#fff;border-bottom:1px solid var(--bd);padding:8px 28px;z-index:5;font-size:14px}
nav.toc a{margin-right:18px;color:var(--acc);text-decoration:none}
main{padding:8px 28px 60px;max-width:1250px}
h2{font-size:18px;margin:30px 0 10px;padding-bottom:4px;border-bottom:2px solid var(--bd)}
pre.scn{white-space:pre-wrap;background:var(--bg);border:1px solid var(--bd);border-radius:6px;padding:12px 14px;font:13px/1.5 Consolas,monospace}
table{border-collapse:collapse;font-size:13.5px;margin:6px 0}th,td{border:1px solid var(--bd);padding:5px 9px;text-align:left;vertical-align:top}
th{background:var(--bg)}td.n{text-align:center}tr.oos td{color:var(--mut)}
.dfd{border:1px solid var(--bd);border-radius:6px;padding:10px;text-align:center;overflow:auto}.dfd svg{max-width:100%;height:auto}
.sev{display:inline-block;min-width:74px;text-align:center;border-radius:10px;padding:0 8px;font-size:12px;font-weight:600}
.sev.vh{background:#7a1010;color:#fff}.sev.h{background:#d9481c;color:#fff}.sev.m{background:#f0b429}.sev.l{background:#9cc7f0}.sev.vl{background:#dde7f2}
.filters{display:flex;flex-wrap:wrap;gap:10px;align-items:center;background:var(--bg);border:1px solid var(--bd);border-radius:6px;padding:9px 12px;margin:8px 0 12px;position:sticky;top:38px;z-index:4}
.filters input[type=search]{flex:1;min-width:220px;padding:5px 8px;border:1px solid var(--bd);border-radius:4px}
.filters select{padding:4px}.filters button{padding:4px 10px;border:1px solid var(--bd);background:#fff;border-radius:4px;cursor:pointer}
#count{color:var(--mut);font-size:13px}
details.f{border:1px solid var(--bd);border-radius:6px;margin:6px 0;background:#fff}
details.f>summary{cursor:pointer;padding:7px 11px;display:flex;gap:10px;align-items:center;list-style:none}
details.f>summary::-webkit-details-marker{display:none}
details.f>summary .id{font:600 13px Consolas,monospace;min-width:52px}
details.f>summary .tg{font:12px Consolas,monospace;background:var(--bg);border:1px solid var(--bd);border-radius:4px;padding:0 6px}
details.f[open]>summary{border-bottom:1px solid var(--bd);background:var(--bg)}
details.f .body{padding:6px 14px 10px}details.f dt{font-weight:600;margin-top:8px;font-size:13px;color:var(--mut)}
details.f dd{margin:2px 0 0}code{font:12.5px Consolas,monospace;background:var(--bg);padding:1px 4px;border-radius:3px}
.note{color:var(--mut);font-size:13px}
.st{display:inline-block;min-width:26px;text-align:center;border-radius:4px;padding:0 5px;font:700 12px Consolas,monospace;color:#fff;background:#666}
.st .sec{font-weight:400;opacity:.85;margin-left:2px}.stS{background:#6a3d9a}.stT{background:#b15928}.stR{background:#33a02c}.stI{background:#1f78b4}.stD{background:#e31a1c}.stE{background:#222}
td.sx{min-width:92px}td.sx.e{color:#aaa;text-align:center}.ids{font:11.5px Consolas,monospace;color:var(--mut)}
.callout{border-left:4px solid #b15928;background:#fdf3ec;padding:8px 12px;font-size:13.5px;margin:8px 0}
.mx td.c{text-align:center;font:12px Consolas,monospace}.mx td.c.hit{background:#fdebd3}
"""

JS = """
const q=document.getElementById('q'),el=document.getElementById('el'),sv=document.getElementById('sv'),fam=document.getElementById('fam'),st=document.getElementById('st');
const items=[...document.querySelectorAll('details.f')],cnt=document.getElementById('count');
function apply(){const t=q.value.toLowerCase();let n=0;
 for(const d of items){const ok=(!el.value||d.dataset.el===el.value)&&(!sv.value||d.dataset.sev===sv.value)&&(!fam.value||d.dataset.fam===fam.value)&&(!st.value||d.dataset.st===st.value)&&(!t||d.textContent.toLowerCase().includes(t));
  d.style.display=ok?'':'none';if(ok)n++;}
 cnt.textContent=n+' of '+items.length+' findings shown';}
[q,el,sv,fam,st].forEach(x=>x.addEventListener('input',apply));
document.getElementById('xo').onclick=()=>items.forEach(d=>{if(d.style.display!=='none')d.open=true});
document.getElementById('xc').onclick=()=>items.forEach(d=>d.open=false);
document.getElementById('rs').onclick=()=>{q.value='';el.value='';sv.value='';fam.value='';st.value='';apply()};
apply();
"""


def family(sid):
    return re.match(r"[A-Z]+", sid).group(0)


def report(model, data, svg, stamp):
    title = data["name"]
    order = element_order(data)
    findings = sorted(data["findings"], key=lambda f: (
        order.index(f["target"]) if f["target"] in order else 999,
        sev_rank(f.get("severity", "")), f["threat_id"]))
    targets = [t for t in order if any(f["target"] == t for f in findings)] + \
        sorted({f["target"] for f in findings} - set(order))
    sevs = sorted({f.get("severity", "") for f in findings}, key=sev_rank)
    fams = sorted({family(f["threat_id"]) for f in findings})

    # summary: element x severity
    by = Counter((f["target"], f.get("severity", "")) for f in findings)
    summ = "<tr><th>Element</th>" + "".join(f"<th>{esc(s)}</th>" for s in sevs) + "<th>Total</th></tr>"
    for t in targets:
        summ += f"<tr><td><b>{esc(t)}</b></td>" + "".join(
            f'<td class="n">{by[(t, s)] or ""}</td>' for s in sevs) + \
            f'<td class="n"><b>{sum(by[(t, s)] for s in sevs)}</b></td></tr>'
    summ += "<tr><th>Total</th>" + "".join(
        f'<th class="n">{sum(by[(t, s)] for t in targets)}</th>' for s in sevs) + \
        f'<th class="n">{len(findings)}</th></tr>'

    elems = ""
    for kind, name, ins, bnd, facts in model_elements(data):
        elems += (f'<tr class="{"" if ins else "oos"}"><td>{esc(kind)}</td><td><b>{esc(name)}</b></td>'
                  f'<td>{"yes" if ins else "no"}</td><td>{esc(bnd)}</td>'
                  f'<td>{"<br>".join(f"<code>{x}</code>" for x in facts)}</td></tr>')

    cards = []
    for f in findings:
        lib = library.get(f["threat_id"], {})
        sev = f.get("severity", "")
        sp, ssec, swhy = stride_of(f["threat_id"])
        stride_txt = (f"<b>{esc(STRIDE_NAMES.get(sp, 'not mapped'))}</b>"
                      + (" (also: " + ", ".join(STRIDE_NAMES[x] for x in ssec) + ")" if ssec else "")
                      + (f" &mdash; {esc(swhy)}" if swhy else ""))
        rows = [("STRIDE (mapping by Claude, not pytm output)", stride_txt),
                ("Rule that fired (pytm condition)", f"<code>{esc(f.get('condition', ''))}</code>"),
                ("Details", esc(f.get("details", ""))),
                ("Prerequisites", esc(lib.get("prerequisites", ""))),
                ("Example", esc(f.get("example", ""))),
                ("Mitigations (pytm library text)", esc(f.get("mitigations", ""))),
                ("References", linkify(f.get("references", "")))]
        body = "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in rows if v)
        cards.append(
            f'<details class="f" data-el="{esc(f["target"])}" data-sev="{esc(sev)}" data-fam="{family(f["threat_id"])}" data-st="{sp}">'
            f'<summary><span class="sev {SEV_CLASS.get(sev, "")}">{esc(sev or "n/a")}</span>{stride_badge(f["threat_id"])}'
            f'<span class="id">{esc(f["threat_id"])}</span><span class="tg">{esc(f["target"])}</span>'
            f'<span>{esc(f.get("description", ""))}</span>'
            f'<span class="note" style="margin-left:auto">likelihood: {esc(f.get("likelihood", "") or "n/a")}</span>'
            f'</summary><div class="body"><dl>{body}</dl></div></details>')

    assumptions = "".join(f"<li>{esc(a if isinstance(a, str) else a.get('name', ''))}</li>"
                          for a in data.get("assumptions", []))
    opt = lambda vals: "".join(f'<option value="{esc(v)}">{esc(v or "n/a")}</option>' for v in vals)

    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>pytm analysis - {esc(title)}</title><style>{CSS}</style></head><body>
<header><h1>pytm analysis &mdash; {esc(title)}</h1>
<p>Model: <code>{esc(model.name)}</code> &middot; OWASP pytm {esc(PYTM_VERSION)} &middot; built-in threat library ({len(library)} threats) &middot; generated {stamp}.
Unedited pytm output: findings are neither added, removed nor re-classified.</p></header>
<nav class="toc"><a href="index.html">&larr; All scenarios</a><a href="#scenario">Scenario</a><a href="#dfd">Diagram</a>
<a href="#model">Model inputs</a><a href="#summary">Summary</a><a href="#stride">STRIDE view</a><a href="#findings">Findings ({len(findings)})</a></nav>
<main>
<h2 id="scenario">Scenario and attacker model (input)</h2>
<pre class="scn">{esc(data.get("description", ""))}</pre>
<p><b>Assumptions recorded in the model</b> (pytm stores them; none excludes any threat):</p><ul class="note">{assumptions}</ul>

<h2 id="dfd">Data-flow diagram</h2>
<p class="note">Drawn by pytm with <code>--colormap</code>: each element is coloured by the highest severity pytm found for it
(red = very high, yellow = medium to high, green = low or none).</p>
<div class="dfd">{svg}</div>

<h2 id="model">Model inputs pytm reasoned on</h2>
<p class="note">pytm matches each library rule against these attributes; anything not listed keeps pytm's default
(controls default to <i>false</i>). Elements with <i>in scope = no</i> are not analysed.</p>
<table><tr><th>Kind</th><th>Name</th><th>In scope</th><th>Boundary</th><th>Attributes set in the model</th></tr>{elems}</table>

<h2 id="summary">Summary: findings by element and severity</h2>
<table>{summ}</table>
<p class="note">Threat families (pytm SID prefixes) found: {", ".join(f"<code>{x}</code> ({sum(1 for f in findings if family(f['threat_id']) == x)})" for x in fams)}.
pytm's library does not assign STRIDE categories.</p>

<h2 id="stride">STRIDE view (mapped)</h2>
<p class="callout">{MAPPING_NOTE} Cells count findings by <i>primary</i> category and list the pytm threat IDs;
the finding cards show secondary categories as <code>+X</code>. In STRIDE-per-element a data flow is examined only
for T, I and D.</p>
<table>{stride_table(findings, targets)}</table>

<h2 id="findings">Findings</h2>
<div class="filters">
<input type="search" id="q" placeholder="Search text in all findings...">
<label>Element <select id="el"><option value="">all</option>{opt(targets)}</select></label>
<label>Severity <select id="sv"><option value="">all</option>{opt(sevs)}</select></label>
<label>STRIDE <select id="st"><option value="">all</option>{"".join(f'<option value="{c}">{c} - {STRIDE_NAMES[c]}</option>' for c in STRIDE_ORDER if any(stride_of(f["threat_id"])[0] == c for f in findings))}</select></label>
<label>Family <select id="fam"><option value="">all</option>{opt(fams)}</select></label>
<button id="xo">Expand shown</button><button id="xc">Collapse all</button><button id="rs">Reset</button>
<span id="count"></span></div>
{"".join(cards)}
</main><script>{JS}</script></body></html>
"""


def index(results, stamp):
    """Overview page with a scenario x threat matrix."""
    cols = [(m, d) for m, d, _ in results]
    hits = defaultdict(lambda: defaultdict(list))
    meta = {}
    for m, d in cols:
        for f in d["findings"]:
            hits[f["threat_id"]][m.stem].append(f["target"])
            meta[f["threat_id"]] = (f.get("description", ""), f.get("severity", ""))
    sids = sorted(hits, key=lambda s: (family(s), int(re.sub(r"\D", "", s) or 0)))

    cards = ""
    for m, d in cols:
        c = Counter(stride_of(f["threat_id"])[0] for f in d["findings"])
        cards += (f'<tr><td><a href="{m.stem}-pytm-report.html"><b>{esc(d["name"])}</b></a></td>'
                  f'<td class="n">{len(element_order(d))}</td>'
                  f'<td class="n">{len({f["target"] for f in d["findings"]})}</td>'
                  + "".join(f'<td class="n">{c[x] or "&ndash;"}</td>' for x in STRIDE_ORDER)
                  + f'<td class="n"><b>{len(d["findings"])}</b></td></tr>')
    head = "".join(f'<th style="writing-mode:vertical-rl;transform:rotate(180deg);font-weight:500">'
                   f'{esc(short_label(d["name"]))}</th>' for _, d in cols)

    def hitcell(s, m, d):
        names = [t for t in element_order(d) if t in hits[s][m.stem]]
        text = " ".join(names)
        if not names:
            return '<td class="c"></td>'
        if len(text) <= 18:
            return f'<td class="c hit">{esc(text)}</td>'
        return f'<td class="c hit" title="{esc(", ".join(names))}">{len(names)} el.</td>'
    mx = ""
    for s in sids:
        desc, sev = meta[s]
        mx += (f'<tr><td><code>{s}</code></td><td>{esc(desc)}</td><td>{stride_badge(s)}</td><td><span class="sev {SEV_CLASS.get(sev, "")}">{esc(sev)}</span></td>'
               + "".join(hitcell(s, m, d) for m, d in cols) + "</tr>")
    srows = ""
    for m, d in cols:
        c = Counter((f["target"], stride_of(f["threat_id"])[0]) for f in d["findings"])
        els = [t for t in element_order(d) if any(f["target"] == t for f in d["findings"])]
        for i, t in enumerate(els):
            lead = (f'<td rowspan="{len(els)}"><a href="{m.stem}-pytm-report.html#stride">'
                    f'{esc(short_label(d["name"]))}</a></td>') if i == 0 else ""
            srows += (f"<tr>{lead}<td>{esc(t)}</td>"
                      + "".join(f'<td class="n">{c[(t, x)] or "&ndash;"}</td>' for x in STRIDE_ORDER) + "</tr>")
    maprows = ""
    for s in sids:
        p, sec, why = stride_of(s)
        maprows += (f"<tr><td><code>{s}</code></td><td>{esc(meta[s][0])}</td>"
                    f"<td>{stride_badge(s)} {esc(STRIDE_NAMES.get(p, 'not mapped'))}</td>"
                    f"<td>{esc(', '.join(STRIDE_NAMES[x] for x in sec))}</td><td>{esc(why)}</td></tr>")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>pytm analyses - {esc(EXAMPLE)} scenarios</title><style>{CSS}</style></head><body>
<header><h1>pytm analyses &mdash; {esc(EXAMPLE)} scenarios</h1>
<p>OWASP pytm {esc(PYTM_VERSION)} &middot; built-in threat library ({len(library)} threats) &middot; generated {stamp}.
Each report is pytm's unedited output for one model in <code>Input/</code>.
&middot; <a href="comparison.html">Comparison with the original analyses &rarr;</a></p></header>
<main>
<h2>Reports</h2>
<table><tr><th>Scenario</th><th>Elements in scope</th><th>Elements with findings</th>{"".join(f'<th title="{STRIDE_NAMES[c]}">{c}*</th>' for c in STRIDE_ORDER)}<th>Total findings</th></tr>{cards}</table>
<p class="note">* Findings by primary STRIDE category, mapped by Claude (not pytm output).</p>
<h2>Which pytm threats fire in which scenario</h2>
<p class="note">Rows: every threat pytm reported in at least one scenario. Cells: the elements it was reported on
(or how many, with the names on hover).</p>
<table class="mx"><tr><th>SID</th><th>Threat</th><th>STRIDE*</th><th>Severity</th>{head}</tr>{mx}</table>
<p class="note">* Mapped by Claude, not pytm output; see the mapping below.</p>
<h2>STRIDE view per scenario (mapped)</h2>
<p class="callout">{MAPPING_NOTE} Counts by primary category.</p>
<table><tr><th>Scenario</th><th>Element</th>{"".join(f'<th title="{STRIDE_NAMES[c]}">{c}</th>' for c in STRIDE_ORDER)}</tr>{srows}</table>
<h2 id="mapping">STRIDE mapping used (by Claude, not pytm)</h2>
<p class="note">{esc(STRIDE_FILE["_about"])}</p>
<table><tr><th>SID</th><th>pytm threat</th><th>Primary</th><th>Secondary</th><th>Reason</th></tr>{maprows}</table>
</main></body></html>
"""


def main():
    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    results = []
    # document order: base cases first, then the "revisited" ones
    for model in sorted(MODELS.glob("*.py"), key=lambda p: ("revisited" in p.stem, p.stem)):
        data, svg = run_pytm(model)
        out = HERE / f"{model.stem}-pytm-report.html"
        out.write_text(report(model, data, svg, stamp), encoding="utf-8")
        results.append((model, data, out))
        print(f"{out.name}: {len(data['findings'])} findings")
    (HERE / "index.html").write_text(index(results, stamp), encoding="utf-8")
    print("index.html")


if __name__ == "__main__":
    main()
