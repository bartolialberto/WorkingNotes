# Chrome on Windows - Cookies in the clear


- [Threat Dragon model](Browser%20-%20Threat%20Dragon/01-chrome-original.json)
- [Threat Dragon model with threats](Browser%20-%20Threat%20Dragon/01-chrome-original-analysed.json)
- [Threat Dragon with threats (HTML Report)](Browser%20-%20Threat%20Dragon/01-chrome-original-analysed-report.html)

## Summary

Of the 49 applicable threats, 42 are relevant and 7 are not. The finding that defines this stage is that cookie values are stored in the clear, so copying one file and reading one column yields live session cookies that bypass authentication entirely, second factor included. The saved passwords are genuinely encrypted, but the service that decrypts them answers any process running as the user, so they cost the attacker one extra step rather than a different kind of attack. Three further threats are independent of storage altogether: reading the browser's memory, injecting code into the browser, and logging the user's keystrokes. No change to how the data is stored would touch them. The judgements rest mainly on two dependencies - host and platform security (D1), and the network and remote-site analyses (D2, D3) - and on there being one OS account with no separation between its processes (C1).

Four conditions that earlier editions of this report left open were checked on 2026-12-16 and are now settled. C4 holds: Chromium passes no entropy tied to the browser, and says so, because there would be nowhere safe to keep it. C7 holds: the account owns its root certificate store outright. C8 holds in the direction that hurts - a protect/unprotect round trip is recorded nowhere the user can read. C6 turned out to depend on the installation: on the machine checked, Chrome sat in `Program Files`, out of the account's reach, so the browser's own binary could not be replaced there, though a per-user installation would be open to it. Only that last one varies by machine; the rows below say so where it matters. The residual risk is recorded at the end: nothing in this design limits what a program running as the user may do, so every judgement of "not relevant" here is about privilege, never about containment.

## Scope and attacker model

The diagram, with the one trust boundary drawn:

```text
TRUST ZONE - the user's Windows session
  one OS account, one integrity level, no separation between its processes
  holds:  (User)  [Chrome]  [DPAPI (user scope)]  [Other local process]
          ==Cookies DB (plaintext)==   ==Login Data (DPAPI)==

OUTSIDE THE ZONE
  (Web site)

FLOWS                                                        crosses the
                                                             boundary?
  (User)                 --logs in-------------> [Chrome]        no
  [Chrome]               --HTTPS + cookie------> (Web site)      YES
  [Chrome]               --writes plaintext----> ==Cookies DB==  no
  [Chrome]               --writes DPAPI blob---> ==Login Data==  no
  [Chrome]               --protect / unprotect-> [DPAPI]         no
  [Other local process]  --unprotect as user---> [DPAPI]         no
  [Other local process]  --copies plaintext----> ==Cookies DB==  no

Key:  (external entity)   [process]   ==data store==

The one boundary this design has is crossed by one flow, and that flow is
the only one that is encrypted. Everything the attacker wants is on the
inside.
```

STRIDE-per-element mapping applied to the elements in scope:

| Element type | Elements in scope | Threats |
|---|---|---|
| External entity | User, Web site | S, R |
| Process | Chrome, DPAPI (user scope), Other local process | S, T, R, I, D, E |
| Data store | Cookies DB (plaintext), Login Data (DPAPI) | T, I, D |
| Data flow | logs in, HTTPS + cookie, writes plaintext, writes DPAPI blob, protect / unprotect, unprotect as user, copies plaintext | T, I, D |

No store in this design holds audit or log records, so no store takes an R row.

**Analysed elsewhere.** The network path between the browser and the remote site is the subject of the boundary analysis D2; this report uses its result and does not repeat it. The remote site's own accountability - its logs, and whether it can detect a session cookie replayed from another machine - is D3. Local privilege escalation, the enforcement of file permissions against other Windows accounts, and the integrity of the operating system itself are the host and platform analysis D1.

**Attacker model.** The attacker is a program the user was tricked into running: an installer, a utility, a document that opened something. It executes under the logged-in user's own Windows account, at the same integrity level as the browser, with no administrator rights. It starts with the user's file permissions, the ability to call Win32 APIs as the user, and the ability to send data off the machine. Its goal is the user's cookies and saved passwords.

Explicitly out of scope: an attacker who is already administrator or SYSTEM; an attacker with physical access or with the disk offline; and attacks on the remote site's own servers.

**Owner of that exclusion (4.5).** Keeping the administrator and SYSTEM attacker out of scope depends on D1a - that the account cannot escalate to administrator or SYSTEM - and on the host and platform analysis more generally. One relevant row in the table bears on it from inside: keystroke capture on the `logs in` flow would take an administrator password if the user typed one into an ordinary application window. It does not reach a Windows elevation prompt, which is shown on a separate desktop that a process at this integrity level cannot read - a platform detail recorded as part of D1a rather than asserted here. No other relevant row in this table produces administrator or SYSTEM rights.

