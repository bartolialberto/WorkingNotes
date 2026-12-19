# Chrome on Windows - app-bound encryption

- [Threat Dragon model](Browser%20-%20Threat%20Dragon/03-app-bound-encryption.json)  
- [Threat Dragon model with threats](Browser%20-%20Threat%20Dragon/03-app-bound-encryption-analysed.json)  
- [Threat Dragon with threats (HTML Report)](Browser%20-%20Threat%20Dragon/03-app-bound-encryption-report.html)

## Summary

Of the 46 applicable threats, 29 are relevant and 17 are not - the first stage in this sequence where a substantial number of threats are actually stopped. The reason is a single mechanism: the key that decrypts the cookies is held behind a service running at a privilege level the attacker does not have, and that service checks which executable is asking before it releases the key (C4). The attack that defined stages 1 and 2 - obtain the key as the user, decrypt the file - no longer works, so copying the cookie file now yields ciphertext and nothing else. What remains open falls into three groups. First, everything that goes through the browser rather than around it: injecting code into it, reading its memory, capturing keystrokes, and acting as the user; in this design, unlike the earlier two, compromising the browser is a genuine escalation, because the browser holds a capability the attacker cannot otherwise obtain. Second, availability: the attacker can still delete `Local State` or the cookie file and cost the user their stored sessions. Third, and most important, the design creates a new attack surface it did not have before - a SYSTEM service that every program running as the user may call - so any flaw in that service is a privilege escalation, which is recorded as a relevant threat and as a residual risk rather than assumed away.

Six conditions that earlier editions left open were checked on 2026-12-16, five of them settled. The important one is C5, and the answer is worse than the question allowed for: the service does not check the caller's identity, and does not even check its full path. It compares the *directory* the caller runs from, after discarding the file name and any `Application`, `Temp` or version-numbered parent. Any `.exe` in that directory is accepted, a patched `chrome.exe` included. What saves the design on the machine checked is C8: that directory was `Program Files`, which this account cannot write to. So the central mechanism of stage 3 rests not on knowing *who* is calling but on the file permissions of one directory - and under a per-user installation it would rest on nothing. C14 holds (the caller is re-checked on every request) and C9 holds (the root store is writable). C10 is thinner than hoped: one warning line on one kind of refusal, with the rest silent. Only C12 remains open. The judgements rest heavily on D1a - that the attacker cannot reach administrator or SYSTEM - and the assume-breach review at the end removes exactly that, as the design's own authors do when they say the aim is to raise the cost of the attack rather than to make it impossible.

## Scope and attacker model

The diagram, with its two trust boundaries:

```text
TRUST ZONE A - the user's session, medium integrity
  one OS account; every program the user runs is in here
  holds:  (User)  [Chrome]  ==Local State==  ==Cookies DB==
  and also, drawn in the model but not an element here: the attacker

TRUST ZONE B - SYSTEM, high integrity, a separate privilege level
  holds:  [Elevation service]  [DPAPI (SYSTEM scope)]

OUTSIDE BOTH ZONES
  (Web site)

FLOWS IN SCOPE                                               crosses a
                                                             boundary?
  (User)       --browses-------------> [Chrome]                 no
  [Chrome]     --unwrap key (verified)-> [Elevation service]     YES  A -> B
  [Elev. svc]  --SYSTEM DPAPI---------> [DPAPI (SYSTEM scope)]  no  (B only)
  [Chrome]     --read / write (enc.)--> ==Cookies DB==           no
  [Chrome]     --reads wrapped key----> ==Local State==          no
  [Chrome]     --HTTPS + cookie-------> (Web site)               YES

FLOWS NOT IN SCOPE - the attacker's own, analysed as attack paths
  attacker     --copies file (ciphertext)--> ==Cookies DB==
  attacker     --refused - not Chrome------> [Elevation service]

Key:  (external entity)   [process]   ==data store==

Zone A is the same zone that failed in stages 1 and 2, and it fails here
too: the attacker is inside it. What is new is zone B, and the one flow
that crosses into it.
```

STRIDE-per-element mapping applied to the elements in scope:

| Element type | Elements in scope | Threats |
|---|---|---|
| External entity | User, Web site | S, R |
| Process | Chrome, Elevation service, DPAPI (SYSTEM scope) | S, T, R, I, D, E |
| Data store | Local State, Cookies DB | T, I, D |
| Data flow | browses, unwrap key (verified), SYSTEM DPAPI, read / write (enc.), reads wrapped key, HTTPS + cookie | T, I, D |

Neither store holds audit or log records, so neither takes an R row.

**How the two kinds of "not relevant" are recorded.** Where a threat does not arise at all, the row says so and the generated model marks it Not applicable. Where a named mechanism in this design defeats it - the caller check, the privilege boundary, the authenticated encryption - the row is still "not relevant", but the model marks it Mitigated, because something is doing the work and could stop doing it.

**Analysed elsewhere.** The network path to the remote site is the boundary analysis D2 and the site's own accountability is D3. Local privilege escalation, the enforcement of the integrity boundary between zone A and zone B, and file permissions against other Windows accounts are the host and platform analysis D1.

**Attacker model.** Unchanged from stages 1 and 2, deliberately: the same `Infostealer malware`, an ordinary program the user was tricked into running, executing under the logged-in user's account at medium integrity with no special privileges. It has the user's file permissions, may call Win32 APIs and COM interfaces as the user, may open other processes of the account, and can send data off the machine. Keeping the attacker fixed is what makes the three stages comparable: every difference in the threat list is attributable to the design.

