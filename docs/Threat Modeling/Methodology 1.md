# Methodology 1

## Threats vs DFDs

Because a DFD abstracts away much of the **execution substrate** (OS, container runtime, hypervisor, shared libraries, supply chain), threats originating in that substrate usually are **invisible** in the DFD.

Threat modeling is inherently an expert judgment exercise: it is the **analyst** that decides which threats are plausible given the architecture, the adversary model, and the existing controls.

The trust-zone topology is the **single most important structural cue** that disciplines that judgment.

**Data flows that cross a zone boundary** deserve special attention and usually need a explicit security control. They are a place to ask "what if the thing on the other side is hostile?"

## Trust Zone

OWASP definition: “*logical areas with uniform trust assumptions*”. 

It is a logical **partition** of the modeled system, grouping elements with **uniform** trust assumptions, that is:

* with the same **trust level**,  
* with the same **mechanisms** for enforcing **authentication** and **authorization**;  
* with the same **input validation assumptions**.

Most importantly, a trust zone is an **assumption** about the oversight and the controls in that area. It is **not** an intrinsic property of the architecture or of the DFD: it is a **modeling artifact** that reflects the judgment of the analyst.

Defining general examples is not possible, because of the reasons just pointed out. What follows is just a set of typical examples:

* Processes associated with the **same account** and running on the **same machine** are in the **same** trust zone.  
* In certain operating systems, for example Windows, processes of the same account may be associated with different privilege levels (called integrity levels in Windows). In those cases, processes of the **same account** but **different privilege levels** must be in **different** trust zones.  
* Processes running on different machines are placed in different trust zones. However, this is not a rule: at coarser abstraction level (e.g., a system based on Active Directory), processes associated with the same domain account and the same privilege level, could belong to the same trust zone even if they run on different workstations.

Trust zones may be **hierarchical**. For example, a zone ZA may contain zones ZB1 and ZB2. This fact might be a consequence of:

* ZB1 and ZB2 have different mechanisms for enforcing access control decisions (e.g., they are different containers on the same virtual or physical machine, or, they are different virtual machines on the same physical machine);  
* it is important to include ZA explicitly in the modeling.

Trust zones are **not** required to be disjoint: the same element may fall under different zone definitions depending on the dimension being modeled (network segment, privilege domain, organizational unit). 



## Trust Boundary

A trust boundary is the locus where **data or control passes between different trust zones** (more precisely, between trust zones with different trust assumptions). The responsibility for enforcing the security policy shifts, thus the analyst must identify the controls (or absence thereof) at that crossing. Typical boundary controls include:

* authentication,  
* authorization,  
* input validation and sanitization,  
* encryption,  
* rate limiting,  
* logging/monitoring. 

The receiving zone must **not** assume that data conforms to its security policy merely because it arrived from another zone. The boundary is precisely the point at which independent verification is needed. A high-trust sending zone may reduce the required verification, but it never eliminates it.

Trust boundaries are **directional**: the controls required for a flow from low-trust to high-trust differ from those for the reverse direction, and each direction must be analyzed separately. 

A trust boundary is the primary locus of adversarial opportunity, because it is where trust assumptions change and thus there might be missing controls.  
   
In STRIDE **every trust boundary crossing should be analyzed systematically**, because that is where data and control transition from a certain trust environment to a different one. Often the trust level also differs (e.g., low to high), but the defining condition is that the environments differ: security-policy decisions taken and enforced in one zone cannot be applied blindly in the other and must be verified. Both **data** flows and **control** flows (e.g., remote procedure calls, command channels, configuration pushes) are boundary crossings and are equally in scope for STRIDE analysis. 

A compromise in the execution environment of a certain trust zone should be confined to the elements in that trust zone. This containment is only as strong as the controls at the boundary and the isolation of the shared execution substrate; it is an assumption to be validated, not a guarantee.  



## Threat Assessment
### Likelihood vs Impact

Likelihood tends to be **more difficult to estimate** than Impact, because it is more dependent on the analyst's skill. More independent assessments may be useful.

