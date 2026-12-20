# Threat analysis: Chrome on Windows

## Storage of passwords and cookies

Each stage corresponds to the historical evolution of Chrome regarding the **storage of passwords and cookies**:

1. *Up to 2013:* **Encrypted passwords, cookies in the clear**. Encryption keys managed by the DPAPI Windows service. It is a SYSTEM process that manages keys on behalf of the requesting account. Chrome interacts with DPAPI directly.
2. *Up to 2024:* **Encrypted passwords and cookies**. Encryption keys managed by DPAPI as above.
3. *Since 2024*: **App-bound encryption**: Like stage 2, but Chrome interacts with an Elevator service that authenticates the pair user account, executable. Keys are thus accessible only to the executable that created them.

In stage 1 and 2 any process under the user account can obtain the encryption keys. In stage 3 only the Chrome executable can access the key that it created. Since 2026 there is yet another evolution not analyzed here (Device-bound session credentials).

### Attacker model
All the analyses assume the same **attacker model**: the attacker is able to execute code under the user account, at the same integrity level as Chrome, without administrator rights. Thus, it can read and write every file the account can, call Windows APIs as the account, open the account's other processes, hook input on the user's desktop, and send data off the machine. Its goal is the user's cookies and saved passwords.

Out of scope: an attacker who is administrator or SYSTEM; physical or offline access to the disk; attacks on the sites' servers.

