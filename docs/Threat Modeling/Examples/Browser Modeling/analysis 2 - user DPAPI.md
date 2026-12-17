# Chrome on Windows - User-scoped DPAPI

- [Threat Dragon model](Browser%20-%20Threat%20Dragon/02-dpapi-user-bound.json)  
- [Threat Dragon model with threats](Browser%20-%20Threat%20Dragon/02-dpapi-user-bound-analysed.json)  
- [Threat Dragon with threats (HTML Report)](Browser%20-%20Threat%20Dragon/02-dpapi-user-bound-report.html)
## Summary

Of the 37 applicable threats, 33 are relevant and 4 are not. The encryption in this design is real and it does real work: the cookie file on its own is now ciphertext, so the one-step theft that defined stage 1 no longer works, and because the values are protected with authenticated encryption an attacker without the key cannot alter them undetectably either. What has not changed is who may obtain the key. The master key is wrapped by DPAPI in user scope, and that call succeeds for any process running as the user, so the attacker reads `Local State`, asks the operating system to unwrap the key, and decrypts the file: three steps instead of one, every one of them available to a program with no privileges at all. Four threats are independent of storage altogether and are unchanged from stage 1: reading the browser's memory, injecting code into it, capturing keystrokes, and acting as the user at the keyboard. The judgements rest on host and platform security (D1) and on the network and remote-site analyses (D2, D3).

Four conditions that earlier editions left open were checked on 2026-12-16. C4 is the one that mattered most here, because entropy known only to the browser would have been the one change inside this design that made the key harder to obtain - and it is not used. Chromium's own reason is worth putting to a class: there would be nowhere safe to keep such a secret, which is the same argument this stage illustrates, one level down. C7 holds (the account owns its root certificate store) and C8 holds in the direction that hurts (the unwrap is recorded nowhere the user can read). C6 depends on the installation: on the machine checked Chrome sat in `Program Files`, out of reach. The residual risk is recorded at the end, and it is the lesson of the stage: a key that the operating system will hand to anyone running as the user is not, against this attacker, a key at all.

## Scope and attacker model

The diagram, with the one trust boundary drawn:

```text
TRUST ZONE - the user's Windows session
  one OS account, one integrity level, no separation between its processes
  holds:  (User)  [Chrome]  [DPAPI (user scope)]
          ==Local State==   ==Cookies DB==
  and also, drawn in the model but not an element here: the attacker
          (see "Attacker model" below)

OUTSIDE THE ZONE
  (Web site)

FLOWS IN SCOPE                                               crosses the
                                                             boundary?
  (User)     --browses--------------> [Chrome]                  no
  [Chrome]   --unprotect as user----> [DPAPI (user scope)]      no
  [Chrome]   --reads wrapped key----> ==Local State==           no
  [Chrome]   --read / write values--> ==Cookies DB==            no
  [Chrome]   --HTTPS + cookie-------> (Web site)                YES

FLOWS NOT IN SCOPE - the attacker's own, analysed as attack paths
  attacker   --reads wrapped key----> ==Local State==
  attacker   --same call, succeeds--> [DPAPI (user scope)]
  attacker   --decrypts values------> ==Cookies DB==

Key:  (external entity)   [process]   ==data store==

Note where DPAPI sits: inside the zone. That is the whole of the matter.
```

STRIDE-per-element mapping applied to the elements in scope:

| Element type | Elements in scope | Threats |
|---|---|---|
| External entity | User, Web site | S, R |
| Process | Chrome, DPAPI (user scope) | S, T, R, I, D, E |
| Data store | Local State, Cookies DB | T, I, D |
| Data flow | browses, unprotect as user, reads wrapped key, read / write values, HTTPS + cookie | T, I, D |

Neither store holds audit or log records, so neither takes an R row.

**Analysed elsewhere.** The network path to the remote site is the boundary analysis D2, and the site's own accountability is D3; this report uses their results rather than repeating them. Local privilege escalation and the enforcement of file permissions against other Windows accounts are the host and platform analysis D1.

**Attacker model.** The attacker is `Infostealer malware`: an ordinary program the user was tricked into running, executing under the logged-in user's own account, at the same integrity level as the browser, with no special privileges. It has the user's file permissions, may call Win32 APIs as the user, may open other processes of the account, and can send data off the machine. Its goal is the cookies and the saved passwords.

