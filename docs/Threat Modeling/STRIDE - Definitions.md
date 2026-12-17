# STRIDE definitions 

## STRIDE-per-element: which threats apply to which element

| Element | S | T | R | I | D | E |
|---|---|---|---|---|---|---|
| External Entity | ✔ | | ✔ | | | |
| Process | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ |
| Data Store | | ✔ | ✔* | ✔ | ✔ | |
| Data Flow | | ✔ | | ✔ | ✔ | |

\* Only when the data store is an audit or log store.

A threat belongs to the element **where the weakness is**, not to the element the attack passes through. Two examples:

- Crafted input sent over a legitimate channel exploits the *receiving process*, so it's a Process threat.
- A Data Flow threat needs something to happen to the data *while it travels* ()read, changed, replayed, dropped or delayed).

---

## 1. Spoofing

* Spoofing is when a malicious person or program pretends to be another user, system or process in order to get access or act with someone else's identity.
* It breaks the **Authentication** property.
* The main controls are strong authentication of users, services and endpoints: multi-factor authentication (MFA), mutual TLS, signed tokens, and checking that a server's identity is real.

**Applies to:** Processes and External Entities.

| Element | Example |
|---|---|
| Process | **Ex. 1: Taking over a local endpoint.** A rogue process grabs the port, named pipe or service name that a legitimate service normally uses, for example while that service restarts. Clients then connect to it and send it their requests and secrets. |
| Process | **Ex. 2: Faking a server on the network.** An attacker uses forged ARP replies, DNS records or IP addresses to pose as a legitimate server, so clients connect to the attacker's machine. |
| Process | **Ex. 3: Stolen or forged service identity.** A rogue or compromised component uses a stolen service-account credential, or forges a workload token, to call other services as a trusted daemon. |
| Process | **Ex. 4: Registering as a trusted service.** In an environment where services find each other through a registry (Consul, Kubernetes DNS), an attacker registers a fake instance under a legitimate service's name. Calls between services get sent to it. |
| External Entity | **Ex. 1: Credential theft / account takeover.** An attacker obtains a user's username and password (through phishing, credential stuffing or a data breach) and logs in as that user. |
| External Entity | **Ex. 2: Session hijacking.** An attacker steals a session cookie or bearer token and uses it as the legitimate user, without logging in at all. |
| External Entity | **Ex. 3: Impersonating an API client.** A malicious party uses a stolen API key, OAuth client secret or client certificate to call the backend as an authorised partner integration. |
| External Entity | **Ex. 4: Misuse of another person's identity.** A user lends their credentials to someone who isn't authorised, or an insider uses a colleague's account. The actions are then recorded against the victim. |

For **External Entities**, ask: how strong is the login, and how are sessions and tokens protected? For **Processes**, ask: how do clients know they're talking to the real service, and how does the service know who its callers are? Look at mutual TLS, certificate pinning, workload identity and access to the service registry.

---

## 2. Tampering

Tampering is unauthorised modification of data or code, which breaks the **Integrity** property. It can affect:
- data at rest (databases, files, caches);
- data in transit (packets, messages);
- the code, memory or decision logic of a running process.

The main defences are digital signatures, MACs, authenticated encryption, access controls on stored data and code, server-side recalculation and validation, and replay protection.

**Applies to:** Processes, Data Stores and Data Flows.

