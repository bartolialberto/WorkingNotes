# Methodology 2
## 1. File the threat where the weakness is

File a threat on the element **where the weakness is**, **not on the element the attack passes through**. 

<details>
<summary><i>Example</i></summary>
 Crafted input sent over a legitimate channel exploits the receiving process, so it's a Process threat, not a Data Flow threat; it should be mitigated by the Process, not by the Data Flow. A Data Flow threat needs something to happen to the data while it travels (read, changed, replayed, dropped or delayed). The mitigation, e.g., HTTPS, is applied to the Data Flow. Information disclosure on a Data Store is a threat on the Data Store itself. The mitigation, e.g., encryption or stricter access control, is applied to the Data Store.
</details>

---

## 2. "Not relevant" is an assumption

**"Not relevant" is a documented assumption, not a fact.** It must list what it relies on and be revisited when any of that changes.


<details>
<summary><i>Example</i></summary>
For example, "Tampering of data store D_app through P2" could be "not relevant" relying on condition "P2 builds every query with parameters". When a later release adds a search feature that pastes the user's text into SQL, the reviewer should find this row through the condition it cites and reopens it; a bare "not relevant" would have stayed silently wrong.
</details>

---

## 3. An out-of-scope exclusion must have an owner

**An out-of-scope exclusion must have an owner.** An exclusion is usually a dependency on the analyses that prevent that path. When an in-scope threat opens the path, the exclusion breaks..

<details>
<summary><i>Example</i></summary>
For example,  an excluded attacker "code running as the zone's account" is often reachable through in-scope paths, such as code execution gained through a boundary-facing process. The excluded attacker is now reachable from inside the scope: the analysis must be redone with that attacker in the zone.
</details>

---

## 4. Conditions must be checkable

**Conditions must be checkable**: a design property, a configuration or a test that a reviewer can verify (parameterised queries, insert-only role, schema check, no native code).

<details>
<summary><i>Example</i></summary>
For example, "P2 writes the audit carefully" cannot be checked. "P2 connects to D_audit with a role that has INSERT but no UPDATE or DELETE" can instead be verified and "every query in P2 is parameterised" can be enforced by a linter.
</details>

---

## 5. Never assume "no vulnerabilities"

**Never assume** "component X has **no vulnerabilities**" or "validation is **perfect**". It is a corollary of the previous point: it is not checkable. If a judgement can only stand on such a claim record it as **residual risk**.

<details>
<summary><i>Example</i></summary>
For example, do not write "P1's JSON parser has no bugs, so P1 cannot be taken over". Write the checkable part as a condition (a maintained parser, pinned version, fuzzed in CI) and record "an unknown parser flaw gives code execution in P1" as <b>residual risk</b>.
</details>

---

## 6. Name the dependencies on other analyses

**Name the dependencies on other analyses** (boundary, host and platform, data stores) and record which rows rely on them. Analyses aren't independent, so a finding in one must reopen the others.

<details>
<summary><i>Example</i></summary>
For example, "Information Disclosure of D_audit: not relevant, only P2 can reach it" relies on file permissions, which belong to the host analysis ("D_audit's folder is readable only by svc-orders"). Record that dependency on the threat: if the host analysis later finds a backup job, running under another account, that reads the folder, this threat must be reopened.
</details>

---

## 7. Make the documentation traceable

**Make the documentation traceable.** Give each condition and dependency an ID, cite the IDs in each row, link them both ways, and keep a table from conditions to rows. When a condition changes, the rows to revisit are then obvious.

<details>
<summary><i>Example</i></summary>
For example, Condition1 could be "P2 uses parameterised queries only" and Dependency-1 could be "D_audit's folder is readable only by svc-orders"; each threat cites the relevant assumptions ("relies on: C1, H1"). When a release drops parameterisation, you look up Condition-1 and reopen exactly the threats that depend on that condition.
</details>

---

## 8. Prefer conditions each element enforces for itself

**Prefer conditions each element enforces for itself** over conditions about its neighbours. A receiver that checks the schema, or a type that enforces its own invariants, makes an element's structural safety independent of upstream bugs. This is **defence in depth** expressed as a modelling rule.

<details>
<summary><i>Example</i></summary>
For example, instead of "P2 is safe because P1 only forwards well-formed orders", let P2 validate each order against a schema and build an <code>Order</code> type whose constructor rejects negative quantities. A bug or a compromise in P1 can then no longer make P2 misbehave: P2 behavior relies on P2 alone.
</details>

