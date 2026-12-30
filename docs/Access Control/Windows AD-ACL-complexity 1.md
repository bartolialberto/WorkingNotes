# Windows Active Directory: from complexity to privilege escalation

**Privilege escalation** means obtaining more access rights than those that one is supposed to have. In Active Directory, it is often not necessary to exploit a software vulnerability: a **chain of steps, each made possible by rights that somebody has assigned**, may be enough. Nobody has decided the whole chain, and nobody has noticed it, for the 12 reasons described in [Windows ACL complexity](Windows-ACL-complexity.md). The numbers of the reasons mentioned below are those of that document.

**BloodHound** is a well-known tool that finds these chains. It reads from AD the identities, the groups, the computers and their ACLs, and builds a graph:

- each **node** is an identity, a group or a computer;
- each **arrow** is a possible step, such as "is a member of", "can reset the password of", "can add members to", "is an administrator of".

A chain is a **path** in the graph. An attacker looks for a path from an identity already obtained, for example by phishing, to a powerful one. The administrators can use the same tool to find the paths first, and remove them.

Much of the information required can be read by every authenticated identity (reason 3): any identity of the domain, even with no special right, is often enough to begin.

In the following cases, an attacker has the credentials of an ordinary person. Each case begins with what one sees by looking only at the two ends of the path: the **position of the attacker** and the **target**. Both seem in order. The problem is in the middle.

## Case 1: a password that can be reset

- **The position of the attacker seems harmless.** The attacker has the credentials of Bob, an ordinary employee of the Milan office. Bob is not an administrator of any computer, and has no right on servers.
- **The target seems configured as expected.** The objective is server `SRV1`, which contains the exams. Its only administrator, besides the technicians, is `svc-exams`, the identity of the program that manages the exams. The program needs it, and Bob does not appear anywhere.

Yet there is a path from Bob to `SRV1`:

![Path from Bob to SRV1: Bob is in Milan Office, which is in Helpdesk, which can reset the password of svc-exams, which is an administrator of SRV1](figures/escalation-1-password.svg)

| Step | Why it is possible | Reason |
| --- | --- | --- |
| Bob has the rights of `Helpdesk` | He is in `Milan Office`. Months ago, somebody inserted the whole office in `Helpdesk`, because two colleagues had to help with the passwords. | 1 |
| `Helpdesk` can reset the password of `svc-exams` | The entry was meant for persons, but was written on the whole domain. `svc-exams`, the identity of a program, inherits it. | 7 |
| The attacker acts as `svc-exams` | Whoever chooses the password of an identity can use that identity. | 12 |

**Better:** insert in `Helpdesk` only the two colleagues; write the entry only on the OU of the persons that the helpdesk assists.

## Case 2: a group whose members can be changed

- **The position of the attacker seems harmless.** The attacker has the credentials of Carol, a secretary. Her only special right is on group `Room Managers`, whose description she keeps up to date. The name of the group does not suggest any power on servers.
- **The target seems configured as expected.** The objective is again server `SRV1`. Its administrators are the members of group `Server Managers`, as the name says. Carol is not in this group, and cannot modify it.

Yet there is a path from Carol to `SRV1`:

![Path from Carol to SRV1: Carol can write all the properties of Room Managers, including its members; Room Managers is in Server Managers, which is an administrator of SRV1](figures/escalation-2-group.svg)

| Step | Why it is possible | Reason |
| --- | --- | --- |
| Carol can change the members of `Room Managers` | She had to update only the **description** of the group. The entry says "write", without specifying the property: it thus concerns all the properties, including the members. | 4 |
| `Room Managers` has the rights of `Server Managers` | It was inserted there because its members had to restart a server in a classroom. | 1 |
| The attacker inserts Carol in `Room Managers` | Whoever controls the members of a group can obtain all its rights. After a new logon, Carol is an administrator of `SRV1`. | 12 |

**Better:** allow Carol to write only the property `description`; do not insert in `Server Managers` a group created for another purpose.

## Case 3: a default group in the wrong place

- **The position of the attacker seems harmless.** The attacker has the credentials of **any** person of the domain. Nobody has given this person any special right: in Active Directory, the only group is `Domain Users`, which contains everybody.
- **The target seems configured as expected.** The objective is the whole domain, that is, group `Domain Admins`. Its members are only Eve and a few other trusted persons, and nobody else can modify the group.

Yet there is a path from any person to `Domain Admins`:

![Path from any person to Domain Admins: any person is in Domain Users, which is an administrator of PC5, which may contain the credentials of Eve, who is in Domain Admins](figures/escalation-3-default-group.svg)

| Step | Why it is possible | Reason |
| --- | --- | --- |
| Any person is in `Domain Users` | Windows inserts every new person in this group automatically. | 2 |
| `Domain Users` is an administrator of `PC5` | A technician inserted the group in `Administrators` of `PC5`, in order to solve quickly a problem with a program. It seemed to concern only one computer. | 1, 2 |
| The attacker obtains the credentials of Eve | Eve, an administrator of the domain, sometimes works on `PC5`. Her credentials may remain in the memory of the computer, and the administrators of the computer can read them. | 9, 12 |

**Better:** never insert `Domain Users` in `Administrators`; the administrators of the domain should not log on to ordinary computers.

## What the three cases have in common

- **Each step is an authorized operation, or a consequence of rights assigned regularly.** For example, no ACL allows stealing the credentials of Eve, but whoever administers a computer can do it. The reference monitor works correctly: it is the configuration that violates the least-privilege principle.
- **Each configuration had an understandable motive.** The danger is in the combination.
- **Looking at one ACL, or at one group, is not enough.** The question is not only "who can access this resource?", but also "who can **become** someone who can access it?".

## Sources

- **BloodHound documentation**
    - [Introduction](https://bloodhound.specterops.io/get-started/introduction)
    - [Resetting a password](https://bloodhound.specterops.io/resources/edges/force-change-password)
    - [Adding members](https://bloodhound.specterops.io/resources/edges/add-member)
    - [Writing all the properties](https://bloodhound.specterops.io/resources/edges/generic-write)
    - [Administrator of a computer](https://bloodhound.specterops.io/resources/edges/admin-to)
    - [Credentials in memory](https://bloodhound.specterops.io/resources/edges/has-session)

