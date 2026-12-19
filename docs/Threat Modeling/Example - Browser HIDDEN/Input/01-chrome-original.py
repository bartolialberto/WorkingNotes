#!/usr/bin/env python3
"""Chrome on Windows, stage 1 - cookie values in the clear

OWASP pytm model of the scenario only (design, attacker model and scope), as the
input for a STRIDE analysis.

Usage (pytm 1.4):
    python 01-chrome-original.py --dfd | dot -Tpng -o dfd.png
    python 01-chrome-original.py --json model.json
"""

from pytm import (TM, Actor, Boundary, Data, Dataflow, Datastore,
                  ExternalEntity, Process)

SCENARIO = """\
SCENARIO - Stage 1: Chrome on Windows with cookie values in the clear (roughly the
state of things up to about 2013).

- Zone. One Windows session, one OS account. Every process in the diagram except the
  remote site runs as that account, at the same integrity level, with the same file
  permissions. The user is inside the zone.
- Chrome. chrome.exe, running as the user. It keeps the session cookies and the saved
  passwords, and it is the only program here that is supposed to read them.
- Cookies DB. The Cookies SQLite file in the user's profile. Cookie values are written
  to the 'value' column exactly as received, with no encryption. (The
  'encrypted_value' column arrived later, by migration.)
- Login Data. The Login Data SQLite file. Saved passwords are stored as DPAPI blobs in
  'password_value'.
- DPAPI (user scope). The Windows key-protection service, called through
  CryptProtectData and CryptUnprotectData in user scope. It protects and unprotects for
  the account: nothing in the call conveys which executable is asking, and the browser
  passes no additional entropy that would tie a blob to itself.
- Other local process. Any other program the user runs (an installer, a utility, a
  game, a document the user opened). It has the same file permissions as the browser
  and may open the browser's process.
- Channels. 'logs in' is the user typing at the keyboard. 'HTTPS + cookie' is a TLS
  connection to the remote site, with certificate validation. The flows between the
  browser and the local files and services are ordinary file access and Win32 calls;
  'unprotect as user' and 'copies plaintext' are the same kind of call and file access,
  made by another program of the account.
- Credentials and keys. The cookies are bearer tokens: presenting one is sufficient,
  because authentication has already happened. The DPAPI master key that protects the
  saved passwords belongs to the account and lives in the user's own profile.
- Audit. None. No element keeps a tamper-evident record of which process did what, and
  the browser's own history and preference files are writable by every process in the
  zone.
- Limits and supervision. None: no rate limit, no supervision, nothing that notices a
  file being copied.
"""

ATTACKER_MODEL = """\
ATTACKER MODEL. The attacker is a program the user was tricked into running: an
installer, a utility, a document that opened something. It executes under the
logged-in user's own Windows account, at the same integrity level as the browser, with
no administrator rights. It starts with the user's file permissions, the ability to
call Win32 APIs as the user, and the ability to send data off the machine. Its goal is
the user's cookies and saved passwords. There is no attacker element in the diagram:
'Other local process' is an ordinary program of the user's.
Out of scope: an attacker who is already administrator or SYSTEM; physical access or
the disk taken offline; attacks on the remote site's own servers.
"""

SCOPE = """\
SCOPE. Every element in the diagram is in scope. Analysed separately: the network path
between the browser and the remote site (boundary analysis); the remote site's own
logs and its ability to detect a replayed cookie; local privilege escalation, file
permissions against other Windows accounts and the integrity of the operating system
(host and platform analysis).
"""

tm = TM("Chrome on Windows, stage 1 - cookie values in the clear")
tm.description = "\n\n".join([SCENARIO, ATTACKER_MODEL, SCOPE])
tm.isOrdered = True
tm.assumptions = [ATTACKER_MODEL, SCOPE]

# --- Trust zone ----------------------------------------------------------------
session = Boundary("User's Windows session")
session.description = """\
A single OS account. Every process the user starts runs as that account, at the same
integrity level, with the same access to this user's files.
"""

# --- External entities ---------------------------------------------------------
user = Actor("User")
user.description = "The human using the machine; owns the Windows account."
user.inBoundary = session

