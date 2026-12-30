# Security requirements that need mandatory access control

ACLs and identity-based rights are enough for many security requirements, but not for all of them. This document describes 5 realistic requirements that they cannot express, or that would be impractical to express with them. All of them can be implemented with **rules within the reference monitor, valid for the whole system**: for each requirement, the document describes the rule and its effect.

The terms are those of [ACL Framework](ACL%20Framework.md). The rules are simplified: they illustrate the idea, not all the details.

## What we need to know

### Discretionary and mandatory

- **Discretionary access control** (DAC): the access rights on a resource are decided by its **owner**, or by whoever has received this right from the owner. The ACLs of Linux and Windows files are an example.
- **Mandatory access control** (MAC): the access is decided by **rules for the whole system**. Neither the owner of a resource nor the subjects that use it can change the rules or avoid them.

DAC has two basic limits:

1. **The owner decides.** The security of the resource depends on the decisions of its owner, who may make a mistake or not respect the requirement.
2. **A program has all the rights of the identity that executes it.** If Bob executes a malicious program, that program can do all that Bob can do.

Each of the 5 requirements conflicts with at least one of these limits.

## How mandatory access control is implemented

In MAC, there is information in a third place: not only with the resource and with the identity, but also **within the reference monitor**.

![With mandatory access control, the reference monitor also contains rules for the whole system, which compare the labels of subject and resource](figures/mandatory-access-control.svg)

Mandatory access control is implemented with labels and rules:

- **Labels**: the system assigns a label to each subject and to each resource, such as `teacher`, `confidential`, `web-server`. A label is an attribute. The owner of a resource cannot change its label.
- **Rules**: they are stored within the reference monitor. Each rule says which operations are allowed, depending on the label of the subject and on the label of the resource.
- **Decision**: for each operation, the reference monitor compares the two labels according to the rules. Normally the ACL must allow the operation too: an ACL can restrict further what the rules allow, but cannot extend it.

For example, Alice adds to the ACL of `exam.docx` an entry that allows Bob to read. Bob has label `student`, the file has label `exam`, and a rule says that only subjects with label `teacher` can read resources with label `exam`. The ACL allows, the rule does not: the operation is denied.

The rules are **the same for the whole system**:

- they mention neither single identities nor the owner of the resource. The result depends only on the labels;
- no subject can exempt itself, administrators included;
- exceptions are possible, but they are part of the rules: the *security administrator* decides them, not the owner.

Some rules do not depend on the label of the subject either: for example, "nobody can modify the logs".

The implementation must guarantee three properties:

1. **Complete mediation**: no operation avoids the reference monitor, including those of the administrators.
2. **Reliable labels**: the system assigns them, and subjects and owners cannot change them.
3. **Protected rules**: only the security administrator can change them, and not the person who administers the system every day.

They correspond to the requirements of every reference monitor: the first means that it is *always invoked*, the other two that it is *protected from tampering*.

## Overview

| Requirement | With DAC | Labels required | What the rule guarantees |
| --- | --- | --- | --- |
| 1. No sharing at the owner's discretion | Impossible in Linux; only in part in Windows | Role of the subject, kind of document | Only teachers read the original document. For its copies, requirement 2 is necessary |
| 2. Confidentiality follows the content | Impossible to guarantee | Level of the subject and of the resource | The content does not reach a lower level within the system |
| 3. A compromised service stays confined | Impractical | Program that the process executes, kind of resource | The service accesses only the resources that it needs, whoever controls it |
| 4. What comes from the Internet cannot modify what is trusted | Impractical | Integrity level of the subject and of the resource | The program cannot modify the documents, if it starts with the correct level |
| 5. Administrators have limits | Impossible, if administrators can avoid the ACLs | Role of the subject, kind of resource | Administrators cannot read the records nor change the logs, if they cannot change the rules |

## The five requirements

### 1. No sharing at the owner's discretion

> Exam papers can be read only by teachers. Not even the teacher who wrote a paper can give access to anyone else.

- **Example**: Alice, a teacher, writes `exam.docx`. Bob, a student who helps her, asks to see it. Alice adds to the ACL an entry that allows Bob to read.
- **Why DAC is not enough**: Alice is the owner, and by default an owner can change the ACL. The requirement is satisfied only as long as all the teachers respect it. One could give the ownership of all the papers to an administrator, but then an administrator must act for each new document. In Windows, an entry for the special group `Owner Rights` can prevent Alice from changing the ACL, but not from creating a copy with a different ACL in another folder.
- **Labels**: the subject has a *role* (`teacher`, `student`); the document has a *kind* (`exam`).
- **Rule**: a subject can read a resource with label `exam` only if it has label `teacher`.
- **Effect**: the entry added by Alice has no effect: the ACL allows Bob, but the rule does not.
- **What remains outside**: Alice can read the document, and could copy its content to another file, without label `exam`. Preventing this is the purpose of requirement 2.

### 2. Confidentiality follows the content

> Whoever reads a confidential document must not be able to copy its content to a place readable by persons who are not authorized, either by mistake or because of a malicious program.

