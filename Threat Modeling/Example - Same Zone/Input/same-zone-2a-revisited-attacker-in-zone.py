#!/usr/bin/env python3
"""Same zone, Case 2a revisited - attacker runs code in the zone

OWASP pytm model of the scenario only (design, attacker model and scope), as the
input for a STRIDE analysis.

Elements outside the scope of this analysis (A, DF_A1, D_app, D_audit, DF_2A,
DF_2U) are in the model with inScope = False, so pytm draws them but does not
analyse them.

Usage (pytm 1.4):
    python same-zone-2a-revisited-attacker-in-zone.py --dfd | dot -Tpng -o dfd.png
    python same-zone-2a-revisited-attacker-in-zone.py --json model.json
"""

from pytm import TM, Actor, Boundary, Data, Dataflow, Datastore, Process

SCENARIO = """\
SCENARIO - Case 2a revisited: attacker runs code in the zone

LAYOUT. Two processes, P1 and P2, and a data flow DF_12 between them, all in the same
trust zone Z. An external actor A is connected to P1 (flow DF_A1). Two data stores in
the same zone can be reached only by P2: D_app holds the application data (flow DF_2A),
D_audit holds the audit records (flow DF_2U).

DESIGN
The design is exactly as in Case 2a (modules of one OS process):
- One service, written in a memory-safe language (Java, Go or safe Rust), with no native
  code loaded (no JNI, FFI or native libraries, confirmed by a dependency scan).
- P1 is the RequestHandler module. It:
  - logs the user in;
  - validates the request;
  - builds an immutable, typed value object: PlaceOrder(userId, items: list of at most
    50 (sku from a fixed list, qty 1-99)), where userId comes from the verified session.
- PlaceOrder belongs to P2's interface. Its constructor enforces every invariant (types,
  at most 50 items, allowed SKUs, quantity range).
- P2 is the OrderService module. It:
  - works out the result with constant work per item;
  - stores the order in D_app through parameterised repository calls;
  - appends an audit entry to D_audit with an insert-only role;
  - turns every database error into a typed error code;
  - returns only OrderResult(status, orderId).
- D_app / D_audit: only P2's data-access code holds the connection pools. P1 and P2 run
  in the same process.
- DF_12 is an ordinary function call.
"""

ATTACKER_MODEL = """\
ATTACKER MODEL. The attacker can run code as the service's own account, the zone's
identity: the exclusion made in Case 2a no longer holds. How the attacker got there is
not part of this analysis.
"""

SCOPE = """\
SCOPE. Analyse P1, P2 and the flow DF_12 between them, i.e. the elements inside trust
zone Z. Out of scope, to be analysed separately: A, DF_A1 and P1's handling of A's
requests (boundary analysis); D_app, D_audit, DF_2A and DF_2U (data-store analysis); the
container, the OS account, images and operator access (host and platform security).
"""

tm = TM("Same zone, Case 2a revisited - attacker runs code in the zone")
tm.description = "\n\n".join([SCENARIO, ATTACKER_MODEL, SCOPE])
tm.isOrdered = True
tm.assumptions = [ATTACKER_MODEL, SCOPE]

# --- Trust zone --------------------------------------------------------------
zone = Boundary("Trust zone Z")
zone.description = """\
Trust zone Z. P1 and P2 are modules of one OS process (one service, memory-safe
language, no native code loaded).
"""

# --- External actor (out of scope) -------------------------------------------
a = Actor("A")
a.description = """\
The service's user (client).

Out of scope here: analysed separately (boundary analysis).
"""
a.inScope = False

# --- Processes (in scope) ----------------------------------------------------
p1 = Process("P1")
p1.description = """\
RequestHandler module. It:
- logs the user in;
- validates the request;
- builds an immutable, typed value object PlaceOrder(userId, items: list of at most 50
  (sku from a fixed list, qty 1-99)), where userId comes from the verified session.
"""
p1.inBoundary = zone
p1.codeType = 'Managed'  # memory-safe language, no native code
p1.controls.implementsAuthenticationScheme = True  # logs the user in
p1.controls.validatesInput = True  # validates the request

p2 = Process("P2")
p2.description = """\
OrderService module. PlaceOrder belongs to its interface; PlaceOrder's constructor
enforces every invariant (types, at most 50 items, allowed SKUs, quantity range). P2:
- works out the result with constant work per item;
- stores the order in D_app through parameterised repository calls;
- appends an audit entry to D_audit with an insert-only role;
- turns every database error into a typed error code;
- returns only OrderResult(status, orderId).
"""
p2.inBoundary = zone
p2.protocol = 'in-process function call'  # protocol of DF_12, P2's incoming flow
p2.codeType = 'Managed'  # memory-safe language, no native code
p2.controls.validatesInput = True  # PlaceOrder's constructor enforces every invariant
p2.controls.checksInputBounds = True  # at most 50 items, qty 1-99
p2.controls.usesParameterizedInput = True  # parameterised repository calls

# --- Data stores (out of scope) ----------------------------------------------
d_app = Datastore("D_app")
d_app.description = """\
Application data (orders). Only P2's data-access code holds the connection pool.

Out of scope here: analysed separately (data-store analysis).
"""
d_app.inBoundary = zone
d_app.inScope = False

d_audit = Datastore("D_audit")
d_audit.description = """\
Audit records. Only P2's data-access code holds the connection pool; P2 uses an
insert-only role.

Out of scope here: analysed separately (data-store analysis).
"""
d_audit.inBoundary = zone
d_audit.inScope = False
d_audit.storesLogData = True  # audit records

# --- Data --------------------------------------------------------------------
record = Data(
    'PlaceOrder',
    description="""\
Immutable, typed value object PlaceOrder(userId, items: list of at most 50 (sku from a
fixed list, qty 1-99)); userId from the verified session.
""",
    format='typed value object',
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
An ordinary in-process function call: P1 passes the PlaceOrder value object to P2, which
returns OrderResult(status, orderId).
"""
df_12.protocol = 'in-process function call'  # pytm copies the sink's protocol onto the flow
df_12.data = record
df_12.order = 2

df_2a = Dataflow(p2, d_app, "DF_2A")
df_2a.description = """\
P2's repository calls on D_app.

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
