# Windows and Active Directory: why it is difficult to know who can do what

Suppose we have a file on a Windows computer. The question is simple: **who can read it? Who can delete it?**

Windows stores the access rights in the ACL of the file, so it seems enough to look at the ACL. In practice, finding the answer is very difficult. The rules are clear and precise, but there are many of them, and the information required is scattered in many places.

This document lists 12 reasons. For each one there are two examples:

- **Windows**: a single computer, `PC1`, with its own identities and groups;
- **Active Directory**: an organization with many computers, whose identities and groups are stored in a central archive.

The terms are those of [ACL Framework](ACL%20Framework.md), sections "Windows" and "Windows Active Directory". The examples are simplified: they illustrate the idea, not all the details.

Another document shows how an attacker can exploit this complexity in Active Directory: [From complexity to privilege escalation](Windows%20AD-ACL-complexity%201.md).

## What we need to know

- An **ACL** is a list of **entries**. Each entry **allows** or **denies** some access rights to an identity or to a group.
- A right that no entry mentions is denied.
- A file **inherits** entries from the folder that contains it. The entries written directly on the file are called **explicit**.
- In **Active Directory** (AD), the identities and the groups are objects, and have an ACL too. They are placed in containers called **organizational units** (OU), similar to folders. A name such as `CORP\Bob` indicates an identity of the domain `CORP`, that is, of the organization.

## Overview

| Family | Reason | In one sentence |
| --- | --- | --- |
| **Who** | 1. Many groups for each identity | The rights of all the groups add up. |
| | 2. Groups created by default | Identities are in groups that nobody has chosen. |
| | 3. Groups without a list of members | Windows decides who is in them at the moment of access. |
| **What** | 4. Many access rights and operations | There are tens of rights and hundreds of operations, and the mapping is not one-to-one. |
| | 5. Right on another resource | The ACL of the resource may not contain the answer. |
| **How the ACL is evaluated** | 6. Allow and deny together | One entry is not enough to know the answer. |
| | 7. Inheritance adds entries | The ACL contains entries written elsewhere, by others. |
| | 8. Inheritance may contradict | Two entries say the opposite, and "deny always wins" is false. |
| **Beyond the ACL** | 9. Owners and privileges | Some identities have rights that the ACL does not show. |
| | 10. Several checks in sequence | The ACL allows, but another check denies. |
| | 11. Changes do not have immediate effect | The ACL and the groups say one thing, a running program can do another. |
| | 12. Indirect power | Whoever controls an identity or a group obtains its rights. |

## Who: identities and groups

### Preliminary: the groups created by default

This list is not to be memorized. It shows **how many** groups exist before anybody creates one, and is useful for understanding better the consequences of reasons 1 and 2.

| Where | Groups created by default |
| --- | --- |
| **Windows**: each computer | **19** |
| **Active Directory**: the domain | **53**: 18 with the same names as those of a single computer, and 35 more |
| **Both**: special groups, without a list of members (reason 3) | **30** |

The numbers are those of the Microsoft documentation. They change slightly with the version of Windows and with the components installed: for example, `DnsAdmins` exists only where the DNS server has been installed.

**Windows: 19 groups on each computer**

| Purpose | Groups |
| --- | --- |
| Administration | `Administrators`, `Power Users`, `System Managed Accounts`, `Device Owners` |
| Normal use | `Users`, `Guests` |
| Access from another computer | `Remote Desktop Users`, `Remote Management Users`, `Distributed COM Users`, `Access Control Assistance Operators` |
| Single administration tasks | `Backup Operators`, `Network Configuration Operators`, `Cryptographic Operators`, `Hyper-V Administrators`, `Event Log Readers`, `Performance Log Users`, `Performance Monitor Users` |
| Used by Windows components | `IIS_IUSRS`, `Replicator` |

**Active Directory: 35 more groups**

The domain also has all the groups of the previous table, except `Power Users`.