Keeping the administrator or SYSTEM attacker out of scope depends on [D1a](#s1-conditions). 

### Accompanying files

I have defined the models for Threat Dragon and asked Claude to execute a threat analysis.

[This listing](Chrome%20analysis%20files.md) contains:

* Threat Dragon models without any threat.
* Threat Dragon models with the threats identified by Claude Code and summarized in this document
* The above files in an easy-to-read HTML report that I generated with a vibe-coded script.

## Stage 1: Chrome on Windows - encrypted passwords, cookie values in the clear

### Summary

Cookie values are stored in the clear: copying one file yields live session cookies, which sign the attacker in to the user's sites without the password or a second factor ([Cookies DB (plaintext) Information Disclosure](#s1-cookies-db-plaintext)). The saved passwords are encrypted, but DPAPI answers any program of the account ([Chrome Spoofing](#s1-chrome), [DPAPI (user scope) Information Disclosure](#s1-dpapi-user-scope)).

Three threats do not depend on how cookies or passwords are stored: reading Chrome's memory ([Chrome Information Disclosure](#s1-chrome)), running code inside Chrome ([Chrome Tampering](#s1-chrome)) and logging keystrokes ([logs in Information Disclosure](#s1-logs-in)).

<a id="s1-scenario"></a>

### Scenario
![](Pasted%20image%2020261220192827.png)
- **Zone.** One Windows account. Every process the user starts runs as that account, at the same (medium) integrity level, with the same access to the user's files ([C1](#s1-conditions)).
- **User.** Signs in to sites at the keyboard. Chrome offers to remember the credentials and keeps the resulting session cookies.
- **Chrome** (`chrome.exe`, the browser process). Runs as the user. Holds the session cookies in memory to send them, and saved passwords when it fills them. Writes cookie values to the `Cookies` file in the clear. Before writing a password to `Login Data`, it calls DPAPI and stores the returned blob.
- **DPAPI (user scope).** `CryptProtectData` and `CryptUnprotectData`, called from Chrome's process through `crypt32.dll`. The master keys are files in the user's profile, protected by a key derived from the user's logon secret; the Local Security Authority (`lsass.exe`, running as SYSTEM) does the master-key work. DPAPI protects and unprotects for the account: nothing in the call tells it which program is asking ([C2](#s1-conditions)).
- **Stores.** `Cookies` and `Login Data`, SQLite files in the user's Chrome profile, with the profile's default permissions ([C6](#s1-conditions)).
- **Flows.** File input/output between Chrome and the stores; a local call from Chrome to DPAPI; keyboard input from the user to Chrome through the Windows input queue.
- **Audit.** None in the design ([C3](#s1-conditions)).
### Analysis

<a id="s1-user"></a>

#### Actor: User

| Element | Threat | Analysis |
|---|---|---|
| User | Spoofing | **Relevant.** Code running as the account is the user to every element in the zone. It can start Chrome on the user's profile, or send input to the running Chrome, and Chrome acts for it with the user's cookies and saved passwords. Impact: any action at any site where the user is signed in, without extracting anything. *Relies on:* [C1](#s1-conditions). |
| User | Repudiation | **Relevant.** Everything the attacker does in the zone is done as the account: opening the profile files, calling DPAPI, driving Chrome. Nothing in the design records which program did it ([C3](#s1-conditions)). Sites see requests carrying the user's cookies; whether a site records or flags a session replayed from another machine is [D2](#s1-conditions). Impact: the user cannot show that actions taken in their name were not theirs, and an investigation has little to work with. *Relies on:* [C3](#s1-conditions), [D2](#s1-conditions). |

<a id="s1-chrome"></a>

#### Process: Chrome

| Element | Threat | Analysis |
|---|---|---|
| Chrome | Spoofing | **Relevant.** Chrome has no identity of its own towards the other elements: the files open for the account, and DPAPI answers the account ([C1](#s1-conditions), [C2](#s1-conditions)). The attacker's process does what Chrome does. It reads the password blobs from `Login Data` and passes them to `CryptUnprotectData`, which returns the plaintext. Impact: every saved password, in the clear, for one API call per entry. *Relies on:* [C1](#s1-conditions), [C2](#s1-conditions). |
| Chrome | Tampering | **Relevant.** Another process of the same account can open `chrome.exe` for writing and create a thread in it, and so run its own code inside the browser ([C4](#s1-conditions)). Where Chrome is installed per user, it can instead replace Chrome's executable or libraries on disk ([C5](#s1-conditions)). The browser process is not sandboxed: Chromium's sandbox confines the renderer processes, not the browser process. Impact: the attacker sees and changes everything the browser handles, including pages, typed passwords and cookies. *Relies on:* [C4](#s1-conditions), [C5](#s1-conditions). |
| Chrome | Repudiation | **Relevant, as a consequence of [Chrome Tampering](#s1-chrome).** Code injected into Chrome sends its requests through the browser, with the user's cookies. Chrome records them, if at all, as the user's own browsing; nothing marks them as coming from injected code. Why nothing else records them is in [User Repudiation](#s1-user). |
| Chrome | Information Disclosure | **Relevant.** The browser process holds session cookies in memory to send them, and saved passwords when it fills them. A process of the same account can open it for reading and scan its memory ([C4](#s1-conditions)). Impact: the same secrets the stores hold, plus anything in memory that the stores do not hold. *Relies on:* [C4](#s1-conditions). |
| Chrome | Denial of Service | **Relevant.** A process of the same account can terminate or suspend `chrome.exe` ([C1](#s1-conditions)). Impact: the user has no browser until it is restarted. This is a nuisance, not a goal, for this attacker. *Relies on:* [C1](#s1-conditions). |
| Chrome | Elevation of Privilege | **Relevant, as a consequence of [Chrome Tampering](#s1-chrome).** Code injected into Chrome gains no operating-system privilege: Chrome runs as the same account at the same integrity level ([C1](#s1-conditions)). It does gain the application credentials Chrome holds, the session cookies and saved passwords, and with them the user's authority at every site. In this stage those credentials are also reachable without injection ([Cookies DB (plaintext) Information Disclosure](#s1-cookies-db-plaintext), [Chrome Spoofing](#s1-chrome)). *Relies on:* [C1](#s1-conditions). |

<a id="s1-dpapi-user-scope"></a>

#### Process: DPAPI (user scope)

| Element | Threat | Analysis |
|---|---|---|
| DPAPI (user scope) | Spoofing | **Not relevant.** To pose as DPAPI, the attacker would have to answer Chrome's calls in its place. Doing that inside Chrome's process means injecting code into it, which is recorded on [Chrome Tampering](#s1-chrome) ([C8](#s1-conditions)). Taking over the Local Security Authority, or its local endpoint, is not possible from the account ([D1b](#s1-conditions)). *Relies on:* [C8](#s1-conditions), [D1b](#s1-conditions). |
| DPAPI (user scope) | Tampering | **Not relevant.** DPAPI's logic and the master keys in use are in the Local Security Authority, a SYSTEM process the account cannot open for writing ([D1b](#s1-conditions)). The account can write its own master key files ([C7](#s1-conditions)), but they are encrypted under a key derived from the user's logon secret. Altering them makes them unusable, which is [DPAPI (user scope) Denial of Service](#s1-dpapi-user-scope); it does not let the attacker steer what DPAPI does. *Relies on:* [C7](#s1-conditions), [D1b](#s1-conditions). |
| DPAPI (user scope) | Repudiation | **Relevant.** An unprotect call made by the attacker is, to DPAPI, a call by the account. Windows can audit DPAPI activity, but whether that policy is on here, and whether its events name the calling program, is not established ([C3](#s1-conditions)). Impact: the theft of the saved passwords leaves no record that tells it apart from Chrome's own use. *Relies on:* [C3](#s1-conditions). |
| DPAPI (user scope) | Information Disclosure | **Relevant, as a consequence of [Chrome Spoofing](#s1-chrome).** DPAPI returns the plaintext to the attacker's process because it answers the account ([C2](#s1-conditions)). This is the point where the saved passwords lose their protection. *Relies on:* [C2](#s1-conditions). |
| DPAPI (user scope) | Denial of Service | **Relevant.** The account can delete or corrupt its own master key files ([C7](#s1-conditions)). Every blob protected under them then fails to decrypt, and Chrome loses the saved passwords. Impact: loss of the saved passwords; of little value to an attacker whose goal is to steal them. *Relies on:* [C7](#s1-conditions). |
| DPAPI (user scope) | Elevation of Privilege | **Not relevant.** In user scope DPAPI acts only for the calling account: it gives a process of the account nothing the account does not already own. Turning a request into SYSTEM rights would need a flaw in the Local Security Authority, which belongs to the host and platform analysis ([D1a](#s1-conditions)). *Relies on:* [D1a](#s1-conditions). |

<a id="s1-cookies-db-plaintext"></a>

####  Data store: Cookies DB (plaintext)

| Element | Threat | Analysis |
|---|---|---|
| Cookies DB (plaintext) | Tampering | **Relevant.** The file has the profile's default permissions, which give the account full control ([C6](#s1-conditions)). The attacker writes rows into it, for instance a session cookie for an account of its own at a site, so that the user works in that account and leaves data there. If Chrome holds the file open, the attacker waits until it exits or terminates it ([Chrome Denial of Service](#s1-chrome)). Impact: the user's sessions are no longer the ones the user opened. *Relies on:* [C6](#s1-conditions). |
| Cookies DB (plaintext) | Information Disclosure | **Relevant.** The attacker copies the `Cookies` file ([C6](#s1-conditions)) and reads the cookie values, which are stored in the clear. No API call, key or privilege is needed. The values are live session cookies: replayed from another machine, they sign the attacker in to the user's sites without the password or a second factor, until the site ends the session ([D2](#s1-conditions)). Impact: takeover of every signed-in account for as long as its session lasts. *Relies on:* [C6](#s1-conditions), [D2](#s1-conditions). |
| Cookies DB (plaintext) | Denial of Service | **Relevant.** The attacker deletes or corrupts the file ([C6](#s1-conditions)). Impact: the user is signed out of every site; the attacker gains nothing from it. *Relies on:* [C6](#s1-conditions). |

<a id="s1-passwords-dpapi"></a>

#### Data store: Passwords (DPAPI)

| Element | Threat | Analysis |
|---|---|---|
| Passwords (DPAPI) | Tampering | **Relevant, as a consequence of [Chrome Spoofing](#s1-chrome).** Because DPAPI protects for any process of the account, the attacker can make valid blobs itself with `CryptProtectData` and write them into `Login Data` ([C6](#s1-conditions)). The blobs are encrypted, but nothing ties them to Chrome. Impact: Chrome fills in a password the attacker chose. *Relies on:* [C6](#s1-conditions). |
| Passwords (DPAPI) | Information Disclosure | **Relevant, as a consequence of [Chrome Spoofing](#s1-chrome).** The attacker copies `Login Data` ([C6](#s1-conditions)). The password values are DPAPI blobs, and [DPAPI (user scope) Information Disclosure](#s1-dpapi-user-scope) turns them into plaintext. Impact: every saved password. *Relies on:* [C6](#s1-conditions). |
| Passwords (DPAPI) | Denial of Service | **Relevant.** As for [Cookies DB (plaintext) Denial of Service](#s1-cookies-db-plaintext): deleting or corrupting `Login Data` ([C6](#s1-conditions)) loses every saved password. *Relies on:* [C6](#s1-conditions). |

<a id="s1-logs-in"></a>

#### Data flow: logs in

| Element | Threat | Analysis |
|---|---|---|
| logs in | Tampering | **Relevant.** Any process on the user's desktop can install a low-level keyboard hook (`SetWindowsHookEx` with `WH_KEYBOARD_LL`), which sees each keystroke before Chrome and can swallow it. The attacker can also inject input of its own with `SendInput`. User Interface Privilege Isolation blocks input only towards a higher integrity level, and Chrome runs at the same level ([C1](#s1-conditions)). Impact: what reaches Chrome is not what the user typed. *Relies on:* [C1](#s1-conditions). |
| logs in | Information Disclosure | **Relevant.** The same hook, or polling the key state, records every keystroke the user types into Chrome ([C1](#s1-conditions)): site passwords, including those never saved, and one-time codes. Impact: credentials beyond the stores' reach; one-time codes are useful only for a short time. The Windows sign-in and elevation prompts are out of reach, because they run on the secure desktop ([D1c](#s1-conditions)). *Relies on:* [C1](#s1-conditions), [D1c](#s1-conditions). |
| logs in | Denial of Service | **Relevant.** The hook swallows the keystrokes, so Chrome receives nothing ([C1](#s1-conditions)). Impact: the user cannot use the browser; a nuisance. *Relies on:* [C1](#s1-conditions). |

<a id="s1-access-to-cookies"></a>

#### Data flow: Access to Cookies

| Element | Threat | Analysis |
|---|---|---|
| Access to Cookies | Tampering | **Not relevant.** The data in transit here is file input/output between Chrome and the file system, carried by the kernel. Another process of the account cannot change it on the way without a kernel driver ([D1b](#s1-conditions)) or code inside Chrome, which is recorded on [Chrome Tampering](#s1-chrome) ([C8](#s1-conditions)). What it can do to the file at rest is [Cookies DB (plaintext) Tampering](#s1-cookies-db-plaintext). *Relies on:* [C8](#s1-conditions), [D1b](#s1-conditions). |
| Access to Cookies | Information Disclosure | **Not relevant.** For the reasons given in [Access to Cookies Tampering](#s1-access-to-cookies). Reading the file at rest is [Cookies DB (plaintext) Information Disclosure](#s1-cookies-db-plaintext). *Relies on:* [C8](#s1-conditions), [D1b](#s1-conditions). |
| Access to Cookies | Denial of Service | **Not relevant.** Blocking the transfer itself needs the kernel ([D1b](#s1-conditions)). Making the file unavailable is [Cookies DB (plaintext) Denial of Service](#s1-cookies-db-plaintext). *Relies on:* [C8](#s1-conditions), [D1b](#s1-conditions). |

<a id="s1-access-to-passwords"></a>

#### Data flow: Access to Passwords

| Element | Threat | Analysis |
|---|---|---|
| Access to Passwords | Tampering | **Not relevant.** As for [Access to Cookies Tampering](#s1-access-to-cookies). The file at rest is [Passwords (DPAPI) Tampering](#s1-passwords-dpapi). *Relies on:* [C8](#s1-conditions), [D1b](#s1-conditions). |
| Access to Passwords | Information Disclosure | **Not relevant.** As for [Access to Cookies Information Disclosure](#s1-access-to-cookies). The file at rest is [Passwords (DPAPI) Information Disclosure](#s1-passwords-dpapi). *Relies on:* [C8](#s1-conditions), [D1b](#s1-conditions). |
| Access to Passwords | Denial of Service | **Not relevant.** As for [Access to Cookies Denial of Service](#s1-access-to-cookies). The file at rest is [Passwords (DPAPI) Denial of Service](#s1-passwords-dpapi). *Relies on:* [C8](#s1-conditions), [D1b](#s1-conditions). |

<a id="s1-data-flow"></a>

#### Data Flow to DPAPI

| Element | Threat | Analysis |
|---|---|---|
| Data Flow | Tampering | **Not relevant.** The call runs in Chrome's process through `crypt32.dll` and continues to the Local Security Authority over a local remote procedure call (RPC) channel. The part inside Chrome's process is Chrome's memory, recorded on [Chrome Tampering](#s1-chrome) ([C8](#s1-conditions)). Another process of the account cannot read or change the local RPC traffic between two other processes ([D1b](#s1-conditions)). *Relies on:* [C8](#s1-conditions), [D1b](#s1-conditions). |
| Data Flow | Information Disclosure | **Not relevant.** For the reasons given in [Data Flow Tampering](#s1-data-flow). Reading the plaintext in Chrome's memory is [Chrome Information Disclosure](#s1-chrome). *Relies on:* [C8](#s1-conditions), [D1b](#s1-conditions). |
| Data Flow | Denial of Service | **Not relevant.** For the reasons given in [Data Flow Tampering](#s1-data-flow). Stopping Chrome from making the call is [Chrome Denial of Service](#s1-chrome). *Relies on:* [C8](#s1-conditions), [D1b](#s1-conditions). |

<a id="s1-notes-and-mitigations"></a>

#### Mitigations

- **M1.** Run only approved programs under the account: application control, such as Windows Defender Application Control or AppLocker. This removes the attacker's starting point rather than any one threat. *Addresses:* [User Spoofing](#s1-user), [Chrome Spoofing](#s1-chrome), [Chrome Tampering](#s1-chrome), [Chrome Information Disclosure](#s1-chrome), [Cookies DB (plaintext) Information Disclosure](#s1-cookies-db-plaintext), [Cookies DB (plaintext) Tampering](#s1-cookies-db-plaintext), [logs in Information Disclosure](#s1-logs-in), [logs in Tampering](#s1-logs-in).
- **M2.** Detect programs other than Chrome that open Chrome's profile files or Chrome's process: endpoint detection rules. Detective only. *Addresses:* [Chrome Spoofing](#s1-chrome), [Chrome Tampering](#s1-chrome), [Chrome Information Disclosure](#s1-chrome), [Cookies DB (plaintext) Information Disclosure](#s1-cookies-db-plaintext), [Passwords (DPAPI) Information Disclosure](#s1-passwords-dpapi).
- **M3.** Limit what a stolen session cookie is worth at the site: short session lifetimes, re-authentication before sensitive actions, sign-out that ends the session on the server. Depends on each site ([D2](#s1-conditions)). *Addresses:* [Cookies DB (plaintext) Information Disclosure](#s1-cookies-db-plaintext), [User Spoofing](#s1-user).
- **M4.** Use a second factor at the sites. It limits the use of stolen or logged passwords, not of stolen session cookies. *Addresses:* [Passwords (DPAPI) Information Disclosure](#s1-passwords-dpapi), [logs in Information Disclosure](#s1-logs-in).
- **M5.** Turn on auditing of DPAPI activity and of access to the profile files, and keep the events where the account cannot erase them. *Addresses:* [User Repudiation](#s1-user), [DPAPI (user scope) Repudiation](#s1-dpapi-user-scope).
- **M6.** Install Chrome system-wide, so that the account cannot replace its files ([C5](#s1-conditions)). *Addresses:* [Chrome Tampering](#s1-chrome).

**Recorded elsewhere.** Impersonating the user at a site with stolen cookies happens outside this diagram. Inside the table it appears through its effects: [User Spoofing](#s1-user), [User Repudiation](#s1-user) and [Cookies DB (plaintext) Information Disclosure](#s1-cookies-db-plaintext); what the site can do about it is [D2](#s1-conditions).
<a id="s1-conditions"></a>

#### Conditions

| Condition | Threat/element pairs relying on it, and other analyses that depend on it |
|---|---|
| **C1.** One OS account: Chrome and every program the user runs, the attacker's included, run as the same account at the same integrity level, with no separation between them. | [User Spoofing](#s1-user), [Chrome Spoofing](#s1-chrome), [Chrome Denial of Service](#s1-chrome), [Chrome Elevation of Privilege](#s1-chrome), [logs in Tampering](#s1-logs-in), [logs in Information Disclosure](#s1-logs-in), [logs in Denial of Service](#s1-logs-in). |
| **C2.** Chrome calls DPAPI in user scope with no secret of its own (no optional entropy the attacker could not also read), so DPAPI authenticates the calling account and nothing else. | [Chrome Spoofing](#s1-chrome), [DPAPI (user scope) Information Disclosure](#s1-dpapi-user-scope). |
| **C3.** Windows auditing of DPAPI activity and of access to the Chrome profile files is off, which is the Windows default; and if on, whether its events name the calling program. | [User Repudiation](#s1-user), [DPAPI (user scope) Repudiation](#s1-dpapi-user-scope). |
| **C4.** Chrome's browser process keeps the default process security descriptor, which lets other processes of the same account open it to read its memory and create threads in it. | [Chrome Tampering](#s1-chrome), [Chrome Information Disclosure](#s1-chrome). |
| **C5.** Chrome is installed system-wide under `Program Files`, which the account cannot write. A per-user installation, under the user's profile, is writable by the account. | [Chrome Tampering](#s1-chrome). |
| **C6.** `Cookies` and `Login Data` keep the default permissions of the user's profile, which give the account full control. | [Cookies DB (plaintext) Tampering](#s1-cookies-db-plaintext), [Cookies DB (plaintext) Information Disclosure](#s1-cookies-db-plaintext), [Cookies DB (plaintext) Denial of Service](#s1-cookies-db-plaintext), [Passwords (DPAPI) Tampering](#s1-passwords-dpapi), [Passwords (DPAPI) Information Disclosure](#s1-passwords-dpapi), [Passwords (DPAPI) Denial of Service](#s1-passwords-dpapi). |
| **C7.** The account can delete or overwrite its own DPAPI master key files under `%APPDATA%\Microsoft\Protect`. | [DPAPI (user scope) Tampering](#s1-dpapi-user-scope), [DPAPI (user scope) Denial of Service](#s1-dpapi-user-scope). |
| **C8.** Convention, not a security property: what code injected into Chrome does is recorded on Chrome, not on the flows Chrome takes part in. | [DPAPI (user scope) Spoofing](#s1-dpapi-user-scope), [Access to Cookies Tampering](#s1-access-to-cookies), [Access to Cookies Information Disclosure](#s1-access-to-cookies), [Access to Cookies Denial of Service](#s1-access-to-cookies), [Access to Passwords Tampering](#s1-access-to-passwords), [Access to Passwords Information Disclosure](#s1-access-to-passwords), [Access to Passwords Denial of Service](#s1-access-to-passwords), [Data Flow Tampering](#s1-data-flow), [Data Flow Information Disclosure](#s1-data-flow), [Data Flow Denial of Service](#s1-data-flow). |
| **D1.** Host and platform analysis: (a) the account cannot escalate to administrator or SYSTEM; (b) code running as the account cannot write to the Local Security Authority or the kernel, nor read or change the local RPC traffic or file input/output of other processes; (c) the Windows sign-in and elevation prompts run on the secure desktop, out of reach of input hooks on the user's desktop. | (a): [DPAPI (user scope) Elevation of Privilege](#s1-dpapi-user-scope). (b): [DPAPI (user scope) Spoofing](#s1-dpapi-user-scope), [DPAPI (user scope) Tampering](#s1-dpapi-user-scope), [Access to Cookies Tampering](#s1-access-to-cookies), [Access to Cookies Information Disclosure](#s1-access-to-cookies), [Access to Cookies Denial of Service](#s1-access-to-cookies), [Access to Passwords Tampering](#s1-access-to-passwords), [Access to Passwords Information Disclosure](#s1-access-to-passwords), [Access to Passwords Denial of Service](#s1-access-to-passwords), [Data Flow Tampering](#s1-data-flow), [Data Flow Information Disclosure](#s1-data-flow), [Data Flow Denial of Service](#s1-data-flow). (c): [logs in Information Disclosure](#s1-logs-in). |
| **D2.** Remote-site analysis: whether a site detects or limits a session cookie replayed from another machine, and what it records. | [User Repudiation](#s1-user), [Cookies DB (plaintext) Information Disclosure](#s1-cookies-db-plaintext). |

<a id="s1-assume-breach-review"></a>

###  Assume-breach review

The exclusion that remains from the attacker model is an administrator or SYSTEM attacker ([D1a](#s1-conditions)). Lifting it would make [DPAPI (user scope) Spoofing](#s1-dpapi-user-scope), [DPAPI (user scope) Tampering](#s1-dpapi-user-scope), [DPAPI (user scope) Elevation of Privilege](#s1-dpapi-user-scope) and the flows' rows relevant. It would expose nothing more: every secret in this design is already within the account's reach.

## Stage 2: Chrome on Windows - encrypted passwords and encrypted cookie values

### Summary

The one change from Stage 1 is that cookie values are now encrypted. That changes the path, not the outcome: the attacker has the cookie values decrypted exactly as it has the passwords decrypted ([Chrome Spoofing](#s2-chrome)).

Every other row, condition and mitigation is like in Stage 1.

<a id="s2-scenario"></a>

### Scenario


![](Pasted%20image%2020261220192932.png)
[Like in Stage 1](#s1-scenario), except:

- **Chrome** calls DPAPI before writing a cookie value as well as a password, and after reading one.
- **Cookies DB (DPAPI).** The `Cookies` file holds DPAPI blobs, not cookie values in the clear.### Analysis

#### Actor: User

| Element | Threat | Analysis |
|---|---|---|
| User | Spoofing | **Relevant.** [Like in Stage 1](#s1-user). *Relies on:* [C1](#s2-conditions). |
| User | Repudiation | **Relevant.** [Like in Stage 1](#s1-user). *Relies on:* [C3](#s2-conditions), [D2](#s2-conditions). |

<a id="s2-chrome"></a>

#### Process: Chrome

| Element | Threat | Analysis |
|---|---|---|
| Chrome | Spoofing | **Relevant.** [Like in Stage 1](#s1-chrome), now for the cookie values as well: the attacker reads the cookie blobs from `Cookies` and passes them to `CryptUnprotectData` in the same way. *Relies on:* [C1](#s2-conditions), [C2](#s2-conditions). |
| Chrome | Tampering | **Relevant.** [Like in Stage 1](#s1-chrome). *Relies on:* [C4](#s2-conditions), [C5](#s2-conditions). |
| Chrome | Repudiation | **Relevant, as a consequence of [Chrome Tampering](#s2-chrome).** [Like in Stage 1](#s1-chrome). |
| Chrome | Information Disclosure | **Relevant.** [Like in Stage 1](#s1-chrome). *Relies on:* [C4](#s2-conditions). |
| Chrome | Denial of Service | **Relevant.** [Like in Stage 1](#s1-chrome). *Relies on:* [C1](#s2-conditions). |
| Chrome | Elevation of Privilege | **Relevant, as a consequence of [Chrome Tampering](#s2-chrome).** [Like in Stage 1](#s1-chrome). *Relies on:* [C1](#s2-conditions). |

#### Process: DPAPI (user scope)

| Element | Threat | Analysis |
|---|---|---|
| DPAPI (user scope) | Spoofing | **Not relevant.** [Like in Stage 1](#s1-dpapi-user-scope). *Relies on:* [C8](#s2-conditions), [D1b](#s2-conditions). |
| DPAPI (user scope) | Tampering | **Not relevant.** [Like in Stage 1](#s1-dpapi-user-scope). *Relies on:* [C7](#s2-conditions), [D1b](#s2-conditions). |
| DPAPI (user scope) | Repudiation | **Relevant.** [Like in Stage 1](#s1-dpapi-user-scope). *Relies on:* [C3](#s2-conditions). |
| DPAPI (user scope) | Information Disclosure | **Relevant, as a consequence of [Chrome Spoofing](#s2-chrome).** [Like in Stage 1](#s1-dpapi-user-scope), now for the cookie values as well. *Relies on:* [C2](#s2-conditions). |
| DPAPI (user scope) | Denial of Service | **Relevant.** [Like in Stage 1](#s1-dpapi-user-scope). The cookie values are lost along with the passwords. *Relies on:* [C7](#s2-conditions). |
| DPAPI (user scope) | Elevation of Privilege | **Not relevant.** [Like in Stage 1](#s1-dpapi-user-scope). *Relies on:* [D1a](#s2-conditions). |

#### Data store: Cookies DB (DPAPI)

| Element | Threat | Analysis |
|---|---|---|
| Cookies DB (DPAPI) | Tampering | **Relevant, as a consequence of [Chrome Spoofing](#s2-chrome).** Path: [Like Passwords (DPAPI) Tampering in Stage 1](#s1-passwords-dpapi). Impact: [Like Cookies DB (plaintext) Tampering in Stage 1](#s1-cookies-db-plaintext). *Relies on:* [C6](#s2-conditions). |
| Cookies DB (DPAPI) | Information Disclosure | **Relevant, as a consequence of [Chrome Spoofing](#s2-chrome).** Path: [Like Passwords (DPAPI) Information Disclosure in Stage 1](#s1-passwords-dpapi). Impact: [Like Cookies DB (plaintext) Information Disclosure in Stage 1](#s1-cookies-db-plaintext) ([D2](#s2-conditions)). *Relies on:* [C6](#s2-conditions), [D2](#s2-conditions). |
| Cookies DB (DPAPI) | Denial of Service | **Relevant.** [Like Cookies DB (plaintext) Denial of Service in Stage 1](#s1-cookies-db-plaintext). *Relies on:* [C6](#s2-conditions). |

#### Data store: Passwords (DPAPI)

| Element | Threat | Analysis |
|---|---|---|
| Passwords (DPAPI) | Tampering | **Relevant, as a consequence of [Chrome Spoofing](#s2-chrome).** [Like in Stage 1](#s1-passwords-dpapi). *Relies on:* [C6](#s2-conditions). |
| Passwords (DPAPI) | Information Disclosure | **Relevant, as a consequence of [Chrome Spoofing](#s2-chrome).** [Like in Stage 1](#s1-passwords-dpapi). *Relies on:* [C6](#s2-conditions). |
| Passwords (DPAPI) | Denial of Service | **Relevant.** [Like in Stage 1](#s1-passwords-dpapi). *Relies on:* [C6](#s2-conditions). |
#### Data flow: logs in

| Element | Threat | Analysis |
|---|---|---|
| logs in | Tampering | **Relevant.** [Like in Stage 1](#s1-logs-in). *Relies on:* [C1](#s2-conditions). |
| logs in | Information Disclosure | **Relevant.** [Like in Stage 1](#s1-logs-in). *Relies on:* [C1](#s2-conditions), [D1c](#s2-conditions). |
| logs in | Denial of Service | **Relevant.** [Like in Stage 1](#s1-logs-in). *Relies on:* [C1](#s2-conditions). |

#### Data flow: Access to Cookies

| Element | Threat | Analysis |
|---|---|---|
| Access to Cookies | Tampering | **Not relevant.** [Like in Stage 1](#s1-access-to-cookies). *Relies on:* [C8](#s2-conditions), [D1b](#s2-conditions). |
| Access to Cookies | Information Disclosure | **Not relevant.** [Like in Stage 1](#s1-access-to-cookies). *Relies on:* [C8](#s2-conditions), [D1b](#s2-conditions). |
| Access to Cookies | Denial of Service | **Not relevant.** [Like in Stage 1](#s1-access-to-cookies). *Relies on:* [C8](#s2-conditions), [D1b](#s2-conditions). |

#### Data flow: Access to Passwords

| Element | Threat | Analysis |
|---|---|---|
| Access to Passwords | Tampering | **Not relevant.** [Like in Stage 1](#s1-access-to-passwords). *Relies on:* [C8](#s2-conditions), [D1b](#s2-conditions). |
| Access to Passwords | Information Disclosure | **Not relevant.** [Like in Stage 1](#s1-access-to-passwords). *Relies on:* [C8](#s2-conditions), [D1b](#s2-conditions). |
| Access to Passwords | Denial of Service | **Not relevant.** [Like in Stage 1](#s1-access-to-passwords). *Relies on:* [C8](#s2-conditions), [D1b](#s2-conditions). |
#### Data Flow to DPAPI

| Element | Threat | Analysis |
|---|---|---|
| Data Flow | Tampering | **Not relevant.** [Like in Stage 1](#s1-data-flow). *Relies on:* [C8](#s2-conditions), [D1b](#s2-conditions). |
| Data Flow | Information Disclosure | **Not relevant.** [Like in Stage 1](#s1-data-flow). *Relies on:* [C8](#s2-conditions), [D1b](#s2-conditions). |
| Data Flow | Denial of Service | **Not relevant.** [Like in Stage 1](#s1-data-flow). *Relies on:* [C8](#s2-conditions), [D1b](#s2-conditions). |

#### Mitigations

- **M1.** [Like in Stage 1](#s1-notes-and-mitigations). 
- **M2.** [Like in Stage 1](#s1-notes-and-mitigations).
- **M3.** [Like in Stage 1](#s1-notes-and-mitigations).
- **M4.** [Like in Stage 1](#s1-notes-and-mitigations). 
- **M5.** [Like in Stage 1](#s1-notes-and-mitigations). 
- **M6.** [Like in Stage 1](#s1-notes-and-mitigations). 

**Recorded elsewhere.** [Like in Stage 1](#s1-notes-and-mitigations).
<a id="s2-conditions"></a>

#### Conditions

| Condition                                                                                                              |
| ---------------------------------------------------------------------------------------------------------------------- |
| **C1.** [Like in Stage 1](#s1-conditions).                                                                |
| **C2.** [Like in Stage 1](#s1-conditions), for the cookie values as well as the passwords.                |
| **C3.** [Like in Stage 1](#s1-conditions).                                                |
| **C4.** [Like in Stage 1](#s1-conditions).                                                |
| **C5.** [Like in Stage 1](#s1-conditions).                                                |
| **C6.** [Like in Stage 1](#s1-conditions).                                                                |
| **C7.** [Like in Stage 1](#s1-conditions).                                                |
| **C8.** [Like in Stage 1](#s1-conditions).                                                                |
| **D1.** [Like in Stage 1](#s1-conditions): (a) like in Stage 1; (b) like in Stage 1; (c) like in Stage 1. |
| **D2.** [Like in Stage 1](#s1-conditions).                                                                |

### Assume-breach review

[Like in Stage 1](#s1-assume-breach-review).

## Stage 3: Chrome on Windows - encrypted passwords and cookies, app-bound encryption

### Summary

The change from Stage 2: Chrome obtains protection through the Elevator Service, a SYSTEM service that checks the calling executable as well as the account, and DPAPI is used in SYSTEM scope. A program of the account can no longer have the stores decrypted for itself ([Chrome Spoofing](#s3-chrome) and [DPAPI (application scope) Information Disclosure](#s3-dpapi-application-scope) are mitigated).

The attacker's path moves to the browser: running code inside Chrome, or driving a Chrome it started itself ([Chrome Tampering](#s3-chrome)); from there the impact is like in Stage 1.

#### Scenario

![](Pasted%20image%2020261220193106.png)

[Like in Stage 2](#s2-scenario), except:

- **Zones.** Zone A, the user's session: [Like in Stage 1](#s1-scenario). Zone B holds the SYSTEM services.
- **Chrome** no longer calls DPAPI itself. It asks the Elevator Service, through the Component Object Model (COM) over local RPC, to protect and unprotect.
- **Elevator Service.** A Windows service running as SYSTEM. It performs the unprotect operation only for a caller whose account and executable it has verified ([C9](#s3-conditions)). In Chromium's implementation it protects one key, kept in the user's profile, which in turn encrypts the stored values; the analysis holds whether it protects a key or the values themselves.
- **DPAPI (application scope).** Called by the Elevator Service, through the `Key access` flow, in SYSTEM scope ([C10](#s3-conditions)), possibly with a user-scope layer as well ([C11](#s3-conditions)).
- **Audit.** Whether the Elevator Service records its callers is not established ([C14](#s3-conditions)).

#### Analysis

#### Actor: User

| Element | Threat | Analysis |
|---|---|---|
| User | Spoofing | **Relevant.** [Like in Stage 1](#s1-user). *Relies on:* [C1](#s3-conditions). |
| User | Repudiation | **Relevant.** [Like in Stage 1](#s1-user). *Relies on:* [C3](#s3-conditions), [D2](#s3-conditions). |

<a id="s3-chrome"></a>

#### Process: Chrome

| Element | Threat | Analysis |
|---|---|---|
| Chrome | Spoofing | **Not relevant.** The Elevator Service checks the calling executable as well as the account ([C9](#s3-conditions)), and DPAPI in SYSTEM scope does not unprotect for the account ([C10](#s3-conditions)). A program other than Chrome fails the check. A genuine copy of `chrome.exe` run from another folder fails it if the check is by path, but not if it is by code signature alone; which it is, is not verified here ([C9](#s3-conditions)). Placing a program at Chrome's own path needs write access to Chrome's installation folder, which the account lacks when Chrome is installed system-wide ([C5](#s3-conditions)). Making the real Chrome do the work instead is [Chrome Tampering](#s3-chrome). *Relies on:* [C5](#s3-conditions), [C9](#s3-conditions), [C10](#s3-conditions), [D1a](#s3-conditions). |
| Chrome | Tampering | **Relevant.** [Like in Stage 1](#s1-chrome), and it is now the attacker's main path to the stores. Code injected into the real `chrome.exe` ([C4](#s3-conditions)) runs under Chrome's executable identity, so the Elevator Service performs the unprotect operation for it; or it simply reads values Chrome has already decrypted. A second path needs no injection: the attacker starts the real `chrome.exe` on the user's profile with a remote debugging switch and asks it for the cookies through the DevTools protocol. Whether the Chrome version in use still allows that on the user's default profile is not verified here ([C13](#s3-conditions)). With a per-user installation, replacing Chrome's files remains open ([C5](#s3-conditions)). Impact: the same cookies and passwords as before, obtained by acting on the browser rather than on its files. *Relies on:* [C4](#s3-conditions), [C5](#s3-conditions), [C13](#s3-conditions). |
| Chrome | Repudiation | **Relevant, as a consequence of [Chrome Tampering](#s3-chrome).** [Like in Stage 1](#s1-chrome). |
| Chrome | Information Disclosure | **Relevant.** [Like in Stage 1](#s1-chrome). *Relies on:* [C4](#s3-conditions). |
| Chrome | Denial of Service | **Relevant.** [Like in Stage 1](#s1-chrome). *Relies on:* [C1](#s3-conditions). |
| Chrome | Elevation of Privilege | **Relevant, as a consequence of [Chrome Tampering](#s3-chrome).** [Like in Stage 1](#s1-chrome), with one addition: the executable identity the Elevator Service checks is now a credential ([C9](#s3-conditions)), and injected code acquires it. Unlike in Stage 1, Chrome's credentials are no longer reachable without acting on Chrome ([Chrome Spoofing](#s3-chrome)). *Relies on:* [C1](#s3-conditions), [C9](#s3-conditions). |

<a id="s3-elevator-service"></a>

#### Process: Elevator Service

| Element | Threat | Analysis |
|---|---|---|
| Elevator Service | Spoofing | **Relevant.** Chrome reaches the service through COM activation. If a registration in the account's own registry hive could redirect that activation to a server of the attacker's ([C12](#s3-conditions)), the fake service would see whatever Chrome sends it and could answer with values of its choosing. What that yields depends on the exchange, which is not verified here. Impact, if C12 does not hold: at the least, Chrome's stored values become unreadable to Chrome; at worst, values protected after the redirection are readable by the attacker. *Relies on:* [C12](#s3-conditions). |
| Elevator Service | Tampering | **Not relevant.** The service runs as SYSTEM, and its executable is part of the system-wide installation. The account can neither open the process for writing nor replace the file ([D1d](#s3-conditions), [C5](#s3-conditions)). Requests the account sends it are considered on [Elevator Service Elevation of Privilege](#s3-elevator-service). *Relies on:* [C5](#s3-conditions), [D1d](#s3-conditions). |
| Elevator Service | Repudiation | **Relevant.** [Like DPAPI (user scope) Repudiation in Stage 1](#s1-dpapi-user-scope), for the calls to the Elevator Service. *Relies on:* [C14](#s3-conditions). |
| Elevator Service | Information Disclosure | **Relevant, as a consequence of [Chrome Tampering](#s3-chrome).** The service returns the plaintext to any caller that passes its checks, and code injected into Chrome, or a Chrome the attacker started, passes them ([C9](#s3-conditions)). This is the point where the stored values lose their protection. *Relies on:* [C9](#s3-conditions). |
| Elevator Service | Denial of Service | **Not relevant.** The account cannot stop, disable or reconfigure a SYSTEM service ([D1d](#s3-conditions)). Making the stored values unusable is a matter of the user's own files, on [Cookies DB (DPAPI) Denial of Service](#s3-cookies-db-dpapi) and [Passwords (DPAPI) Denial of Service](#s3-passwords-dpapi). *Relies on:* [D1d](#s3-conditions). |
| Elevator Service | Elevation of Privilege | **Relevant.** The service runs as SYSTEM and accepts requests from programs of the account. A flaw in how it handles them would give the attacker SYSTEM rights, which the attacker model otherwise excludes ([D1a](#s3-conditions)). No such flaw is asserted here. The claim that there is none cannot be checked, so this row is recorded as residual risk. Impact, if a flaw exists: the attacker leaves the account and controls the machine. *Relies on:* [D1a](#s3-conditions). |

<a id="s3-dpapi-application-scope"></a>

#### Process: DPAPI (application scope)

| Element | Threat | Analysis |
|---|---|---|
| DPAPI (application scope) | Spoofing | **Not relevant.** Its only caller is the Elevator Service. Answering in DPAPI's place would mean running code inside that SYSTEM service or inside the Local Security Authority ([D1b](#s3-conditions), [D1d](#s3-conditions)). *Relies on:* [D1b](#s3-conditions), [D1d](#s3-conditions). |
| DPAPI (application scope) | Tampering | **Not relevant.** DPAPI's logic and SYSTEM's master keys belong to SYSTEM; the account can write to neither ([D1b](#s3-conditions)). *Relies on:* [D1b](#s3-conditions). |
| DPAPI (application scope) | Repudiation | **Not relevant.** The account cannot have DPAPI unprotect in SYSTEM scope ([C10](#s3-conditions)). Every request reaches it through the Elevator Service, and accountability for those requests is [Elevator Service Repudiation](#s3-elevator-service). *Relies on:* [C10](#s3-conditions). |
| DPAPI (application scope) | Information Disclosure | **Not relevant.** DPAPI in SYSTEM scope unprotects only for SYSTEM ([C10](#s3-conditions)); a call made by the account fails. The plaintext leaves zone B only through [Elevator Service Information Disclosure](#s3-elevator-service). *Relies on:* [C10](#s3-conditions), [D1a](#s3-conditions). |
| DPAPI (application scope) | Denial of Service | **Not relevant.** SYSTEM's master keys are outside the account's reach ([D1b](#s3-conditions)). If the protection also has a user-scope layer ([C11](#s3-conditions)), the account can break that layer: [Like DPAPI (user scope) Denial of Service in Stage 1](#s1-dpapi-user-scope). *Relies on:* [C11](#s3-conditions), [D1b](#s3-conditions). |
| DPAPI (application scope) | Elevation of Privilege | **Not relevant.** [Like DPAPI (user scope) Elevation of Privilege in Stage 1](#s1-dpapi-user-scope). *Relies on:* [D1a](#s3-conditions). |

<a id="s3-cookies-db-dpapi"></a>

#### Data store: Cookies DB (DPAPI)

| Element | Threat | Analysis |
|---|---|---|
| Cookies DB (DPAPI) | Tampering | **Relevant, as a consequence of [Chrome Tampering](#s3-chrome).** Writing a valid value needs the plaintext key, or a protect operation, which the attacker obtains only through Chrome ([Elevator Service Information Disclosure](#s3-elevator-service)). Without it, the attacker can only delete values, which is [Cookies DB (DPAPI) Denial of Service](#s3-cookies-db-dpapi). Once it has it: [Like Passwords (DPAPI) Tampering in Stage 1](#s1-passwords-dpapi). *Relies on:* [C6](#s3-conditions). |
| Cookies DB (DPAPI) | Information Disclosure | **Relevant, as a consequence of [Chrome Tampering](#s3-chrome).** The attacker still copies the file ([C6](#s3-conditions)), but decrypting the values needs the Elevator Service, which serves only Chrome ([Chrome Spoofing](#s3-chrome)). The path is therefore [Chrome Tampering](#s3-chrome). Impact, once there: [Like Cookies DB (plaintext) Information Disclosure in Stage 1](#s1-cookies-db-plaintext) ([D2](#s3-conditions)). *Relies on:* [C6](#s3-conditions), [D2](#s3-conditions). |
| Cookies DB (DPAPI) | Denial of Service | **Relevant.** [Like Cookies DB (plaintext) Denial of Service in Stage 1](#s1-cookies-db-plaintext). *Relies on:* [C6](#s3-conditions). |

<a id="s3-passwords-dpapi"></a>

#### Data store: Passwords (DPAPI)

| Element | Threat | Analysis |
|---|---|---|
| Passwords (DPAPI) | Tampering | **Relevant, as a consequence of [Chrome Tampering](#s3-chrome).** As for [Cookies DB (DPAPI) Tampering](#s3-cookies-db-dpapi). *Relies on:* [C6](#s3-conditions). |
| Passwords (DPAPI) | Information Disclosure | **Relevant, as a consequence of [Chrome Tampering](#s3-chrome).** As for [Cookies DB (DPAPI) Information Disclosure](#s3-cookies-db-dpapi), for the saved passwords. *Relies on:* [C6](#s3-conditions). |
| Passwords (DPAPI) | Denial of Service | **Relevant.** [Like in Stage 1](#s1-passwords-dpapi). *Relies on:* [C6](#s3-conditions). |

#### Data flow: logs in

| Element | Threat | Analysis |
|---|---|---|
| logs in | Tampering | **Relevant.** [Like in Stage 1](#s1-logs-in). *Relies on:* [C1](#s3-conditions). |
| logs in | Information Disclosure | **Relevant.** [Like in Stage 1](#s1-logs-in). *Relies on:* [C1](#s3-conditions), [D1c](#s3-conditions). |
| logs in | Denial of Service | **Relevant.** [Like in Stage 1](#s1-logs-in). *Relies on:* [C1](#s3-conditions). |

#### Data flow: Access to Cookies

| Element | Threat | Analysis |
|---|---|---|
| Access to Cookies | Tampering | **Not relevant.** [Like in Stage 1](#s1-access-to-cookies). *Relies on:* [C8](#s3-conditions), [D1b](#s3-conditions). |
| Access to Cookies | Information Disclosure | **Not relevant.** [Like in Stage 1](#s1-access-to-cookies). *Relies on:* [C8](#s3-conditions), [D1b](#s3-conditions). |
| Access to Cookies | Denial of Service | **Not relevant.** [Like in Stage 1](#s1-access-to-cookies). *Relies on:* [C8](#s3-conditions), [D1b](#s3-conditions). |

#### Data flow: Access to Passwords

| Element | Threat | Analysis |
|---|---|---|
| Access to Passwords | Tampering | **Not relevant.** [Like in Stage 1](#s1-access-to-passwords). *Relies on:* [C8](#s3-conditions), [D1b](#s3-conditions). |
| Access to Passwords | Information Disclosure | **Not relevant.** [Like in Stage 1](#s1-access-to-passwords). *Relies on:* [C8](#s3-conditions), [D1b](#s3-conditions). |
| Access to Passwords | Denial of Service | **Not relevant.** [Like in Stage 1](#s1-access-to-passwords). *Relies on:* [C8](#s3-conditions), [D1b](#s3-conditions). |

#### Data Flow to DPAPI

| Element | Threat | Analysis |
|---|---|---|
| Data Flow | Tampering | **Not relevant.** [Like in Stage 1](#s1-data-flow). *Relies on:* [C8](#s3-conditions), [D1b](#s3-conditions). |
| Data Flow | Information Disclosure | **Not relevant.** [Like in Stage 1](#s1-data-flow). *Relies on:* [C8](#s3-conditions), [D1b](#s3-conditions). |
| Data Flow | Denial of Service | **Not relevant.** [Like in Stage 1](#s1-data-flow). *Relies on:* [C8](#s3-conditions), [D1b](#s3-conditions). |

<a id="s3-key-access"></a>

#### Data flow: Key access

| Element | Threat | Analysis |
|---|---|---|
| Key access | Tampering | **Not relevant.** The call runs inside the Elevator Service's process and continues to the Local Security Authority over local RPC. Both ends run as SYSTEM: the account can neither open the service's process nor read or change the local RPC traffic ([D1b](#s3-conditions), [D1d](#s3-conditions)). *Relies on:* [D1b](#s3-conditions), [D1d](#s3-conditions). |
| Key access | Information Disclosure | **Not relevant.** For the reasons given in [Key access Tampering](#s3-key-access). The plaintext leaves zone B only through [Elevator Service Information Disclosure](#s3-elevator-service). *Relies on:* [D1b](#s3-conditions), [D1d](#s3-conditions). |
| Key access | Denial of Service | **Not relevant.** For the reasons given in [Key access Tampering](#s3-key-access). Stopping the service is [Elevator Service Denial of Service](#s3-elevator-service). *Relies on:* [D1b](#s3-conditions), [D1d](#s3-conditions). |

#### Mitigations

- **M1.** [Like in Stage 1](#s1-notes-and-mitigations). 
- **M2.** [Like in Stage 1](#s1-notes-and-mitigations).
- **M3.** [Like in Stage 1](#s1-notes-and-mitigations). 
- **M4.** [Like in Stage 1](#s1-notes-and-mitigations). 
- **M5.** [Like in Stage 1](#s1-notes-and-mitigations). 
- **M6.** [Like in Stage 1](#s1-notes-and-mitigations). It now also keeps a program out of Chrome's path ([C5](#s3-conditions)). *Addresses:* [Chrome Tampering](#s3-chrome), [Chrome Spoofing](#s3-chrome).
- **M7.** Keep Chrome up to date, so that a remote debugging switch is refused on the user's default profile where the version supports that ([C13](#s3-conditions)). *Addresses:* [Chrome Tampering](#s3-chrome).
- **M8.** Detect code injected into `chrome.exe`, and Chrome started with remote debugging switches: endpoint detection rules. Detective only. *Addresses:* [Chrome Tampering](#s3-chrome), [Elevator Service Information Disclosure](#s3-elevator-service).
- **M9.** Have the Elevator Service log each caller it serves, with its process and executable, where the account cannot erase it. *Addresses:* [Elevator Service Repudiation](#s3-elevator-service).

**Recorded elsewhere.** [Like in Stage 1](#s1-notes-and-mitigations).
<a id="s3-conditions"></a>

#### Conditions

| Condition                                                                                                                                                                                                                                                                                              | Threat/element pairs relying on it, and other analyses that depend on it                                                                                                                                                                                                                                                                                                                                                               |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **C1.** [Like in Stage 1](#s1-conditions).                                                                                                                                                                                                                                                |                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| **C3.** [Like in Stage 1](#s1-conditions).                                                                                                                                                                                                                                |                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| **C5.** [Like in Stage 1](#s1-conditions). The Elevator Service is part of the same installation.                                                                                                                                                                         |                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| **C6.** [Like in Stage 1](#s1-conditions).                                                                                                                                                                                                                                                |                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| **C8.** [Like in Stage 1](#s1-conditions).                                                                                                                                                                                                                                                |                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| **C9.** The Elevator Service performs the unprotect operation only for a caller whose account and executable it has verified (given in the case description). How it identifies the executable - the path of the calling process's image, a code signature, or both - is not verified. | [Chrome Spoofing](#s3-chrome), [Chrome Elevation of Privilege](#s3-chrome), [Elevator Service Information Disclosure](#s3-elevator-service).                                                                                                                                                                                                                                                  |
| **C10.** The Elevator Service protects with DPAPI as SYSTEM, without the machine-wide flag (`CRYPTPROTECT_LOCAL_MACHINE`), so only code running as SYSTEM can unprotect.                                                                                                               | [Chrome Spoofing](#s3-chrome), [DPAPI (application scope) Repudiation](#s3-dpapi-application-scope), [DPAPI (application scope) Information Disclosure](#s3-dpapi-application-scope).                                                                                                                                                                                       |
| **C11.** Whether the protection also includes a user-scope DPAPI layer.                                                                                                                                                                                                                | [DPAPI (application scope) Denial of Service](#s3-dpapi-application-scope).                                                                                                                                                                                                                                                                                                                                     |
| **C12.** A registration in the account's own registry hive cannot redirect Chrome's COM activation of the Elevator Service to another server.                                                                                                                                          | [Elevator Service Spoofing](#s3-elevator-service).                                                                                                                                                                                                                                                                                                                                                                      |
| **C13.** The Chrome version in use refuses remote debugging switches on the user's default profile.                                                                                                                                                                                    | [Chrome Tampering](#s3-chrome).                                                                                                                                                                                                                                                                                                                                                                                           |
| **C14.** Whether the Elevator Service records its callers, and where.                                                                                                                                                                                                                  | [Elevator Service Repudiation](#s3-elevator-service).                                                                                                                                                                                                                                                                                                                                                                   |
| **D1.** Host and platform analysis: (a) like in Stage 1; (b) like in Stage 1; (c) like in Stage 1; (d) the account cannot stop, reconfigure, open for writing or replace a SYSTEM service or its files.                                                                                                | (d): [Elevator Service Tampering](#s3-elevator-service), [Elevator Service Denial of Service](#s3-elevator-service), [DPAPI (application scope) Spoofing](#s3-dpapi-application-scope), [Key access Tampering](#s3-key-access), [Key access Information Disclosure](#s3-key-access), [Key access Denial of Service](#s3-key-access). |
| **D2.** [Like in Stage 1](#s1-conditions).                                                                                                                                                                                                                                                |                                                                                                                                                                                                                                                                                                                                                                                                                                        |

### Assume-breach review

Zone B's identity is SYSTEM. The attacker model excludes code running as administrator or SYSTEM ([D1a](#s3-conditions)), and several "not relevant" rows rely on that exclusion. This review lifts it: the attacker can run code as administrator, and so as SYSTEM. Rows whose verdict does not change are not repeated.

####  Analysis (assume-breach)

| Element | Threat | Analysis |
|---|---|---|
| Chrome | Spoofing | **Relevant.** An administrator can write into Chrome's installation folder and put its own program at Chrome's path, or simply act as SYSTEM, as in the DPAPI row below. *Original case relied on:* [C5](#s3-conditions-assume-breach), [D1a](#s3-conditions-assume-breach). |
| Elevator Service | Tampering | **Relevant.** An administrator can replace the service's executable or run code inside the service. *Original case relied on:* [D1d](#s3-conditions-assume-breach). |
| Elevator Service | Denial of Service | **Relevant.** An administrator can stop or disable the service; Chrome can then no longer read its stored values. *Original case relied on:* [D1d](#s3-conditions-assume-breach). |
| DPAPI (application scope) | Spoofing | **Relevant.** Code running as SYSTEM can run inside the Elevator Service and answer in DPAPI's place. *Original case relied on:* [D1b](#s3-conditions-assume-breach), [D1d](#s3-conditions-assume-breach). |
| DPAPI (application scope) | Tampering | **Relevant.** An administrator can open the Local Security Authority unless it runs as a protected process, which this analysis has not checked. *Original case relied on:* [D1b](#s3-conditions-assume-breach). |
| DPAPI (application scope) | Repudiation | **Relevant.** Code running as SYSTEM calls DPAPI directly, bypassing the Elevator Service and whatever it records. *Original case relied on:* [C10](#s3-conditions-assume-breach). |
| DPAPI (application scope) | Information Disclosure | **Relevant.** Code running as SYSTEM unprotects the stored values, or the key, directly: no check of the executable is involved, and nothing in Chrome is touched. This is the one-step path to every cookie and password. *Original case relied on:* [C10](#s3-conditions-assume-breach), [D1a](#s3-conditions-assume-breach). |
| DPAPI (application scope) | Denial of Service | **Relevant.** An administrator can delete SYSTEM's master key files, making the stored values unrecoverable. *Original case relied on:* [D1b](#s3-conditions-assume-breach). |
| Data Flow | Tampering, Information Disclosure, Denial of Service | **Relevant.** An administrator can load a kernel driver or open both processes, and read or change the exchange between Chrome and the service. *Original case relied on:* [D1b](#s3-conditions-assume-breach). |
| Key access | Tampering, Information Disclosure, Denial of Service | **Relevant.** Code running as SYSTEM can open the Elevator Service's process and read or change its exchange with DPAPI. *Original case relied on:* [D1b](#s3-conditions-assume-breach), [D1d](#s3-conditions-assume-breach). |

<a id="s3-conditions-assume-breach"></a>

#### Conditions (assume-breach)

| Condition | Status with an administrator or SYSTEM attacker |
|---|---|
| **C1, C3, C4, C6, C8** | Still hold; they concern the user's zone, where the attacker already was. |
| **C5** | No longer holds: an administrator can write to `Program Files`. |
| **C9** | Holds only in part: the check still runs, but an administrator can bypass the service entirely. |
| **C10** | No longer protects: it keeps the account out, not SYSTEM. |
| **C11** | Unchanged; it no longer matters, as SYSTEM can undo both layers. |
| **C12, C13, C14** | Unchanged; they matter only to an attacker without administrator rights. |
| **D1a** | No longer holds, by assumption. |
| **D1b, D1d** | No longer hold. |
| **D1c** | Still holds against input hooks on the user's desktop; it no longer matters. |
| **D2** | Still holds; it concerns the sites. |

#### Key insight
The new design protects the stores only against an attacker that stays at the account's privilege and stays outside Chrome. An administrator recovers every cookie and password in one step, as SYSTEM, without touching Chrome. The design moves the decisive line from "can run code as the user" to "can run code as an administrator, or inside Chrome".

| Mitigation | Effect |
|---|---|
| Do not give the everyday account administrator rights | Keeps [D1a](#s3-conditions) true, so the review's attacker stays out of scope. |
| Run the Local Security Authority as a protected process (LSA protection) | Hinders an administrator from opening it; it does not stop SYSTEM code from calling DPAPI. |
| Application control and endpoint detection, as in M1 and M2 | Keeps the attacker's code from running, or reports it, at either privilege. |

### Residual risks

- **[Elevator Service Elevation of Privilege](#s3-elevator-service).** The service is SYSTEM code that accepts requests from the account. Whether it handles them without a flaw cannot be stated as a checkable condition, so the row stays relevant and the risk is carried here. If such a flaw exists, the exclusion of a SYSTEM attacker no longer holds, and the assume-breach review applies.