- **Example**: Alice is authorized to read `salaries.xlsx`. She executes a program downloaded from the Internet, which secretly copies the content to a public folder.
- **Why DAC is not enough**: an ACL protects the **file**, not the **information**. The program has the identity of Alice, so it can read the file and create a copy with a different ACL.
- **Labels**: subject and resource have a *level*, such as `public` or `confidential`.
- **Rule**: a subject can read only resources of its own level or lower, and can write only to resources of its own level or higher. A new file takes the level of the subject that creates it.
- **Effect**: a program that can read `salaries.xlsx` has level `confidential`, and thus cannot write to a public folder, whoever executes it.
- **What remains outside**: whatever does not pass through the reference monitor, such as a photograph of the screen. Moreover, a document must sometimes become public: a few trusted programs or persons must be authorized to lower its level. This exception is itself part of the rules: the security administrator decides it, not the owner.

This is the idea of the **Bell-LaPadula** model, often summarized as *no read up, no write down*.

### 3. A compromised service stays confined

> The web server can read only the pages of the site and write only its own logs, even if an attacker takes control of it, and even if it runs with identity `root`.

- **Example**: an attacker exploits a vulnerability of the web server and executes commands with its identity. The commands read `/etc/passwd` and other files that everybody can read.
- **Why DAC is not enough**: the process can access all that its identity can access, including the many files readable by everybody. If the identity is `root`, the ACLs do not stop it. One would need a separate identity for each service, and correct ACLs on **all** the resources of the system.
- **Labels**: the process has a label that depends on the **program** that it executes (`web-server`); the resources have a *kind* (`web-page`, `web-log`).
- **Rule**: a subject with label `web-server` can only read resources with label `web-page` and write to those with label `web-log`. All that is not mentioned is denied.
- **Effect**: the attacker controls the process, but the process keeps its label, and the identity `root` does not appear in the rule.
- **What remains outside**: the attacker can still do what the rule allows, such as reading the pages and writing false logs.

### 4. What comes from the Internet cannot modify what is trusted

> A program that opens files downloaded from the Internet cannot modify the documents of the person who executes it, nor the configuration of the system.

- **Example**: Bob opens a downloaded PDF file. The file exploits a vulnerability of the PDF reader and encrypts all the documents of Bob, in order to ask for a ransom.
- **Why DAC is not enough**: the PDF reader has the identity of Bob, so it can modify all his documents. The ACL does not distinguish Bob from his programs. One would need a separate identity for each program, with its own rights on the documents.
- **Labels**: subject and resource have an *integrity level*, such as `low` or `medium`. Programs that process data from the Internet start with level `low`; the documents have level `medium`.
- **Rule**: a subject cannot write to resources of a level higher than its own.
- **Effect**: the PDF reader cannot modify the documents, even if the ACL allows Bob to do it.
- **What remains outside**: this rule does not prevent **reading** the documents. Moreover, it works only if the program starts with level `low`.

The rule concerns integrity, while that of requirement 2 concerns confidentiality. For this reason the forbidden direction of writing is the opposite: there, to lower levels; here, to higher levels.

### 5. Administrators have limits

> System administrators can install software and restart servers, but they cannot read the medical records of patients, nor modify or delete the logs of their own actions.

- **Example**: Eve, a system administrator, reads the medical record of a colleague out of curiosity, and then deletes the lines of the log that show it.
- **Why DAC is not enough**: an administrator can normally avoid the ACLs, change them, or become the owner of any resource.
- **Labels**: the subject has a *role* (`system-administrator`, `doctor`); the resources have a *kind* (`medical-record`, `log`).
- **Rules**: a subject can read a resource with label `medical-record` only if it has label `doctor`. **Nobody** can modify or delete existing lines of a resource with label `log`: it is only possible to add new ones.
- **Effect**: Eve can neither read the medical record nor delete the lines of the log. This holds on condition that the administrators of the system cannot change the rules, or replace the reference monitor by installing software: a separate security administrator is thus required.
- **What remains outside**: whoever can take the disk out of the server can read it with another computer. Encryption is necessary, and often also sending the logs to another server.

The rule on the logs is the only one that **does not look at the subject**: the answer is "no" for everybody.

## Real systems

| System | What it offers | Useful for requirements |
| --- | --- | --- |
| **SELinux** (Linux, Android) | Each process and each resource has a label; rules written by whoever configures the system. Rules based on the program are the most used; rules based on levels are optional. Separate roles for the administration of the system, of security and of logs can be configured. | 1, 2, 3, 4, 5 |
| **AppArmor** (Linux) | A list of allowed operations for each program. Resources do not have a label: they are identified by their path. | 3, in part 4 |
| **Windows**: Mandatory Integrity Control | Each process and each resource has an integrity level. By default, writing to a higher level is forbidden, reading is not. | 4 |

In Linux, the ACL is examined first and the rules later; in Windows, the integrity level is examined first and the ACL later. The result is the same: both must allow the operation.

## Support in the systems of the other documents

