<style>
/* Example boxes in the site's primary colour (MkDocs Material); Obsidian ignores this */
.md-typeset details { border-color: var(--md-primary-fg-color); }
.md-typeset details > summary { background-color: color-mix(in srgb, var(--md-primary-fg-color) 10%, transparent); }
.md-typeset details > summary::before { background-color: var(--md-primary-fg-color); }
.md-typeset details:focus-within { box-shadow: 0 0 0 .2rem color-mix(in srgb, var(--md-primary-fg-color) 10%, transparent); }
</style>

## 1. "Not relevant" is an assumption

**"Not relevant" is a documented assumption, not a fact.** It must list what it relies on and be revisited when any of that changes.

<details>
<summary><i>Example</i></summary>
For example, "Tampering of D_app through P2: not relevant" should read "not relevant; relies on: P2 builds every query with parameters". When a later release adds a search feature that pastes the user's text into SQL, the reviewer finds this row through the condition it cites and reopens it; a bare "not relevant" would have stayed silently wrong.
</details>

---

## 2. The attacker model drives design decisions

**The attacker model drives design decisions**. For each component you assume an attacker could compromise, everything that shares its identity or privilege domain is within the attacker's reach. If that reach includes something that must stay protected, the design needs a boundary that a mechanism actually enforces (a separate identity or privilege domain) between the component and what must be protected. No security control should depend only on a component the attacker might control.

<details>
<summary><i>Example</i></summary>
For example, consider P1, P2, data stores accessible only to P2, all in the same trust zone. If you assume P1 can be compromised and want to protect P2's rights over the stores (risk to be avoided), the fix is to <b>split P1 and P2 into separate processes under separate accounts</b>, and to generate the audit somewhere P2 can't bypass.
</details>

---

## 3. Conditions must be checkable

**Conditions must be checkable**: a design property, a configuration or a test that a reviewer can verify (parameterised queries, insert-only role, schema check, no native code).

<details>
<summary><i>Example</i></summary>
For example, "P2 writes the audit carefully" cannot be checked. "P2 connects to D_audit with a role that has INSERT but no UPDATE or DELETE" can be verified by reading the database grants, and "every query in P2 is parameterised" can be enforced by a linter rule that fails the build.
</details>

---

## 4. Never assume "no vulnerabilities"

**Never assume** "component X has **no vulnerabilities**" or "validation is **perfect**". It is a corollary of the previous point: it is not checkable. If a judgement can only stand on such a claim record it as **residual risk**.

<details>
<summary><i>Example</i></summary>
For example, do not write "P1's JSON parser has no bugs, so P1 cannot be taken over". Write the checkable part as a condition (a maintained parser, pinned version, fuzzed in CI) and record "an unknown parser flaw gives code execution in P1" as <b>residual risk</b>; point 2 then tells you what that code execution would reach.
</details>

---

## 5. File the threat where the weakness is

File a threat on the element **where the weakness is**, **not on the element the attack passes through**. A Data Flow threat needs something to happen to the data in transit. If a threat belongs to an element outside the table (for example, Spoofing of an external entity), note it and point to where it's recorded.

<details>
<summary><i>Example</i></summary>
For example, in the Browser stage 1 a local program steals cookies through the flow "copies plaintext". Nothing happens to the data on that flow: the weakness is that the Cookies DB stores the values in the clear, so Information Disclosure goes on the <b>Cookies DB</b>. The stolen cookie is then replayed against the Web site: that is Spoofing of an external entity, so note it and point to the analysis where it is recorded.
</details>

---

## 6. A shared trust zone does not clean data from outside

A **shared trust zone** removes threats **between** elements, **not** threats carried **through** **them** by data that came **from outside**.

<details>
<summary><i>Example</i></summary>
For example, P1 and P2 run in the same zone, so P2 does not need to authenticate P1: Spoofing between them is removed. But the promo_code that P1 forwards was typed by the external actor A; if P2 pastes it into its SQL query, SQL injection on D_app is still there, carried through P1 from outside the zone.
</details>

---

## 7. Prefer conditions each element enforces for itself

**Prefer conditions each element enforces for itself** over conditions about its neighbours. A receiver that checks the schema, or a type that enforces its own invariants, makes an element's structural safety independent of upstream bugs. This is **defence in depth** expressed as a modelling rule.

<details>
<summary><i>Example</i></summary>
For example, instead of "P2 is safe because P1 only forwards well-formed orders", let P2 validate each order against a schema and build an <code>Order</code> type whose constructor rejects negative quantities. A bug or a compromise in P1 can then no longer make P2 misbehave structurally, and P2's row relies on P2 alone.
</details>

---

## 8. Name the dependencies on other analyses