| Purpose | Groups |
| --- | --- |
| Administration of the organization | `Domain Admins`, `Enterprise Admins`, `Schema Admins`, `Key Admins`, `Enterprise Key Admins`, `Group Policy Creator Owners` |
| Single administration tasks | `Account Operators`, `Server Operators`, `Print Operators`, `DnsAdmins`, `DHCP Administrators`, `DHCP Users`, `Storage Replica Administrators`, `Incoming Forest Trust Builders` |
| All the identities of a kind | `Domain Users`, `Domain Guests`, `Domain Computers`, `Domain Controllers`, `Read-only Domain Controllers`, `Enterprise Read-only Domain Controllers` |
| Servers with a special role | `Cert Publishers`, `Cloneable Domain Controllers`, `DnsUpdateProxy`, `RAS and IAS Servers`, `RDS Endpoint Servers`, `RDS Management Servers`, `RDS Remote Access Servers`, `Terminal Server License Servers` |
| Protection and compatibility | `Protected Users`, `Allowed RODC Password Replication`, `Denied RODC Password Replication`, `Pre–Windows 2000 Compatible Access`, `Windows Authorization Access`, `Certificate Service DCOM Access`, `WinRMRemoteWMIUsers__` |

**Special groups: 30, in both cases**

Some of them are meaningful only in Active Directory.

| Purpose | Groups |
| --- | --- |
| How the identity has reached the computer | `Interactive`, `Console logon`, `Remote Interactive Logon`, `Terminal Server User`, `Network`, `Dialup`, `Batch`, `Service`, `Proxy` |
| How the identity has been verified | `Authenticated Users`, `Anonymous Logon`, `NTLM Authentication`, `Digest Authentication`, `SChannel Authentication`, `Authentication authority asserted identity`, `Service asserted identity`, `Key trust`, `Fresh Public Key identity`, `MFA key property`, `Attested key property` |
| Where the identity comes from | `Everyone`, `This Organization`, `Other Organization`, `Enterprise Domain Controllers` |
| Relation with the resource | `Creator Owner`, `Creator Group`, `Owner Rights`, `Principal Self` |
| Others | `Restricted`, `Window Manager\Window Manager Group` |

Three observations:

- **The names do not say everything.** From the names, it is not evident what a member of `Server Operators` or `Account Operators` can do, nor that `Backup Operators` can read all the files.
- **Nobody has chosen.** Suppose Bob is a new identity of the domain, and nobody has inserted him in any group. When he works on `PC1`, he is already in at least 5 groups: `Domain Users`, `Users`, `Everyone`, `Authenticated Users`, `Interactive`.
- **This is only the beginning.** An organization adds its own groups, such as `Staff` and `Tutors`, often more numerous than those created by default.

To see the groups of a real system, use these PowerShell commands: `Get-LocalGroup` for a computer, `Get-ADGroup -Filter *` for a domain. The command `whoami /groups` shows the groups of the current identity, including the special ones.

### 1. Each identity belongs to many groups

An ACL normally mentions groups, not single identities. An identity can be in many groups, and the same identities can be in several groups at once. The rights allowed to all these groups **add up**.

| | Situation | Consequence |
| --- | --- | --- |
| **Windows** | The ACL of `plan.txt` has two entries: `Readers` can read, `Writers` can write. Bob is in both groups. | Bob can read and write. No single entry says so. |
| **Active Directory** | The ACL of `plan.txt` has one entry: `Staff` can read. Bob is in `Tutors`, and `Tutors` is in `Staff`. | Bob can read, but neither his name nor his group is in the ACL. In AD, groups can contain groups, on several levels. |

### 2. Many groups are created by default

Windows creates many groups by itself (19 on a computer, 53 in a domain: see the preliminary subsection) and inserts identities in some of them automatically. These groups appear in many ACLs.

| | Situation | Consequence |
| --- | --- | --- |
| **Windows** | The ACL of folder `C:\Projects` has an entry: `Users` can read. Alice creates on `PC1` an identity for Bob, who only has to use the printer. She does not insert him in any group. | Bob can read the folder. Windows has created `Users` and has inserted in it `Authenticated Users`, that is, whoever enters with valid credentials. Alice has chosen neither of the two. |
| **Active Directory** | The ACL of a folder of `PC1` has an entry: `Users` can read. Then `PC1` joins the domain. | Windows inserts the group `Domain Users` in `Users`. All the persons of the organization, even thousands, can now read the folder. The ACL has not changed. |