| Element | Example |
|---|---|
| Process | **Ex. 1: Trusting values the client sends.** The client sends `price=0` in a hidden field or in the API request, and the server uses it as-is instead of recalculating it. The client is entitled to send whatever it likes; the flaw is that the server trusts a value it should work out itself. A field such as `role=admin` is Elevation of Privilege instead (see EoP Ex. 2). |
| Process | **Ex. 2: Memory corruption.** A buffer overflow, use-after-free or unsafe deserialization lets an attacker overwrite critical variables, object state or control data such as return addresses and function pointers. This changes what the process decides or does. It often goes together with Elevation of Privilege, because the attacker gains control of execution. An attacker who already has a foothold on the host can get the same effect by injecting code into the process (DLL injection, process hollowing). |
| Process | **Ex. 3: Planting code that the process will run.** A file-upload or path-traversal flaw lets an attacker write a script, plugin or library into a folder that the process loads code from, so the process runs the attacker's code. |
| Process | **Ex. 4: Injection that changes how input is processed.** Unvalidated input such as an SQL fragment, template expression or command argument reaches a process that puts it into a query or command. The structure of the query or command changes, so the process does something different from what was intended. |
| Data Store | **Ex. 1: Directly changing database records.** An attacker with stolen database credentials, or using SQL injection, writes straight to the database. They change transactions, permissions or balances without going through the application's checks. |
| Data Store | **Ex. 2: Changing configuration files or the registry.** An attacker edits configuration files, registry keys or environment files, for example to point the database connection somewhere else or turn off security checks. |
| Data Store | **Ex. 3: Changing or deleting logs.** An attacker edits or deletes log records to hide an intrusion or create false evidence. This also enables Repudiation. |
| Data Store | **Ex. 4: Cache poisoning.** An attacker puts malicious content into a shared cache (Redis, an HTTP cache, a DNS cache). Later requests read the poisoned data. |
| Data Flow | **Ex. 1: Changing data in transit (man-in-the-middle).** An attacker positioned on the network intercepts and changes data on an unprotected channel, for example the amount in a transfer, or the contents of a firmware update. |
| Data Flow | **Ex. 2: Replay.** An attacker records a valid message (for example a signed payment confirmation) and sends it again, causing the same effect twice. This only works **if there is no freshness check** (nonce, timestamp, sequence number). Replay doesn't change the message's content; it breaks freshness and ordering. Replaying an *authentication token* is Spoofing. |
| Data Flow | **Ex. 3: Changing an API response.** An attacker or a malicious proxy changes a backend's response (a balance, a permission list, a transaction result), so the client acts on false data. |
| Data Flow | **Ex. 4: Downgrading or stripping TLS.** An attacker on the network forces an unencrypted connection or a weak cipher (because HSTS is missing, or certificate checking is turned off). Once the channel has no integrity protection, they can change its messages. |

Tampering happens when a system assumes data or code won't be changed, or uses it without checking its integrity.
- **Processes:** never trust a value the server can work out itself, validate input for how it will actually be used, and use memory-safe code and safe deserialization.
- **Data Stores:** control who can write, protect configuration and code folders, and keep an audit trail.
- **Data Flows:** use integrity protection in transport (TLS with proper certificate checks, MACs, signatures) and replay protection.

---

## 3. Repudiation

Repudiation is when someone denies having done something and the system can't prove otherwise. It breaks the **Non-repudiation** property. The main defences are:
- secure logging that shows any tampering;
- strong authentication that ties each action to one specific identity;
- digital signatures;
- trusted timestamps.

**Applies to:** Processes and External Entities. Applies to Data Stores only when the store holds audit or log records. Doesn't apply to Data Flows: repudiation is about the endpoints of a flow, not the connection itself.

| Element | Example |
|---|---|
| Process | **Ex. 1: No audit record of privileged actions.** A process carries out sensitive operations (permission changes, financial transactions, data exports) without writing an audit record. An operator can later deny having done them. |
| Process | **Ex. 2: The audited process can write to its own audit log.** An attacker who compromises the process can delete or change entries and then deny the action. |
| Process | **Ex. 3: A shared account hides who acted.** Several components or users share one service account, so the logs only show that shared identity. |
| Process | **Ex. 4: Unreliable clocks.** Poor time synchronisation lets someone manipulate timestamps, or leaves it unclear *when* an action happened. The logs become weak evidence. |
| Data Store | **Ex. 1: The audit store isn't write-once.** The log store lets entries be changed or deleted, with no hash chaining and no external timestamps. Someone with access can quietly remove evidence. |
| Data Store | **Ex. 2: Flooding the log store.** An attacker generates enough log entries that the store wraps around or drops the records of their own actions. |
| Data Store | **Ex. 3: The audit trail is controlled by the people it audits.** The change log of a database is stored in that same database, and the database administrators whose actions it records can turn it off or edit it. A fraudulent change can then be denied. |
| Data Store | **Ex. 4: No trusted timestamps.** The log store accepts entries without timestamps that can be checked independently, so someone can claim an action happened at a different time. Timestamps prove *when*, not *who*; identity has to come from authentication. |
| External Entity | **Ex. 1: A user denies an action.** A user approves a payment or changes a configuration, then claims they never did it, and the system has no evidence. |
| External Entity | **Ex. 2: A shared account hides the real person.** Several people use one team login, so the logs can't show which of them carried out a prohibited action. |
| External Entity | **Ex. 3: No signed receipt for a high-value transaction.** There is no digital signature or non-repudiable receipt from the external party, so they can deny authorising the transaction. |
| External Entity | **Ex. 4: Account takeover followed by denial.** An attacker takes over an account and acts with it, and the real user rightly denies those actions. The root threat is Spoofing; the Repudiation threat is that weak authentication evidence means the system can't tell attacker activity from genuine activity. |