**A note on how the attacker is drawn.** There is no malware element in this diagram. `Other local process` is in scope because the operating system genuinely runs other programs under this account; the possibility that one of them is hostile is the attacker model, not an element. Stages 2 and 3 draw the adversary instead, and those reports say what that changes.

## Case 1: Cookie values in the clear

### Scenario

- **Zone.** One Windows session, one OS account. Every process in the diagram except the remote site runs as that account, at the same integrity level, with the same file permissions (C1). The user is inside the zone: the human at the keyboard and the programs acting for them are not distinguished by anything in this design.
- **Chrome.** `chrome.exe`, running as the user. It keeps the session cookies and the saved passwords, and it is the only program here that is supposed to read them.
- **Cookies DB.** The `Cookies` SQLite file in the user's profile. Cookie values are written to the `value` column exactly as received, with no encryption (C2). The `encrypted_value` column arrived later, by migration.
- **Login Data.** The `Login Data` SQLite file. Saved passwords are stored as DPAPI blobs in `password_value` (C3).
- **DPAPI (user scope).** The Windows key-protection service, called through `CryptProtectData` and `CryptUnprotectData` in user scope. It protects and unprotects for the account, not for a program: nothing in the call conveys which executable is asking, and the browser passes no additional entropy that would tie a blob to itself (C4).
- **Other local process.** Any other program the user runs. It has the same file permissions as the browser and may open the browser's process.
- **Channels.** `logs in` is the user typing at the keyboard. `HTTPS + cookie` is a TLS connection to the remote site, with certificate validation (C5). The three flows between the browser and the local files and services are ordinary file access and in-process Win32 calls.
- **Credentials and keys.** The cookies are bearer tokens: presenting one is sufficient, because authentication has already happened. The DPAPI master key that protects the saved passwords belongs to the account and lives in the user's own profile.
- **Audit.** There is none. No element in this design keeps a tamper-evident record of which process did what (C9), and the browser's own history and preference files are writable by every process in the zone.
- **Limits and supervision.** None relevant: no rate limit, no supervision, nothing that notices a file being copied.

### Analysis

One heading per element, so that every link in this report lands on the element whose row it names.

#### User

