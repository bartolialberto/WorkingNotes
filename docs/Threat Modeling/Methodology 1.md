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