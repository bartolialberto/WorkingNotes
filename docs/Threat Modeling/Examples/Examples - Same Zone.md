## Key question: how to reason within a trust zone

**Scenario**: two processes and a data flow **in the same trust zone**, an external actor connected to one of the processes, and two data stores that **only P2** can reach, in the same zone:

- **D_app** holds the application data;
- **D_audit** holds the audit records.

![Same Zone Threat Dragon.png](Same Zone Threat Dragon.png)

**Attacker model**: the attacker is **outside** the zone. An attacker who already runs code under the zone's identity is **out of scope**. Each case lists the assumptions for keeping the attacker outside the zone. The end of the document revisits the case where the exclusion fails.

**Key question**: which STRIDE threats apply to the elements *inside* the zone. 

Each case has three parts:

- **Scenario**: the design being analysed;
- **Analysis**: the threat table (only for P1, P2 and DF_12);
- **Conditions**: what the "not relevant" judgements rely on:

    - A **design condition** that can be **checked** (by review, test or configuration);
    - A **dependency** on another analysis (a finding in that analyses reopens this judgement).
 
 The following are not analysed (they are meant to be analysed **separately**):

  -  the **boundary analysis**: A, DF_A1, and the threats A poses directly to P1 (login bypass, bugs in P1's own request handling);
  - the **data-store analysis**: D_app, D_audit and their flows (DF_2A, DF_2U);
  - **host and platform security**: the container, the OS account, images, operator access.

---

## Case 1: separate OS processes

<a id="case-1a"></a>

### Case 1a: all threats judged not relevant

#### Scenario

- Both processes run in a dedicated container under one service account, `svc-orders`, maintained by one team.
- **A** is a customer's browser.
- **P1** is `checkout-api`. It:

    - logs the user in (so it holds the session-signing key);
    - validates the order;
    - computes the total itself;
    - turns each order into a **fixed internal record**: `order_id` (a UUID that P1 generates), `user_id` (from the verified session), `action` (one value from a fixed list), `amount_cents` (a bounded integer) and `currency` (one value from a fixed list). No free text from A goes any further;
    - waits for P2's acknowledgement with a timeout, using a bounded queue, and fails the request cleanly if P2 doesn't answer.

- **P2** is `ledger-writer`. For each record it:

    - **checks the record against the fixed schema** (types, ranges, allowed values) and rejects anything outside it;
    - writes the ledger entry to **D_app** with parameterised queries;
    - appends an audit entry to **D_audit** (verified `user_id`, `order_id`, action, amount, P2's own timestamp, outcome);
    - acknowledges the record to P1 with a status code only.

    The work per record is constant. If the audit write fails, the ledger write is rolled back and P2 returns an error.

- **D_app / D_audit**: only P2 holds their credentials, and P1 has none. P2's database role can only **insert** into D_audit (no update, no delete).
- **DF_12** is a `socketpair()` created by a supervisor process. Only these two processes can use it.

#### Analysis

| Element | Threat | Analysis |
|---|---|---|
| <a id="c1a-p1-s"></a>P1 | Spoofing | **Not relevant.** Nothing can pose as P1 towards P2: the channel is an unnamed socket pair and nothing else runs in the container. Doing so would require running code as `svc-orders`, which the attacker model excludes. (Impersonating P1 towards A is a boundary threat, covered by TLS on DF_A1.) *Relies on:* [C4](#c1a-c4), [D1a](#c1a-d1), [D2](#c1a-d2). |
| <a id="c1a-p1-t"></a>P1 | Tampering | **Not relevant.** The only thing P1 receives from inside the zone is P2's fixed-format status code. P2 has no way to change P1's logic, state or code. *Relies on:* [C7](#c1a-c7), [D2](#c1a-d2). |
| <a id="c1a-p1-r"></a>P1 | Repudiation | **Not relevant.** P1 ties every record to the identity from the verified session and changes nothing except through P2. P2 writes an audit entry for every record before acknowledging it, so every action P1 takes on a user's behalf is attributable. *Relies on:* [C1](#c1a-c1), [C5](#c1a-c5), [C6](#c1a-c6), [D1b](#c1a-d1). |
| <a id="c1a-p1-i"></a>P1 | Information Disclosure | **Not relevant.** P1 has no store credentials, and P2 returns only status codes, never stored data. P1 has nothing from D_app or D_audit that it could leak to A. *Relies on:* [C5](#c1a-c5), [C7](#c1a-c7). |
| <a id="c1a-p1-d"></a>P1 | Denial of Service | **Not relevant.** P1 waits for P2 with a timeout and a bounded queue, and fails quickly if P2 is slow or down. A supervisor restarts P2. Flooding P1 is a boundary threat, handled by rate limits. *Relies on:* [C8](#c1a-c8), [D1c](#c1a-d1). |
| <a id="c1a-p1-e"></a>P1 | Elevation of Privilege | **Not relevant from inside the zone.** P1 only interprets status codes from P2, so nothing on DF_12 can make it run code or do more than its job. Both processes have the same OS privileges. **Escalation from A into P1** is a boundary threat. This row, and the attacker-model exclusion as a whole, depend on the boundary analysis finding no route for A to code execution in P1. If such a route exists, A runs as `svc-orders` and [Case 1a revisited](#case-1a-revisited) applies. *Relies on:* [C7](#c1a-c7), [D1a](#c1a-d1). |
| <a id="c1a-p2-s"></a>P2 | Spoofing | **Not relevant.** Nothing can pose as P2 towards P1 (for example, acknowledging orders without recording them): the channel is closed, and running code as `svc-orders` is excluded. *Relies on:* [C4](#c1a-c4), [D1a](#c1a-d1), [D2](#c1a-d2). |
| <a id="c1a-p2-t"></a>P2 | Tampering | **Not relevant.** *Structural tampering:* P2 checks every record against the fixed schema, uses only parameterised queries, and has no parser or interpreter for A's content. So no value on DF_12 can change P2's logic or the structure of what it writes, **whatever P1 sends**. *Semantic tampering* (a value that is valid but wrong, such as an incorrect amount or identity) depends on P1's boundary checks and is recorded with the boundary threats on P1. *Relies on:* [C2](#c1a-c2), [C3](#c1a-c3), [D1b](#c1a-d1). |
| <a id="c1a-p2-r"></a>P2 | Repudiation | **Not relevant.** Every ledger write has a matching audit entry carrying the verified identity and P2's own timestamp. The two writes succeed or fail together. P2's role can't change past entries. Whether anyone else can alter D_audit is a question for the data-store analysis. *Relies on:* [C6](#c1a-c6), [D1b](#c1a-d1), [D3](#c1a-d3). |
| <a id="c1a-p2-i"></a>P2 | Information Disclosure | **Not relevant.** P2 returns only status codes and logs only IDs, and the record holds no personal data beyond IDs and an amount. The store credentials in P2's memory could only be read by code running as `svc-orders`, which is excluded. *Relies on:* [C1](#c1a-c1), [C7](#c1a-c7), [D1a](#c1a-d1), [D2](#c1a-d2). |
| <a id="c1a-p2-d"></a>P2 | Denial of Service | **Not relevant.** Records have a fixed size and constant processing cost, and database calls have timeouts and connection-pool limits. Volume is capped by P1's boundary rate limits, and a supervisor restarts P2. A store filling up is a data-store threat. *Relies on:* [C2](#c1a-c2), [C8](#c1a-c8), [D1c](#c1a-d1), [D3](#c1a-d3). |
| <a id="c1a-p2-e"></a>P2 | Elevation of Privilege | **Not relevant.** A's input has no route to code execution in P2: P2 enforces the schema itself and has no parser or interpreter. There **is** a privilege difference: P2 holds the store credentials and P1 doesn't. But the only way to use them is the fixed record interface, which offers exactly the operation P1 is supposed to request. That interface stops protecting anything if an attacker runs code as `svc-orders` (see [Case 1a revisited](#case-1a-revisited)). *Relies on:* [C2](#c1a-c2), [C3](#c1a-c3), [C5](#c1a-c5), [D1a](#c1a-d1), [D2](#c1a-d2). |
| <a id="c1a-df12-t"></a>DF_12 | Tampering | **Not relevant.** The data goes through a kernel socket pair, never over a network, and only the two endpoints can use it. Changing it in transit would require code running as `svc-orders`. *Relies on:* [C4](#c1a-c4), [D1a](#c1a-d1), [D2](#c1a-d2). |
| <a id="c1a-df12-i"></a>DF_12 | Information Disclosure | **Not relevant.** Only the two endpoints can read the channel, and the data on it is minimal (IDs, action, amount). *Relies on:* [C1](#c1a-c1), [C4](#c1a-c4), [D1a](#c1a-d1), [D2](#c1a-d2). |
| <a id="c1a-df12-d"></a>DF_12 | Denial of Service | **Not relevant.** Only P1 can write to the flow, its rate is capped at the boundary, and a full socket buffer shows up as a timeout that P1 handles. *Relies on:* [C4](#c1a-c4), [C8](#c1a-c8), [D1c](#c1a-d1). |

#### Conditions

| Condition | Threat/element pairs relying on it, and other analyses that depend on it |
|---|---|
| <a id="c1a-c1"></a>**C1.** P1 sends only the fixed record (`order_id`, verified `user_id`, `action`, `amount_cents`, `currency`); no free text from A goes further. | [P1 Repudiation](#c1a-p1-r), [P2 Information Disclosure](#c1a-p2-i), [DF_12 Information Disclosure](#c1a-df12-i). |
| <a id="c1a-c2"></a>**C2.** P2 checks every record against the fixed schema (types, ranges, allowed values) and rejects anything outside it. | [P2 Tampering](#c1a-p2-t), [P2 Denial of Service](#c1a-p2-d), [P2 Elevation of Privilege](#c1a-p2-e). It makes P2's structural safety independent of P1. |
| <a id="c1a-c3"></a>**C3.** P2 uses only parameterised queries on both stores and has no parser, template engine or interpreter for A's content. | [P2 Tampering](#c1a-p2-t), [P2 Elevation of Privilege](#c1a-p2-e). *Also relied on by:* the data-store analysis of D_app (injection into the store). |
| <a id="c1a-c4"></a>**C4.** DF_12 is a `socketpair()` created by the supervisor; nothing else runs in the container. | [P1 Spoofing](#c1a-p1-s), [P2 Spoofing](#c1a-p2-s), [DF_12 Tampering](#c1a-df12-t), [DF_12 Information Disclosure](#c1a-df12-i), [DF_12 Denial of Service](#c1a-df12-d). |
| <a id="c1a-c5"></a>**C5.** Only P2 holds the store credentials; P1 has none and changes nothing except through P2; P2 offers only the record operation. | [P1 Repudiation](#c1a-p1-r), [P1 Information Disclosure](#c1a-p1-i), [P2 Elevation of Privilege](#c1a-p2-e). *Also relied on by:* the data-store analysis of D_app / D_audit (who can reach the stores). |
| <a id="c1a-c6"></a>**C6.** An audit entry for every ledger write, written before the acknowledgement, succeeding or failing together with it; P2's role on D_audit is insert-only; P2 sets its own timestamp. | [P1 Repudiation](#c1a-p1-r), [P2 Repudiation](#c1a-p2-r). *Also relied on by:* the data-store analysis of D_audit (Tampering, Repudiation). |
| <a id="c1a-c7"></a>**C7.** P2 returns only status codes to P1 and logs only IDs. | [P1 Tampering](#c1a-p1-t), [P1 Information Disclosure](#c1a-p1-i), [P1 Elevation of Privilege](#c1a-p1-e), [P2 Information Disclosure](#c1a-p2-i). |
| <a id="c1a-c8"></a>**C8.** Constant cost per record; database timeouts and pool limits in P2; bounded queue and timeout in P1; supervisor restarts P2. | [P1 Denial of Service](#c1a-p1-d), [P2 Denial of Service](#c1a-p2-d), [DF_12 Denial of Service](#c1a-df12-d). *Also relied on by:* the boundary analysis (P1's availability towards A). |
| <a id="c1a-d1"></a>**D1. Boundary analysis of DF_A1 → P1:** (a) no route for A to code execution in P1; (b) P1 binds the verified identity and computes correct values; (c) rate limits and timeouts at the boundary. | (a): [P1 Spoofing](#c1a-p1-s), [P1 Elevation of Privilege](#c1a-p1-e), [P2 Spoofing](#c1a-p2-s), [P2 Information Disclosure](#c1a-p2-i), [P2 Elevation of Privilege](#c1a-p2-e), [DF_12 Tampering](#c1a-df12-t), [DF_12 Information Disclosure](#c1a-df12-i), and the attacker-model exclusion itself. (b): [P1 Repudiation](#c1a-p1-r), [P2 Tampering](#c1a-p2-t) (semantic part), [P2 Repudiation](#c1a-p2-r). (c): [P1 Denial of Service](#c1a-p1-d), [P2 Denial of Service](#c1a-p2-d), [DF_12 Denial of Service](#c1a-df12-d). If (a) fails, [Case 1a revisited](#case-1a-revisited) applies. |
| <a id="c1a-d2"></a>**D2. Host and platform security:** no other code runs as `svc-orders` (no `exec` access into the container, no debugging shells, image integrity); core dumps turned off or protected. | [P1 Spoofing](#c1a-p1-s), [P1 Tampering](#c1a-p1-t), [P2 Spoofing](#c1a-p2-s), [P2 Information Disclosure](#c1a-p2-i), [P2 Elevation of Privilege](#c1a-p2-e), [DF_12 Tampering](#c1a-df12-t), [DF_12 Information Disclosure](#c1a-df12-i), and the attacker-model exclusion itself. If it fails, [Case 1a revisited](#case-1a-revisited) applies. |
| <a id="c1a-d3"></a>**D3. Data-store analysis of D_app / D_audit:** capacity, integrity of the stores, and who else (for example DBAs) can write to them. | [P2 Repudiation](#c1a-p2-r), [P2 Denial of Service](#c1a-p2-d). |

---

<a id="case-1b"></a>

### Case 1b: some threats judged relevant

#### Scenario

The same layout as [Case 1a](#case-1a), but P1 **passes A's data on** instead of turning it into a fixed record, and the stores are less well protected:

- P1 checks only the request's format and size. It forwards the raw JSON order to P2 over a Unix domain socket in a `0700` folder (still closed to other processes). The order includes `promo_code`, a free-text `note` and a `user_id` **copied from a request header**. P1 waits for P2 **with no timeout**, and passes P2's error messages back to A.
- P2 is `pricing-worker`. It:

    - turns the JSON back into objects with a library that handles polymorphic types;
    - builds its SQL query on D_app by pasting `promo_code` into it;
    - applies promotion rules whose cost grows with the number of line items;
    - writes the ledger to D_app and the audit entry to D_audit, using the forwarded `user_id`;
    - when it hits an error, writes the full order (including payment details) into D_audit as "error context", and returns the database error text to P1.

- **D_app / D_audit**: P2's database role has full rights on both stores, including update and delete on D_audit. A wider auditing team can read D_audit.

#### Analysis

| Element | Threat | Analysis |
|---|---|---|
| <a id="c1b-p1-s"></a>P1 | Spoofing | **Not relevant.** The channel is closed and nothing else runs in the container, so nothing can pose as P1 towards P2. *Relies on:* [C1](#c1b-c1), [D1](#c1b-d1), [D2](#c1b-d2). |
| <a id="c1b-p1-t"></a>P1 | Tampering | **Relevant, as a consequence of [P2 Elevation of Privilege](#c1b-p2-e).** A has no direct route to change P1. But once A gains code execution in P2, A runs as `svc-orders` and can change P1's files or memory. At that point "same account" gives no protection at all. |
| <a id="c1b-p1-r"></a>P1 | Repudiation | **Relevant.** P1 is where identity should be bound to each action, and it doesn't do that: it forwards a `user_id` that A supplied. No record can be tied to an authenticated user, and P1 keeps no record of its own. |
| <a id="c1b-p1-i"></a>P1 | Information Disclosure | **Relevant.** P1 returns P2's database error messages to A. These reveal table names, the query structure and, through injection, row data from D_app. |
| <a id="c1b-p1-d"></a>P1 | Denial of Service | **Relevant.** P1 waits on DF_12 with no timeout. When P2 is slow (see [P2 Denial of Service](#c1b-p2-d)), P1's connections pile up and the front end stops responding. The two processes don't fully share fate, but P1 has no protection against P2 failing. |
| <a id="c1b-p1-e"></a>P1 | Elevation of Privilege | **Relevant, as a consequence of [P2 Elevation of Privilege](#c1b-p2-e).** With code running as `svc-orders`, A can read `/proc/<P1>/environ` or P1's files and take the session-signing key. That lets A forge a session for any user. |
| <a id="c1b-p2-s"></a>P2 | Spoofing | **Not relevant.** The channel is closed, so nothing can pose as P2 towards P1. (The forwarded `user_id` lets A pose as another customer, but STRIDE-per-element files that as Spoofing of the external entity A. See the note below the table.) *Relies on:* [C1](#c1b-c1), [D1](#c1b-d1), [D2](#c1b-d2). |
| <a id="c1b-p2-t"></a>P2 | Tampering | **Relevant.** `promo_code` passes P1's format check and goes into P2's SQL query on D_app. The query's structure changes, and with full rights so does any price, ledger record or table. |
| <a id="c1b-p2-r"></a>P2 | Repudiation | **Relevant.** P2 writes audit entries using the unverified `user_id`, so the real customer can deny the order and the actual sender can't be identified. P2's role can also update and delete rows in D_audit, so the same injection can erase or rewrite audit entries. |
| <a id="c1b-p2-i"></a>P2 | Information Disclosure | **Relevant.** Error paths copy full orders, including payment details, into D_audit, which a wider audience can read. Injection can also read any table in D_app; the results come back through the error text that P1 relays. |
| <a id="c1b-p2-d"></a>P2 | Denial of Service | **Relevant.** Orders with many line items are cheap for P1 to accept but expensive for P2 to price, so a few requests keep P2's CPU busy. |
| <a id="c1b-p2-e"></a>P2 | Elevation of Privilege | **Relevant.** A crafted `note` or nested object exploits the polymorphic JSON handling and gives A code execution as `svc-orders`. A goes from anonymous customer to running code inside the zone, and gets P2's full rights on both stores. **This also breaks the attacker-model exclusion from inside the zone**, which is why [P1 Tampering](#c1b-p1-t) and [P1 Elevation of Privilege](#c1b-p1-e) are relevant as consequences. |
| <a id="c1b-df12-t"></a>DF_12 | Tampering | **Not relevant.** The socket is closed to other processes. The data on it is shaped by A, but A sent it as a legitimate input; it isn't changed in transit. If P2 is compromised, anything the attacker does to the data happens at that endpoint and is recorded under P2. *Relies on:* [C1](#c1b-c1), [C2](#c1b-c2), [D1](#c1b-d1), [D2](#c1b-d2). |
| <a id="c1b-df12-i"></a>DF_12 | Information Disclosure | **Not relevant** while the channel is closed, even though it now carries personal and payment data. If P2 is compromised, the flow's contents are exposed through that endpoint; that is recorded under P2. *Relies on:* [C1](#c1b-c1), [C2](#c1b-c2), [D1](#c1b-d1), [D2](#c1b-d2). |
| <a id="c1b-df12-d"></a>DF_12 | Denial of Service | **Relevant (same root cause as [P2 Denial of Service](#c1b-p2-d)).** The flow has no flow control beyond the socket buffer. P1 forwards every request as fast as the boundary allows, so when P2 slows down the buffer fills and P1's writes block. |

**Note.** A posing as another customer through the forwarded `user_id` is real, but STRIDE-per-element records it as Spoofing of the external entity A, with A's analysis. It shows up here only through its effects: [P1 Repudiation](#c1b-p1-r) and [P2 Repudiation](#c1b-p2-r).

<a id="c1b-loopback"></a>**Another possible trigger: a reachable channel.** If DF_12 were a loopback TCP port that other processes under the same account could reach, Spoofing of P1 and P2 and Tampering, Information Disclosure and Denial of Service on DF_12 would become relevant too, even if P2 were well written.

#### Conditions

| Condition | Threat/element pairs relying on it, and other analyses that depend on it |
|---|---|
| <a id="c1b-c1"></a>**C1.** DF_12 is a Unix domain socket in a `0700` folder; nothing else runs in the container. | [P1 Spoofing](#c1b-p1-s), [P2 Spoofing](#c1b-p2-s), [DF_12 Tampering](#c1b-df12-t), [DF_12 Information Disclosure](#c1b-df12-i). If it becomes a [reachable loopback port](#c1b-loopback), these four rows become relevant. |
| <a id="c1b-c2"></a>**C2.** Consequences of compromising P2 are recorded on P2 (and on P1 as "relevant, as a consequence"), not on DF_12. | [DF_12 Tampering](#c1b-df12-t), [DF_12 Information Disclosure](#c1b-df12-i). This is a recording convention, not a security property. It avoids counting the same threat twice. |
| <a id="c1b-d1"></a>**D1. Boundary analysis of DF_A1 → P1:** no route for A to code execution in P1. | [P1 Spoofing](#c1b-p1-s), [P2 Spoofing](#c1b-p2-s), [DF_12 Tampering](#c1b-df12-t), [DF_12 Information Disclosure](#c1b-df12-i). Note that [P2 Elevation of Privilege](#c1b-p2-e) already gives A that position through another route; fixing it is what turns the "relevant, as a consequence" rows back to "not relevant". |
| <a id="c1b-d2"></a>**D2. Host and platform security:** no other code runs as `svc-orders`. | [P1 Spoofing](#c1b-p1-s), [P2 Spoofing](#c1b-p2-s), [DF_12 Tampering](#c1b-df12-t), [DF_12 Information Disclosure](#c1b-df12-i). |

---

## Case 2: modules of one OS process

<a id="case-2a"></a>

### Case 2a: all threats judged not relevant

#### Scenario

- One service, written in a memory-safe language (Java, Go or safe Rust), **with no native code loaded** (no JNI, FFI or native libraries, confirmed by a dependency scan).
- **P1** is the `RequestHandler` module. It:

    - logs the user in;
    - validates the request;
    - builds an **immutable, typed value object**: `PlaceOrder(userId, items: list of at most 50 (sku from a fixed list, qty 1–99))`, where `userId` comes from the verified session.

- `PlaceOrder` belongs to P2's interface. **Its constructor enforces every invariant** (types, at most 50 items, allowed SKUs, quantity range), so no invalid instance can exist, whatever P1's code does.
- **P2** is the `OrderService` module. It:

    - works out the result with constant work per item;
    - stores the order in **D_app** through parameterised repository calls;
    - appends an audit entry to **D_audit** with an insert-only role;
    - turns every database error into a typed error code;
    - returns only `OrderResult(status, orderId)`.

- **D_app / D_audit**: only P2's data-access code holds the connection pools. Inside a single process this is a **code-structure rule, not a security boundary**: the credentials are in memory that the whole process shares. No judgement below relies on it.
- **DF_12** is an ordinary function call.

#### Analysis

| Element | Threat | Analysis |
|---|---|---|
| <a id="c2a-p1-s"></a>P1 | Spoofing | **Not relevant.** A function call isn't a claim of identity, and there's no channel anyone could connect to. *Relies on:* nothing beyond the in-process design. |
| <a id="c2a-p1-t"></a>P1 | Tampering | **Not relevant.** P2 returns only a typed result, and with no native code no data that P2 handles can corrupt P1's memory. *Relies on:* [C1](#c2a-c1), [C6](#c2a-c6). |
| <a id="c2a-p1-r"></a>P1 | Repudiation | **Not relevant.** P1 puts the verified `userId` into the value object, and P2 audits every state change made with it. *Relies on:* [C4](#c2a-c4), [C5](#c2a-c5), [D1b](#c2a-d1). |
| <a id="c2a-p1-i"></a>P1 | Information Disclosure | **Not relevant.** P2 returns only a status and an order ID, never stored data or raw database errors, so P1 has nothing from the stores that it could pass to A. *Relies on:* [C6](#c2a-c6). |
| <a id="c2a-p1-d"></a>P1 | Denial of Service | **Not relevant.** P1 and P2 share fate, but the cost per request is capped (at most 50 items, constant work each) and the boundary enforces rate limits and timeouts. *Relies on:* [C2](#c2a-c2), [C7](#c2a-c7), [D1c](#c2a-d1). |
| <a id="c2a-p1-e"></a>P1 | Elevation of Privilege | **Not relevant from inside the zone.** The modules have the same privileges, and nothing in DF_12 or the result can lead to code execution. **Escalation from A into P1** is a boundary threat, and here it decides everything: in one process, code execution in P1 *is* code execution in P2, with all the store credentials. *Relies on:* [C1](#c2a-c1), [C6](#c2a-c6), [D1a](#c2a-d1). |
| <a id="c2a-p2-s"></a>P2 | Spoofing | **Not relevant.** A function call isn't a claim of identity, so nothing can pose as P2 towards P1. *Relies on:* nothing beyond the in-process design. |
| <a id="c2a-p2-t"></a>P2 | Tampering | **Not relevant.** *Structural tampering:* no value object can break its invariants, P2 has no interpreter and uses only parameterised calls, and with no native code memory can't be corrupted. So no input can change P2's logic or the structure of its queries, **whatever P1's code does**. *Semantic tampering* (a valid but wrong `userId` or quantity) depends on P1's boundary checks and is recorded with the boundary threats on P1. *Relies on:* [C1](#c2a-c1), [C2](#c2a-c2), [C3](#c2a-c3), [D1b](#c2a-d1). |
| <a id="c2a-p2-r"></a>P2 | Repudiation | **Not relevant.** Every change to D_app has an audit entry carrying the verified `userId`. If the audit write fails, the operation fails. The insert-only role can't change past entries. *Relies on:* [C4](#c2a-c4), [C5](#c2a-c5), [D1b](#c2a-d1), [D3](#c2a-d3). |
| <a id="c2a-p2-i"></a>P2 | Information Disclosure | **Not relevant.** P2 doesn't log the request and returns no stored data. Leftover memory (core dumps) is a host question. *Relies on:* [C6](#c2a-c6), [D2](#c2a-d2). |
| <a id="c2a-p2-d"></a>P2 | Denial of Service | **Not relevant.** The cost per request is bounded, and database calls have timeouts and pool limits. Volume is capped at the boundary. *Relies on:* [C2](#c2a-c2), [C7](#c2a-c7), [D1c](#c2a-d1), [D3](#c2a-d3). |
| <a id="c2a-p2-e"></a>P2 | Elevation of Privilege | **Not relevant.** The store credentials live in the shared process, so "only P2 can reach the stores" isn't enforced by any security mechanism, and this row doesn't rely on it. It relies instead on A's input having no route to code execution: no native code, no interpreter, invariants enforced by the type. *Relies on:* [C1](#c2a-c1), [C2](#c2a-c2), [C3](#c2a-c3), [D1a](#c2a-d1). |
| <a id="c2a-df12-t"></a>DF_12 | Tampering | **Not relevant.** The value object is immutable and never leaves the process's memory. Changing it would require code running inside the process. *Relies on:* [C1](#c2a-c1), [C2](#c2a-c2), [D1a](#c2a-d1), [D2](#c2a-d2). |
| <a id="c2a-df12-i"></a>DF_12 | Information Disclosure | **Not relevant.** The value never leaves the process's memory. *Relies on:* [C1](#c2a-c1), [D1a](#c2a-d1), [D2](#c2a-d2). |
| <a id="c2a-df12-d"></a>DF_12 | Denial of Service | **Not relevant.** A function call has no resources of its own to exhaust, and the object's size is bounded by its invariants. *Relies on:* [C2](#c2a-c2). |

#### Conditions

| Condition | Threat/element pairs relying on it, and other analyses that depend on it |
|---|---|
| <a id="c2a-c1"></a>**C1.** No native code in the process (memory-safe language; dependency scan shows no JNI/FFI or native libraries). | [P1 Tampering](#c2a-p1-t), [P1 Elevation of Privilege](#c2a-p1-e), [P2 Tampering](#c2a-p2-t), [P2 Elevation of Privilege](#c2a-p2-e), [DF_12 Tampering](#c2a-df12-t), [DF_12 Information Disclosure](#c2a-df12-i). *Also relied on by:* the boundary analysis of P1 (code execution in P1). [Case 2b](#case-2b) shows what happens when it fails. |
| <a id="c2a-c2"></a>**C2.** `PlaceOrder` is immutable, and its constructor enforces every invariant (types, at most 50 items, allowed SKUs, quantity 1–99). | [P1 Denial of Service](#c2a-p1-d), [P2 Tampering](#c2a-p2-t), [P2 Denial of Service](#c2a-p2-d), [P2 Elevation of Privilege](#c2a-p2-e), [DF_12 Tampering](#c2a-df12-t), [DF_12 Denial of Service](#c2a-df12-d). It makes P2's structural safety independent of P1's code. |
| <a id="c2a-c3"></a>**C3.** P2 uses only parameterised repository calls, with no dynamic queries, templates or interpreters on request data. | [P2 Tampering](#c2a-p2-t), [P2 Elevation of Privilege](#c2a-p2-e). *Also relied on by:* the data-store analysis of D_app (injection into the store). |
| <a id="c2a-c4"></a>**C4.** `userId` in the value object comes from the verified session. | [P1 Repudiation](#c2a-p1-r), [P2 Repudiation](#c2a-p2-r). |
| <a id="c2a-c5"></a>**C5.** An audit entry for every change to D_app; the operation fails if the audit write fails; insert-only role on D_audit. | [P1 Repudiation](#c2a-p1-r), [P2 Repudiation](#c2a-p2-r). *Also relied on by:* the data-store analysis of D_audit (Tampering, Repudiation). |
| <a id="c2a-c6"></a>**C6.** P2 returns only `OrderResult(status, orderId)`; database errors become typed codes; no request data is logged. | [P1 Tampering](#c2a-p1-t), [P1 Information Disclosure](#c2a-p1-i), [P1 Elevation of Privilege](#c2a-p1-e), [P2 Information Disclosure](#c2a-p2-i). |
| <a id="c2a-c7"></a>**C7.** Constant cost per item; database timeouts and pool limits. | [P1 Denial of Service](#c2a-p1-d), [P2 Denial of Service](#c2a-p2-d). |
| <a id="c2a-d1"></a>**D1. Boundary analysis of DF_A1 → P1:** (a) no route for A to code execution in P1, which in one process means in the whole process; (b) P1 binds the verified identity; (c) rate limits and timeouts at the boundary. | (a): [P1 Elevation of Privilege](#c2a-p1-e), [P2 Elevation of Privilege](#c2a-p2-e), [DF_12 Tampering](#c2a-df12-t), [DF_12 Information Disclosure](#c2a-df12-i), and the attacker-model exclusion itself. (b): [P1 Repudiation](#c2a-p1-r), [P2 Tampering](#c2a-p2-t) (semantic part), [P2 Repudiation](#c2a-p2-r). (c): [P1 Denial of Service](#c2a-p1-d), [P2 Denial of Service](#c2a-p2-d). |
| <a id="c2a-d2"></a>**D2. Host and platform security:** no debugger can attach to the process; core dumps turned off or protected; no other code runs as the service's account. | [P2 Information Disclosure](#c2a-p2-i), [DF_12 Tampering](#c2a-df12-t), [DF_12 Information Disclosure](#c2a-df12-i), and the attacker-model exclusion itself. |
| <a id="c2a-d3"></a>**D3. Data-store analysis of D_app / D_audit:** capacity, integrity, and who else can write to them. | [P2 Repudiation](#c2a-p2-r), [P2 Denial of Service](#c2a-p2-d). |

---

<a id="case-2b"></a>

### Case 2b: some threats judged relevant

#### Scenario

- **A** uploads a profile picture.
- **P1** is the `UploadController` module. It logs the user in, checks the file's size (at most 10 MB) and type, and passes the bytes and the verified `userId` to P2. It returns P2's error messages to A as they are.
- **P2** is the `ThumbnailService` module. It:

    - decodes the image with a **native C library** called from inside the same process (through JNI/FFI);
    - stores the original and the thumbnail in **D_app** and publishes the thumbnail;
    - appends an audit entry to **D_audit** with an insert-only role.

- **DF_12** is a function call that passes the uploaded bytes.
- The process holds P1's session-signing key and P2's credentials for both stores.

#### Analysis

| Element | Threat | Analysis |
|---|---|---|
| <a id="c2b-p1-s"></a>P1 | Spoofing | **Not relevant.** A function call isn't a claim of identity. *Relies on:* nothing beyond the in-process design. |
| <a id="c2b-p1-t"></a>P1 | Tampering | **Relevant.** Memory corruption in P2's native decoder can overwrite P1's state or code, because the two modules **share the same memory**. For example, an attacker could switch off P1's login checks. |
| <a id="c2b-p1-r"></a>P1 | Repudiation | **Not relevant.** P1 passes the verified `userId`, and P2 audits every upload with it. (What happens after P2 is compromised is recorded under [P2 Repudiation](#c2b-p2-r).) *Relies on:* [C2](#c2b-c2), [D1](#c2b-d1). |
| <a id="c2b-p1-i"></a>P1 | Information Disclosure | **Relevant.** P1 returns the decoder's error messages to A, revealing internal paths and the library's version. Once P2 is compromised, the session-signing key in the shared memory is exposed too. |
| <a id="c2b-p1-d"></a>P1 | Denial of Service | **Relevant.** A decompression bomb handled by P2 exhausts the process's memory, so the process is killed and P1 goes down with it (shared fate). |
| <a id="c2b-p1-e"></a>P1 | Elevation of Privilege | **Relevant.** Code execution gained through [P2 Elevation of Privilege](#c2b-p2-e) gives A everything P1 holds. With the session-signing key, A can forge a session for any user, including administrators. |
| <a id="c2b-p2-s"></a>P2 | Spoofing | **Not relevant.** A function call isn't a claim of identity. *Relies on:* nothing beyond the in-process design. |
| <a id="c2b-p2-t"></a>P2 | Tampering | **Relevant.** A crafted image corrupts P2's memory and changes what P2 writes to D_app, for example overwriting other users' images or thumbnails. |
| <a id="c2b-p2-r"></a>P2 | Repudiation | **Relevant, as a consequence of [P2 Elevation of Privilege](#c2b-p2-e).** Running code in P2, the attacker can write false audit entries and skip writing real ones. The insert-only role still protects entries written *before* the compromise. |
| <a id="c2b-p2-i"></a>P2 | Information Disclosure | **Relevant.** The thumbnail keeps the photo's embedded metadata (EXIF), including GPS location, and it's shown publicly. After a compromise, P2's credentials expose everything in D_app and D_audit. |
| <a id="c2b-p2-d"></a>P2 | Denial of Service | **Relevant.** A decompression bomb (a small file that claims to be 50,000 × 50,000 pixels) makes the decoder allocate gigabytes of memory. |
| <a id="c2b-p2-e"></a>P2 | Elevation of Privilege | **Relevant.** A crafted image triggers a memory-corruption bug in the native decoder, and A gets code execution in the process. The host language's memory safety doesn't cover native code. A gains P2's store credentials and, through the shared memory, everything else in the process. This breaks the attacker-model exclusion from inside the zone. |
| <a id="c2b-df12-t"></a>DF_12 | Tampering | **Not relevant.** The data stays in the process's memory. Changing it would require code running in the process, which is what [P2 Elevation of Privilege](#c2b-p2-e) leads to and is recorded there. *Relies on:* [C3](#c2b-c3), [D2](#c2b-d2). |
| <a id="c2b-df12-i"></a>DF_12 | Information Disclosure | **Not relevant.** Same reasoning as [DF_12 Tampering](#c2b-df12-t). *Relies on:* [C3](#c2b-c3), [D2](#c2b-d2). |
| <a id="c2b-df12-d"></a>DF_12 | Denial of Service | **Not relevant.** The call passes a reference to a buffer of at most 10 MB. The cost is in P2's decoding, recorded under [P2 Denial of Service](#c2b-p2-d). *Relies on:* [C1](#c2b-c1). |

**Typical mitigation, and what it shows.**

- Move the decoder into a separate, sandboxed OS process: its own account, seccomp, no credentials, memory and CPU limits, and only pixels returned.
- Re-encode images to strip their metadata.
- Return generic error messages to A.

The sandbox puts the decoder in a zone of its own. The shared-fate and shared-memory amplification disappear. The design moves towards [Case 1](#case-1a), but with a real trust boundary between the decoder and the rest of the service.

#### Conditions

| Condition | Threat/element pairs relying on it, and other analyses that depend on it |
|---|---|
| <a id="c2b-c1"></a>**C1.** P1 caps uploads at 10 MB and passes the buffer by reference. | [DF_12 Denial of Service](#c2b-df12-d). *Also relied on by:* the boundary analysis (request size on DF_A1). |
| <a id="c2b-c2"></a>**C2.** P1 passes the verified `userId`; P2 audits every upload; insert-only role on D_audit. | [P1 Repudiation](#c2b-p1-r), and the limit on [P2 Repudiation](#c2b-p2-r) (entries written before a compromise stay intact). *Also relied on by:* the data-store analysis of D_audit. |
| <a id="c2b-c3"></a>**C3.** Consequences of code execution in the process are recorded on P2 (and on P1 as consequences), not on DF_12. | [DF_12 Tampering](#c2b-df12-t), [DF_12 Information Disclosure](#c2b-df12-i). This is a recording convention that avoids counting the same threat twice. |
| <a id="c2b-d1"></a>**D1. Boundary analysis of DF_A1 → P1:** P1 binds the verified identity. | [P1 Repudiation](#c2b-p1-r). |
| <a id="c2b-d2"></a>**D2. Host and platform security:** no debugger can attach to the process; no other code runs as the service's account. | [DF_12 Tampering](#c2b-df12-t), [DF_12 Information Disclosure](#c2b-df12-i). |

---

## Comparison

| | Separate OS processes (Case 1) | Modules of one process (Case 2) |
|---|---|---|
| Is DF_12 a channel others could reach? | It can be. Spoofing of P1/P2 and Tampering, Information Disclosure and Denial of Service on DF_12 depend on who can reach it. It was closed in [Case 1a](#case-1a) and [Case 1b](#case-1b), and open in the [loopback variant](#c1b-loopback). | No. Only code running inside the process could touch it. |
| Shared fate | Partial. P2 failing shows up in P1 through waiting and backpressure ([Case 1b, P1 Denial of Service](#c1b-p1-d)). | Complete. P2 crashing or being compromised means P1 crashes or is compromised too ([Case 2b, P1 Denial of Service](#c2b-p1-d)). |
| What enforces "only P2 can reach the stores"? | Who holds the credentials ([Case 1a, C5](#c1a-c5)). Under one OS account the OS doesn't enforce it; it holds only while running code as that account is out of scope. | Code structure only. The credentials are in the shared memory, so no judgement should rely on it. |
| Where P2's structural safety comes from | P2 checking the record schema itself ([Case 1a, C2](#c1a-c2)). | The value object's type enforcing its own invariants ([Case 2a, C2](#c2a-c2)). |
| Audit | P2 is the only writer, so the audit is only as trustworthy as the identity P1 passes on and P2's own integrity. | The same. |
| What makes threats relevant | A's data passed on to P2 unchanged; unsafe use of the stores (injection, excessive rights, sensitive data in the audit); a reachable channel. | A's data reaching native code or an injection point inside the shared process. |
| What makes them not relevant | Typed record with the verified identity, checked by P2; closed channel; least-privilege store roles; an audit entry for every write; timeouts and supervision. | No native code; a value object that enforces its invariants; least-privilege store roles; an audit entry for every change. |
| Key dependency | Boundary analysis: no code execution in P1 ([Case 1a, D1](#c1a-d1)). | The same, with a bigger impact: code execution in P1 means the whole process, P2 included ([Case 2a, D1](#c2a-d1)). |

In all four cases, deciding that a threat doesn't apply is a **documented assumption**: it lists its conditions and dependencies, and has to be revisited whenever one of them changes.

---

<a id="case-1a-revisited"></a>

## Attacker runs code within the trust zone

If the attacker can run code as the zone's account then the analysis of threats is deeply different. We focus on only one case for brevity.
### Separate OS processes

As in [Case 1a](#case-1a) (separate OS processes within the same container).

**How the attacker gets there.**

 * The most realistic route is a failure of [D1a](#c1a-d1) "no route for A to code execution in P1": a bug in P1's request handling, a vulnerable dependency, a poisoned package in the build.
 * Other routes break [D2](#c1a-d2) "no other code runs as `svc-orders`": a stolen deployment credential that allows `exec` into the container, or a debugging shell left behind.

### Analysis

| Element | Threat | Analysis (Linux specifics) |
|---|---|---|
| <a id="rev-p1-s"></a>P1 | Spoofing | **Relevant.** A third process running as `svc-orders` can take over P1's end of the socket with `pidfd_getfd()` or ptrace, where debugger access is allowed, and send records as P1. If P1 itself is the foothold, no impersonation is needed (see [DF_12 Tampering](#rev-df12-t)). *Case 1a relied on:* [C4](#c1a-c4), [D1a](#c1a-d1), [D2](#c1a-d2). |
| <a id="rev-p1-t"></a>P1 | Tampering | **Relevant.** If the filesystem is writable by `svc-orders`, the attacker can replace P1's binary or configuration. With debugger access they can change P1's memory, for example to remove validation or alter the totals it computes. *Case 1a relied on:* [C7](#c1a-c7), [D2](#c1a-d2). |
| <a id="rev-p1-r"></a>P1 | Repudiation | **Relevant.** P1 is where identity is bound to each action. A compromised P1 sends records carrying real customers' `user_id`s, and P2 faithfully audits them as those customers' actions. The customers can deny them and the attacker can't be traced. *Case 1a relied on:* [C1](#c1a-c1), [C5](#c1a-c5), [C6](#c1a-c6), [D1b](#c1a-d1). |
| <a id="rev-p1-i"></a>P1 | Information Disclosure | **Relevant.** Any process of the same user can read `/proc/<P1>/environ`, **even with Yama set to 1**, because Yama only restricts attaching a debugger. That exposes the session-signing key and any client secrets kept in environment variables. With debugger access, all customer traffic in P1's memory is exposed too. *Case 1a relied on:* [C5](#c1a-c5), [C7](#c1a-c7). |
| <a id="rev-p1-d"></a>P1 | Denial of Service | **Relevant.** A process can always send signals to processes of the same user, so a repeated `kill -9` takes P1 down faster than it can be restarted. *Case 1a relied on:* [C8](#c1a-c8), [D1c](#c1a-d1). |
| <a id="rev-p1-e"></a>P1 | Elevation of Privilege | **Relevant.** The attacker gains everything P1 holds. With the session-signing key, they can forge a session for any user. *Case 1a relied on:* [C7](#c1a-c7), [D1a](#c1a-d1). |
| <a id="rev-p2-s"></a>P2 | Spoofing | **Relevant.** A third process can take over P2's end of the socket and accept P1's records, acknowledging them without writing anything. Orders then appear recorded when they aren't. *Case 1a relied on:* [C4](#c1a-c4), [D1a](#c1a-d1), [D2](#c1a-d2). |
| <a id="rev-p2-t"></a>P2 | Tampering | **Relevant.** The attacker can replace P2's binary or configuration on a writable filesystem, or change its memory with a debugger, and so change what P2 writes to D_app. P2's schema check doesn't help: a compromised P1 sends records that are valid but false, and a compromised P2 skips the check. *Case 1a relied on:* [C2](#c1a-c2), [C3](#c1a-c3), [D1b](#c1a-d1). |
| <a id="rev-p2-r"></a>P2 | Repudiation | **Relevant.** P2 is the only audit writer. Controlling P2, the attacker can write to the ledger without writing audit entries, or add false ones. The insert-only role still protects entries written before the compromise. *Case 1a relied on:* [C6](#c1a-c6), [D1b](#c1a-d1), [D3](#c1a-d3). |
| <a id="rev-p2-i"></a>P2 | Information Disclosure | **Relevant.** `/proc/<P2>/environ` and credential files owned by `svc-orders` expose the store credentials. The attacker can then read D_app and D_audit directly, bypassing P2's logic. "Only P2 can reach the stores" stops holding, because the OS can't tell P1 and P2 apart. *Case 1a relied on:* [C1](#c1a-c1), [C7](#c1a-c7), [D1a](#c1a-d1), [D2](#c1a-d2). |
| <a id="rev-p2-d"></a>P2 | Denial of Service | **Relevant.** A repeated `kill -9` on P2 defeats the supervisor. *Case 1a relied on:* [C2](#c1a-c2), [C8](#c1a-c8), [D1c](#c1a-d1), [D3](#c1a-d3). |
| <a id="rev-p2-e"></a>P2 | Elevation of Privilege | **Relevant.** This is the point Case 1a's analysis depended on: **one OS account, but different credentials.** Compromising P1 hands over P2's rights to both stores. The "no privilege difference" claim was true for OS privileges, but not for the application credentials each process holds. *Case 1a relied on:* [C2](#c1a-c2), [C3](#c1a-c3), [C5](#c1a-c5), [D1a](#c1a-d1), [D2](#c1a-d2). |
| <a id="rev-df12-t"></a>DF_12 | Tampering | **Relevant.** A compromised P1 sends forged records directly. Alternatively, a debugger attached to either endpoint changes the data before it's sent or after it's received. *Case 1a relied on:* [C4](#c1a-c4), [D1a](#c1a-d1), [D2](#c1a-d2). |
| <a id="rev-df12-i"></a>DF_12 | Information Disclosure | **Relevant.** The data can be read through either endpoint's memory, or by stealing a socket end. *Case 1a relied on:* [C1](#c1a-c1), [C4](#c1a-c4), [D1a](#c1a-d1), [D2](#c1a-d2). |
| <a id="rev-df12-d"></a>DF_12 | Denial of Service | **Relevant.** The attacker can flood the flow from P1, or hold a stolen socket end and stop the flow. *Case 1a relied on:* [C4](#c1a-c4), [C8](#c1a-c8), [D1c](#c1a-d1). |

### Conditions

What still holds from Case 1a, and what it still protects.

| Condition                                                                                                                                                                                                                                                                                                                | Threat/element pairs relying on it, and other analyses that depend on it                                                                                                                                                             |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| <a id="rev-excl"></a>**Attacker-model exclusion ([D1a](#c1a-d1), [D2](#c1a-d2)): no longer holds.**                                                                                                                                                                                                                      | Every row above. This is the dependency whose failure produced this analysis.                                                                                                                                                        |
| <a id="rev-c4"></a>**[C4](#c1a-c4), closed channel: holds against outside processes, not against code running as `svc-orders`.**                                                                                                                                                                                         | [P1 Spoofing](#rev-p1-s), [P2 Spoofing](#rev-p2-s), [DF_12 Tampering](#rev-df12-t), [DF_12 Information Disclosure](#rev-df12-i) (now relevant).                                                                                      |
| <a id="rev-c5"></a>**[C5](#c1a-c5), only P2 holds the store credentials: no longer enforced**, because the OS doesn't separate P1 from P2.                                                                                                                                                                               | [P2 Information Disclosure](#rev-p2-i), [P2 Elevation of Privilege](#rev-p2-e) (now relevant). *Also affects:* the data-store analysis of D_app / D_audit, which must now treat the whole `svc-orders` account as a possible writer. |
| <a id="rev-c6"></a>**[C6](#c1a-c6), insert-only role on D_audit: still holds.**                                                                                                                                                                                                                                          | Limits [P2 Repudiation](#rev-p2-r) to actions after the compromise; past entries stay intact. *Also relied on by:* the data-store analysis of D_audit.                                                                               |
| <a id="[[#c1a-c3]]rev-c2c3"></a>**[C2](#c1a-c2) and [C3](#c1a-c3), schema check and parameterised queries: still hold for P2's code, but no longer protect anything** once P1 is compromised (it sends valid but false records, <a id="[[#c1a-c3]]rev-c2c3"></a>[C1](#c1a-c1) no longer valid) or P2 is (it skips them). | [P2 Tampering](#rev-p2-t), [DF_12 Tampering](#rev-df12-t) (now relevant).                                                                                                                                                            |

### Key insight

With this attacker model, **the OS account is the real security boundary**: everything that shares it can be reached once the attacker is in. Separating P1 and P2 into different processes adds reliability, but **no isolation** between them.

The STRIDE question becomes "**how far can damage spread once the most exposed process is compromised, and do we accept that?**"

### Mitigations

| Mitigation | Effect |
|---|---|
| **Run P1 and P2 under different accounts** (`svc-checkout`, `svc-ledger`) | Separates signals, `/proc` access, debugger access and file ownership. DF_12 becomes a **real trust boundary**, and P2 must treat P1 as untrusted. The store credentials are no longer reachable from P1. |
| **P2 checks who is calling** with `SO_PEERCRED` | Blocks Spoofing of P1 by any other process, once the accounts differ. |
| **P2 validates and cross-checks records against something P1 can't forge**, for example the payment provider's confirmation, or a per-user limit | Reduces forged ledger entries even if P1 is compromised. A signature from P1 alone **doesn't help**, because the signing key would sit in the compromised P1. |
| **Least-privilege database roles**: P2 can only insert into the ledger, and only insert into D_audit | Limits what stolen P2 credentials can do. Past entries can't be rewritten. |
| **Audit generated in a way P2 can't skip**: database-side triggers, change-data capture into D_audit, and a copy shipped to an external append-only store | Restores the evidence needed against Repudiation, even when P2 or P1 is compromised. |
| **Credentials kept out of environment variables**, one secret per process, both processes marked non-dumpable (`prctl(PR_SET_DUMPABLE, 0)`) | Their `/proc` files then belong to root, which closes the `environ` and memory leaks to the same user. |
| **Debugger access turned off** (Yama `ptrace_scope` 2 or 3, no `CAP_SYS_PTRACE`, seccomp) | Closes memory reading and changing, and socket stealing. |
| **Read-only filesystem**, signed images | Blocks binaries being replaced and changes that survive restarts. |
| **Supervisor and resource limits** outside the account (systemd or Kubernetes, cgroups) | Contains the kill/restart loop and the flooding, although a compromised P1 can still slow its own service. |

### In-process scenario (Case 2a)

If P1 and P2 are modules of **one** OS process ([Case 2a](#case-2a)), a same-account attacker simply controls the whole process, including the store credentials in its memory. No threat *between* the modules remains to analyse, and **no mitigation inside the process** can separate them.

Only the host-level controls (debugger access, non-dumpable, read-only filesystem) and the store-side controls (least-privilege roles, audit P2 can't skip, external append-only copy) apply, and they protect the process as a whole. Thus, if we assume that the attacker is within the trust zone, then these controls are irrelevant.



---

## Threat Dragon Models

- [Threat Dragon Model - Case 1a: separate OS processes, all threats not relevant](same-zone-1a-separate-processes.json)
- [Analysis Report (HTML) - Case 1a: separate OS processes, all threats not relevant](same-zone-1a-separate-processes-report.html)
- [Threat Dragon Model - Case 1b: separate OS processes, some threats relevant](same-zone-1b-separate-processes.json)
- [Analysis Report (HTML) - Case 1b: separate OS processes, some threats relevant](same-zone-1b-separate-processes-report.html)
- [Threat Dragon Model - Case 2a: modules of one OS process, all threats not relevant](same-zone-2a-one-process.json)
- [Analysis Report (HTML) - Case 2a: modules of one OS process, all threats not relevant](same-zone-2a-one-process-report.html)
- [Threat Dragon Model - Case 2b: modules of one OS process, some threats relevant](same-zone-2b-one-process.json)
- [Analysis Report (HTML) - Case 2b: modules of one OS process, some threats relevant](same-zone-2b-one-process-report.html)
- [Threat Dragon Model - Case 1a revisited: attacker runs code in the zone](same-zone-1a-revisited-attacker-in-zone.json)
- [Analysis Report (HTML) - Case 1a revisited: attacker runs code in the zone](same-zone-1a-revisited-attacker-in-zone-report.html)
- [Threat Dragon Model - Case 2a revisited: attacker runs code in the zone](same-zone-2a-revisited-attacker-in-zone.json)
- [Analysis Report (HTML) - Case 2a revisited: attacker runs code in the zone](same-zone-2a-revisited-attacker-in-zone-report.html)