| Threat | Analysis |
|---|---|
| Spoofing | **Relevant.** Nothing authenticates the person at the keyboard to the browser; Chrome treats whatever reaches its window as the user. A program in the zone can send synthetic input or drive the browser's user interface, and the browser cannot tell those keystrokes from the user's own. The attacker then acts inside sessions that are already authenticated, without touching a credential or a cookie file at all. *Relies on:* [C1](#Conditions). |
| Repudiation | **Relevant.** The design keeps no record of which process did what (C9), and the files in which the browser keeps history and preferences are writable by every process in the zone. Whoever took an action can therefore remove the trace of it. The user can deny an action, and an investigator cannot separate the user's own actions from a hostile program's. *Relies on:* [C1](#Conditions), [C9](#Conditions). |

#### Web site

| Threat | Analysis |
|---|---|
| Spoofing | **Relevant.** From inside the zone the attacker need not break TLS on the wire. It can add a certificate to the current user's root store and send the browser through a proxy it controls, after which the browser trusts a certificate the attacker holds. That the store can be written without elevation was confirmed on the analysis machine (C7): the account owns the key and holds Full Control of it, so the row stands on its own rather than falling back to the network analysis (D2a). The attacker then reads and alters traffic to any site, including the session cookie in use. *Relies on:* [C5](#Conditions), [C7](#Conditions), [D2a](#Conditions). |
| Repudiation | **Relevant, as a consequence of [Cookies DB (plaintext) Information Disclosure](#Cookies%20DB%20%28plaintext%29).** Once the session cookie has been copied, requests the attacker makes from another machine carry the user's identity, and the site records them as the user's own (D2b). The site's records no longer show who acted, so the user can plausibly deny what is attributed to them and the site has nothing with which to contradict it. Whether the site can detect the replay at all is D3. *Relies on:* [D2b](#Conditions), [D3](#Conditions). |

#### Chrome

| Threat | Analysis |
|---|---|
| Spoofing | **Relevant.** Where the browser's own binary can be replaced depends on how it was installed (C6), and the two cases differ: on the machine used for this analysis Chrome sat in `Program Files`, where this account cannot write, while a per-user installation under `%LOCALAPPDATA%` would be writable by the attacker. Registering as the default browser needs no write access to the browser at all and is open either way. The user then types into the attacker's program believing it is the browser, and credentials are taken at the point of entry, before any storage protection applies. *Relies on:* [C1](#Conditions), [C6](#Conditions). |
| Tampering | **Relevant.** Processes of one account may open one another with full rights (C1), so a program in the zone can load a library into the running browser or patch its code in memory. The attacker is then executing inside the browser, where the cookie values and the saved passwords are already decrypted, and every protection that depends on the browser behaving as written stops holding. This row is the root of several others below. *Relies on:* [C1](#Conditions). |
| Repudiation | **Relevant.** Chrome writes no tamper-evident record of which process asked it to act, and the files holding its history and preferences are writable throughout the zone (C9). An action taken through an injected or automated browser cannot afterwards be told apart from one the user took. For the effect on the user's own accountability see [User Repudiation](#User). *Relies on:* [C1](#Conditions), [C9](#Conditions). |
| Information Disclosure | **Relevant.** While the browser runs, cookie values and saved passwords are in its memory in the clear, and a program in the zone may read the memory of another process under the same account (C1). The asset is taken without going near a file, and no storage design can close it. *Relies on:* [C1](#Conditions). |
| Denial of Service | **Relevant.** Any process in the zone can terminate the browser or damage the profile directory it reads at startup (C1). The user loses the browser and possibly the profile. The asset this design protects is confidentiality, so this is a nuisance rather than the attacker's goal. *Relies on:* [C1](#Conditions). |
| Elevation of Privilege | **Not relevant.** Taking over the browser yields nothing the attacker lacks. Both run under the same account at the same integrity level (C1), and in this design the browser holds no credential the attacker cannot obtain for itself: the cookie file is plaintext (C2) and the call that unprotects the saved passwords succeeds for any caller in the zone (C4). That covers OS privileges and application credentials alike. The row would change only if the browser came to hold a capability the attacker could not reproduce; here it holds none. *Relies on:* [C1](#Conditions), [C2](#Conditions), [C4](#Conditions), [D1a](#Conditions). |

#### DPAPI (user scope)

| Threat | Analysis |
|---|---|
| Spoofing | **Relevant.** `CryptUnprotectData` in user scope decrypts for any process running as the user. Nothing in the call conveys which executable is asking, and the browser passes no additional entropy that would tie a blob to itself (C4). The attacker does not have to impersonate the browser, because the service never asks who is calling. Every DPAPI blob in the profile, the saved passwords included, can be decrypted on request. *Relies on:* [C1](#Conditions), [C4](#Conditions). |
| Tampering | **Relevant, as a consequence of [Chrome Tampering](#Chrome).** Part of the call runs inside the calling process, so an attacker with code in the browser can hook it and return a value of its own choosing instead of the one the service produced. The browser can then be made to accept an attacker-chosen password, or to write a blob the attacker can read. |
| Repudiation | **Relevant.** The design keeps no record of which process asked for a blob to be unprotected (C9), so decrypting the saved passwords leaves no trace the user can inspect. Nor does the platform: a protect/unprotect round trip on the analysis machine produced no event anywhere the user can read (C8). The theft is invisible afterwards, which is what makes this design fail quietly rather than loudly. *Relies on:* [C8](#Conditions), [C9](#Conditions). |
| Information Disclosure | **Relevant, as a consequence of [DPAPI (user scope) Spoofing](#DPAPI%20%28user%20scope%29).** The attacker obtains the protected plaintext by asking for it rather than by attacking the key. The account's master key material also sits in the user's own profile, readable throughout the zone, which is a second route to the same place. The effect on the stored passwords is recorded at [Login Data (DPAPI) Information Disclosure](#Login%20Data%20%28DPAPI%29). |
| Denial of Service | **Relevant.** The account's DPAPI master key files are in the user's own profile and are writable in the zone (C1). Deleting or corrupting them makes every blob the account owns undecryptable, so the saved passwords are lost for good. This is destruction or leverage for ransom, not a route to the asset. *Relies on:* [C1](#Conditions). |
| Elevation of Privilege | **Not relevant.** The service decrypts only what this account's key protects, and the attacker already holds the account (C1, C4). Calling it confers nothing the caller did not have. The row would read differently only if the service ran at a privilege this account does not have and held a key the caller could not obtain; it does neither. *Relies on:* [C1](#Conditions), [C4](#Conditions), [D1a](#Conditions). |

#### Other local process

| Threat | Analysis |
|---|---|
| Spoofing | **Relevant.** Nothing identifies one program in the zone to another: a process can claim to be any other when it calls an interface, opens a named pipe or writes a file (C1). A program that expects to be talking to a particular partner has nothing with which to verify it. This is the same absence of caller identity that the DPAPI row turns into the central weakness of the design. *Relies on:* [C1](#Conditions). |
| Tampering | **Relevant.** Programs under this account can write to one another's files and inject into one another's processes (C1). The attacker's reach is therefore not limited to the browser: it can modify any program the user runs, which is how a hostile program persists across restarts and spreads inside the account. *Relies on:* [C1](#Conditions). |
| Repudiation | **Relevant.** Actions taken by a program in the zone cannot be attributed to it afterwards, for the reason given at [User Repudiation](#User): there is no record the account cannot edit (C9). An investigator cannot say which of the user's programs opened the cookie file. *Relies on:* [C1](#Conditions), [C9](#Conditions). |
| Information Disclosure | **Relevant.** The memory and the files of any program in the zone are readable by any other (C1). A program that handles secrets of its own - a password manager, a mail client, a VPN client - exposes them to the same attacker. The loss is not confined to the browser, which is worth saying explicitly: this design's weakness is a property of the account, not of Chrome. *Relies on:* [C1](#Conditions). |
| Denial of Service | **Relevant.** Any process in the zone can terminate any other (C1). Security software running as the user can therefore be stopped by the malware it is meant to catch, which is why endpoint agents run as a service at a higher privilege level instead. *Relies on:* [C1](#Conditions). |
| Elevation of Privilege | **Not relevant.** Compromising one program in the zone yields no more privilege than the zone already carries: one account, one integrity level (C1). Nothing here is a route upward; escalation to administrator or SYSTEM is D1a. *Relies on:* [C1](#Conditions), [D1a](#Conditions). |

#### Cookies DB (plaintext)

| Threat | Analysis |
|---|---|
| Tampering | **Relevant.** The file is an ordinary SQLite database in the user's profile, writable by every process in the zone (C1), and nothing checks its integrity when the browser reads it. An attacker can insert a cookie for a site it controls or replace the user's session with one it holds. The user's browser then operates under an attacker-chosen identity without any visible change. *Relies on:* [C1](#Conditions). |
| Information Disclosure | **Relevant.** Values are stored in the `value` column in the clear (C2), so copying the file and reading one column yields live session cookies. Those are bearer tokens: presenting one is enough, because authentication has already happened, so the password and any second factor are bypassed rather than attacked. The result is account takeover at every site the user is signed in to, driven from the attacker's own machine. The file permissions that do hold keep other Windows accounts out (D1b) and no one else. This is the threat the stage exists to show. *Relies on:* [C1](#Conditions), [C2](#Conditions), [D1b](#Conditions). |
| Denial of Service | **Relevant.** Deleting or corrupting the file is as easy as reading it (C1). The user is signed out everywhere - visible, recoverable by signing in again, and of little use to an attacker who wants the cookies rather than the user's inconvenience. *Relies on:* [C1](#Conditions). |

#### Login Data (DPAPI)

| Threat | Analysis |
|---|---|
| Tampering | **Relevant.** The file is writable in the zone (C1), and the attacker can produce valid DPAPI blobs itself, because the protect call is open to it on the same terms as the unprotect call (C4). It can therefore plant working credentials rather than merely corrupt existing ones: the browser later offers an attacker-chosen password for a site, and the blob gives no reason to doubt it. Encryption at rest buys confidentiality from outside the account, not integrity from inside it. *Relies on:* [C1](#Conditions), [C4](#Conditions). |
| Information Disclosure | **Relevant, as a consequence of [DPAPI (user scope) Spoofing](#DPAPI%20%28user%20scope%29).** The stored passwords are genuinely encrypted (C3), so reading the file is not enough: the attacker must ask DPAPI to unprotect each blob, and that call succeeds. The passwords come back in the clear - one step more than the cookies required (C2), and the asymmetry this model exists to show. Note which asset was the better protected, and which one the attacker would rather have. *Relies on:* [C2](#Conditions), [C3](#Conditions). |
| Denial of Service | **Relevant.** Deleting the file, or the master keys it depends on ([DPAPI (user scope) Denial of Service](#DPAPI%20%28user%20scope%29)), destroys the saved passwords (C1). The user loses stored credentials and must reset or retype them. *Relies on:* [C1](#Conditions). |

#### logs in

| Threat | Analysis |
|---|---|
| Tampering | **Relevant.** Input reaching the browser is neither authenticated nor integrity-protected: a program in the zone can install a keyboard hook, or send synthetic input, and alter or add to what the browser receives (C1). What is submitted then differs from what the user intended - a different recipient, a different amount - while the screen shows what they expect. *Relies on:* [C1](#Conditions). |
| Information Disclosure | **Relevant.** The same hook reads what the user types (C1). Passwords are captured as they are entered, before any storage protection is involved, so no storage design bears on it at all. It is also the row that bears on the attacker model's exclusions: it would capture an administrator password typed into an ordinary window, though not one typed into a Windows elevation prompt (D1a). *Relies on:* [C1](#Conditions), [D1a](#Conditions). |
| Denial of Service | **Relevant.** A program in the zone can block or consume the user's input (C1). The user cannot sign in. The failure is obvious, and of no value to an attacker who is after the stored asset. *Relies on:* [C1](#Conditions). |

#### HTTPS + cookie

| Threat | Analysis |
|---|---|
| Tampering | **Relevant, as a consequence of [Web site Spoofing](#Web%20site).** On the network path itself TLS protects this flow (C5, D2a). The way to change it from inside the zone is to make the browser trust a certificate the attacker holds, which is the root row. Requests and responses can then be altered inside a session the user believes is protected. |
| Information Disclosure | **Relevant, as a consequence of [Web site Spoofing](#Web%20site).** The cookie travels inside TLS, so reading it needs the same step as altering it: the browser must trust the attacker's certificate (C5, D2a). The session cookie is then taken in transit, without touching the file this stage's main finding concerns - a second route to the same asset. |
| Denial of Service | **Relevant.** A program in the zone can block the browser's network access or change its proxy settings (C1). The user cannot browse. It does not reach the asset, and it is immediately visible. *Relies on:* [C1](#Conditions). |

#### writes plaintext

| Threat | Analysis |
|---|---|
| Tampering | **Relevant, as a consequence of [Cookies DB (plaintext) Tampering](#Cookies%20DB%20%28plaintext%29).** Nothing protects the path between the browser's write and the file: a process in the zone can write the same file between the browser's own writes. The browser persists, and later reads back, cookies the attacker chose. |
| Information Disclosure | **Relevant, as a consequence of [Chrome Tampering](#Chrome).** What crosses this flow is the cookie value in the clear (C2). Observing it at the moment of writing requires code inside the browser, since the write is a local call; the simpler route to the same data is to read the file afterwards, recorded at [Cookies DB (plaintext) Information Disclosure](#Cookies%20DB%20%28plaintext%29). |
| Denial of Service | **Relevant.** A process in the zone can lock the file or fill the volume so the write fails (C1). Cookies are not persisted and the user is signed out at the next restart. *Relies on:* [C1](#Conditions). |

#### writes DPAPI blob

| Threat | Analysis |
|---|---|
| Tampering | **Relevant, as a consequence of [Chrome Tampering](#Chrome).** Altering what is written on this path requires code in the browser. What the attacker can do without that is write the file directly, recorded at [Login Data (DPAPI) Tampering](#Login%20Data%20%28DPAPI%29). Either way a password the user never typed is stored as though it had been. |
| Information Disclosure | **Not relevant.** What crosses this flow is already a DPAPI blob (C3), so reading it in transit yields nothing that reading the file would not. The step that turns the blob into a password is the unprotect call, recorded at [DPAPI (user scope) Spoofing](#DPAPI%20%28user%20scope%29). Compare the same row on `writes plaintext`, where the value crosses in the clear: this is the asymmetry of the design in a single pair of rows. *Relies on:* [C3](#Conditions). |
| Denial of Service | **Relevant.** As for the cookie write: a process in the zone can lock the file or fill the volume (C1), and the password is not saved. *Relies on:* [C1](#Conditions). |

#### protect / unprotect

| Threat | Analysis |
|---|---|
| Tampering | **Relevant, as a consequence of [Chrome Tampering](#Chrome).** The call is made inside the browser's own process, so altering it requires code there. What hooking it achieves is recorded at [DPAPI (user scope) Tampering](#DPAPI%20%28user%20scope%29). |
| Information Disclosure | **Relevant, as a consequence of [Chrome Tampering](#Chrome).** The password in the clear crosses this call in both directions. Reading it requires code in the process; from outside, the attacker's simpler route is to make the call itself, recorded at [DPAPI (user scope) Spoofing](#DPAPI%20%28user%20scope%29). |
| Denial of Service | **Relevant, as a consequence of [DPAPI (user scope) Denial of Service](#DPAPI%20%28user%20scope%29).** If the account's master keys have been destroyed, this call fails and the browser cannot recover the saved passwords. |

#### unprotect as user

| Threat | Analysis |
|---|---|
| Tampering | **Not relevant.** Both ends of this flow belong to the attacker's side of the picture: its own process, and the service it is calling. There is no party whose data could be altered in transit to their disadvantage. What matters about this flow is not that it can be tampered with but that it succeeds at all, recorded at [DPAPI (user scope) Spoofing](#DPAPI%20%28user%20scope%29). *Relies on:* [C10](#Conditions). |
| Information Disclosure | **Not relevant.** The plaintext returned here goes to the process that asked for it, which is the attacker; there is no third party to disclose it to. The loss of the saved passwords is recorded at [Login Data (DPAPI) Information Disclosure](#Login%20Data%20%28DPAPI%29) and its cause at [DPAPI (user scope) Spoofing](#DPAPI%20%28user%20scope%29). *Relies on:* [C10](#Conditions). |
| Denial of Service | **Not relevant.** Preventing this particular call would deny the attacker its own request, which is not a threat to the system. Availability of the service to legitimate callers is recorded at [DPAPI (user scope) Denial of Service](#DPAPI%20%28user%20scope%29). *Relies on:* [C10](#Conditions). |

#### copies plaintext

| Threat | Analysis |
|---|---|
| Tampering | **Relevant, as a consequence of [Cookies DB (plaintext) Tampering](#Cookies%20DB%20%28plaintext%29).** The flow is drawn in one direction, but file access in the zone is not one-way: the same open that reads the file can write it. |
| Information Disclosure | **Relevant, as a consequence of [Cookies DB (plaintext) Information Disclosure](#Cookies%20DB%20%28plaintext%29).** This flow is the attack in a single step: open the file, read the column, send the result. It is drawn because it needs no technique more advanced than reading a file the account owns - no exploit, no privilege, nothing the operating system would consider unusual. |
| Denial of Service | **Relevant, as a consequence of [Cookies DB (plaintext) Denial of Service](#Cookies%20DB%20%28plaintext%29).** The access that permits the copy equally permits deletion: nothing about opening the file distinguishes reading it from removing it. An attacker who wanted to cover its tracks, or simply to disrupt, deletes the file after copying it, and the user is signed out everywhere. |

**Threats recorded outside this table (3.2).** Spoofing and Repudiation of the *attacker's own* program are not analysed: the attacker is the attacker model, not an element in scope, and `Other local process` is in the table as an ordinary program of the user's rather than as the adversary. Threats to the remote site's servers, and the site's ability to detect a replayed cookie, belong to D3. Everything on the network path between the browser and the site belongs to D2.

**Mitigations.**

- **Encrypt the cookie values at rest.** Addresses [Cookies DB (plaintext) Information Disclosure](#Cookies%20DB%20%28plaintext%29) and weakens [copies plaintext Information Disclosure](#copies%20plaintext). It removes the one-step read; it does nothing against an attacker that can also obtain the key.
- **Bind the protected data to the application, not only to the account.** Addresses [DPAPI (user scope) Spoofing](#DPAPI%20%28user%20scope%29) and, through it, [Login Data (DPAPI) Information Disclosure](#Login%20Data%20%28DPAPI%29). Additional entropy known only to the browser raises the cost; a service that verified which executable was calling would be the stronger form.
- **Run the browser under a separate account or at a different integrity level.** Addresses [Chrome Tampering](#Chrome), [Chrome Information Disclosure](#Chrome) and [Other local process Information Disclosure](#Other%20local%20process) at once, by making C1 false. It is the most effective change available here and the least likely to be adopted, because it breaks how people use a desktop.
- **Keep a record the account cannot edit.** Addresses [User Repudiation](#User), [Chrome Repudiation](#Chrome) and [DPAPI (user scope) Repudiation](#DPAPI%20%28user%20scope%29). It does not prevent the theft; it makes the theft discoverable.

### Conditions

| Condition | Threat/element pairs relying on it, and other analyses that depend on it |
|---|---|
| **C1.** Every process in the zone runs under the same Windows account at the same integrity level, with the same file permissions, and the operating system places no barrier between them. Checkable: compare the account and integrity level of the browser and of any other program the user runs. | [User Spoofing](#User), [User Repudiation](#User), [Chrome Spoofing](#Chrome), [Chrome Tampering](#Chrome), [Chrome Repudiation](#Chrome), [Chrome Information Disclosure](#Chrome), [Chrome Denial of Service](#Chrome), [Chrome Elevation of Privilege](#Chrome), [DPAPI (user scope) Spoofing](#DPAPI%20%28user%20scope%29), [DPAPI (user scope) Denial of Service](#DPAPI%20%28user%20scope%29), [DPAPI (user scope) Elevation of Privilege](#DPAPI%20%28user%20scope%29), [Other local process Spoofing](#Other%20local%20process), [Other local process Tampering](#Other%20local%20process), [Other local process Repudiation](#Other%20local%20process), [Other local process Information Disclosure](#Other%20local%20process), [Other local process Denial of Service](#Other%20local%20process), [Other local process Elevation of Privilege](#Other%20local%20process), [Cookies DB (plaintext) Tampering](#Cookies%20DB%20%28plaintext%29), [Cookies DB (plaintext) Information Disclosure](#Cookies%20DB%20%28plaintext%29), [Cookies DB (plaintext) Denial of Service](#Cookies%20DB%20%28plaintext%29), [Login Data (DPAPI) Tampering](#Login%20Data%20%28DPAPI%29), [Login Data (DPAPI) Denial of Service](#Login%20Data%20%28DPAPI%29), [logs in Tampering](#logs%20in), [logs in Information Disclosure](#logs%20in), [logs in Denial of Service](#logs%20in), [HTTPS + cookie Denial of Service](#HTTPS%20+%20cookie), [writes plaintext Denial of Service](#writes%20plaintext), [writes DPAPI blob Denial of Service](#writes%20DPAPI%20blob). |
| **C2.** Cookie values are written to the `value` column of the `Cookies` SQLite file without encryption. Checkable: read the column. | [Chrome Elevation of Privilege](#Chrome), [Cookies DB (plaintext) Information Disclosure](#Cookies%20DB%20%28plaintext%29), [Login Data (DPAPI) Information Disclosure](#Login%20Data%20%28DPAPI%29). |
| **C3.** Saved passwords are written to `Login Data` as DPAPI blobs. Checkable: inspect the stored bytes for the DPAPI blob header. | [Login Data (DPAPI) Information Disclosure](#Login%20Data%20%28DPAPI%29), [writes DPAPI blob Information Disclosure](#writes%20DPAPI%20blob). |
| **C4.** The browser's DPAPI calls are made in user scope and pass no additional entropy that would tie a blob to the browser. **Verified 2026-12-16** against Chromium's `os_crypt` source and design notes: the optional entropy parameter is not used, and the reason given is that there is nowhere safe to keep such a secret - an argument worth putting to a class that proposes adding one. | [Chrome Elevation of Privilege](#Chrome), [DPAPI (user scope) Spoofing](#DPAPI%20%28user%20scope%29), [DPAPI (user scope) Elevation of Privilege](#DPAPI%20%28user%20scope%29), [Login Data (DPAPI) Tampering](#Login%20Data%20%28DPAPI%29). |
| **C5.** The connection to the remote site uses HTTPS and the browser validates the certificate chain. Checkable: inspect the connection and the browser's validation settings. | [Web site Spoofing](#Web%20site). |
| **C6.** Whether the browser sits where this account can write decides whether its binary can be replaced. **Checked on the analysis machine 2026-12-16:** Chrome was installed machine-wide under `C:\Program Files\Google\Chrome\Application`, which grants write access only to TrustedInstaller, SYSTEM and Administrators, and a write attempt from the user's own session failed. A per-user installation under `%LOCALAPPDATA%` would be writable. Checkable, and to be checked per machine: the verdict follows the installation. | [Chrome Spoofing](#Chrome). |
| **C7.** A process at this integrity level can add a certificate to the current user's root store. **Verified 2026-12-16:** the account owns `HKCU\Software\Microsoft\SystemCertificates\Root\Certificates` and holds Full Control of it, so no permission stands in the way. Whether a particular API path also warns the user was not tested; the registry route needs no such path. | [Web site Spoofing](#Web%20site). |
| **C8.** Windows does not record individual DPAPI unprotect calls where the user can review them. **Verified 2026-12-16:** the `Microsoft-Windows-Crypto-DPAPI/Operational` channel is enabled but carries master-key lifecycle events only - key creation and credential-key lookups - and an explicit protect/unprotect round trip added no entry to it, nor to Application or Security. | [DPAPI (user scope) Repudiation](#DPAPI%20%28user%20scope%29). |
| **C9.** No element in this design keeps a record of which process performed an action that the account itself cannot edit. Checkable: look for an append-only or integrity-protected log; there is none. | [User Repudiation](#User), [Chrome Repudiation](#Chrome), [DPAPI (user scope) Repudiation](#DPAPI%20%28user%20scope%29), [Other local process Repudiation](#Other%20local%20process). |
| **C10.** **Convention, not a security property:** what a hostile program achieves by making a call on its own behalf is recorded on the element whose weakness lets the call succeed, not on the flow that carries it. | [unprotect as user Tampering](#unprotect%20as%20user), [unprotect as user Information Disclosure](#unprotect%20as%20user), [unprotect as user Denial of Service](#unprotect%20as%20user). |
| **D1.** Host and platform analysis: (a) the account cannot escalate to administrator or SYSTEM, and a process at this integrity level cannot read a Windows elevation prompt; (b) file permissions keep other Windows accounts out of this user's profile. | (a): [Chrome Elevation of Privilege](#Chrome), [DPAPI (user scope) Elevation of Privilege](#DPAPI%20%28user%20scope%29), [Other local process Elevation of Privilege](#Other%20local%20process), [logs in Information Disclosure](#logs%20in). (b): [Cookies DB (plaintext) Information Disclosure](#Cookies%20DB%20%28plaintext%29). |
| **D2.** Boundary analysis of the `HTTPS + cookie` flow: (a) TLS protects the flow against an attacker on the network path; (b) the remote site accepts the session cookie as proof of identity. | (a): [Web site Spoofing](#Web%20site). (b): [Web site Repudiation](#Web%20site). |
| **D3.** The remote site's own analysis: what it logs, and whether it can detect a session cookie presented from a different machine. | [Web site Repudiation](#Web%20site). |

## Assume-breach review

### What this review has to do here

The main analysis already assumes the attacker runs code under the zone's identity: that **is** the attacker model, not an exclusion. So for this case the review does not repeat the table. Every relevant row above was reached with the attacker inside the account, and none of them changes.

One exclusion does remain - the attacker is not administrator or SYSTEM (D1a) - and that is what this section removes.

### Scenario (assume-breach)
As the main scenario, with one change: the attacker now also holds administrator rights, or can obtain them, and can therefore run code at high integrity and read the memory of processes outside this account.

### Analysis (assume-breach)
Only the rows whose verdict depends on D1a change. They are the three "Elevation of Privilege" rows, which were the only "not relevant" verdicts in the table that rested on privilege rather than on the design.

| Element | Threat | Analysis |
|---|---|---|
| Chrome | Elevation of Privilege | **Relevant.** With administrator rights the attacker can install a service or a driver that persists outside the user's account, and can act on other accounts' data on the machine. The browser is not the route - it is simply no longer a limit. *Original case relied on:* [D1a](#Conditions). |
| DPAPI (user scope) | Elevation of Privilege | **Relevant.** At administrator or SYSTEM the attacker reaches the key material of *other* accounts on the machine, not only this one. The single-account reasoning that made this row not relevant no longer bounds the damage. *Original case relied on:* [D1a](#Conditions). |
| Other local process | Elevation of Privilege | **Relevant.** The zone stops being the boundary of the compromise: the attacker can act on every account on the machine and can disable protective software that runs as a service. *Original case relied on:* [D1a](#Conditions). |

Every other row in the main table is unchanged, and for one reason: they were already judged with an attacker running freely inside the account. Rather than restate forty rows, note what does **not** change - the cookie file was already readable, the DPAPI call already succeeded, the browser's memory was already open. Administrator rights add persistence and reach across accounts; they add nothing to the theft of this user's cookies, which needed no privilege at all.

### Conditions (assume-breach)
| Condition | Status under assume-breach |
|---|---|
| C1 (one account, no separation) | **Still holds**, and now protects nothing at all: it was never a protection, only a description of the zone. |
| C2, C3 (what is stored, and how) | **Still hold.** They are facts about the design and do not depend on the attacker's privilege. |
| C4 (user-scope DPAPI, no extra entropy) | **Still holds**, and is now weaker still: at SYSTEM the attacker need not even call the service as the user. |
| D1a (no escalation) | **No longer holds.** This is the exclusion the review removes. D1b still holds in the sense that the OS enforces permissions, but the attacker is no longer bound by them. |

**Key insight.** For this design, removing the administrator exclusion changes almost nothing, and that is the point. The attack that matters - copy one file, read one column - works at the lowest privilege the operating system offers. A design whose confidentiality rests on the account boundary has already lost to an attacker inside the account, so the question "what if the attacker is also administrator?" is nearly idle here. It becomes a real question only in a design where a privilege boundary is actually doing work.

| Mitigation | Effect |
|---|---|
| Encrypt the cookie values at rest | Removes the one-step read. Does not survive an attacker who can call the unwrap path as the user - |
| Bind the key to the application | Makes the user-level attacker's position materially worse. |
| Run the browser in a different account or integrity level | Makes C1 false, which is the only change here that would alter the shape of the table rather than individual rows. |
| Record what cannot be prevented | Converts a silent theft into a detectable one. It is the only mitigation in this list that administrator rights defeat outright, since a record the account cannot edit is still a record administrator can. |

## Residual risks

- **Nothing in this design limits what a program running as the user may do.** Every "not relevant" verdict in the table is about privilege - the attacker gains nothing *more* - and none of them is about containment. There is no statement anywhere in this analysis of the form "the attacker cannot reach this", because inside this zone there is nothing it cannot reach.
- **The asset leaves the machine undetected.** No element records the read, the copy or the unprotect call (C9, C8), so there is no point at which the theft could be noticed from inside the design. Detection, if it happens at all, happens at the remote site (D3) and after the fact.
- **One condition varies by machine** (C6). On the installation checked, the browser's binary was not writable by this account, so [Chrome Spoofing](#Chrome) rests on default-browser registration rather than on patching the binary. Under a per-user installation both routes are open. C4, C7 and C8 were verified and are no longer a source of doubt - C7 in particular, which lets [Web site Spoofing](#Web%20site) stand on its own rather than falling back to the network analysis.