The systems are those of [ACL Summary Tables](ACL%20Summary%20Tables.md) and [ACL Framework](ACL%20Framework.md).

- **Yes** means that the system has mandatory access control in the sense of this document.
- **In part** means that the administrators can set rules for the whole system or organization, which the owners of the resources cannot avoid. However, the rules are not a general mechanism based on labels.
- **No** means that the system has no mechanism of its own.

**Operating systems**

- **Linux**: yes. [SELinux](https://github.com/SELinuxProject/selinux-notebook/blob/main/src/mac.md), [AppArmor](https://documentation.ubuntu.com/server/how-to/security/apparmor/), [Smack](https://docs.kernel.org/admin-guide/LSM/Smack.html)
- **Windows**: yes, for integrity: [Mandatory Integrity Control](https://learn.microsoft.com/en-us/windows/win32/secauthz/mandatory-integrity-control). In part, for the files of the servers: [Central Access Policies](https://learn.microsoft.com/en-us/windows-server/identity/solution-guides/scenario--central-access-policy)
- **Windows Active Directory**: in part. [Authentication Policies and Silos](https://learn.microsoft.com/en-us/windows-server/security/credentials-protection-and-management/authentication-policies-and-authentication-policy-silos)
- **Android**: yes. [SELinux](https://source.android.com/docs/security/features/selinux)

**Application servers**

- **PostgreSQL**: yes, on Linux with SELinux. [sepgsql](https://www.postgresql.org/docs/current/sepgsql.html)
- **Tomcat**: no. The [Security Manager](https://tomcat.apache.org/migration-11.0.html), which restricted what applications could do, was removed in version 11
- **Exchange Server**: in part. [Mail flow rules](https://learn.microsoft.com/en-us/exchange/policy-and-compliance/mail-flow-rules/mail-flow-rules)
- **Dovecot**: in part. [Global ACLs](https://doc.dovecot.org/latest/core/plugins/acl.html)
- **Postfix**: in part. [Access restriction lists](https://www.postfix.org/SMTPD_ACCESS_README.html)

**Cloud services**

- **GitHub, both kinds of token**: in part. [Personal access token policies](https://docs.github.com/en/organizations/managing-programmatic-access-to-your-organization/setting-a-personal-access-token-policy-for-your-organization), [Enterprise policies](https://docs.github.com/en/enterprise-cloud@latest/admin/enforcing-policies/enforcing-policies-for-your-enterprise/enforcing-repository-management-policies-in-your-enterprise), [Rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets)
- **Amazon AWS**: in part. [Service control policies](https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_scps.html), [Resource control policies](https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_rcps.html)
- **Google Cloud**: in part. [Organization Policy](https://cloud.google.com/resource-manager/docs/organization-policy/overview), [Deny policies](https://cloud.google.com/iam/docs/deny-overview), [Principal Access Boundary policies](https://cloud.google.com/iam/docs/principal-access-boundary-policies), [VPC Service Controls](https://cloud.google.com/vpc-service-controls/docs/overview)

An application server that has no mandatory access control can still be confined **from outside**: on Linux, SELinux or AppArmor can restrict what the process of the server does, as in requirement 3.

## Why not use mandatory access control everywhere?

Because it has a cost:

- **somebody must write the rules** and assign a label to every resource. A mistake can stop an application that worked;
- **legitimate operations become more difficult**. With the rule of requirement 2, Alice cannot copy to a public file even a harmless sentence of a confidential document;
- **exceptions are inevitable**, and each exception is a point that an attacker can look for.

For this reason, real systems normally use DAC for the everyday sharing of resources, and add a few mandatory rules where a mistake would be most serious.

## Sources

The documentation of the systems listed in "Support in the systems of the other documents" is linked there.

### Official documentation of the systems

- **Linux**
    - [SELinux: mandatory access control](https://github.com/SELinuxProject/selinux-notebook/blob/main/src/mac.md)
    - [SELinux: rules based on the program](https://github.com/SELinuxProject/selinux-notebook/blob/main/src/type_enforcement.md)
    - [SELinux: rules based on levels](https://github.com/SELinuxProject/selinux-notebook/blob/main/src/mls_mcs.md)
    - [SELinux: role of the security administrator](https://github.com/SELinuxProject/refpolicy/blob/main/policy/modules/roles/secadm.if)
    - [SELinux: role of the administrator of the logs](https://github.com/SELinuxProject/refpolicy/blob/main/policy/modules/roles/auditadm.if)
    - [AppArmor](https://documentation.ubuntu.com/server/how-to/security/apparmor/)
- **Android**
    - [SELinux in Android](https://source.android.com/docs/security/features/selinux)
- **Windows**
    - [Mandatory Integrity Control](https://learn.microsoft.com/en-us/windows/win32/secauthz/mandatory-integrity-control)

### Definitions

- **NIST**
    - [Discretionary access control](https://csrc.nist.gov/glossary/term/discretionary_access_control)
    - [Mandatory access control](https://csrc.nist.gov/glossary/term/mandatory_access_control)