web_site = ExternalEntity("Web site")
web_site.description = "A remote site; receives the session cookie."
web_site.protocol = "HTTPS"  # pytm copies the sink's protocol onto incoming flows
web_site.controls.isEncrypted = True  # TLS connection (pytm copies it onto the flow)

# --- Processes -----------------------------------------------------------------
chrome = Process("Chrome")
chrome.description = """\
chrome.exe, running as the user. Keeps the session cookies and the saved passwords.
Writes cookie values straight to disk; calls DPAPI before writing saved passwords.
"""
chrome.inBoundary = session
chrome.OS = "Windows"
chrome.controls.authenticatesDestination = True  # validates the site's certificate chain

dpapi = Process("DPAPI (user scope)")
dpapi.description = """\
The Windows key-protection service, called in user scope through CryptProtectData /
CryptUnprotectData. Protects and unprotects for the account; nothing in the call
conveys which executable is asking. The browser passes no additional entropy.
"""
dpapi.inBoundary = session
dpapi.OS = "Windows"
dpapi.protocol = "Win32 API"  # protocol of its incoming calls

other = Process("Other local process")
other.description = """\
Any other program running under this user account - an installer, a utility, a game,
a document the user opened. Same file permissions as the browser; may open the
browser's process.
"""
other.inBoundary = session
other.OS = "Windows"

# --- Data stores ---------------------------------------------------------------
cookies_db = Datastore("Cookies DB (plaintext)")
cookies_db.description = """\
The Cookies SQLite file in the user's profile. Cookie values sit in the 'value' column
in the clear.
"""
cookies_db.inBoundary = session
cookies_db.isSQL = True  # SQLite
cookies_db.storesSensitiveData = True  # session cookies

login_data = Datastore("Login Data (DPAPI)")
login_data.description = """\
The Login Data SQLite file. Saved passwords are stored as DPAPI blobs in
'password_value'.
"""
login_data.inBoundary = session
login_data.isSQL = True  # SQLite
login_data.storesSensitiveData = True  # saved passwords
login_data.controls.isEncryptedAtRest = True  # passwords stored as DPAPI blobs

# --- Data ----------------------------------------------------------------------
typed = Data(
    "Typed credentials",
    description="What the user types at the keyboard when signing in to sites.",
    isCredentials=True,
)
cookies = Data(
    "Session cookies",
    description="Bearer tokens: presenting one is sufficient to act in the session.",
    isCredentials=True,
    isStored=True,
)
passwords = Data(
    "Saved passwords",
    description="Site passwords the browser remembers; stored as DPAPI blobs.",
    isCredentials=True,
    isStored=True,
)

# --- Data flows ----------------------------------------------------------------
logs_in = Dataflow(user, chrome, "logs in")
logs_in.description = """\
The user signs in to sites at the keyboard; the browser offers to remember the
credentials and keeps the resulting session cookie.
"""
logs_in.data = typed
logs_in.order = 1

https_cookie = Dataflow(chrome, web_site, "HTTPS + cookie")
https_cookie.description = "The session cookie in normal use, over TLS with certificate validation."
https_cookie.protocol = "HTTPS"
https_cookie.data = cookies
https_cookie.order = 2

writes_plain = Dataflow(chrome, cookies_db, "writes plaintext")
writes_plain.description = "Cookie values go to disk exactly as received."
writes_plain.data = cookies
writes_plain.order = 3

writes_blob = Dataflow(chrome, login_data, "writes DPAPI blob")
writes_blob.description = "Saved passwords are passed through CryptProtectData before being written."
writes_blob.data = passwords
writes_blob.order = 4

protect = Dataflow(chrome, dpapi, "protect / unprotect")
protect.description = "The browser calls DPAPI for passwords only; cookies never take this path."
protect.protocol = "Win32 API"
protect.data = passwords
protect.order = 5

unprotect_other = Dataflow(other, dpapi, "unprotect as user")
unprotect_other.description = """\
The same API call, made by another program of the account. (It also reads Login Data
first; that read is not drawn.)
"""
unprotect_other.protocol = "Win32 API"
unprotect_other.data = passwords
unprotect_other.order = 6

copies = Dataflow(other, cookies_db, "copies plaintext")
copies.description = "Another program of the account opens the Cookies file and reads the 'value' column."
copies.data = cookies
copies.order = 7

if __name__ == "__main__":
    tm.process()