Repudiation is often the "forgotten" category because it doesn't directly cause data loss or a breach. Instead it removes accountability. It comes from a gap in the evidence: the action isn't logged, the log can be changed, or the action can't be tied to a specific identity.
- **Processes:** what is logged, and who can change the logs.
- **Data Stores (log stores):** log integrity, write-once storage, and separating the log from the people it audits.
- **External Entities:** strength of authentication and non-repudiable proof of transactions.

A useful test: if someone could credibly say "I didn't do that" and you couldn't prove otherwise, you have a Repudiation threat.

---

## 4. Information Disclosure

Information Disclosure is when people or processes see data they shouldn't, which breaks **Confidentiality**. It covers data in transit, data at rest and data in use (process memory). The main defences are:
- encryption in transit and at rest;
- strict permission checks for every object;
- secure coding (error handling, memory hygiene);
- least privilege and data minimisation.

**Applies to:** Processes, Data Stores and Data Flows. The key question is: how do I know that no one can see this data in transit, in use or at rest?

| Element | Example |
|---|---|
| Process | **Ex. 1: Error messages that say too much.** Error responses include stack traces, SQL fragments, file paths or configuration details. |
| Process | **Ex. 2: Memory disclosure.** An out-of-bounds read (for example Heartbleed) or uninitialised memory returned in a response exposes secrets left in memory, such as passwords, keys or tokens. Core dumps can expose the same data. |
| Process | **Ex. 3: Debug interfaces left on.** In production, debug endpoints, admin APIs or documentation pages are reachable without logging in and show internal state or configuration. |
| Process | **Ex. 4: Sensitive data written to logs.** The process logs passwords, tokens, personal data or full card numbers, and too many people can read those logs. |
| Process | **Ex. 5: Missing per-object permission check (IDOR, insecure direct object reference).** The API returns a record identified by an ID in the request without checking that the caller is allowed to see it. An attacker can read other users' data by changing the ID. |
| Data Store | **Ex. 1: Missing or misconfigured permissions.** Database tables, file shares or storage buckets (for example S3) are publicly readable or have weak access settings. |
| Data Store | **Ex. 2: Data stored unencrypted.** User tables, backups or configuration files are stored in plain text, so anyone who obtains a disk image or backup can read them. |
| Data Store | **Ex. 3: Least privilege not applied.** The application's database account can read every table, so any injection flaw can reach all of them. This doesn't cause a leak by itself; it makes any other weakness far more damaging. |
| Data Store | **Ex. 4: A copy of the data skips the original's permissions.** A search index, log aggregator or cache holds sensitive data but doesn't apply the same permission rules as the main database. |
| Data Flow | **Ex. 1: Unencrypted channel.** HTTP, plain TCP or unencrypted gRPC carries credentials and tokens that can be captured by listening on the network. |
| Data Flow | **Ex. 2: Secrets in URLs.** Tokens or personal data put in URL query parameters end up in browser history and in proxy and server access logs. The leak happens at those endpoints and logs, but it's prevented by how the data flow is designed. |
| Data Flow | **Ex. 3: Weak or downgraded TLS.** Outdated protocol versions, weak ciphers or turned-off certificate checks let someone listening on the network decrypt the traffic, or act as a man in the middle. |
| Data Flow | **Ex. 4: Metadata leaks.** Even when the content is encrypted, message size, timing, DNS queries or the server name sent at connection start (SNI) can reveal sensitive facts, such as which medical service a user visits. |

Information Disclosure is often the "silent" category, yet leaked data can be worth more than any other kind of damage.
- **Processes:** error handling, memory handling, debug interfaces, logging, and permission checks on every object.
- **Data Stores:** encryption, access control, least privilege, and indirect copies (indexes, caches, backups).
- **Data Flows:** transport security (encryption, correct certificate checks) and limiting metadata.

Data that an attacker sends out of an already compromised system through a hidden channel (for example DNS tunnelling) is handled by detection and egress filtering. It isn't a weakness of the flow itself.

A practical principle: treat all data as if unauthorised people will see it, and prove at every layer that they can't.

---

## 5. Denial of Service

Denial of Service is when an attacker, or an accident, stops legitimate users from using the system, which breaks **Availability**. It can happen through:
- resource exhaustion (CPU, memory, connections, disk, threads);
- crashes, deadlocks, or failure of a component that has no backup.

The main defences are rate limiting, quotas, timeouts, input bounds, redundancy, graceful degradation, and auto-scaling **with spending limits**. Without limits, auto-scaling can turn a DoS into a runaway bill ("denial of wallet").

**Applies to:** Processes, Data Stores and Data Flows. External Entities aren't included: they're outside the system's control and aren't something the system has to protect.

