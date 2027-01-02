#!/usr/bin/env python3
"""Same zone, Case 2b - modules of one OS process (UploadController / ThumbnailService)

OWASP pytm model of the scenario only (design, attacker model and scope), as the
input for a STRIDE analysis.

Elements outside the scope of this analysis (A, DF_A1, D_app, D_audit, DF_2A,
DF_2U) are in the model with inScope = False, so pytm draws them but does not
analyse them.

Usage (pytm 1.4):
    python same-zone-2b-one-process.py --dfd | dot -Tpng -o dfd.png
    python same-zone-2b-one-process.py --json model.json
"""

from pytm import TM, Actor, Boundary, Data, Dataflow, Datastore, Process

SCENARIO = """\
SCENARIO - Case 2b: modules of one OS process

LAYOUT. Two processes, P1 and P2, and a data flow DF_12 between them, all in the same
trust zone Z. An external actor A is connected to P1 (flow DF_A1). Two data stores in
the same zone can be reached only by P2: D_app holds the application data (flow DF_2A),
D_audit holds the audit records (flow DF_2U).

DESIGN
- A uploads a profile picture.
- P1 is the UploadController module. It logs the user in, checks the file's size (at
  most 10 MB) and type, and passes the bytes and the verified userId to P2. It returns
  P2's error messages to A as they are.
- P2 is the ThumbnailService module. It:
  - decodes the image with a native C library called from inside the same process
    (through JNI/FFI);
  - stores the original and the thumbnail in D_app and publishes the thumbnail;
  - appends an audit entry to D_audit with an insert-only role.
- DF_12 is a function call that passes the uploaded bytes.
- The process holds P1's session-signing key and P2's credentials for both stores.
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

tm = TM("Same zone, Case 2b - modules of one OS process (UploadController / ThumbnailService)")
tm.description = "\n\n".join([SCENARIO, ATTACKER_MODEL, SCOPE])
tm.isOrdered = True
tm.assumptions = [ATTACKER_MODEL, SCOPE]

# --- Trust zone --------------------------------------------------------------
zone = Boundary("Trust zone Z")
zone.description = """\
Trust zone Z. P1 and P2 are modules of one OS process, which holds P1's session-signing
key and P2's credentials for both stores.
"""

# --- External actor (out of scope) -------------------------------------------
a = Actor("A")
a.description = """\
A user who uploads a profile picture.

Out of scope here: analysed separately (boundary analysis).
"""
a.inScope = False

# --- Processes (in scope) ----------------------------------------------------
p1 = Process("P1")
p1.description = """\
UploadController module. It logs the user in, checks the file's size (at most 10 MB) and
type, and passes the bytes and the verified userId to P2. It returns P2's error messages
to A as they are.
"""
p1.inBoundary = zone
p1.controls.implementsAuthenticationScheme = True  # logs the user in
p1.controls.checksInputBounds = True  # file size at most 10 MB
p1.controls.validatesContentType = True  # checks the file's type

p2 = Process("P2")
p2.description = """\
ThumbnailService module. It:
- decodes the image with a native C library called from inside the same process (through
  JNI/FFI);
- stores the original and the thumbnail in D_app and publishes the thumbnail;
- appends an audit entry to D_audit with an insert-only role.
"""
p2.inBoundary = zone
p2.protocol = 'in-process function call'  # protocol of DF_12, P2's incoming flow

# --- Data stores (out of scope) ----------------------------------------------
d_app = Datastore("D_app")
d_app.description = """\
Original images and thumbnails.

Out of scope here: analysed separately (data-store analysis).
"""
d_app.inBoundary = zone
d_app.inScope = False

d_audit = Datastore("D_audit")
d_audit.description = """\
Audit records. P2 uses an insert-only role.

Out of scope here: analysed separately (data-store analysis).
"""
d_audit.inBoundary = zone
d_audit.inScope = False
d_audit.storesLogData = True  # audit records

# --- Data --------------------------------------------------------------------
record = Data(
    'Uploaded image',
    description="""\
The bytes of the uploaded profile picture (at most 10 MB) and the verified userId.
""",
    format='image bytes',
)

# --- Data flows --------------------------------------------------------------
df_a1 = Dataflow(a, p1, "DF_A1")
df_a1.description = """\
A's upload requests to P1.

Out of scope here: analysed separately (boundary analysis).
"""
df_a1.inScope = False
df_a1.order = 1

df_12 = Dataflow(p1, p2, "DF_12")
df_12.description = """\
An in-process function call that passes the uploaded bytes and the verified userId from
P1 to P2.
"""
df_12.protocol = 'in-process function call'  # pytm copies the sink's protocol onto the flow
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
