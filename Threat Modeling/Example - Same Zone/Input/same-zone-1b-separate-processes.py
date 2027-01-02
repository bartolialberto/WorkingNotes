#!/usr/bin/env python3
"""Same zone, Case 1b - separate OS processes (checkout-api / pricing-worker)

OWASP pytm model of the scenario only (design, attacker model and scope), as the
input for a STRIDE analysis.

Elements outside the scope of this analysis (A, DF_A1, D_app, D_audit, DF_2A,
DF_2U) are in the model with inScope = False, so pytm draws them but does not
analyse them.

Usage (pytm 1.4):
    python same-zone-1b-separate-processes.py --dfd | dot -Tpng -o dfd.png
    python same-zone-1b-separate-processes.py --json model.json
"""

from pytm import TM, Actor, Boundary, Data, Dataflow, Datastore, Process

SCENARIO = """\
SCENARIO - Case 1b: separate OS processes

LAYOUT. Two processes, P1 and P2, and a data flow DF_12 between them, all in the same
trust zone Z. An external actor A is connected to P1 (flow DF_A1). Two data stores in
the same zone can be reached only by P2: D_app holds the application data (flow DF_2A),
D_audit holds the audit records (flow DF_2U).

DESIGN
The same layout as Case 1a (P1 = checkout-api, logs the user in and holds the
session-signing key; both processes in one container under the service account
svc-orders), but P1 passes A's data on instead of turning it into a fixed record, and
the stores are protected differently:
- P1 checks only the request's format and size. It forwards the raw JSON order to P2
  over a Unix domain socket in a 0700 folder (closed to other processes). The order
  includes promo_code, a free-text note and a user_id copied from a request header. P1
  waits for P2 with no timeout, and passes P2's error messages back to A.
- P2 is pricing-worker. It:
  - turns the JSON back into objects with a library that handles polymorphic types;
  - builds its SQL query on D_app by pasting promo_code into it;
  - applies promotion rules whose cost grows with the number of line items;
  - writes the ledger to D_app and the audit entry to D_audit, using the forwarded
    user_id;
  - when it hits an error, writes the full order (including payment details) into
    D_audit as "error context", and returns the database error text to P1.
- D_app / D_audit: P2's database role has full rights on both stores, including update
  and delete on D_audit. A wider auditing team can read D_audit.
"""

ATTACKER_MODEL = """\
ATTACKER MODEL. The attacker is outside trust zone Z. An attacker who already runs code
under the zone's identity is out of scope.
"""

SCOPE = """\
SCOPE. Analyse P1, P2 and the flow DF_12 between them, i.e. the elements inside trust
zone Z. Out of scope, to be analysed separately: A, DF_A1 and P1's handling of A's
requests (boundary analysis); D_app, D_audit, DF_2A and DF_2U (data-store analysis); the
container, the OS account, images and operator access (host and platform security).
"""

tm = TM("Same zone, Case 1b - separate OS processes (checkout-api / pricing-worker)")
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
checkout-api. Logs the user in (so it holds the session-signing key). It checks only the
request's format and size, and forwards the raw JSON order to P2. The order includes
promo_code, a free-text note and a user_id copied from a request header. P1 waits for P2
with no timeout, and passes P2's error messages back to A.
"""
p1.inBoundary = zone
p1.controls.implementsAuthenticationScheme = True  # logs the user in
p1.controls.checksInputBounds = True  # checks only the request's format and size

p2 = Process("P2")
p2.description = """\
pricing-worker. It:
- turns the JSON back into objects with a library that handles polymorphic types;
- builds its SQL query on D_app by pasting promo_code into it;
- applies promotion rules whose cost grows with the number of line items;
- writes the ledger to D_app and the audit entry to D_audit, using the forwarded
  user_id;
- when it hits an error, writes the full order (including payment details) into D_audit
  as "error context", and returns the database error text to P1.
"""
p2.inBoundary = zone
p2.protocol = 'Unix domain socket (in a 0700 folder)'  # protocol of DF_12, P2's incoming flow

# --- Data stores (out of scope) ----------------------------------------------
d_app = Datastore("D_app")
d_app.description = """\
Application data (the ledger), SQL. P2's database role has full rights on it.

Out of scope here: analysed separately (data-store analysis).
"""
d_app.inBoundary = zone
d_app.inScope = False
d_app.isSQL = True  # SQL queries

d_audit = Datastore("D_audit")
d_audit.description = """\
Audit records. P2's database role has full rights on it, including update and delete. A
wider auditing team can read it.

Out of scope here: analysed separately (data-store analysis).
"""
d_audit.inBoundary = zone
d_audit.inScope = False
d_audit.storesLogData = True  # audit records
d_audit.storesSensitiveData = True  # full orders incl. payment details on errors

# --- Data --------------------------------------------------------------------
record = Data(
    'Raw JSON order',
    description="""\
The order as sent by A: includes promo_code, a free-text note, a user_id copied from a
request header, and payment details.
""",
    format='JSON',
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
A Unix domain socket in a 0700 folder (closed to other processes). Carries the raw JSON
order (promo_code, free-text note, user_id from a request header, payment details) from
P1 to P2; P2 answers with a status or the database error text.
"""
df_12.protocol = 'Unix domain socket (in a 0700 folder)'  # pytm copies the sink's protocol onto the flow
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
