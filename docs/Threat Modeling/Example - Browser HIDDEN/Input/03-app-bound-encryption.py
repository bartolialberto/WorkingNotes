#!/usr/bin/env python3
"""Chrome on Windows, stage 3 - app-bound encryption

OWASP pytm model of the scenario only (design, attacker model and scope), as the input
for a STRIDE analysis.

The attacker ('Infostealer malware') and its flows are drawn, as in the Threat Dragon
model, but are not elements in scope: they have inScope = False.

Usage (pytm 1.4):
    python 03-app-bound-encryption.py --dfd | dot -Tpng -o dfd.png
    python 03-app-bound-encryption.py --json model.json
"""

from pytm import TM, Actor, Boundary, Data, Dataflow, Datastore, ExternalEntity, Process

SCENARIO = """\
SCENARIO - Stage 3: Chrome on Windows with app-bound encryption.

- Zone A - the user's session. One Windows account at medium integrity. The browser,
  the user's files and the attacker's program are all here.
- Zone B - SYSTEM. High integrity, a separate privilege level enforced by the operating
  system; crossing into it requires administrator rights. The elevation service and the
  SYSTEM-scope DPAPI call live here.
- Chrome. chrome.exe, in zone A. It is the only executable the elevation service will
  release the app-bound key to. It holds the unwrapped key and the decrypted cookie
  values in memory while it runs.
- Elevation service. A Windows service running as SYSTEM in zone B. It unwraps the
  app-bound key for a caller it has checked, and what it checks is the directory the
  caller runs from, not the caller's identity. Its binary and its registration are
  writable only by administrators. Every program running as the user can reach its
  interface.
- DPAPI (SYSTEM scope). The OS key-protection service, called by the elevation service
  from inside zone B.
- Local State. A file in zone A holding the app-bound key in wrapped form.
- Cookies DB. A file in zone A holding cookie values as authenticated ciphertext under
  the app-bound key.
- Channels. 'browses' is the user at the keyboard. 'unwrap key (verified)' is a COM call
  from zone A into zone B. 'SYSTEM DPAPI' is a call inside zone B. 'HTTPS + cookie' is
  TLS with certificate validation. The two local file flows are ordinary file access.
- Credentials and keys. One app-bound key protects the cookie values. It is bound to the
  application, enforced by a service at a privilege level the application itself does
  not have.
- Audit. The service writes one warning line when a caller's path does not match, and
  nothing for any other refusal. In zone A there is no record the account cannot edit.
- Limits and supervision. None: nothing rate-limits requests to the service, and nothing
  notices repeated refusals.
"""

ATTACKER_MODEL = """\
ATTACKER MODEL. The attacker is 'Infostealer malware', the same as in stages 1 and 2: an
ordinary program the user was tricked into running, executing under the logged-in
user's account at medium integrity with no special privileges. It has the user's file
permissions, may call Win32 APIs and COM interfaces as the user, may open other
processes of the account, and can send data off the machine. Its goal is the cookies
and the saved passwords. The model draws this attacker and its two flows (copying the
cookie file, asking the elevation service for the key); they are not elements in
scope.
Out of scope: an attacker who is already administrator or SYSTEM; physical access or
the disk taken offline; attacks on the remote site's servers.
"""

SCOPE = """\
SCOPE. In scope: User, Web site, Chrome, Elevation service, DPAPI (SYSTEM scope), Local
State, Cookies DB, and the flows browses, unwrap key (verified), SYSTEM DPAPI, read /
write (enc.), reads wrapped key, HTTPS + cookie. Not in scope: Infostealer malware and
its flows. Analysed separately: the network path to the remote site (boundary analysis)
and the site's own accountability; local privilege escalation, the enforcement of the
integrity boundary between zone A and zone B, and file permissions against other
Windows accounts (host and platform analysis).
"""

tm = TM("Chrome on Windows, stage 3 - app-bound encryption")
tm.description = "\n\n".join([SCENARIO, ATTACKER_MODEL, SCOPE])
tm.isOrdered = True
tm.assumptions = [ATTACKER_MODEL, SCOPE]

# --- Trust zones ---------------------------------------------------------------
zone_a = Boundary("User's session - medium integrity")
zone_a.description = "Runs as the logged-in user; every program the user runs is in here."

zone_b = Boundary("SYSTEM - high integrity")
zone_b.description = "A separate privilege level enforced by the OS; crossing into it requires administrator rights."

# --- External entities ---------------------------------------------------------
user = Actor("User")
user.description = "The human using the machine."
user.inBoundary = zone_a

web_site = ExternalEntity("Web site")
web_site.description = "A remote site; receives the session cookie."
web_site.protocol = "HTTPS"  # pytm copies the sink's protocol onto incoming flows
web_site.controls.isEncrypted = True  # TLS connection (pytm copies it onto the flow)

malware = Actor("Infostealer malware")
malware.description = """\
The same adversary as in the earlier stages, with the same privileges. Drawn for
clarity; it is the attacker model, not an element in scope.
"""
malware.inBoundary = zone_a
malware.inScope = False

