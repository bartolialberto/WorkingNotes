#!/usr/bin/env python3
"""Chrome on Windows, stage 2 - browser secrets protected with user-scoped DPAPI

OWASP pytm model of the scenario only (design, attacker model and scope), as the input
for a STRIDE analysis.

The attacker ('Infostealer malware') and its flows are drawn, as in the Threat Dragon
model, but are not elements in scope: they have inScope = False.

Usage (pytm 1.4):
    python 02-dpapi-user-bound.py --dfd | dot -Tpng -o dfd.png
    python 02-dpapi-user-bound.py --json model.json
"""

from pytm import TM, Actor, Boundary, Data, Dataflow, Datastore, ExternalEntity, Process

SCENARIO = """\
SCENARIO - Stage 2: Chrome on Windows with browser secrets protected by user-scoped
DPAPI.

- Zone. One Windows session, one OS account. The browser, the key-protection service
  and the attacker's program all run as that account at the same integrity level. The
  trust boundary drawn around the session contains DPAPI as well.
- Chrome. chrome.exe, running as the user. It holds the master key in memory while it
  runs and does all encryption and decryption itself.
- Cookies DB. The Cookies SQLite file. Values are stored as AES-GCM ciphertext under the
  master key. The algorithm is authenticated encryption: a modified ciphertext fails to
  decrypt rather than decrypting to something else.
- Local State. A JSON file in the profile holding the master key in wrapped form, that
  is, encrypted by DPAPI in user scope.
- DPAPI (user scope). The Windows key-protection service, reached through
  CryptUnprotectData. It decrypts for the account. Nothing in the call conveys which
  executable is asking, and the browser passes no additional entropy that would tie the
  wrapped key to itself.
- Channels. 'browses' is the user at the keyboard. 'HTTPS + cookie' is a TLS connection
  with certificate validation. The three local flows are ordinary file access and a
  Win32 call.
- Credentials and keys. One master key protects every cookie value. It is bound to the
  Windows account - not to the browser, not to a password the user types, not to
  hardware.
- Audit. None. No element keeps a record of which process did what that the account
  itself cannot edit.
- Limits and supervision. None. Nothing rate-limits unwrap requests, notices an unusual
  caller, or records that the key was handed out.
"""

ATTACKER_MODEL = """\
ATTACKER MODEL. The attacker is 'Infostealer malware': an ordinary program the user was
tricked into running, executing under the logged-in user's own account, at the same
integrity level as the browser, with no special privileges. It has the user's file
permissions, may call Win32 APIs as the user, may open other processes of the account,
and can send data off the machine. Its goal is the cookies and the saved passwords.
The model draws this attacker and its three flows (reading Local State, making the
same DPAPI call the browser makes, decrypting the cookie file); they are not elements
in scope.
Out of scope: an attacker who is already administrator or SYSTEM; physical access or
the disk taken offline; attacks on the remote site's servers.
"""

SCOPE = """\
SCOPE. In scope: User, Web site, Chrome, DPAPI (user scope), Local State, Cookies DB,
and the flows browses, unprotect as user, reads wrapped key (from Chrome), read / write
values, HTTPS + cookie. Not in scope: Infostealer malware and its flows. Analysed
separately: the network path to the remote site (boundary analysis) and the site's own
accountability; local privilege escalation and file permissions against other Windows
accounts (host and platform analysis).
"""

tm = TM("Chrome on Windows, stage 2 - user-scoped DPAPI")
tm.description = "\n\n".join([SCENARIO, ATTACKER_MODEL, SCOPE])
tm.isOrdered = True
tm.assumptions = [ATTACKER_MODEL, SCOPE]

# --- Trust zone ----------------------------------------------------------------
session = Boundary("User's Windows session")
session.description = """\
One OS account, one integrity level. DPAPI in user scope sits inside it and serves any
process this user runs.
"""

# --- External entities ---------------------------------------------------------
user = Actor("User")
user.description = "The human using the machine; owns the Windows account."
user.inBoundary = session

web_site = ExternalEntity("Web site")
web_site.description = "A remote site; receives the session cookie."
web_site.protocol = "HTTPS"  # pytm copies the sink's protocol onto incoming flows
web_site.controls.isEncrypted = True  # TLS connection (pytm copies it onto the flow)

