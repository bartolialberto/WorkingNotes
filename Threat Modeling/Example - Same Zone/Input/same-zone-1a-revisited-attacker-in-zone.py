#!/usr/bin/env python3
"""Same zone, Case 1a revisited - attacker runs code in the zone

OWASP pytm model of the scenario only (design, attacker model and scope), as the
input for a STRIDE analysis.

Elements outside the scope of this analysis (A, DF_A1, D_app, D_audit, DF_2A,
DF_2U) are in the model with inScope = False, so pytm draws them but does not
analyse them.

Usage (pytm 1.4):
    python same-zone-1a-revisited-attacker-in-zone.py --dfd | dot -Tpng -o dfd.png
    python same-zone-1a-revisited-attacker-in-zone.py --json model.json
"""

from pytm import TM, Actor, Boundary, Data, Dataflow, Datastore, Process

SCENARIO = """\
SCENARIO - Case 1a revisited: attacker runs code in the zone

LAYOUT. Two processes, P1 and P2, and a data flow DF_12 between them, all in the same
trust zone Z. An external actor A is connected to P1 (flow DF_A1). Two data stores in
the same zone can be reached only by P2: D_app holds the application data (flow DF_2A),
D_audit holds the audit records (flow DF_2U).

DESIGN
The design is exactly as in Case 1a (separate OS processes in the same container):
- Both processes run in a dedicated container under one service account, svc-orders,
  maintained by one team.
- A is a customer's browser.
- P1 is checkout-api. It:
  - logs the user in (so it holds the session-signing key);
  - validates the order;
  - computes the total itself;
  - turns each order into a fixed internal record: order_id (a UUID that P1 generates),
    user_id (from the verified session), action (one value from a fixed list),
    amount_cents (a bounded integer) and currency (one value from a fixed list). No free
    text from A goes any further;
  - waits for P2's acknowledgement with a timeout, using a bounded queue, and fails the
    request cleanly if P2 doesn't answer.
- P2 is ledger-writer. For each record it:
  - checks the record against the fixed schema (types, ranges, allowed values) and
    rejects anything outside it;
  - writes the ledger entry to D_app with parameterised queries;
  - appends an audit entry to D_audit (verified user_id, order_id, action, amount, P2's
    own timestamp, outcome);
  - acknowledges the record to P1 with a status code only.
  The work per record is constant. If the audit write fails, the ledger write is rolled
  back and P2 returns an error.
- D_app / D_audit: only P2 holds their credentials, and P1 has none. P2's database role
  can only insert into D_audit (no update, no delete).
- DF_12 is a socketpair() created by a supervisor process. Only these two processes can
  use it.
"""

ATTACKER_MODEL = """\
ATTACKER MODEL. The attacker can run code as the zone's own account, svc-orders, inside
the container (Linux): the exclusion made in Case 1a no longer holds. How the attacker
got there is not part of this analysis.
"""

SCOPE = """\
SCOPE. Analyse P1, P2 and the flow DF_12 between them, i.e. the elements inside trust
zone Z. Out of scope, to be analysed separately: A, DF_A1 and P1's handling of A's
requests (boundary analysis); D_app, D_audit, DF_2A and DF_2U (data-store analysis); the
container, the OS account, images and operator access (host and platform security).
"""

tm = TM("Same zone, Case 1a revisited - attacker runs code in the zone")
tm.description = "\n\n".join([SCENARIO, ATTACKER_MODEL, SCOPE])
tm.isOrdered = True
tm.assumptions = [ATTACKER_MODEL, SCOPE]

# --- Trust zone --------------------------------------------------------------
zone = Boundary("Trust zone Z")
zone.description = """\
Trust zone Z. P1 and P2 are separate OS processes in one container, under one service
account (svc-orders).
"""

# --- External actor (out of scope) -------------------------------------------
a = Actor("A")
a.description = """\
A customer's browser.

Out of scope here: analysed separately (boundary analysis).
"""
a.inScope = False