# --- Processes -----------------------------------------------------------------
chrome = Process("Chrome")
chrome.description = """\
chrome.exe, in zone A - the only executable the elevation service will release the
app-bound key to. Holds the unwrapped key and the decrypted cookie values in memory
while it runs.
"""
chrome.inBoundary = zone_a
chrome.OS = "Windows"
chrome.controls.authenticatesDestination = True  # validates the site's certificate chain

elevation = Process("Elevation service")
elevation.description = """\
A Windows service running as SYSTEM in zone B. Unwraps the app-bound key only for a
caller it has checked; the check is on the directory the caller runs from, not on the
caller's identity. Binary and registration writable only by administrators. Reachable
by every program running as the user. Logs one warning line on a path mismatch.
"""
elevation.inBoundary = zone_b
elevation.OS = "Windows"
elevation.protocol = "COM"  # protocol of its incoming calls
elevation.controls.authorizesSource = True  # releases the key only to a checked caller

dpapi_system = Process("DPAPI (SYSTEM scope)")
dpapi_system.description = "The OS key-protection service, called by the elevation service from inside zone B."
dpapi_system.inBoundary = zone_b
dpapi_system.OS = "Windows"
dpapi_system.protocol = "Win32 API"  # protocol of its incoming calls

# --- Data stores ---------------------------------------------------------------
local_state = Datastore("Local State")
local_state.description = "A file in zone A holding the app-bound key in wrapped form."
local_state.inBoundary = zone_a
local_state.isSQL = False  # JSON file
local_state.storesSensitiveData = True  # the (wrapped) app-bound key
local_state.controls.isEncryptedAtRest = True  # key stored wrapped

cookies_db = Datastore("Cookies DB")
cookies_db.description = "A file in zone A holding cookie values as authenticated ciphertext under the app-bound key."
cookies_db.inBoundary = zone_a
cookies_db.isSQL = True  # SQLite
cookies_db.storesSensitiveData = True  # session cookies
cookies_db.controls.isEncryptedAtRest = True  # values stored as ciphertext
cookies_db.controls.isEncrypted = True  # values written encrypted (pytm copies it onto incoming flows)
cookies_db.controls.usesEncryptionAlgorithm = "AES"  # AES-GCM

# --- Data ----------------------------------------------------------------------
typed = Data(
    "Typed credentials",
    description="What the user types at the keyboard while browsing and signing in.",
    isCredentials=True,
)
cookies = Data(
    "Session cookies",
    description="Bearer tokens: presenting one is sufficient to act in the session.",
    isCredentials=True,
    isStored=True,
)
app_key = Data(
    "App-bound key",
    description="The key that encrypts the cookie values; stored wrapped, unwrapped only by the elevation service.",
    isCredentials=True,
    isStored=True,
)

# --- Data flows (in scope) -----------------------------------------------------
browses = Dataflow(user, chrome, "browses")
browses.description = "The user at the keyboard."
browses.data = typed
browses.order = 1

unwrap = Dataflow(chrome, elevation, "unwrap key (verified)")
unwrap.description = """\
COM call from zone A into zone B: Chrome asks the elevation service to unwrap the
app-bound key; the service checks which executable is calling before answering.
Bidirectional: the unwrapped key comes back to Chrome.
"""
unwrap.protocol = "COM"
unwrap.data = app_key
unwrap.order = 2

system_dpapi = Dataflow(elevation, dpapi_system, "SYSTEM DPAPI")
system_dpapi.description = "The unwrap is performed at SYSTEM, inside zone B, rather than as the user."
system_dpapi.protocol = "Win32 API"
system_dpapi.data = app_key
system_dpapi.order = 3

read_write = Dataflow(chrome, cookies_db, "read / write (enc.)")
read_write.description = "Cookie values are encrypted before they are written and decrypted after they are read."
read_write.data = cookies
read_write.order = 4

reads_key = Dataflow(chrome, local_state, "reads wrapped key")
reads_key.description = "The browser reads the wrapped app-bound key from Local State."
reads_key.data = app_key
reads_key.order = 5

https_cookie = Dataflow(chrome, web_site, "HTTPS + cookie")
https_cookie.description = "The session cookie in normal use, over TLS with certificate validation."
https_cookie.protocol = "HTTPS"
https_cookie.data = cookies
https_cookie.order = 6

# --- Data flows of the attacker (not in scope) ---------------------------------
m_copies = Dataflow(malware, cookies_db, "copies file (ciphertext)")
m_copies.description = "The malware copies the cookie file; its values are ciphertext under the app-bound key."
m_copies.inScope = False
m_copies.order = 7

m_asks = Dataflow(malware, elevation, "refused - not Chrome")
m_asks.description = "The malware asks the elevation service to unwrap the key; the service checks the caller."
m_asks.protocol = "COM"
m_asks.inScope = False
m_asks.order = 8

if __name__ == "__main__":
    tm.process()