malware = Actor("Infostealer malware")
malware.description = """\
An ordinary program the user was tricked into running, as the user, with no special
privileges. Drawn for clarity; it is the attacker model, not an element in scope.
"""
malware.inBoundary = session
malware.inScope = False

# --- Processes -----------------------------------------------------------------
chrome = Process("Chrome")
chrome.description = """\
chrome.exe, running as the user. Asks DPAPI to unwrap the master key, holds it in
memory while it runs, and does all encryption and decryption of cookie values itself.
"""
chrome.inBoundary = session
chrome.OS = "Windows"
chrome.controls.authenticatesDestination = True  # validates the site's certificate chain

dpapi = Process("DPAPI (user scope)")
dpapi.description = """\
The Windows key-protection service, reached through CryptUnprotectData in user scope.
Decrypts for the account; nothing in the call conveys which executable is asking. The
browser passes no additional entropy.
"""
dpapi.inBoundary = session
dpapi.OS = "Windows"
dpapi.protocol = "Win32 API"  # protocol of its incoming calls

# --- Data stores ---------------------------------------------------------------
local_state = Datastore("Local State")
local_state.description = "A JSON file in the profile holding the master key, wrapped by DPAPI (user scope)."
local_state.inBoundary = session
local_state.isSQL = False  # JSON file
local_state.storesSensitiveData = True  # the (wrapped) master key
local_state.controls.isEncryptedAtRest = True  # key stored DPAPI-wrapped

cookies_db = Datastore("Cookies DB")
cookies_db.description = """\
The Cookies SQLite file. Values are AES-GCM ciphertext under the master key
(authenticated encryption).
"""
cookies_db.inBoundary = session
cookies_db.isSQL = True  # SQLite
cookies_db.storesSensitiveData = True  # session cookies
cookies_db.controls.isEncryptedAtRest = True  # values stored as AES-GCM ciphertext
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
master_key = Data(
    "Master key",
    description="The key that encrypts every cookie value; stored wrapped by user-scoped DPAPI.",
    isCredentials=True,
    isStored=True,
)

# --- Data flows (in scope) -----------------------------------------------------
browses = Dataflow(user, chrome, "browses")
browses.description = "The user at the keyboard."
browses.data = typed
browses.order = 1

unprotect = Dataflow(chrome, dpapi, "unprotect as user")
unprotect.description = "CryptUnprotectData on the wrapped master key; nothing in the call conveys which application is asking."
unprotect.protocol = "Win32 API"
unprotect.data = master_key
unprotect.order = 2

reads_key = Dataflow(chrome, local_state, "reads wrapped key")
reads_key.description = "The browser reads the DPAPI-protected master key from disk."
reads_key.data = master_key
reads_key.order = 3

read_write = Dataflow(chrome, cookies_db, "read / write values")
read_write.description = "Cookie values are decrypted after reading and encrypted before writing."
read_write.data = cookies
read_write.order = 4

https_cookie = Dataflow(chrome, web_site, "HTTPS + cookie")
https_cookie.description = "The session cookie in normal use, over TLS with certificate validation."
https_cookie.protocol = "HTTPS"
https_cookie.data = cookies
https_cookie.order = 5

# --- Data flows of the attacker (not in scope) ---------------------------------
m_decrypts = Dataflow(malware, cookies_db, "decrypts values")
m_decrypts.description = "With the master key in hand, the malware reads and decrypts the cookie file."
m_decrypts.inScope = False
m_decrypts.order = 6

m_reads_key = Dataflow(malware, local_state, "reads wrapped key")
m_reads_key.description = "The malware reads Local State with the user's file permissions."
m_reads_key.inScope = False
m_reads_key.order = 7

m_unprotect = Dataflow(malware, dpapi, "same call, succeeds")
m_unprotect.description = "The same CryptUnprotectData call as the browser's, made by the malware as the user."
m_unprotect.protocol = "Win32 API"
m_unprotect.inScope = False
m_unprotect.order = 8

if __name__ == "__main__":
    tm.process()