**Name the dependencies on other analyses** (boundary, host and platform, data stores) and record which rows rely on them. Analyses aren't independent, so a finding in one must reopen the others.

<details>
<summary><i>Example</i></summary>
For example, "Information Disclosure of D_audit: not relevant, only P2 can reach it" relies on file permissions, which belong to the host analysis ("D_audit's folder is readable only by svc-orders"). Record that dependency on the row: if the host analysis later finds a backup job, running under another account, that reads the folder, this row must be reopened.
</details>

---

## 9. An out-of-scope exclusion must have an owner

**An out-of-scope exclusion must have an owner.** An exclusion is usually a dependency on the analyses that prevent that path. When an in-scope threat opens the path, the exclusion breaks. For example an excluded attacker "code running as the zone's account" is often reachable through in-scope paths, such as code execution gained through a boundary-facing process.

<details>
<summary><i>Example</i></summary>
For example, the analysis excludes "an attacker running code as svc-orders" and names the host analysis as its owner. An in-scope row then finds that P2 deserialises A's input with polymorphic types, which gives A code execution in P2, that is, as svc-orders. The excluded attacker is now reachable from inside the scope: the exclusion breaks, and the analysis must be redone with that attacker in the zone.
</details>

---

## 10. Make chains explicit

**Make chains explicit.** When one threat enables others (code execution in P2 → Tampering, Information Disclosure and Elevation of Privilege in P1), mark the follow-on rows "relevant, as a consequence of …" and point to the root. Fix the root, and limit how far the damage can spread. Record each consequence once, on the element where it happens.

<details>
<summary><i>Example</i></summary>
For example, code execution in P2 (Elevation of Privilege on P2, the root) lets the attacker read P1's session-signing key, because both run as one account. Record "Information Disclosure on P1: relevant, as a consequence of P2's Elevation of Privilege" once, on P1. Then fix the root (a deserialiser without polymorphic types) and limit the spread (separate accounts for P1 and P2).
</details>

---

## 11. "Only X may…" is code structure, not a boundary

A rule "**only X may do something**" is **code structure**, not a **security boundary**. Such a rule is only as strong as the mechanism that enforces it. Don't base a judgement on them unless something enforces them.

<details>
<summary><i>Example</i></summary>
For example, "only P2 writes to D_audit" is true of the code: only P2 contains the write. But P1 runs under the same account and can read the same database credentials, so a compromised P1 can write too. The rule becomes a boundary only when the database grants the write to an account P1 does not have.
</details>

---

## 12. Separate processes are not isolation

**Separate processes give reliability; isolation needs separate identities** (accounts, security domains, credentials) and something enforcing them.

<details>
<summary><i>Example</i></summary>
For example, in the Browser stages 1 and 2 the infostealer is a separate process from Chrome, yet it reads Chrome's files and gets the same answer from DPAPI, because both run as the same user. Only in stage 3, where the key is released by a service running as SYSTEM, does the attacker meet an identity it does not have.
</details>

---

## 13. Test the design against a stronger attacker

**State the attacker model, and test the design against a stronger one** ("assume breach" of the most exposed component). The difference between the two analyses is the written justification for isolation measures.

<details>
<summary><i>Example</i></summary>
For example, with the stated attacker (an external actor sending requests to P1), P1 and P2 sharing one account raises no row. Under "assume P1 is breached", the attacker runs as that account and can rewrite D_audit. The rows that flip between the two analyses are the written reason for giving P2 its own account.
</details>

---

## 14. Make the documentation traceable

**Make the documentation traceable.** Give each condition and dependency an ID, cite the IDs in each row, link them both ways, and keep a table from conditions to rows. When a condition changes, the rows to revisit are then obvious.

<details>
<summary><i>Example</i></summary>
For example, C1 is "P2 uses parameterised queries only" and H1 is "D_audit's folder is readable only by svc-orders"; each row cites the IDs it relies on ("relies on: C1, H1"), and a table lists C1 → the Tampering and Information Disclosure rows of D_app. When a release drops parameterisation, you look up C1 and reopen exactly those rows.
</details>

---

## 15. Separate structural from semantic integrity

Separate **structural integrity** from **semantic integrity**. Every component should make sure that **no input can change what it does**. That it can do alone. It can't usually check whether a value is semantically correct; only the component that created the value can. So in the analysis, record the first as the receiver's own condition and the second as a dependency on the producer.

<details>
<summary><i>Example</i></summary>
For example, P2 receives an order whose user_id P1 copied from a request header. P2 can make sure on its own that the order fits the schema and that user_id is a positive integer that never changes which code runs (structural). It cannot know whether user_id is really the logged-in user: only P1, which authenticated the user, can (semantic). Record the first as P2's condition and the second as a dependency on P1.
</details>