|                     | Low Impact                      | High Impact                                                                          |
| ------------------- | ------------------------------- | ------------------------------------------------------------------------------------ |
| **Low Likelihood**  | Usually considered not relevant | Do **not** discard.<br><br>Keep in the list as<br>"*known residual risk, accepted*". |
| **High Likelihood** | It depends                      | Must be addressed                                                                    |

### Threats "solved" or "not relevant"

1. Categorize the **reason**:
	1. **out of scope** by stated assumption (e.g., low likelihood);
	2. **mitigated** by named control;
	3. **accepted** residual risk;
2. Specify **owner** and **review date**.
 
That makes the subjective parts explicit, and the people who disagree with a judgment can see exactly which assumption to challenge.
### Attacker model

STRIDE does **not** make any assumption about attackers. It is a methodology for **enumerating** threats ("what could go wrong with this element?"), **not** for assessing their **relevance** ("who would do it? is it difficult?"). Threats should **not** be generated from attacker profiles.

The attacker model is useful for filtering and prioritizing threats:
- **scope** of the analysis;
- rate **likelihood**.

The attacker model usually takes this form: "*an actor who starts at this side of this boundary with this privilege.*" For example, the anonymous internet attacker starts outside the outermost boundary, the authenticated user starts inside the application zone, and so on.

A possible list:
- anonymous internet attacker
- authenticated low-privilege user
- malicious or compromised tenant
- compromised third-party dependency or supplier
- malicious insider with a given access level
- attacker with a foothold on one internal host

## How detailed should a DFD be?

- **Match the level of detail to what you can change.** For example, consider a browser. For a team building a web app, the browser is a single external entity, because they can't fix its internals. For the browser's own developers, the renderer/browser split is exactly what they need to analyse.
- **Split an element only where trust changes.** Draw two elements when the parts run with different privileges, handle different data, or are separated by an enforced mechanism such as a process sandbox, a network or a container. Otherwise keep one element. _The Vivaldi example: the browser process and the renderers become separate circles only because the sandbox lies between them._
- **Leave out what doesn't move data across a boundary.** Threads, functions, classes, libraries/DLLs, control flow are not relevant for this analysis. They may be relevant for other analyses: code review, sequence diagrams, dependency inventories. A DFD shows **where data goes** and **who you trust**, not how the code works.

General suggestion:

- Every element and every boundary in the diagram should raise at least one threat question.
- If it raises none, it's too detailed.
- If one box hides a trust boundary, it's too coarse.

## When should an OS process correspond to multiple process elements?

One process element is normally the right level. Modules in the same OS process share one address space and one set of privileges: if an attacker compromises one, they effectively control all of them. A data flow between two such modules is just a function call in memory. 

There are still a few cases where splitting into modules pays off:

1. **An isolation mechanism inside the process enforces a boundary.** Examples:
    
    - a JavaScript engine running untrusted scripts (V8, with its heap sandbox)
    - WebAssembly
    - an eBPF program checked by the kernel verifier
    - an embedded interpreter with restricted capabilities
    - hardware compartments (Intel MPK, CHERI)
    
    The interesting threat is escaping that mechanism.
    
2. **Only some modules handle untrusted input.** In a monolithic server, the TLS stack, the image decoder or the request parser touch attacker-controlled data, while the rest doesn't. Splitting them out shows where the attack surface is and leads to specific threats, such as memory corruption in the decoder, instead of one generic "server compromised".
3. **A module enforces a security property, and you need to check it can't be bypassed.** Examples: authentication, authorization, input validation, audit logging. Drawing them separately lets you ask: does every path to the database pass through the validation module? Does every sensitive action reach the audit log (repudiation)?
4. **The code comes from sources you trust differently.** Third-party libraries, plugins and drivers can be loaded into your process, like the 21 Intel DLLs in Vivaldi's GPU process. They have the same privileges but a different origin and patching cycle, which raises supply-chain and update questions.

**Synthetic Rule:**

- Split a process into modules only if doing so changes the threats you would write down.
- Don't draw a trust boundary between modules unless something actually enforces it.