The model draws this attacker as an element. It is **not** an element in scope here: a data-flow diagram models the system, and the adversary belongs to the attacker model. Its three flows - reading `Local State`, making the same DPAPI call the browser makes, and decrypting the cookie file - are therefore not rows in the table. They appear as the attack paths in the relevant rows of the elements whose weakness lets them succeed, chiefly [DPAPI (user scope) Spoofing](#DPAPI%20%28user%20scope%29).

Explicitly out of scope: an attacker who is already administrator or SYSTEM; physical access or the disk taken offline; attacks on the remote site's servers.

**Owner of that exclusion (4.5).** Keeping the administrator and SYSTEM attacker out of scope depends on D1a. One relevant row bears on it from inside: keystroke capture on `browses` would take an administrator password typed into an ordinary window, though not one typed into a Windows elevation prompt, which is a platform property recorded in D1a. No other relevant row in this table yields administrator or SYSTEM rights. The assume-breach review at the end removes the exclusion and says what changes - which, in this design, is remarkably little.

## Case 2: User-scoped DPAPI

### Scenario

- **Zone.** One Windows session, one OS account. The browser, the key-protection service and the attacker's program all run as that account at the same integrity level (C1). The trust boundary drawn around the session contains DPAPI as well, which is the point of the diagram.
- **Chrome.** `chrome.exe`, running as the user. It holds the master key in memory while it runs and does all encryption and decryption itself.
- **Cookies DB.** The `Cookies` SQLite file. Values are stored as AES-GCM ciphertext under the master key (C2). The algorithm is authenticated encryption: a modified ciphertext fails to decrypt rather than decrypting to something else (C10).
- **Local State.** A JSON file in the profile holding the master key in wrapped form - that is, encrypted by DPAPI in user scope (C3).
- **DPAPI (user scope).** The Windows key-protection service, reached through `CryptUnprotectData`. It decrypts for the account. Nothing in the call conveys which executable is asking, and the browser passes no additional entropy that would tie the wrapped key to itself (C4).
- **Channels.** `browses` is the user at the keyboard. `HTTPS + cookie` is a TLS connection with certificate validation (C5). The three local flows are ordinary file access and an in-process Win32 call.
- **Credentials and keys.** One master key protects every cookie value. It is bound to the Windows account - not to the browser, not to a password the user types, not to hardware.
- **Audit.** None. No element keeps a record of which process did what that the account itself cannot edit (C9).
- **Limits and supervision.** None. Nothing rate-limits unwrap requests, notices an unusual caller, or records that the key was handed out.

### What changed since stage 1

Stage 1 kept the cookie values in the clear, so reading one file was the whole attack. This design encrypts them and has to keep a key somewhere, which is what the new `Local State` element is for. Three changes and one non-change are worth holding on to before reading the table.

- **Reading the store is no longer enough.** [Cookies DB Information Disclosure](#Cookies%20DB) held the entire attack in stage 1; here the same read returns ciphertext, and the attacker needs the key as well.
- **The key became a modelled asset.** `Local State` and the `reads wrapped key` flow exist only because there is now a key to protect, and they bring threats of their own - most of them about substituting the key rather than reading it.
- **One flow stopped carrying anything useful.** [read / write values Information Disclosure](#read%20/%20write%20values) is the one row the encryption closes outright: in stage 1 the same flow carried plaintext.
- **No boundary was added.** Every element still sits in one zone under one account, and the unwrap still succeeds for any program running as the user. This is the thing to watch for as the table is read: the design has made the attack longer without making it impossible.

### Analysis

One heading per element, so that every link in this report lands on the element whose row it names.

#### User

| Threat | Analysis |
|---|---|
| Spoofing | **Relevant.** Nothing authenticates the person at the keyboard to the browser. A program in the zone can send synthetic input or drive the browser's interface, and the browser cannot distinguish it from the user (C1). The attacker acts inside sessions that are already authenticated, which needs neither the key nor the file. Changing how the cookies are stored does not touch this row at all. *Relies on:* [C1](#Conditions). |
| Repudiation | **Relevant.** No element records which process performed an action in a way the account cannot edit (C9), so an action taken by the attacker cannot afterwards be told from one the user took. The user can deny it, and nothing in the design contradicts them. *Relies on:* [C1](#Conditions), [C9](#Conditions). |

#### Web site

| Threat | Analysis |
|---|---|
| Spoofing | **Relevant.** A program in the zone can add a certificate to the current user's root store and route the browser through a proxy it controls, after which the browser trusts a certificate the attacker holds; that the store is writable without elevation was confirmed on the analysis machine (C7). It then reads and alters traffic to any site, taking live session cookies without touching the stored ones, so the row stands on its own rather than falling back to the network analysis (D2a). *Relies on:* [C5](#Conditions), [C7](#Conditions), [D2a](#Conditions). |
| Repudiation | **Relevant, as a consequence of [Cookies DB Information Disclosure](#Cookies%20DB).** Once the attacker holds decrypted cookies, requests it makes from another machine carry the user's identity and the site records them as the user's own (D2b). The site cannot distinguish them, so the user can deny what is attributed to them. Whether the site can detect the replay at all is D3. *Relies on:* [D2b](#Conditions), [D3](#Conditions). |

#### Chrome

| Threat | Analysis |
|---|---|
| Spoofing | **Relevant.** Whether the browser's binary can be replaced depends on how it was installed (C6): on the analysis machine Chrome sat in `Program Files`, out of this account's reach, while a per-user installation would be writable. Registering as the default browser is open either way. Note what this does **not** require: the attacker that replaces or impersonates the browser never needs to defeat the encryption, because the user hands it the plaintext. *Relies on:* [C1](#Conditions), [C6](#Conditions). |
| Tampering | **Relevant.** Processes of one account may open one another with full rights (C1), so a program in the zone can load a library into the running browser or patch its code. The browser is the one process that holds the unwrapped master key in memory, so code inside it obtains both the key and the decrypted values, and every protection in this design stops holding at once. *Relies on:* [C1](#Conditions). |
| Repudiation | **Relevant.** The browser writes no tamper-evident record of which process asked it to act, and its history and preference files are writable throughout the zone (C9). For the effect on the user's own accountability see [User Repudiation](#User). *Relies on:* [C1](#Conditions), [C9](#Conditions). |
| Information Disclosure | **Relevant.** While the browser runs, the unwrapped master key and the decrypted cookie values are in its memory, and a program in the zone may read the memory of another process under the same account (C1). This is the shortest route to the asset that does not involve DPAPI at all, and no storage design closes it. *Relies on:* [C1](#Conditions). |
| Denial of Service | **Relevant.** Any process in the zone can terminate the browser or damage its profile (C1). The user loses the browser; the asset's confidentiality is untouched. Of little interest to this attacker. *Relies on:* [C1](#Conditions). |
| Elevation of Privilege | **Not relevant.** Taking over the browser still yields nothing the attacker lacks. Both run under the same account at the same integrity level (C1), and - this is the row this design failed to change - the browser holds no key the attacker cannot obtain for itself, because the unwrap call succeeds for any caller in the zone (C4). Section 3.9 is satisfied in both senses: OS privileges and application credentials alike. *Relies on:* [C1](#Conditions), [C4](#Conditions), [D1a](#Conditions). |

#### DPAPI (user scope)

| Threat | Analysis |
|---|---|
| Spoofing | **Relevant.** `CryptUnprotectData` in user scope decrypts for any process running as the user; nothing in the call conveys which executable is asking, and the browser passes no entropy that would tie the wrapped key to itself (C4). The attacker reads the wrapped key from `Local State`, makes the identical call the browser makes, receives the master key, and decrypts the cookie file offline. It never has to impersonate anything, because the service never asks who is calling. This is the one weakness that makes the rest of the design ineffective against this attacker. *Relies on:* [C1](#Conditions), [C3](#Conditions), [C4](#Conditions). |
| Tampering | **Relevant, as a consequence of [Chrome Tampering](#Chrome).** Part of the call runs inside the calling process, so an attacker with code in the browser can hook it and return a key of its own choosing. The browser would then encrypt new cookie values under a key the attacker holds. |
| Repudiation | **Relevant.** No part of this design records which process asked for the key (C9), so the moment the attacker obtains it passes without a trace the user could inspect. Neither does the platform: an explicit unprotect call on the analysis machine was logged nowhere the user can read (C8). The design therefore fails silently: the user's first evidence is activity at the remote site. *Relies on:* [C8](#Conditions), [C9](#Conditions). |
| Information Disclosure | **Relevant, as a consequence of [DPAPI (user scope) Spoofing](#DPAPI%20%28user%20scope%29).** The service returns the unwrapped master key to the caller. Since the caller need not be the browser, the key reaches the attacker by the ordinary, documented route rather than by any attack on the cryptography. What the key then opens is recorded at [Cookies DB Information Disclosure](#Cookies%20DB). |
| Denial of Service | **Relevant.** The account's DPAPI master key files live in the user's own profile and are writable in the zone (C1). Destroying them makes the wrapped key in `Local State` permanently unwrappable, and with it every stored cookie value. The impact is worse than in stage 1: there, destroying the keys cost the saved passwords; here it costs the cookie store too, because the store now depends on the key. *Relies on:* [C1](#Conditions), [C3](#Conditions). |
| Elevation of Privilege | **Not relevant.** The service decrypts only what this account's key protects, and the attacker already holds the account (C1, C4). Calling it confers no privilege the caller lacked. The row would read differently only if the service ran at a privilege this account does not have and held a key the caller could not otherwise obtain. *Relies on:* [C1](#Conditions), [C4](#Conditions), [D1a](#Conditions). |

#### Local State

| Threat | Analysis |
|---|---|
| Tampering | **Relevant.** The file is writable by every process in the zone (C1) and nothing checks its integrity when the browser reads it. An attacker can replace the wrapped key with one it holds. The browser then encrypts new values under the attacker's key, which it can read at leisure, and existing values stop decrypting - a loud failure, but the new ones are silently exposed. *Relies on:* [C1](#Conditions), [C3](#Conditions). |
| Information Disclosure | **Relevant, as a consequence of [DPAPI (user scope) Spoofing](#DPAPI%20%28user%20scope%29).** Reading the file yields the master key in wrapped form, which on its own is useless - the encryption here is sound. It becomes the master key by one documented call that the platform grants to any caller in the account. The file's protection is therefore exactly as strong as the account boundary, and the attacker is inside it. |
| Denial of Service | **Relevant.** Any process in the zone can delete or corrupt the file (C1). Without the wrapped key no stored cookie value can be decrypted, so the user is signed out everywhere and the stored values are unrecoverable. *Relies on:* [C1](#Conditions), [C3](#Conditions). |

#### Cookies DB

| Threat | Analysis |
|---|---|
| Tampering | **Relevant, as a consequence of [DPAPI (user scope) Spoofing](#DPAPI%20%28user%20scope%29).** This is where the design does something real. The values are protected with authenticated encryption (C10), so an attacker without the key cannot alter one undetectably: a modified ciphertext fails to decrypt. Against this attacker the protection does not hold, because the key is obtainable - but it is a genuine improvement on stage 1, where any process could write a cookie into the file directly. *Relies on:* [C2](#Conditions), [C10](#Conditions). |
| Information Disclosure | **Relevant, as a consequence of [DPAPI (user scope) Spoofing](#DPAPI%20%28user%20scope%29).** Copying the file now yields ciphertext, so the one-step theft of stage 1 fails. The attack that replaces it is three steps and no harder: read `Local State`, call DPAPI to unwrap the key, decrypt the file - optionally all of it offline, on the attacker's own machine. The outcome is identical to stage 1: live session cookies that bypass the password and the second factor. Measure the improvement honestly: it is two extra steps, not a new barrier. *Relies on:* [C2](#Conditions), [D1b](#Conditions). |
| Denial of Service | **Relevant.** Any process in the zone can delete or corrupt the file (C1). The user is signed out everywhere: visible, recoverable, and of little use to this attacker. *Relies on:* [C1](#Conditions). |

#### browses

| Threat | Analysis |
|---|---|
| Tampering | **Relevant.** Input reaching the browser is neither authenticated nor integrity-protected: a program in the zone can hook the keyboard or send synthetic input (C1). What is submitted then differs from what the user intended while the screen shows what they expect. *Relies on:* [C1](#Conditions). |
| Information Disclosure | **Relevant.** The same hook reads what the user types (C1), capturing passwords as they are entered - before encryption, before storage, before any part of this design applies. It is also the row that bears on the attacker model's exclusions: it would capture an administrator password typed into an ordinary window, though not one typed into a Windows elevation prompt (D1a). *Relies on:* [C1](#Conditions), [D1a](#Conditions). |
| Denial of Service | **Relevant.** A program in the zone can block or consume the user's input (C1). The user cannot browse; the failure is obvious and of no value to this attacker. *Relies on:* [C1](#Conditions). |

#### unprotect as user

| Threat | Analysis |
|---|---|
| Tampering | **Relevant, as a consequence of [Chrome Tampering](#Chrome).** The call is made inside the browser's own process, so altering it requires code there. What hooking it achieves is recorded at [DPAPI (user scope) Tampering](#DPAPI%20%28user%20scope%29). |
| Information Disclosure | **Relevant, as a consequence of [Chrome Tampering](#Chrome).** The master key comes back through this call in the clear, so reading it here requires code in the process. The attacker outside the process does not need to: it makes the same call itself, recorded at [DPAPI (user scope) Spoofing](#DPAPI%20%28user%20scope%29). The flow is drawn precisely so that it can be compared with the attacker's identical one. |
| Denial of Service | **Relevant, as a consequence of [DPAPI (user scope) Denial of Service](#DPAPI%20%28user%20scope%29).** If the account's DPAPI master keys have been destroyed this call fails, and the browser cannot recover any stored cookie value. |

#### reads wrapped key

| Threat | Analysis |
|---|---|
| Tampering | **Relevant, as a consequence of [Local State Tampering](#Local%20State).** Nothing authenticates the file to the browser, so what crosses this flow is whatever the attacker last wrote there. |
| Information Disclosure | **Not relevant.** What crosses this flow is the master key in wrapped form (C3), so observing it in transit yields nothing that reading the file would not, and reading the file is recorded at [Local State Information Disclosure](#Local%20State). The step that turns the wrapped key into the master key is the unwrap call, recorded at [DPAPI (user scope) Spoofing](#DPAPI%20%28user%20scope%29). The ciphertext here is sound; the weakness is entirely in who may ask for it to be undone. *Relies on:* [C3](#Conditions). |
| Denial of Service | **Relevant, as a consequence of [Local State Denial of Service](#Local%20State).** If the file has been deleted or locked the browser cannot obtain the key, and no stored value decrypts. |

#### read / write values

| Threat | Analysis |
|---|---|
| Tampering | **Relevant, as a consequence of [Cookies DB Tampering](#Cookies%20DB).** Nothing authenticates the file to the browser beyond the authenticated encryption of each value (C10), so an attacker holding the key can place values here that the browser will accept. |
| Information Disclosure | **Not relevant.** Values are encrypted before they are written and decrypted after they are read (C2), so what crosses this flow is ciphertext. The plaintext exists only inside the browser, where it is recorded at [Chrome Information Disclosure](#Chrome), and the key only after the unwrap, recorded at [DPAPI (user scope) Spoofing](#DPAPI%20%28user%20scope%29). Compare the same row in stage 1, where the value crossed the equivalent flow in the clear: this pair of rows is the improvement stage 2 actually made. *Relies on:* [C2](#Conditions). |
| Denial of Service | **Relevant, as a consequence of [Cookies DB Denial of Service](#Cookies%20DB).** A process in the zone can lock the file or fill the volume, and the browser cannot read or persist cookies. |

#### HTTPS + cookie

| Threat | Analysis |
|---|---|
| Tampering | **Relevant, as a consequence of [Web site Spoofing](#Web%20site).** On the network path TLS protects this flow (C5, D2a). The way to change it from inside the zone is to make the browser trust a certificate the attacker holds, which is the root row. |
| Information Disclosure | **Relevant, as a consequence of [Web site Spoofing](#Web%20site).** The cookie travels inside TLS, so reading it needs the same step as altering it. Worth noting against this stage's main finding: this route reaches the live cookie without the stored file, the key or DPAPI being involved at all. |
| Denial of Service | **Relevant.** A program in the zone can block network access or change the proxy settings (C1). The user cannot browse; the asset is untouched. *Relies on:* [C1](#Conditions). |

**Threats recorded outside this table (3.2).** The attacker's own three flows - `reads wrapped key`, `same call, succeeds` and `decrypts values` - have no rows, because the attacker is not an element in scope. Each appears instead as the attack path of the row whose weakness permits it: [DPAPI (user scope) Spoofing](#DPAPI%20%28user%20scope%29) for the call, [Local State Information Disclosure](#Local%20State) for the wrapped key, and [Cookies DB Information Disclosure](#Cookies%20DB) for the decryption. Spoofing and Repudiation of the attacker itself are not analysed at all; they would be threats *to* the adversary. The remote site's own accountability is D3, and everything on the network path is D2.

**On comparing this stage with stage 1.** Three rows carry the whole comparison, and the point of the exercise is to read them together rather than to count threats.

- [Cookies DB Information Disclosure](#Cookies%20DB) - **one step became three.** In stage 1, reading this file *was* the attack: the cookie values were in it in the clear. Here the same read yields ciphertext (C2), so the attacker needs two further steps: read the wrapped key from `Local State` (C3), then have DPAPI unwrap it (C4). The file is no less readable; it is the contents that stopped being useful on their own.
- [read / write values Information Disclosure](#read%20/%20write%20values) - **a flow that carried plaintext now carries ciphertext**, so watching it no longer yields anything, and the row turns from relevant to not relevant. This is the one row where the encryption closes a threat outright.
- [Chrome Elevation of Privilege](#Chrome) - **unchanged, and the reason the other two do not add up to a defence.** Taking over the browser still gains the attacker nothing it lacks, because there is no privilege boundary between them: they are the same account at the same integrity level (C1). Every one of the three steps above is a step the browser itself performs as this account, so an attacker with the account's privileges can perform them too. The encryption raised the attacker's effort without creating a boundary. The row would change only if the browser came to hold something the attacker could not obtain for itself - which no change to the storage format can bring about.

**Mitigations.**

- **Verify which executable is asking before releasing the key.** Addresses [DPAPI (user scope) Spoofing](#DPAPI%20%28user%20scope%29) and, through it, [Local State Information Disclosure](#Local%20State) and [Cookies DB Information Disclosure](#Cookies%20DB) - the entire main attack path. It is the only change in this list that alters the outcome rather than the cost.
- **Pass additional entropy known only to the browser.** DPAPI's `CryptProtectData` takes an optional second secret that must be supplied again to unprotect the blob; with one in use, the attacker's call fails for want of it. Weakens [DPAPI (user scope) Spoofing](#DPAPI%20%28user%20scope%29) without leaving this design (C4). It is obfuscation rather than a boundary: the browser must read that secret unattended at every launch, so it lives in `chrome.exe` or in a file this account can read too (C1) - and a value compiled into the binary is the same on every machine, so it is recovered once and published. It raises cost and no more. Worth saying plainly to a class that proposes it.
- **Authenticate `Local State` to the browser.** Nothing lets the browser tell the file it wrote from one the attacker has edited, so the wrapped key can be swapped for the attacker's own. Authenticating it means carrying a check value the browser can recompute, and refusing a file that fails it. Addresses [Local State Tampering](#Local%20State) and [reads wrapped key Tampering](#reads%20wrapped%20key). It does not touch confidentiality - it stops the substitution, not the reading - and in this stage it meets the same obstacle as the entropy above: the key for the check has nowhere safe to live either.
- **Record who asked for the key.** Addresses [DPAPI (user scope) Repudiation](#DPAPI%20%28user%20scope%29) and [User Repudiation](#User). It makes a silent failure a detectable one, which is the most that can be bought without moving the key out of the account.

### Conditions

| Condition | Threat/element pairs relying on it, and other analyses that depend on it |
|---|---|
| **C1.** Every process in the zone runs under the same Windows account at the same integrity level, with the same file permissions, and the operating system places no barrier between them. Checkable: compare the account and integrity level of the browser and of any other program the user runs. | [User Spoofing](#User), [User Repudiation](#User), [Chrome Spoofing](#Chrome), [Chrome Tampering](#Chrome), [Chrome Repudiation](#Chrome), [Chrome Information Disclosure](#Chrome), [Chrome Denial of Service](#Chrome), [Chrome Elevation of Privilege](#Chrome), [DPAPI (user scope) Spoofing](#DPAPI%20%28user%20scope%29), [DPAPI (user scope) Denial of Service](#DPAPI%20%28user%20scope%29), [DPAPI (user scope) Elevation of Privilege](#DPAPI%20%28user%20scope%29), [Local State Tampering](#Local%20State), [Local State Denial of Service](#Local%20State), [Cookies DB Denial of Service](#Cookies%20DB), [browses Tampering](#browses), [browses Information Disclosure](#browses), [browses Denial of Service](#browses), [HTTPS + cookie Denial of Service](#HTTPS%20+%20cookie). |
| **C2.** Cookie values are stored as AES-GCM ciphertext under the master key, encrypted before writing and decrypted after reading. Checkable: read the stored column and confirm it is not plaintext. | [Cookies DB Tampering](#Cookies%20DB), [Cookies DB Information Disclosure](#Cookies%20DB), [read / write values Information Disclosure](#read%20/%20write%20values). |
| **C3.** The master key is held in `Local State` in wrapped form - encrypted by DPAPI in user scope. Checkable: inspect the file and the DPAPI blob header. | [DPAPI (user scope) Spoofing](#DPAPI%20%28user%20scope%29), [DPAPI (user scope) Denial of Service](#DPAPI%20%28user%20scope%29), [Local State Tampering](#Local%20State), [Local State Denial of Service](#Local%20State), [reads wrapped key Information Disclosure](#reads%20wrapped%20key). |
| **C4.** The browser's DPAPI calls are made in user scope and pass no additional entropy that would tie a blob to the browser. **Verified 2026-12-16** against Chromium's `os_crypt` source and design notes: the optional entropy parameter is not used, and the reason given is that there is nowhere safe to keep such a secret - an argument worth putting to a class that proposes adding one. | [Chrome Elevation of Privilege](#Chrome), [DPAPI (user scope) Spoofing](#DPAPI%20%28user%20scope%29), [DPAPI (user scope) Elevation of Privilege](#DPAPI%20%28user%20scope%29). |
| **C5.** The connection to the remote site uses HTTPS and the browser validates the certificate chain. Checkable: inspect the connection and the browser's validation settings. | [Web site Spoofing](#Web%20site). |
| **C6.** Whether the browser sits where this account can write decides whether its binary can be replaced. **Checked on the analysis machine 2026-12-16:** Chrome was installed machine-wide under `C:\Program Files\Google\Chrome\Application`, which grants write access only to TrustedInstaller, SYSTEM and Administrators, and a write attempt from the user's own session failed. A per-user installation under `%LOCALAPPDATA%` would be writable. Checkable, and to be checked per machine: the verdict follows the installation. | [Chrome Spoofing](#Chrome). |
| **C7.** A process at this integrity level can add a certificate to the current user's root store. **Verified 2026-12-16:** the account owns `HKCU\Software\Microsoft\SystemCertificates\Root\Certificates` and holds Full Control of it, so no permission stands in the way. Whether a particular API path also warns the user was not tested; the registry route needs no such path. | [Web site Spoofing](#Web%20site). |
| **C8.** Windows does not record individual DPAPI unprotect calls where the user can review them. **Verified 2026-12-16:** the `Microsoft-Windows-Crypto-DPAPI/Operational` channel is enabled but carries master-key lifecycle events only - key creation and credential-key lookups - and an explicit protect/unprotect round trip added no entry to it, nor to Application or Security. | [DPAPI (user scope) Repudiation](#DPAPI%20%28user%20scope%29). |
| **C9.** No element in this design keeps a record of which process performed an action that the account itself cannot edit. Checkable: look for an append-only or integrity-protected log; there is none. | [User Repudiation](#User), [Chrome Repudiation](#Chrome), [DPAPI (user scope) Repudiation](#DPAPI%20%28user%20scope%29). |
| **C10.** The cookie values are protected with authenticated encryption, so a modified ciphertext fails to decrypt rather than decrypting to something else. Checkable: the algorithm is AES-GCM; alter a stored value and observe the failure. | [Cookies DB Tampering](#Cookies%20DB). |
| **D1.** Host and platform analysis: (a) the account cannot escalate to administrator or SYSTEM, and a process at this integrity level cannot read a Windows elevation prompt; (b) file permissions keep other Windows accounts out of this user's profile, which is the attacker this design's encryption genuinely defeats. | (a): [Chrome Elevation of Privilege](#Chrome), [DPAPI (user scope) Elevation of Privilege](#DPAPI%20%28user%20scope%29), [browses Information Disclosure](#browses). (b): [Cookies DB Information Disclosure](#Cookies%20DB). |
| **D2.** Boundary analysis of the `HTTPS + cookie` flow: (a) TLS protects the flow against an attacker on the network path; (b) the remote site accepts the session cookie as proof of identity. | (a): [Web site Spoofing](#Web%20site). (b): [Web site Repudiation](#Web%20site). |
| **D3.** The remote site's own analysis: what it logs, and whether it can detect a session cookie presented from a different machine. | [Web site Repudiation](#Web%20site). |

## Assume-breach review

### What this review has to do here

As in stage 1, the main analysis already assumes the attacker runs code under the zone's identity: that is the attacker model, not an exclusion. The table above is therefore not repeated. The one exclusion left to remove is that the attacker is not administrator or SYSTEM (D1a).

### Scenario (assume-breach)
As the main scenario, with one change: the attacker also holds administrator rights, or can obtain them, and can therefore run at high integrity and reach other accounts on the machine.

### Analysis (assume-breach)
Only the two rows whose verdict rested on privilege change.

| Element | Threat | Analysis |
|---|---|---|
| Chrome | Elevation of Privilege | **Relevant.** With administrator rights the attacker can persist outside the user's account and act on other accounts' data. The browser is not the route; it is simply no longer a limit. *Original case relied on:* [D1a](#Conditions). |
| DPAPI (user scope) | Elevation of Privilege | **Relevant.** At administrator or SYSTEM the attacker reaches the DPAPI material of *other* accounts on the machine. The reasoning that bounded the damage to this one account no longer holds. *Original case relied on:* [D1a](#Conditions). |

Nothing else moves, and the reason is the finding of this stage rather than an accident of the table: the main attack path - read the wrapped key, ask for it to be unwrapped, decrypt the file - already succeeds at the lowest privilege Windows offers. Administrator rights make the attacker harder to remove and let it reach other users. They do not make this user's cookies any more obtainable, because they were already obtainable.

### Conditions (assume-breach)
| Condition | Status under assume-breach |
|---|---|
| C1 (one account, no separation) | **Still holds**, and still protects nothing: it describes the zone rather than defending it. |
| C2, C10 (the encryption and its integrity) | **Still hold.** They are properties of the cryptography and do not depend on the attacker's privilege. They continue to defeat an attacker who has the file but not the account. |
| C3, C4 (where the key is, and how it is wrapped) | **Hold only in part.** The facts are unchanged, but at SYSTEM the attacker has routes to key material that do not involve asking politely as the user. |
| D1a (no escalation) | **No longer holds.** This is the exclusion removed. D1b still describes what the OS enforces, but the attacker is no longer bound by it. |

**Key insight.** The question "what if the attacker were administrator?" barely changes this design, and the reason is worth stating: the design's confidentiality rests on the user account, and the attacker was already inside the user account. Encryption moved the asset behind a key but left the key behind the same boundary that had already failed. That is the difference between protecting data and protecting a key, and it is why the stage-3 design moves the key to a privilege level the attacker does not hold - at which point the administrator question stops being idle and becomes the central one.

| Mitigation | Effect |
|---|---|
| Verify the calling executable before unwrapping | Breaks the main path for a user-level attacker. An administrator-level attacker defeats it. |
| Additional entropy in the DPAPI call | Raises cost for a user-level attacker. Worthless against administrator, who can read wherever the entropy is kept. |
| Keep the key outside the account's reach | The general form of the above: the only change that survives this review for a user-level attacker. |
| Record who asked for the key | Still valuable, and now partly defeated: an administrator can edit the record a user cannot. Detection has to leave the machine to survive this attacker. |

## Residual risks

- **A key the operating system hands to anyone running as the user is not, against this attacker, a key.** Every judgement in this report that depends on the key being protected ultimately depends on C4, and C4 only says the call carries no extra secret. The cryptography is sound and does not matter.
- **The improvement over stage 1 is real but narrow.** It is complete against an attacker who obtains the file without the account - a backup, a stolen disk, a file copied by another user - and absent against the attacker in the model. Be explicit about which attacker any claim of improvement is about.
- **The failure is silent** (C8, C9). Nothing records the unwrap, so there is no moment inside the design at which the theft could be noticed.
- **The one change that would have helped inside this design is absent** (C4, verified). The browser passes no entropy tied to itself, so the main path is as open as it looks. Of the rest, only C6 varies by machine, and it bears on [Chrome Spoofing](#Chrome) alone.