### 3. Some groups do not have a list of members

For some special groups, nobody can see or change the members. Windows decides who belongs to them according to **how** the access occurs.

| | Situation | Consequence |
| --- | --- | --- |
| **Windows** | The ACL of `plan.txt` has one entry: `INTERACTIVE` can read. This group contains whoever is working directly on the computer. | Bob can read the file while he works on `PC1`. He cannot read it from another computer through the network. The identity is the same. |
| **Active Directory** | The ACL of `plan.txt` has one entry: `Authenticated Users` can read. | Whoever has entered with valid credentials can read: all the persons of the domain, but also the computers, which have identities too. There is no list to look at. |

## What: access rights and operations

### 4. There are many access rights and many operations

**How many access rights?** Each kind of resource has its own. The following table counts the elementary rights, that is, those that cannot be divided further.

| Kind of resource | Access rights | Some examples | Operations |
| --- | --- | --- | --- |
| File or folder | **14** | read data, append data, read attributes, delete, change the ACL | about **130** functions |
| Service | **13** | start, stop, pause, change the configuration | about **20** functions |
| Registry key | **10** | read a value, write a value, create a subkey | about **40** functions |
| Process | **17** | terminate, read the memory, write the memory | not counted |
| Object of Active Directory | **14**, but see below | read a property, write a property, create an object | only **6** kinds of request: search, compare, add, delete, modify, rename or move |

The operations are the functions listed in the Microsoft documentation; for Active Directory, the requests of the LDAP standard that concern objects. The numbers give the order of magnitude: some functions do not require any right. There are also other kinds of resources, such as printers, network shares and threads.

**In Active Directory, 14 is only apparently a small number**, because many rights can be limited to a part of the object:

- the rights to read and write a property can concern any one of more than **1400** kinds of property; an account of a person can have more than **350**;
- the right to create an object can concern any one of more than **250** kinds of object;
- the "special" right corresponds in fact to more than **50** different rights, such as `Reset Password`.

**Windows shows a simplified view.** For files, the 14 elementary rights are grouped in a few sets with a simple name. "Modify" contains 11 of them, "Full control" all 14. The three additional ones are the most dangerous: delete the content of a folder, change the ACL, become the owner.

**The mapping between operations and access rights is not one-to-one.** Knowing the two lists is thus not enough:

| Difficulty | Example |
| --- | --- |
| One operation, **different rights** depending on its parameters | The function `CreateFile` opens a file: it may require the right to read, to write or to delete, depending on what the program declares. In AD, "modify" requires a different right for each property. |
| One operation, **several rights together** | Moving a file to another folder requires the right to delete it from the first folder **and** the right to create files in the second one. |
| One operation, **alternative rights** | Deleting a file requires a right on the file **or** another right on its folder (reason 5). |
| One right, **much more than its name says** | "Change the configuration" of a service includes choosing which program the service executes. Whoever has it can execute any program with the identity of the service, often a very powerful one. |
| Same internal code, **different meanings** | Windows stores each right as a number. The number `0x20` means "execute" for a file, "enter" for a folder, "stop" for a service, "write the memory" for a process, "write a property" for an object of AD. |

The consequence is that a simple question may have a complex answer:

| | Situation | Consequence |
| --- | --- | --- |
| **Windows** | Alice wants Bob to be able to change `plan.txt`. She chooses "Full control" instead of "Modify", because the two seem similar. | Bob can also change the ACL of the file, and thus let other persons in. This right is one of the three that "Modify" does not include. |
| **Active Directory** | The helpdesk has the right to "write" on the account of Bob, which can have more than 350 properties. | "Write" is not a sufficient answer: the entry may concern all the properties or only one, such as the telephone number. One must look at the details of the entry. |

### 5. The right may be on another resource

Reason 4 has shown that the mapping is complex. This is the case that causes most mistakes: the right that decides is **on another resource**, not on the one that we are examining.