The attacker is drawn in the model but is not an element in scope here, for the reason given in stage 2. Its two flows - copying the cookie file, and asking the service for the key - appear as the attack paths of [Cookies DB Information Disclosure](#Cookies%20DB) and [Elevation service Spoofing](#Elevation%20service).

Explicitly out of scope: an attacker who is already administrator or SYSTEM; physical access or the disk taken offline; attacks on the remote site's servers.

**Owner of that exclusion (4.5).** This exclusion carries far more weight here than in the earlier stages, because the design's central mechanism is a privilege boundary rather than a secret. It is owned by D1a. Two relevant rows in this table bear on it from inside, and both are recorded rather than assumed away: [Elevation service Elevation of Privilege](#Elevation%20service), because the design exposes a SYSTEM interface to every program the user runs, and [browses Information Disclosure](#browses), because keystroke capture would take an administrator password typed into an ordinary window. The assume-breach review at the end removes the exclusion and shows what is left.

## Case 3: App-bound encryption

### Scenario

- **Zone A - the user's session.** One Windows account at medium integrity. The browser, the user's files and the attacker's program are all here (C1). This is the same zone that stages 1 and 2 relied on, and it is no more effective here: the attacker is inside it.
- **Zone B - SYSTEM.** High integrity, a separate privilege level. The elevation service and the SYSTEM-scope DPAPI call live here. A medium-integrity process cannot read the memory of a process here, write to its files, or make calls as it (D1a).
- **Chrome.** `chrome.exe`, in zone A. It is the only executable the elevation service will release the app-bound key to (C4). It holds the unwrapped key and the decrypted cookie values in memory while it runs.
- **Elevation service.** A Windows service running as SYSTEM in zone B. It unwraps the app-bound key for a caller it has checked - and what it checks is the *directory the caller runs from*, not the caller's identity (C4, C5). Its binary and its registration are writable only by administrators (C6). Every program running as the user can reach its interface; that is what it is for.
- **DPAPI (SYSTEM scope).** The OS key-protection service, called by the elevation service from inside zone B. In stage 2 the browser called the equivalent *as the user*, which is exactly why malware could too.
- **Local State.** A file in zone A holding the app-bound key in wrapped form (C3). Reading it is easy; unwrapping it is the whole problem.
- **Cookies DB.** A file in zone A holding cookie values as authenticated ciphertext under the app-bound key (C2, C13).
- **Channels.** `browses` is the user at the keyboard. `unwrap key (verified)` is a COM call from zone A into zone B - the only flow that crosses the enforced boundary. `HTTPS + cookie` is TLS with certificate validation (C7). The two local file flows are ordinary file access.
- **Credentials and keys.** One app-bound key protects the cookie values. It is bound to the *application*, enforced by a service at a privilege level the application itself does not have.
- **Audit.** The service is in a position to record refused requests, which nothing in the earlier stages could do, and it does so only barely: one warning line on a path mismatch, nothing for any other refusal (C10). In zone A there is still no record the account cannot edit (C11).
- **Limits and supervision.** None recorded: nothing rate-limits requests to the service, and nothing in this design notices repeated refusals.

### What changed since stage 2

Stage 2 encrypted the data and left the key where the attacker could ask for it. This design moves the question "who may unwrap the key?" out of the user's account altogether, and everything else follows from that one move.

- **The unwrap now sits behind a boundary the account cannot cross.** A SYSTEM service holds the key and answers only a caller it has checked, so holding the account is no longer sufficient.
- **Two rows that were the whole attack became dead ends.** [Cookies DB Information Disclosure](#Cookies%20DB) and [Local State Information Disclosure](#Local%20State) are unchanged as *files* - still readable by anyone in the zone - but what they yield is no longer usable. The files did not change; the answer to who may unwrap them did.
- **Taking over the browser finally buys something.** [Chrome Elevation of Privilege](#Chrome) was not relevant in either earlier stage, because the browser held nothing the attacker lacked. It now holds a capability the attacker cannot reproduce, and the row becomes critical. This is the clearest measure of what a boundary is worth.
- **And the boundary brings a threat of its own.** [Elevation service Elevation of Privilege](#Elevation%20service) exists only because this design exists: a SYSTEM interface reachable by every program the user runs. Adding a defence added an attack surface, which is worth stating plainly rather than treating the change as free.

### Analysis

One heading per element, so that every link in this report lands on the element whose row it names.

#### User

| Threat | Analysis |
|---|---|
| Spoofing | **Relevant.** Nothing authenticates the person at the keyboard to the browser, and a program in zone A can send synthetic input or drive the browser's interface (C1). The attacker acts inside sessions that are already authenticated. This needs no key and no file, so it is unchanged from stages 1 and 2 - and in this design it is relatively more important, because the storage routes have been closed and this one has not. *Relies on:* [C1](#Conditions). |
| Repudiation | **Relevant.** In zone A no element records which process performed an action in a way the account cannot edit (C11), so an action taken by the attacker through the browser cannot afterwards be told from one the user took. The service in zone B is the first element in this sequence that could keep such a record; whether it does is C10. *Relies on:* [C10](#Conditions), [C11](#Conditions). |

#### Web site

| Threat | Analysis |
|---|---|
| Spoofing | **Relevant.** A program in zone A can add a certificate to the current user's root store and route the browser through a proxy it controls (C9), after which it reads and alters traffic to any site and takes live session cookies. Note what this bypasses: the whole of the app-bound mechanism, which protects cookies at rest and says nothing about cookies in use. If that store needs elevation on the target build, this row falls back to the network analysis D2a. *Relies on:* [C7](#Conditions), [C9](#Conditions), [D2a](#Conditions). |
| Repudiation | **Relevant, as a consequence of [Chrome Information Disclosure](#Chrome).** Cookies obtained from the browser's memory, or from a session the attacker drives, carry the user's identity when replayed, and the site records the attacker's requests as the user's own (D2b). The user can deny what is attributed to them. Whether the site can detect the replay is D3; note that this is the only place in the whole sequence where the theft can still be caught. *Relies on:* [D2b](#Conditions), [D3](#Conditions). |

#### Chrome

| Threat | Analysis |
|---|---|
| Spoofing | **Relevant.** Two directions, with different outcomes. Towards the user: a program in zone A can register itself as the default browser and collect what the user types, and if the browser is installed where this account can write it can also replace or patch `chrome.exe`. On the machine used for this analysis it could not - Chrome sat in `Program Files` (C8) - but a per-user installation would be open to it. Towards the service: a program that merely claims to be the browser is refused (C4). Note what the refusal rests on. The service compares the *directory* the caller runs from, having stripped the file name (C5), so it is not the browser's identity that is checked: a patched `chrome.exe` is accepted, and so is any other `.exe` placed in that directory. The second direction holds here only because that directory happens to be one this account cannot write to. *Relies on:* [C1](#Conditions), [C4](#Conditions), [C5](#Conditions), [C8](#Conditions). |
| Tampering | **Relevant.** Processes of one account may open one another with full rights (C1), so a program in zone A can load a library into the running browser or patch its code in memory. The browser is the one process the service will serve, so code inside it inherits that privilege as well as the key and the decrypted values. This is the root of the design's most serious remaining path and of [Chrome Elevation of Privilege](#Chrome) below. *Relies on:* [C1](#Conditions). |
| Repudiation | **Relevant.** The browser writes no tamper-evident record of which process asked it to act, and its own files are writable throughout zone A (C11). For the effect on the user's accountability see [User Repudiation](#User); for the one element that could record something useful, see [Elevation service Repudiation](#Elevation%20service). *Relies on:* [C1](#Conditions), [C11](#Conditions). |
| Information Disclosure | **Relevant.** While the browser runs, the unwrapped app-bound key and the decrypted cookie values are in its memory, and a program in zone A may read the memory of another process under the same account (C1). No part of this design addresses it: the key is protected on the way out of storage, not once it has arrived. This is the shortest remaining route to the asset and the reason the stage's own description lists memory access as still open. *Relies on:* [C1](#Conditions). |
| Denial of Service | **Relevant.** Any process in zone A can terminate the browser or damage its profile (C1). The user loses the browser; confidentiality of the asset is untouched. *Relies on:* [C1](#Conditions). |
| Elevation of Privilege | **Relevant, as a consequence of [Chrome Tampering](#Chrome).** This is the row that changes between the stages, and it is the clearest measure of what the design achieved. In stages 1 and 2, compromising the browser gained the attacker nothing it did not already have. Here the browser is the only caller the service will serve (C4), so code running inside it can obtain the app-bound key - a capability no other program in zone A has, and one that crosses the boundary into zone B by asking rather than by breaking anything. Section 3.9 is the point: the privilege gained is an application credential, not an OS right. |

#### Elevation service

| Threat | Analysis |
|---|---|
| Spoofing | **Relevant.** A caller pretending to be the browser is refused, which is the design's central mechanism and is recorded at [Chrome Spoofing](#Chrome). The reverse direction is the threat to this element: if COM activation consults the current user's registrations before the machine-wide ones (C12), a program in zone A can register an object that the browser activates instead of the real service. The impostor receives the browser's request but cannot answer it - it has no way to reach SYSTEM-scope DPAPI (D1a) - so the gain is the request's contents and the ability to deny service, not the key. *Relies on:* [C6](#Conditions), [C12](#Conditions), [D1a](#Conditions). |
| Tampering | **Not relevant.** Modifying the service means writing its binary or its machine-wide registration, both of which are writable only by administrators (C6), or injecting into a SYSTEM process from medium integrity, which the OS prevents (D1a). The attacker in this model can do neither. This is the privilege boundary doing exactly the work the design asks of it. *Relies on:* [C6](#Conditions), [D1a](#Conditions). |
| Repudiation | **Relevant.** This service is the first element in the whole sequence that is both outside the account and in a position to notice an attack: every refusal is a program that tried to obtain the key and was not the browser. What it records is one warning line, on one kind of refusal, in a service log (C10) - no metric and no event-tracing record, and the other refusals are silent. So the attacker can very nearly probe freely, and the design's detection value - which the authors describe as raising the *visibility* of the attack, not only its cost - is realised only in the weakest sense. *Relies on:* [C10](#Conditions). |
| Information Disclosure | **Not relevant.** The key material and the unwrapped key exist inside a SYSTEM process, whose memory a medium-integrity process cannot read (D1a). The only way to obtain the key from this element is to be a caller it will serve, which is [Chrome Elevation of Privilege](#Chrome). *Relies on:* [C6](#Conditions), [D1a](#Conditions). |
| Denial of Service | **Relevant.** Every program running as the user may call this interface, so a program in zone A can call it repeatedly. It cannot stop the service - that needs administrator rights (C6) - but it can consume its attention, and if the service does log refusals it can bury a real attempt in noise. The practical effect on the user is that the browser's own unwrap may fail and the stored cookies become temporarily unusable. *Relies on:* [C6](#Conditions), [C10](#Conditions). |
| Elevation of Privilege | **Relevant.** The design deliberately places a SYSTEM service at the end of an interface that any medium-integrity program may call, and the attacker may call it as often as it likes. Any flaw in how it parses a request, resolves a path or identifies its caller is therefore a route from medium integrity to SYSTEM. This row cannot be closed by asserting that the service is correct - section 4.2 forbids exactly that - so it stands as relevant, and as a residual risk. Its severity is the point: this is the one threat in the table whose success would also void D1a, on which thirteen other rows depend. *Relies on:* [C6](#Conditions), [C14](#Conditions). |

#### DPAPI (SYSTEM scope)

| Threat | Analysis |
|---|---|
| Spoofing | **Not relevant.** The unwrap happens at SYSTEM rather than as the user, which is the change that makes the whole scheme work. A medium-integrity process cannot make the call in SYSTEM scope (D1a); it can only ask the elevation service to, and that request is checked (C4). Compare stage 2, where the equivalent call was available to every program in the account. *Relies on:* [C4](#Conditions), [D1a](#Conditions). |
| Tampering | **Not relevant.** Altering this service or its key material requires administrator or SYSTEM rights (D1a); nothing in zone A reaches it. *Relies on:* [D1a](#Conditions). |
| Repudiation | **Not relevant from inside the zone.** The only caller is the elevation service, inside zone B. Who *caused* a call is therefore a question about that service, and the analysis of it is at [Elevation service Repudiation](#Elevation%20service). Nothing in zone A can call this element directly (D1a). *Relies on:* [C10](#Conditions), [D1a](#Conditions). |
| Information Disclosure | **Not relevant.** The key material exists inside zone B, whose process memory and files a medium-integrity process cannot read (D1a). This is the whole difference from stage 2, where the equivalent material was in the user's own profile. *Relies on:* [D1a](#Conditions). |
| Denial of Service | **Not relevant.** Destroying SYSTEM-scope DPAPI key material requires administrator rights (D1a). Contrast stage 2, where the equivalent files sat in the user's own profile and any program could delete them. *Relies on:* [D1a](#Conditions). |
| Elevation of Privilege | **Not relevant from inside the zone.** This element is already at the highest privilege in the picture, and nothing in zone A can reach it except through the elevation service. The analysis of that path, which is where an escalation would actually occur, is at [Elevation service Elevation of Privilege](#Elevation%20service). *Relies on:* [D1a](#Conditions). |

#### Local State

| Threat | Analysis |
|---|---|
| Tampering | **Relevant.** The file is in zone A, writable by every process there (C1), and nothing authenticates it to the browser. An attacker can replace the wrapped key. It gains no readable data by doing so - it cannot produce a wrapped key the service would unwrap for the browser - but the browser's existing values stop decrypting. This row is unchanged from stage 2: the design protected the key's confidentiality and not the file's integrity. *Relies on:* [C1](#Conditions), [C3](#Conditions). |
| Information Disclosure | **Not relevant.** The file is readable - that has not changed - but what it holds is the app-bound key in wrapped form (C3), and the only way to unwrap it is to ask a service that will not serve this caller - as long as the caller cannot run from the browser's own directory (C4, C5, C8). Put this row beside the same row in stage 2, where reading the same file was the first step of a successful attack: the file did not change, the answer to 'who may unwrap it' did. *Relies on:* [C3](#Conditions), [C4](#Conditions), [C5](#Conditions), [D1a](#Conditions). |
| Denial of Service | **Relevant.** Any process in zone A can delete or corrupt the file (C1). Without the wrapped key no stored cookie value can be decrypted: the user is signed out everywhere and the stored values are unrecoverable. Confidentiality was moved out of the account; availability was not. *Relies on:* [C1](#Conditions), [C3](#Conditions). |

#### Cookies DB

| Threat | Analysis |
|---|---|
| Tampering | **Not relevant.** The values are authenticated ciphertext (C13) under a key the attacker cannot obtain (C4), so a modified value fails to decrypt rather than decrypting to something the browser would accept. Planting a working cookie, which stage 1 allowed outright and stage 2 allowed once the key was taken, is closed here. Destroying the file is a different matter and is the row below. *Relies on:* [C2](#Conditions), [C4](#Conditions), [C13](#Conditions). |
| Information Disclosure | **Not relevant.** This is the headline result. The attacker copies the file exactly as in stages 1 and 2 - the same action, the same privileges, the same ease - and obtains ciphertext under a key that the elevation service will not release to it (C2, C4, C13). Offline, on the attacker's own machine, the copy is useless. The asset is still reachable through the browser itself ([Chrome Information Disclosure](#Chrome)), which is a different attack with a different cost: it must run on this machine, while the browser is running, and it is far more visible than copying a file. *Relies on:* [C2](#Conditions), [C4](#Conditions), [C13](#Conditions), [D1a](#Conditions), [D1b](#Conditions). |
| Denial of Service | **Relevant.** Any process in zone A can delete or corrupt the file (C1). The user is signed out everywhere. Visible, recoverable by signing in again, and of no use to an attacker who wants the cookies - but note that it is the one thing this attacker can still do to the file. *Relies on:* [C1](#Conditions). |

#### browses

| Threat | Analysis |
|---|---|
| Tampering | **Relevant.** Input reaching the browser is neither authenticated nor integrity-protected: a program in zone A can hook the keyboard or send synthetic input (C1), so what is submitted differs from what the user intended while the screen shows what they expect. *Relies on:* [C1](#Conditions). |
| Information Disclosure | **Relevant.** The same hook reads what the user types (C1), capturing passwords before any part of this design applies. It is also the row that bears on the attacker model's exclusions: it would capture an administrator password typed into an ordinary window, though not one typed into a Windows elevation prompt (D1a). Since this design rests on the attacker never reaching administrator, that matters more here than in the earlier stages. *Relies on:* [C1](#Conditions), [D1a](#Conditions). |
| Denial of Service | **Relevant.** A program in zone A can block or consume the user's input (C1). The user cannot browse; the failure is obvious. *Relies on:* [C1](#Conditions). |

#### unwrap key (verified)

| Threat | Analysis |
|---|---|
| Tampering | **Relevant, as a consequence of [Chrome Tampering](#Chrome).** From outside, this flow crosses into zone B and interfering with the inter-process call would itself require the privilege the design is protecting (D1a). From inside the browser it is simply a function call, so an attacker with code there controls both what is asked and what is done with the answer. |
| Information Disclosure | **Relevant, as a consequence of [Chrome Tampering](#Chrome).** This is the one moment at which the app-bound key is in zone A in usable form. Observing it from outside the browser is prevented by the OS (D1a); observing it from inside the browser is the whole of the attack that remains. Everything the design does is intended to make this flow the only route, and it has succeeded in that - which is why the route is now worth the attacker's effort. |
| Denial of Service | **Relevant.** A program in zone A that can occupy the activation path (C12) or flood the service ([Elevation service Denial of Service](#Elevation%20service)) can make the browser's unwrap fail. The user's stored cookies become temporarily unusable and they are signed out. The attacker gains nothing except the user's inconvenience - or a reason for the user to disable the protection. *Relies on:* [C12](#Conditions). |

#### SYSTEM DPAPI

| Threat | Analysis |
|---|---|
| Tampering | **Not relevant from inside the zone.** This flow runs between two processes at SYSTEM, entirely inside zone B. Altering it in transit requires being inside that zone, which the attacker model excludes and the host and platform analysis owns (D1a). *Relies on:* [D1a](#Conditions). |
| Information Disclosure | **Not relevant from inside the zone.** The unwrapped key material crosses this flow, but both ends are at SYSTEM: reading it requires the privilege the design is built on, which the host and platform analysis owns (D1a). Compare the equivalent flow in stage 2, which ran inside the user's own session. *Relies on:* [D1a](#Conditions). |
| Denial of Service | **Not relevant from inside the zone.** Preventing this call requires acting inside zone B (D1a). The attacker can deny the service from outside only by the routes recorded at [Elevation service Denial of Service](#Elevation%20service), which is a different analysis. *Relies on:* [D1a](#Conditions). |

#### read / write (enc.)

| Threat | Analysis |
|---|---|
| Tampering | **Not relevant.** What the browser accepts from this file is authenticated ciphertext under a key the attacker cannot obtain (C4, C13), so a value placed here by anyone else fails to decrypt. The analysis is at [Cookies DB Tampering](#Cookies%20DB). *Relies on:* [C4](#Conditions), [C13](#Conditions). |
| Information Disclosure | **Not relevant.** Values are encrypted before writing and decrypted after reading (C2), so what crosses this flow is ciphertext. The plaintext exists only inside the browser, recorded at [Chrome Information Disclosure](#Chrome). *Relies on:* [C2](#Conditions). |
| Denial of Service | **Relevant.** A process in zone A can lock the file or fill the volume (C1), and the browser cannot read or persist cookies. The effect on the stored values is at [Cookies DB Denial of Service](#Cookies%20DB). *Relies on:* [C1](#Conditions). |

#### reads wrapped key

| Threat | Analysis |
|---|---|
| Tampering | **Relevant, as a consequence of [Local State Tampering](#Local%20State).** Nothing authenticates the file to the browser, so what crosses this flow is whatever the attacker last wrote there. The browser cannot tell a replaced wrapped key from its own. |
| Information Disclosure | **Not relevant.** What crosses is the app-bound key in wrapped form (C3). Observing it yields nothing that reading the file would not, and reading the file is a dead end here for the reason at [Local State Information Disclosure](#Local%20State): unwrapping needs a service that refuses this caller (C4). *Relies on:* [C3](#Conditions), [C4](#Conditions). |
| Denial of Service | **Relevant, as a consequence of [Local State Denial of Service](#Local%20State).** If the file has been deleted or locked the browser cannot obtain the key, and no stored value decrypts. |

#### HTTPS + cookie

| Threat | Analysis |
|---|---|
| Tampering | **Relevant, as a consequence of [Web site Spoofing](#Web%20site).** On the network path TLS protects this flow (C7, D2a). The way to change it from inside zone A is to make the browser trust a certificate the attacker holds, which is the root row. |
| Information Disclosure | **Relevant, as a consequence of [Web site Spoofing](#Web%20site).** The cookie travels inside TLS, so reading it needs the same step as altering it. This route deserves emphasis in this stage: it reaches the live session cookie without the stored file, the app-bound key or the elevation service being involved at all. A design that protects data at rest does not protect it in use. |
| Denial of Service | **Relevant.** A program in zone A can block network access or change the proxy settings (C1). The user cannot browse; the asset is untouched. *Relies on:* [C1](#Conditions). |

**Threats recorded outside this table (3.2).** The attacker's two flows have no rows of their own: `copies file (ciphertext)` is the attack path of [Cookies DB Information Disclosure](#Cookies%20DB), and `refused - not Chrome` is the attack path of [Chrome Spoofing](#Chrome) - the request the service turns down. Spoofing and Repudiation of the attacker itself are not analysed; they would be threats to the adversary. The remote site's accountability is D3 and the network path is D2.

**Reading this table against stages 1 and 2.** Four rows carry the comparison. [Cookies DB Information Disclosure](#Cookies%20DB) went from the entire attack to nothing usable. [Local State Information Disclosure](#Local%20State) went from the first step of a successful attack to a dead end, without the file changing at all. [Chrome Elevation of Privilege](#Chrome) went from not relevant to critical, because the browser now holds something worth stealing. And [Elevation service Elevation of Privilege](#Elevation%20service) is new: a threat that exists only because the design exists.

**Mitigations.**

- **Record refused requests as evidence, outside the account.** Addresses [Elevation service Repudiation](#Elevation%20service) and, through it, [User Repudiation](#User) and [Chrome Repudiation](#Chrome). This is the cheapest unrealised gain in the design, and it is nearly realised already: the service sees every attempt and writes a warning line for one kind of refusal (C10). What is missing is that the line is a developer's log rather than a record the user's account cannot edit, and that the other refusals leave nothing at all.
- **Keep the service's interface small.** Addresses [Elevation service Elevation of Privilege](#Elevation%20service). Re-checking the caller on every request is already done (C14); keeping the interface narrow is the part still worth asking about. Neither removes the row, but together they are what keep the trade favourable.
- **Authenticate `Local State` to the browser.** A check value the browser can recompute, so a swapped wrapped key is refused. Addresses [Local State Tampering](#Local%20State) and [reads wrapped key Tampering](#reads%20wrapped%20key), which this design left exactly as stage 2 had them - though here, for the first time, there is a key the attacker cannot reach to compute it with.
- **Rate-limit requests to the service.** Addresses [Elevation service Denial of Service](#Elevation%20service) and [unwrap key (verified) Denial of Service](#unwrap%20key%20%28verified%29), and protects the value of any record kept under the first mitigation.
- **Reduce the time the key and the plaintext spend in browser memory.** Does not close [Chrome Information Disclosure](#Chrome) or [Chrome Elevation of Privilege](#Chrome) - nothing in this architecture does - but it narrows the window, and those rows are now the main remaining path.

### Conditions

| Condition | Threat/element pairs relying on it, and other analyses that depend on it |
|---|---|
| **C1.** Every program the user runs, including the browser and the attacker's, executes under the same Windows account at medium integrity, with the same file permissions and no barrier between them. Checkable: compare the account and integrity level of the browser and of any other program the user runs. | [User Spoofing](#User), [Chrome Spoofing](#Chrome), [Chrome Tampering](#Chrome), [Chrome Repudiation](#Chrome), [Chrome Information Disclosure](#Chrome), [Chrome Denial of Service](#Chrome), [Local State Tampering](#Local%20State), [Local State Denial of Service](#Local%20State), [Cookies DB Denial of Service](#Cookies%20DB), [browses Tampering](#browses), [browses Information Disclosure](#browses), [browses Denial of Service](#browses), [read / write (enc.) Denial of Service](#read%20/%20write%20%28enc.%29), [HTTPS + cookie Denial of Service](#HTTPS%20+%20cookie). |
| **C2.** Cookie values are stored as ciphertext under the app-bound key, encrypted before writing and decrypted after reading. Checkable: read the stored column and confirm it is not plaintext. | [Cookies DB Tampering](#Cookies%20DB), [Cookies DB Information Disclosure](#Cookies%20DB), [read / write (enc.) Information Disclosure](#read%20/%20write%20%28enc.%29). |
| **C3.** The app-bound key is held in `Local State` in wrapped form and can be unwrapped only by the elevation service. Checkable: inspect the file, and confirm that no user-scope call unwraps it. | [Local State Tampering](#Local%20State), [Local State Information Disclosure](#Local%20State), [Local State Denial of Service](#Local%20State), [reads wrapped key Information Disclosure](#reads%20wrapped%20key). |
| **C4.** The elevation service verifies the identity of the calling executable before releasing the key, and refuses a caller that is not the browser. Checkable: call the interface from another program and observe the refusal. | [Chrome Spoofing](#Chrome), [DPAPI (SYSTEM scope) Spoofing](#DPAPI%20%28SYSTEM%20scope%29), [Local State Information Disclosure](#Local%20State), [Cookies DB Tampering](#Cookies%20DB), [Cookies DB Information Disclosure](#Cookies%20DB), [read / write (enc.) Tampering](#read%20/%20write%20%28enc.%29), [reads wrapped key Information Disclosure](#reads%20wrapped%20key). |
| **C5.** The caller check is a check of **the directory the caller runs from**, not of executable identity. **Verified 2026-12-16** against Chromium's `chrome/elevation_service` source: `ValidateData` compares the stored path against the caller's, and the path is first put through `MaybeTrimProcessPath`, which drops the file name when it ends in `.exe` and strips an `Application`, `Temp` or version-numbered parent. `app.exe` and `app2.exe` in one directory therefore produce the same validation data. No signature or hash is checked. The strength of the check is exactly the write permission on that directory - which is C8, and why the two conditions have to be read together. | [Chrome Spoofing](#Chrome), [Local State Information Disclosure](#Local%20State). |
| **C6.** The elevation service runs as SYSTEM at high integrity, and its binary and machine-wide registration are writable only by administrators. Checkable: inspect the service configuration and the permissions on both. | [Elevation service Spoofing](#Elevation%20service), [Elevation service Tampering](#Elevation%20service), [Elevation service Information Disclosure](#Elevation%20service), [Elevation service Denial of Service](#Elevation%20service), [Elevation service Elevation of Privilege](#Elevation%20service). |
| **C7.** The connection to the remote site uses HTTPS and the browser validates the certificate chain. Checkable: inspect the connection and the browser's validation settings. | [Web site Spoofing](#Web%20site). |
| **C8.** The directory the caller check compares against is one this account can write to. **Checked on the analysis machine 2026-12-16:** Chrome was installed machine-wide, the service ran from `elevation_service.exe` under the versioned subdirectory of `C:\Program Files\Google\Chrome\Application`, and a write attempt against both `...\Google\Chrome` and `...\Chrome\Application` failed - the ACL grants write access only to TrustedInstaller, SYSTEM and Administrators. So the condition is **false here**, and the check holds. Under a per-user installation it would be true, and the check would be defeated by writing a file. To be checked per machine. | [Chrome Spoofing](#Chrome). |
| **C9.** A process at this integrity level can add a certificate to the current user's root store. **Verified 2026-12-16:** the account owns `HKCU\Software\Microsoft\SystemCertificates\Root\Certificates` and holds Full Control of it. | [Web site Spoofing](#Web%20site). |
| **C10.** The service records a refused request, but not in a form that serves as evidence. **Verified 2026-12-16** in the same source: a path mismatch emits one `SYSLOG(WARNING)` naming the caller's path, and that is all - no metric, no event-tracing record, and the other validation failures emit nothing at all. Enough for a developer reading a service log, not enough for the user to establish what happened. | [User Repudiation](#User), [Elevation service Repudiation](#Elevation%20service), [Elevation service Denial of Service](#Elevation%20service), [DPAPI (SYSTEM scope) Repudiation](#DPAPI%20%28SYSTEM%20scope%29). |
| **C11.** In zone A no element keeps a record of which process performed an action that the account itself cannot edit. Checkable: look for an append-only or integrity-protected log in the user's session; there is none. | [User Repudiation](#User), [Chrome Repudiation](#Chrome). |
| **C12.** Whether COM activation of the service can be redirected by a per-user registration. **Partly established 2026-12-16:** the service is registered machine-wide as an AppID (`{708860E0-F641-4611-8895-7D867DD3675B}`) whose `LocalService` value names the Windows service, and the CLSID key carries only that AppID. The account can create per-user class registrations - it holds Full Control of `HKCU\Software\Classes\CLSID` and already has 55 subkeys there - so the precondition is present. Whether a per-user entry would actually take precedence for this activation was **not** tested, because testing it means hijacking a live COM registration. Still to verify. **(to verify)** | [Elevation service Spoofing](#Elevation%20service), [unwrap key (verified) Denial of Service](#unwrap%20key%20%28verified%29). |
| **C13.** The cookie values are protected with authenticated encryption, so a modified ciphertext fails to decrypt rather than decrypting to something else. Checkable: alter a stored value and observe the failure. | [Cookies DB Tampering](#Cookies%20DB), [Cookies DB Information Disclosure](#Cookies%20DB), [read / write (enc.) Tampering](#read%20/%20write%20%28enc.%29). |
| **C14.** The service re-checks the caller on every request rather than once per connection. **Verified 2026-12-16** in the same source: `DecryptData` calls `GetCallingProcess` and `ValidateData` on each invocation, inside a `ScopedClientImpersonation` scope, and nothing caches the result for a connection. | [Elevation service Elevation of Privilege](#Elevation%20service). |
| **D1.** Host and platform analysis: (a) the account cannot escalate to administrator or SYSTEM; a medium-integrity process cannot read the memory of, write to, or make calls as a SYSTEM process; and it cannot read a Windows elevation prompt; (b) file permissions keep other Windows accounts out of this user's profile. | (a): [Elevation service Spoofing](#Elevation%20service), [Elevation service Tampering](#Elevation%20service), [Elevation service Information Disclosure](#Elevation%20service), [DPAPI (SYSTEM scope) Spoofing](#DPAPI%20%28SYSTEM%20scope%29), [DPAPI (SYSTEM scope) Tampering](#DPAPI%20%28SYSTEM%20scope%29), [DPAPI (SYSTEM scope) Repudiation](#DPAPI%20%28SYSTEM%20scope%29), [DPAPI (SYSTEM scope) Information Disclosure](#DPAPI%20%28SYSTEM%20scope%29), [DPAPI (SYSTEM scope) Denial of Service](#DPAPI%20%28SYSTEM%20scope%29), [DPAPI (SYSTEM scope) Elevation of Privilege](#DPAPI%20%28SYSTEM%20scope%29), [Local State Information Disclosure](#Local%20State), [Cookies DB Information Disclosure](#Cookies%20DB), [browses Information Disclosure](#browses), [SYSTEM DPAPI Tampering](#SYSTEM%20DPAPI), [SYSTEM DPAPI Information Disclosure](#SYSTEM%20DPAPI), [SYSTEM DPAPI Denial of Service](#SYSTEM%20DPAPI). (b): [Cookies DB Information Disclosure](#Cookies%20DB). |
| **D2.** Boundary analysis of the `HTTPS + cookie` flow: (a) TLS protects the flow against an attacker on the network path; (b) the remote site accepts the session cookie as proof of identity. | (a): [Web site Spoofing](#Web%20site). (b): [Web site Repudiation](#Web%20site). |
| **D3.** The remote site's own analysis: what it logs, and whether it can detect a session cookie presented from a different machine. In this design it is the last place the theft can be noticed. | [Web site Repudiation](#Web%20site). |

## Assume-breach review

### Why this review matters here, and did not before

In stages 1 and 2 this section was nearly empty: the attacker already ran code under the zone's identity, so there was almost nothing left to remove. This design is different. Its central mechanism is not a secret but a privilege boundary, and seventeen rows above are judged not relevant because the attacker cannot cross it. Removing that exclusion is therefore not an academic exercise - it is the design's own stated limit. The authors of the scheme say as much: the aim is to raise the cost and the visibility of the attack, not to claim it is impossible.

Note also that this review is not hypothetical. One relevant row in the main table, [Elevation service Elevation of Privilege](#Elevation%20service), is precisely the path by which the attacker would reach the position assumed here.

### Scenario (assume-breach)
As the main scenario, with one change: the attacker holds administrator rights, or SYSTEM, whether by local escalation, by a flaw in the elevation service, or because the user ran the program elevated. It can now read and write the memory of any process, call SYSTEM-scope DPAPI directly, and modify the elevation service and its registration.

### Analysis (assume-breach)
Seventeen rows in the main table were judged not relevant. Thirteen of them rested on D1a and change here. Rather than restate them one by one, the table gives the four that carry the argument; the rest - the remaining `DPAPI (SYSTEM scope)` rows, the three `SYSTEM DPAPI` flow rows and `Elevation service` Tampering - all fail for the same single reason, that zone B is no longer out of reach, and are not repeated.

| Element | Threat | Analysis |
|---|---|---|
| Local State | Information Disclosure | **Relevant.** The attacker reads the wrapped key as before, and now unwraps it: at SYSTEM it can call SYSTEM-scope DPAPI itself, without going near the elevation service or its caller check. The file is unchanged; what changed is that the answer to "who may unwrap this" now includes the attacker. *Original case relied on:* [C4](#Conditions), [C5](#Conditions), [D1a](#Conditions). |
| Cookies DB | Information Disclosure | **Relevant, as a consequence of [Local State Information Disclosure](#Analysis%20%28assume-breach%29).** With the key, copying the file yields the cookies, exactly as in stages 1 and 2. The headline result of the main analysis is undone, and by the same three-step attack stage 2 suffered. *Original case relied on:* [C4](#Conditions), [D1a](#Conditions). |
| Elevation service | Information Disclosure | **Relevant.** At SYSTEM the attacker reads the service's memory, or simply replaces it. The caller check becomes advice: the component that enforces it is under the attacker's control. *Original case relied on:* [C6](#Conditions), [D1a](#Conditions). |
| Elevation service | Spoofing | **Relevant.** The impostor in the main analysis could receive the browser's request but not answer it. Now it can: it reaches SYSTEM-scope DPAPI, so it can both answer the browser convincingly and keep the key. *Original case relied on:* [C6](#Conditions), [D1a](#Conditions). |

Four of the seventeen do **not** change, and they are worth naming because they are what survives: `read / write (enc.)` Information Disclosure and `reads wrapped key` Information Disclosure still carry only ciphertext across those flows, and `Cookies DB` Tampering still requires the key rather than privilege - the attacker now has the key, so the row changes in practice through the row above it, but the cryptography itself has not failed. `DPAPI (SYSTEM scope)` Elevation of Privilege remains a matter for the host analysis. The distinction is the useful one for a class: the cryptography never breaks in any of these three stages. What breaks, every time, is who is allowed to ask for the key.

Every relevant row in the main table is unchanged here, and for the reason given in the earlier stages: they were already reached with the attacker running freely in zone A. Administrator rights add persistence, reach across accounts, and the ability to edit records - they add nothing to attacks that already worked.

### Conditions (assume-breach)
| Condition | Status under assume-breach |
|---|---|
| C1 (one account, medium integrity) | **Still holds** as a description, and still protects nothing. |
| C2, C13 (encryption and its integrity) | **Still hold.** The cryptography is unaffected by the attacker's privilege, and still defeats an attacker who has the file but neither the key nor the machine. |
| C4, C5 (the caller check) | **No longer hold in any useful sense.** The check still runs, but the attacker can bypass the service entirely, or modify the component performing the check. A control is only as strong as the privilege of whoever may edit it. |
| C6 (the service is administrator-protected) | **No longer holds.** This condition *is* the exclusion, stated as a permission. |
| C10 (the service records refusals) | **Holds only in part**, and this is the sharpest loss. A record kept on the machine by a service the attacker now controls proves nothing. Detection that matters has to leave the machine. |
| D1a (no escalation) | **No longer holds.** This is the exclusion removed, and seventeen rows above depend on it. |

**Key insight.** This design converts a problem of secrecy into a problem of privilege, and that is a real improvement, because privilege is something an operating system can actually enforce while "a key only this program may use" is not. But the improvement is exactly as large as the privilege boundary is strong, and no larger. Stage 2 failed because its key was behind a boundary that the attacker was already inside; stage 3 succeeds because its key is behind one the attacker is outside - and so the whole of the design's value rests on one question, which the main table does not assume away but records as a relevant threat: how hard is it to get from medium integrity to SYSTEM on this machine? Everything else in this report is downstream of that.

| Mitigation | Effect |
|---|---|
| Hold the key in hardware that will not export it | Survives an administrator who can read memory and files, since the key never exists in either. It does not survive one who can ask the hardware to use the key, so it raises the cost again rather than ending the argument - the same shape of improvement as this design made over stage 2. |
| Bind the session to the device at the server | Moves the defence off the machine entirely, which is the only move in this list the attacker's privilege cannot follow. A stolen cookie stops being worth stealing. |
| Send the record of refused requests off the machine | Restores what C10 loses here. Detection outside the attacker's reach is worth more than any on-machine log. |
| Reduce what the elevation service accepts, and re-check the caller each time | Attacks the escalation path itself ([C14](#Conditions)), which is the route by which this scenario is most likely to arise in the first place. |
| Require the user's own credential to unwrap | Protects against an attacker who holds the machine but not the user, which is a different attacker from the one in this model - worth saying so rather than counting it twice. |

## Residual risks

- **The design creates a privilege-escalation surface it did not have before.** A SYSTEM service that any program running as the user may call is, by construction, a route from medium integrity to SYSTEM if it is ever wrong. This is recorded as a relevant threat ([Elevation service Elevation of Privilege](#Elevation%20service)) rather than argued away, because section 4.2 forbids resting a judgement on the claim that a component has no flaws. It is a good trade - a certain loss exchanged for a contingent one - and it is still a trade, and it is the one thing the design added to the attack surface rather than removed from it.
- **Everything the design achieves rests on one dependency.** Seventeen rows are not relevant, and thirteen of them depend on D1a. The assume-breach review above is not a formality here: it is the design's own stated limit, and its authors say so.
- **The asset is still reachable through the browser.** [Chrome Information Disclosure](#Chrome), [Chrome Tampering](#Chrome) and [Chrome Elevation of Privilege](#Chrome) remain open and are now the main path. The design narrowed the attack to one route and defended that route well; the attacker's answer is to take the route that was never closed. Expect the attack to move from copying files to injecting into browsers, which is noisier and more detectable - which is precisely the improvement claimed.
- **Availability was not addressed at all.** [Local State Denial of Service](#Local%20State), [Cookies DB Denial of Service](#Cookies%20DB) and [Elevation service Denial of Service](#Elevation%20service) are all open. An attacker who cannot read the cookies can still destroy them, and a protection that can be made to fail is a protection users may be provoked into turning off.
- **The caller check is a directory check** (C5, verified). It does not establish who is calling. It holds wherever the browser's directory is closed to the attacker and nowhere else, which makes a machine-wide installation (C8) part of the security argument rather than a packaging detail. Under a per-user installation the attacker defeats the central mechanism by writing a file, without touching the browser at all.
- **One condition remains unverified** (C12). Whether a per-user COM registration can take the service's place was not tested, because testing it means hijacking a live registration. The precondition is present: the account can create such registrations.