# --- Processes (in scope) ----------------------------------------------------
p1 = Process("P1")
p1.description = """\
checkout-api. It:
- logs the user in (so it holds the session-signing key);
- validates the order;
- computes the total itself;
- turns each order into a fixed internal record: order_id (a UUID that P1 generates),
  user_id (from the verified session), action (one value from a fixed list),
  amount_cents (a bounded integer) and currency (one value from a fixed list). No free
  text from A goes any further;
- waits for P2's acknowledgement with a timeout, using a bounded queue, and fails the
  request cleanly if P2 doesn't answer.
"""
p1.inBoundary = zone
p1.controls.implementsAuthenticationScheme = True  # logs the user in
p1.controls.validatesInput = True  # validates the order
p1.controls.definesConnectionTimeout = True  # waits for P2 with a timeout
p1.controls.handlesResourceConsumption = True  # bounded queue towards P2

p2 = Process("P2")
p2.description = """\
ledger-writer. For each record it:
- checks the record against the fixed schema (types, ranges, allowed values) and rejects
  anything outside it;
- writes the ledger entry to D_app with parameterised queries;
- appends an audit entry to D_audit (verified user_id, order_id, action, amount, P2's
  own timestamp, outcome);
- acknowledges the record to P1 with a status code only.
The work per record is constant. If the audit write fails, the ledger write is rolled
back and P2 returns an error.
"""
p2.inBoundary = zone
p2.protocol = 'socketpair() (AF_UNIX, created by a supervisor)'  # protocol of DF_12, P2's incoming flow
p2.controls.validatesInput = True  # checks every record against the fixed schema
p2.controls.checksInputBounds = True  # schema covers types, ranges, allowed values
p2.controls.usesParameterizedInput = True  # parameterised queries
p1.OS = "Linux"
p2.OS = "Linux"

# --- Data stores (out of scope) ----------------------------------------------
d_app = Datastore("D_app")
d_app.description = """\
Application data (the ledger). Only P2 holds its credentials; P1 has none.

Out of scope here: analysed separately (data-store analysis).
"""
d_app.inBoundary = zone
d_app.inScope = False

d_audit = Datastore("D_audit")
d_audit.description = """\
Audit records. Only P2 holds its credentials; P1 has none. P2's database role can only
insert into D_audit (no update, no delete).

Out of scope here: analysed separately (data-store analysis).
"""
d_audit.inBoundary = zone
d_audit.inScope = False
d_audit.storesLogData = True  # audit records

# --- Data --------------------------------------------------------------------
record = Data(
    'Order record',
    description="""\
Fixed internal record: order_id (UUID generated by P1), user_id (from the verified
session), action (fixed list), amount_cents (bounded integer), currency (fixed list). No
free text from A.
""",
    format='fixed record',
)

# --- Data flows --------------------------------------------------------------
df_a1 = Dataflow(a, p1, "DF_A1")
df_a1.description = """\
A's requests to P1.

Out of scope here: analysed separately (boundary analysis).
"""
df_a1.inScope = False
df_a1.order = 1

df_12 = Dataflow(p1, p2, "DF_12")
df_12.description = """\
A socketpair() created by a supervisor process; only P1 and P2 can use it. Carries the
fixed record from P1 to P2; P2 answers with a status code only.
"""
df_12.protocol = 'socketpair() (AF_UNIX, created by a supervisor)'  # pytm copies the sink's protocol onto the flow
df_12.data = record
df_12.order = 2

df_2a = Dataflow(p2, d_app, "DF_2A")
df_2a.description = """\
P2's reads and writes on D_app.

Out of scope here: analysed separately (data-store analysis).
"""
df_2a.note = "read/write"
df_2a.inScope = False
df_2a.order = 3

df_2u = Dataflow(p2, d_audit, "DF_2U")
df_2u.description = """\
P2's audit writes to D_audit.

Out of scope here: analysed separately (data-store analysis).
"""
df_2u.inScope = False
df_2u.order = 4

if __name__ == "__main__":
    tm.process()