| | Situation | Consequence |
| --- | --- | --- |
| **Windows** | Bob does not have the right to delete `plan.txt`. He has the right "delete subfolders and files" on the folder that contains it. | Bob can delete the file. Looking only at the ACL of the file, one would say the opposite. |
| **Active Directory** | We want to know who can insert Bob in group `Staff`. We look at the ACL of Bob's account, and find nothing. | The right required is on the **group**: "write the property *members*". Nothing on Bob's account shows it. |

## How the ACL is evaluated

### 6. Allow and deny can be together

An ACL can contain entries that allow and entries that deny. Finding an entry that allows is not enough: one must verify that no other entry denies.

| | Situation | Consequence |
| --- | --- | --- |
| **Windows** | The ACL of `plan.txt` has two explicit entries: `Staff` is allowed to read, `Interns` is denied. Bob is in both groups. | Bob cannot read. Whoever sees only the entry for `Staff` gives the wrong answer. |
| **Active Directory** | The ACL of an OU has two explicit entries: `Helpdesk` is allowed to create accounts, `Interns` is denied. Carol is in `Helpdesk` and in `Milan Office`, which is in `Interns`. | Carol cannot create accounts. To discover it, one must also follow the groups contained in other groups. |

### 7. Inheritance adds entries to the ACL

A resource receives entries from the containers above it. The person who manages the resource may not know them, because someone else has written them elsewhere.

| | Situation | Consequence |
| --- | --- | --- |
| **Windows** | Alice creates `plan.txt` in `C:\Shared` and adds one entry: Bob can read. The folder has an entry, inherited by its files: `Staff` can modify. | Alice believes that only Bob can read her file. All the members of `Staff` can read it, and also modify it. |
| **Active Directory** | The account of Bob is in OU `Tutors`, which is in OU `Teaching`, which is in the domain. Years ago, an administrator added an entry on the whole domain: `Helpdesk` can reset passwords. | The helpdesk can reset the password of Bob. The entry was written three levels above. |

### 8. Inheritance may give contradictory indications

Two entries may say the opposite. Many people believe that "deny always wins", but it is **false**. Two rules come first:

1. an **explicit** entry prevails over an inherited one;
2. among inherited entries, that of the **nearest** container prevails.

Only between entries at the same level does deny prevail over allow.

| | Situation | Consequence |
| --- | --- | --- |
| **Windows** | Folder `C:\Shared` denies reading to `Interns`, and its files inherit the entry. The file `plan.txt` has an explicit entry: Bob can read. Bob is in `Interns`. | Bob **can** read. The explicit allow prevails over the inherited deny. |
| **Active Directory** | An entry on the whole domain denies `Interns` the right to reset passwords. An entry on OU `Students` allows it. | The members of `Interns` **can** reset the passwords of the students. Both entries are inherited, but the OU is nearer than the domain. |

## Beyond the ACL

### 9. Owners and privileges

Some rights do not appear as entries in the ACL. The **owner** of a resource can, by default, change its ACL, even if no entry says so. A **privilege** is a right on the whole computer, which may avoid the ACLs.

| | Situation | Consequence |
| --- | --- | --- |
| **Windows** | The ACL of `salaries.txt` has only one entry: Alice can read. Bob is in group `Backup Operators`, which has the privilege of making copies of all the files. | Bob can read the content of the file by means of a backup program. The ACL does not mention him. |
| **Active Directory** | Carol, a technician, created group `Tutors`. She is thus its owner. Later she moves to another office, and all the entries that mention her are removed. | Carol can still change the ACL of the group, and give herself all the rights again. |

### 10. Several checks in sequence

An operation may have to pass more than one check, each with its own rules. The ACL of the resource is only one of them.

| | Situation | Consequence |
| --- | --- | --- |
| **Windows** | Folder `C:\Shared` is accessible through the network. There are two ACLs: that of the network share, which allows only reading, and that of the folder, which allows Bob to modify. | Bob can modify the files while he works on `PC1`. Through the network, he can only read them: both ACLs must allow the operation. |
| **Active Directory** | A server contains `plan.txt`. Both its ACLs allow Bob to read. The administrators of the domain have set a rule for all the servers: `Interns` cannot access them through the network. Bob is in `Interns`. | Bob cannot read the file from his computer. The reason is not in any ACL of that server. |