---

## 9. Separate structural from semantic integrity

Separate **structural integrity** from **semantic integrity**. Every component should make sure that **no input can change what it does**. That it can do alone. It can't usually check whether a value is semantically correct; only the component that created the value can. So in the analysis, record the first as the receiver's own condition and the second as a dependency on the producer.

<details>
<summary><i>Example</i></summary>
For example, P2 receives an order whose user_id P1 copied from a request header. P2 can make sure on its own that the order fits the schema and that user_id is a positive integer that never changes which code runs (structural). It cannot know whether user_id is really the logged-in user: only P1, which authenticated the user, can (semantic). Record the first as P2's condition and the second as a dependency on P1.
</details>

---

## 10. A shared trust zone does not clean data from outside

A **shared trust zone** removes threats **between** elements, **not** threats carried **through** **them** by data that came **from outside**.

<details>
<summary><i>Example</i></summary>
For example, processes P1 and P2 run in the same zone, so P2 does not need to authenticate P1 and there is Spoofing threat on P1. But P1 could forward to P2 data that was by an external actor; if P2 pastes those data into a SQL query on a data store, SQL injection could result, carried through P1 from outside the zone.
</details>

---

## 11. Make chains explicit

**Make chains explicit.** When one threat enables others (code execution in P2 → Tampering, Information Disclosure and Elevation of Privilege in P1), mark the follow-on threats "relevant, as a consequence of …" and point to the root. Fix the root, and limit how far the damage can spread. Record each consequence once, on the element where it happens.

<details>
<summary><i>Example</i></summary>
For example, P1 and P2 in the same zone. Code execution in P2 (Elevation of Privilege on P2, the root) lets the attacker read P1's session-signing key, because both run as one account. Record "Information Disclosure on P1: relevant, as a consequence of P2's Elevation of Privilege" once, on P1. Then fix or mitigate P2 and limit the spread (separate accounts for P1 and P2).
</details>

---

## 12. "Only X may…" is code structure, not a boundary

A rule "**only X may do something**" is **code structure**, not a **security boundary**. Such a rule is only as strong as the mechanism that enforces it. Don't base a judgement on them unless something enforces them.

<details>
<summary><i>Example</i></summary>
For example, "only P2 writes to D_audit" is true of the code: only P2 contains the write. But P1 runs under the same account and can read the same database credentials, so a compromised P1 can write too. The rule becomes a boundary only when the database grants the write to an account P1 does not have.
</details>

---

## 13. Separate processes are not isolation

**Separate processes give reliability; isolation needs separate identities** (accounts, security domains, credentials) and something enforcing them.

<details>
<summary><i>Example</i></summary>
For example, if cookies and passwords are encrypted with a key managed by DPAPI, then all processes under the same account can read the encryption key. Thus, an infostealer that is a separate process from the Browser can read the encryption key from DPAPI, because both run as the same user.
</details>

---

## 14. Test the design against a stronger attacker

**State the attacker model, and test the design against a stronger one** ("assume breach" of the most exposed component). The difference between the two analyses is the written justification for isolation measures.

<details>
<summary><i>Example</i></summary>
For example, P1 and P2 in the same trust zone and with the same account; P2 manages the audit log D_audit. With an attacker that operates from outside of the zone by sending requests to P1, there might be no relevant threat. Under "assume P1 is breached", there might be threats that become relevant, e.g., the attacker can modify D_audit because P1 and P2 run under the same account. These could be reasons for giving P2 its own account.
</details>

---



## 15. The attacker model drives design decisions

**The attacker model drives design decisions**. For each component you assume an attacker could compromise, everything that shares its identity or privilege domain is within the attacker's reach. If that reach includes something that must stay protected, the design needs a boundary that a mechanism actually enforces (a separate identity or privilege domain) between the component and what must be protected. No security control should depend only on a component the attacker might control.

<details>
<summary><i>Example</i></summary>
For example, consider P1, P2, data stores accessible only to P2, all in the same trust zone. If you assume P1 can be compromised and want to protect P2's rights over the stores (risk to be avoided), the fix is to split P1 and P2 into separate processes under separate accounts, and to generate the audit somewhere P2 can't bypass.
</details>