| Element | Example |
|---|---|
| Process | **Ex. 1: No limit on resources a request can use.** User input sets object counts, array sizes or the number of loop iterations with no upper limit, exhausting memory or CPU. |
| Process | **Ex. 2: Crash on malformed input.** Malformed or malicious serialized data causes an exception that isn't handled, or an assertion that fails, and the process crashes. |
| Process | **Ex. 3: Resource leak.** Database connections, file handles or locks aren't released when errors occur. Repeated requests use up the pool. |
| Process | **Ex. 4: Algorithmic complexity attack.** Specially crafted input (hash collisions, deeply nested JSON, a regular expression that makes the matcher backtrack endlessly) makes processing time explode. |
| Data Store | **Ex. 1: Filling the database.** An attacker writes oversized or endless records until the disk is full. Writes then fail, or old data gets overwritten. |
| Data Store | **Ex. 2: Flooding the log store.** A flood of log entries fills the log store. Writes fail, or old entries are rotated out. If the system stops when it can't log, the whole service stops. |
| Data Store | **Ex. 3: Exhausting a shared cache.** Requests for huge numbers of different keys push legitimate entries out of the cache, so the backend takes the full load. |
| Data Store | **Ex. 4: Bloating the session store.** An attacker creates huge numbers of sessions, or very large ones, and uses up the session store's memory. |
| Data Flow | **Ex. 1: Flooding with traffic.** An attacker sends so much traffic that the link's bandwidth is used up and legitimate requests can't get through. |
| Data Flow | **Ex. 2: Slowloris / slow read.** An attacker keeps connections open by sending or reading data very slowly. The flow is the method of attack, but the resource used up is the endpoint's connection pool, so timeouts are needed at the receiving process. |
| Data Flow | **Ex. 3: Amplification / reflection.** An attacker sends requests with a forged source IP to services such as DNS or NTP, which send much larger responses to the target and flood its link. |
| Data Flow | **Ex. 4: Disrupting the path.** An attacker on the network drops packets selectively, injects TCP reset (RST) packets, or hijacks routes (BGP or DNS), so messages on the flow never arrive. |

**Teaching note.** DoS comes from resources that untrusted input can use up without limit, and from parts of the system that can fail with no backup.
- **Processes:** memory and loop limits, releasing resources, algorithm complexity, handling errors safely.
- **Data Stores:** capacity limits, quotas, and what happens when the store is full.
- **Data Flows:** rate limiting, timeouts, protection against amplification, and backup network paths.

A practical rule: any resource that client input can use up must have an upper limit, and any single component whose failure stops the service needs a backup plan.

---

## 6. Elevation of Privilege

Elevation of Privilege is when an attacker gains abilities, access or permissions beyond what they were legitimately given, which breaks **Authorization**. The main defences are:
- permission checks on the server for every operation and every object;
- running with least privilege;
- input validation and memory-safe code, which prevent escalation through injection or code execution;
- isolation (sandboxes, separate accounts, security domains).

**Applies to:** Processes only.

| Element | Example |
|---|---|
| Process | **Ex. 1: No server-side role check.** A standard user calls an admin-only endpoint (for example `/admin/refund`) that checks only that the caller is logged in, not that they're an admin. This is vertical escalation: a user gets admin rights. |
| Process | **Ex. 2: Relying on client-side controls or hidden UI elements.** The application hides admin buttons or disables fields in the browser and treats that as access control. The server doesn't check the caller's role again. An attacker using the browser's developer tools, an intercepting proxy (Burp Suite) or a direct API call can use the "hidden" function. |
| Process | **Ex. 3: Injection leading to command execution.** SQL or OS command injection lets an attacker run database or shell commands **as the process's own identity**. This reaches database-administrator or host-level access only if that identity already has those rights (see Ex. 4). |
| Process | **Ex. 4: A process with too many privileges.** A service runs as root, with a database account that has full rights, or with a cloud role that allows everything. Any flaw that gives code execution (buffer overflow, unsafe deserialization) hands all of those rights to the attacker. |

Elevation of Privilege is not listed for data stores because a data store doesn't run with a privilege level, it is not listed for data flows because a data flow is only a channel and escalation happens in the processes at either end. Unauthorised direct access to a database is an EoP in the process that holds the credentials or fails to check permissions: the data store is only the target.

Elevation of Privilege comes from broken permission logic, or from gaining code execution in a context with more privileges. The most common mistakes are:
1. relying on client-side controls;
2. checking that the user is logged in, but not their role or their right to each specific object;
3. running code with more privileges than it needs;
4. memory-unsafe or injectable code that turns input into code execution.

A practical rule: before every sensitive operation, the server must answer two questions. "Who are you?" (authentication) and "Are you allowed to do this to this specific resource?" (authorization). Then limit what an attacker could gain if both checks were bypassed.