### 11. Changes do not have immediate effect

When Bob logs on, Windows prepares a list of his groups, called **access token**. His programs use that list, which is not updated until he logs on again.

| | Situation | Consequence |
| --- | --- | --- |
| **Windows** | `Writers` can modify `plan.txt`. Alice removes Bob from `Writers` while he is working on the computer. | Bob can still modify the file, until he logs off. The ACL and the list of members say the opposite. |
| **Active Directory** | Alice removes Bob from group `Staff` in AD. Bob is working on his computer and uses files on three servers. | Each computer may continue to use the old groups for some time. Moreover, AD is stored in several servers, and the change takes time to reach all of them. |

### 12. Indirect power

A person may have no right on a resource, but be able to **obtain** it, by controlling an identity or a group that has it.

| | Situation | Consequence |
| --- | --- | --- |
| **Windows** | The ACL of `exams.txt` has one entry: `Teachers` can read. Carol is not in `Teachers`, but is an administrator of the computer. | Carol can insert herself in `Teachers`, log on again and read the file. |
| **Active Directory** | Only Alice can read `exams.txt`. Dave works at the helpdesk and can reset the password of Alice. | Dave can choose a new password for Alice, enter with her identity and read the file. The ACL of the file mentions neither Dave nor the helpdesk. |

## Putting all together

The following two cases combine several reasons. In both, looking at a single entry suggests an answer, and the answer is wrong.

### Windows: can Bob delete `C:\Shared\plan.txt`?

**It seems that he cannot.** Bob is in group `Interns`, and the ACL of the file has an entry that denies `Interns` the right to delete.

Let us analyze. The overall scenario is the following. Bob is in groups `Interns` and `Assistants`, and there are two ACLs to consider:

| Resource | Entries of the ACL |
| --- | --- |
| File `plan.txt` | Explicit: Bob can read<br>Inherited: `Interns` is **denied** the right to delete<br>Inherited: `Staff` can modify |
| Folder `C:\Shared` | `Assistants` has "Full control", for this folder only |

1. *Which groups?* Those of Bob are `Interns` and `Assistants`. The entry for `Staff` does not concern him (reason 1).
2. *What does the ACL of the file say?* The explicit entry allows only reading. The inherited entry for `Interns` denies deleting (reasons 6 and 7). This ACL confirms the first impression.
3. *Are there other ways?* A file can also be deleted by whoever has the right "delete subfolders and files" on the folder (reason 5).
4. *Does Bob have it?* "Full control" includes it (reason 4), and Bob is in `Assistants`.

**Yes, Bob can delete the file**, although the ACL of the file denies it.

### Active Directory: can Dave reset the password of Alice?

**It seems that he cannot.** Dave is in group `Interns`, and the ACL of the whole domain has an entry that denies `Interns` the right to reset passwords.

Let us analyze. The overall scenario is the following. Dave is in `Interns`, but also in `Milan Office`, which is in `Helpdesk`. The account of Alice is in OU `Teachers`. There are three ACLs to consider:

| Resource | Entries of the ACL |
| --- | --- |
| Whole domain | `Interns` is **denied** the right to reset passwords |
| OU `Teachers` | `Helpdesk` can reset passwords |
| Account of Alice | No explicit entry; it inherits the two above |

1. *Which groups?* `Interns`, `Milan Office` and, through the latter, `Helpdesk` (reason 1).
2. *Which entries concern him?* Both, and they say the opposite (reason 6).
3. *Which one prevails?* Both are inherited (reason 7). The OU is nearer to the account than the domain, so its entry comes first (reason 8).

**Yes, Dave can reset the password**, and can thus also read all the files of Alice (reason 12).

## Can a tool give the answer?

Only in part. In the advanced security settings of a file, Windows has a tab called *Effective Access* (*Effective Permissions* in older versions). Given **one identity** and **one resource**, it calculates the access rights. This is useful for reasons 1, 6, 7 and 8. However:

- it does not consider everything: for example, the groups that depend on how the access occurs (reason 3);
- it does not show indirect power (reason 12);
- it answers the question "what can Bob do on this file?". The question "**who** can access this file?" is much harder: it would require repeating the calculation for all the identities.

## Is Windows badly designed?

Not necessarily. Each mechanism exists for a good reason: groups avoid writing one entry for each person, inheritance avoids writing the same ACL on thousands of files, and deny allows exceptions. Linux is simpler to understand, but it can also express less.

The complexity has a cost, however. If nobody is able to say who can access a resource, nobody notices that someone can do too much. This is one of the reasons why the **least-privilege principle** is so often violated in practice.

Some habits reduce the problem:

- give rights to groups, not to single identities;
- use few levels of groups contained in other groups;
- avoid deny entries, and explicit entries on single files;
- write entries on few folders and OUs, and let inheritance do the rest.

## Sources

### Microsoft documentation

- **Groups**
    - [Groups of a computer](https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-server-2008-R2-and-2008/cc771990%28v=ws.11%29)
    - [Groups of a domain and groups in groups](https://learn.microsoft.com/en-us/windows-server/identity/ad-ds/manage/understand-security-groups)
    - [Groups without a list of members](https://learn.microsoft.com/en-us/windows-server/identity/ad-ds/manage/understand-special-identities-groups)
- **Access rights and operations on files**
    - [Rights on files](https://learn.microsoft.com/en-us/windows/win32/fileio/file-access-rights-constants)
    - [Sets of rights on files](https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-server-2008-R2-and-2008/cc732880%28v=ws.11%29)
    - [Functions on files](https://learn.microsoft.com/en-us/windows/win32/fileio/file-management-functions)
    - [Deleting a file](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-deletefilew)
- **Access rights and operations on other resources**
    - [Rights on services](https://learn.microsoft.com/en-us/windows/win32/services/service-security-and-access-rights)
    - [Functions on services](https://learn.microsoft.com/en-us/windows/win32/services/service-functions)
    - [Rights on registry keys](https://learn.microsoft.com/en-us/windows/win32/sysinfo/registry-key-security-and-access-rights)
    - [Functions on the registry](https://learn.microsoft.com/en-us/windows/win32/sysinfo/registry-functions)
    - [Rights on processes](https://learn.microsoft.com/en-us/windows/win32/procthread/process-security-and-access-rights)
- **Access rights in Active Directory**
    - [Rights on AD objects](https://learn.microsoft.com/en-us/windows/win32/api/iads/ne-iads-ads_rights_enum)
    - [Special rights in AD](https://learn.microsoft.com/en-us/windows/win32/adschema/extended-rights)
    - [Reset Password](https://learn.microsoft.com/en-us/windows/win32/adschema/r-user-force-change-password)
    - [Kinds of object in AD](https://learn.microsoft.com/en-us/windows/win32/adschema/classes-all)
    - [Kinds of property in AD](https://learn.microsoft.com/en-us/windows/win32/adschema/attributes-all)
    - [Properties of a person](https://learn.microsoft.com/en-us/windows/win32/adschema/c-user)
- **How access is decided**
    - [Order of the entries](https://learn.microsoft.com/en-us/windows/win32/secauthz/order-of-aces-in-a-dacl)
    - [Owner](https://learn.microsoft.com/en-us/windows/win32/secauthz/owner-of-a-new-object)
    - [Privileges](https://learn.microsoft.com/en-us/windows/win32/secauthz/privilege-constants)
    - [Access token](https://learn.microsoft.com/en-us/windows/win32/secauthz/access-tokens)
    - [Share and folder](https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-server-2008-R2-and-2008/cc754178%28v=ws.11%29)
    - [Denying access through the network](https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-10/security/threat-protection/security-policy-settings/deny-access-to-this-computer-from-the-network)
    - [Effective permissions](https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-server-2008-R2-and-2008/cc772184%28v=ws.11%29)

### Other sources

- **LDAP**
    - [LDAP standard (RFC 4511)](https://www.rfc-editor.org/rfc/rfc4511)
