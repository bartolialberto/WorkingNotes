## Access Control

The following sections describe a general framework and then examples of several systems. Examples are meant to be illustrative, not exhaustive.

The page [Compare the systems](Compare%20the%20systems.md) shows the diagrams of any two systems side by side.

While the general framework has a clean structuring, real systems are much more complex. They use different names for similar concepts, identical names for different concepts, apply a mix of the various components and mechanisms of the general framework.

Violations of the **least-privilege principle** are described in terms of **needs** of persons and applications:

- **Need**: what the person or application has to do.
- **Excess**: what its identity can do beyond the need (based on the access rights of that identity).
- **Risk**: what could go wrong.
- **Better**: access rights closer to the need.

## Principle of Complete Mediation

A **subject** asks to perform an **operation** on a **resource**. The **reference monitor** analyzes each operation and decides whether to allow it. The dashed boxes contain the information that the reference monitor can use for deciding.

![The reference monitor between subject and resource](figures/reference-monitor.svg)

The reference monitor should satisfy three requirements:

1. it is **always invoked**: no operation can avoid it;
2. it is **protected from tampering**: subjects cannot modify it, nor the information that it uses, without authorization;
3. it is **small enough to be verified** (i.e., to have "high assurance" that it contains no mistake).

The first requirement is the principle of **complete mediation**: *every* access to *every* resource must be checked.

Real systems satisfy this principle only in part. Each section says when the check occurs and what escapes it.

### Identity

An **identity** is a string, or a number, that identifies a person, an application or a service within a system. For example, `alice` may identify a person and `webapp` an application. The system does not see persons or applications: it sees only identities.

How a system verifies that an entity is entitled to use an identity (*authentication*) is another problem, not treated here.

An identity is meaningful only within its system: `alice` in Linux and `alice` in PostgreSQL are two different identities, even if they correspond to the same person.

Each section specifies what an identity corresponds to in that system. Many systems keep a record for each identity, called *account*.

A **group** is a set of identities.

> **Beware of the word *subject*.**
>
> - When a request (a subject) carries a JWT token, the part of the token containing the identity string is called "subject" (field `sub`).
> - X.509 certificates are often used, by both clients and servers, for *authentication*, which is a different problem from access control (*authorization*). The part of a certificate containing the string that will typically be used as identity in subsequent interactions is called "subject" (field *Subject* or *Subject Alternative Name*).
> - In access control (*authorization*), a subject is an active entity, not a string or another form of identifier.

### Subject, operation, resource

- **Subject**: the active entity that issues the operation, such as a process or a request. A subject is associated with an identity or, in some systems, with **no identity**. A subject has one or more **attributes**: what the reference monitor knows about the subject and can use for deciding. The most important is the identity; others may be groups, roles or the network address.
- **Resource**: what the system protects, such as a file or a table.
- **Operation**: what a subject **asks to do** on a resource, at a given moment.

### Access rights

Execution of a certain operation requires possession of certain **access rights**. Which access rights are required for each operation is part of the system design. An access right (or **permission**) is what an identity **is allowed to do** on a resource. 

For each operation, the reference monitor determines the access rights required, and verifies that the subject has **all** of them.

The actual configuration of access rights across identities and resources of a system can be imagined as a table, called **access matrix**, with a row for each identity and a column for each resource:

|             | `report.txt` | `exams.txt` | `plan.txt`  |
| ----------- | ------------ | ----------- | ----------- |
| **`alice`** | read, write  | read, write |             |
| **`bob`**   | read         |             | read, write |
| **`carol`** | read         |             |             |

In practice the table would be very large and almost empty, so no system stores it in this form. There are two ways of storing only the cells that are not empty: by column or by row.


### ACL: stored with the resource

An **access control list** (ACL) is a **column** of the matrix, stored with the resource. The ACL of `report.txt` is: `alice` → read, write; `bob` → read; `carol` → read.

Each element of the list is an **entry**, which says:

- **who**: an identity, or a set of identities, such as a group, a role or "everybody";
- **which access rights**;
- in some systems, whether the entry **allows** or **denies** them.

The reference monitor compares the attributes of the subject with the "who" of the entries. This is why attributes such as groups and roles are important: with an entry for group `staff`, there is no need for one entry for each member.

When several entries apply to the same subject, each system has its own rule for combining them: for example, adding all the rights allowed, or considering only the first entry that applies.

In some systems a resource has an **owner**, an identity that can change its ACL.

An ACL answers easily the question "who can access this resource?". The question "which resources can be accessed by this identity?" requires examining the ACLs of all the resources.

### Identity-based rights: stored with the identity

The alternative is to store with each identity a **row** of the matrix. The row of `bob` is: `report.txt` → read; `plan.txt` → read, write. We call these access rights **identity-based rights**; textbooks call the row *capability list*. They are **not an ACL**. The easy and difficult questions are exchanged.

Some systems use ACLs, others identity-based rights, others both.

Do not confuse identity-based rights with **attributes**, such as groups and roles, which are also stored with the identity. An attribute says *who* the subject is, and has no effect until an ACL mentions it. An identity-based right says *what* the subject can do.

The word *role* has different meanings in different systems: a set of identities, as in Tomcat; a single identity, as in AWS; a **set of access rights**, as in Google Cloud. In PostgreSQL, both identities and groups are called roles.

### Privileges: rights on the whole system

A **privilege** is a right that does not refer to a specific resource, but to the **whole system**. It is not a cell of the access matrix. A privilege can:

- **avoid the ACLs**: for example, reading any file, whatever its ACL says;
- allow an operation that **does not concern a single resource**: for example, shutting down the computer.

Privileges are stored with the identity or with its groups. 

### Containers

A **container** is a resource that contains other resources, such as a folder or a project. In some systems, the entries of a container also apply to its content (**inheritance**). In others, each resource has only its own ACL.

With inheritance, a single entry can give access to many resources, including future ones.

### Expressiveness

In principle, each cell of the access matrix could contain any set of access rights, independently of all the other cells. In practice, this is not the case: some policies cannot be specified at all, others can be specified only with difficulty.

**Constraints**: no configuration satisfies the policy.

- **Operations that cannot be distinguished.** Operations that depend on the same access right can only be allowed or denied together. In Linux, the right `w` on a file allows both adding data at the end and modifying the existing data: an ACL cannot allow only the former.
- **Decisions that cannot be assigned.** In Linux, only the owner of a resource and `root` can change its ACL. This ability cannot be given to other identities, nor taken away from the owner.

**Difficulties**: a configuration exists, but it is inconvenient and easy to get wrong.

- **Exceptions.** Consider the policy "all the members of the group, except `bob`". If the system can **deny** an access right explicitly, as in Windows, one more entry is enough. If it can only allow, as in PostgreSQL, one must create another group without `bob`, and keep the two groups aligned whenever a member changes.

The **expressiveness** of a system is the set of security policies that can be specified in it. It depends only on the constraints, not on the difficulties. In practice, however, difficulties matter too: a configuration that is difficult to write often ends up giving more access rights than necessary.

Different systems have different expressiveness. [Windows vs Linux](Windows-vs-Linux-ACL.md) describes 5 realistic requirements that can be satisfied with the ACLs of Windows, but not with those of Linux. More expressiveness is not necessarily an advantage: it also makes it more difficult to understand who can do what (see [Windows ACL complexity](Windows-ACL-complexity.md)). 

## Hardware

### A hypothetical CPU

This system does not exist, but it is similar to real ones. It is the simplest example of the general framework: two subjects, one kind of resource, three operations.

![A hypothetical CPU: a circuit between the privilege level and the memory pages](figures/hypothetical-cpu.svg)

- **Reference monitor**: a hardware device, conceptually placed between the CPU and the memory, through which every access to memory passes. It allows an operation only if the ACL of the page gives the corresponding right to the current level.
- **Subject**: the **privilege level** at which the CPU is executing, `high` or `low`. The operating system is executed at level `high`, all the other programs at level `low`.
- **Identity**: the level itself. 
- **Attributes of the subject**: only the level.
- **Resource**: a **memory page**, that is, a block of memory of fixed size, such as 4096 bytes.
- **Operation**: read (`R`), write (`W`) or execute (`X`), that is, fetch an instruction from the page in order to execute it.
- **Access right**: `R`, `W` or `X`. Each operation requires exactly the right with the same name.
- **ACL**: every page has one, with two entries: the rights of `high` and those of `low`.
- **How it is specified**: the ACLs are stored in memory, in some pages that only `high` can write. The operating system can thus change them, the other programs cannot. This protects the reference monitor from tampering.
- **Complete mediation**: the check occurs at **every** access, including the fetch of each instruction. 

**IMPORTANT** The privilege level of the CPU has **nothing** to do with the concept of privilege at the operating system level. **Hardware** and **operating system** are **different** abstraction levels. A process that runs with high privilege (e.g., because it is associated with the `root` account) has the CPU that runs with either `low` privilege or `high` privilege depending on the code being executed (user program or system call); whenever that process will issue a system call, the corresponding request will be granted by the operating system.

The access matrix is so small that it can be written in full. Each column is the ACL of a page:

| | Code of the operating system | Data of the operating system | Pages with the ACLs | Code of a program | Data of a program |
| --- | --- | --- | --- | --- | --- |
| **`high`** | `R`, `X` | `R`, `W` | `R`, `W` | `R` | `R`, `W` |
| **`low`** | | | | `R`, `X` | `R`, `W` |

Level `high` cannot execute the code of a program: the operating system thus cannot be deceived into executing, at level `high`, instructions written by others.

#### From operations to access rights

The correspondence between operations and access rights is one-to-one. In most of the systems described below it is not. However, a single instruction of a program may consist of several operations. The program is executed at level `low`.

| Instruction | Operations and access rights required | Explanation |
| --- | --- | --- |
| Copy a value from memory to the CPU | `X` on the page of the instruction<br>`R` on the page of the value | Every instruction requires at least `X`, because the CPU must fetch it. |
| Add 1 to a value in memory | `X` on the page of the instruction<br>`R` and `W` on the page of the value | The CPU reads the value, adds 1 and writes the result: two operations on the same page. |
| Jump to an instruction in a page with data | `X` on the page with data | Denied: the page has only `R` and `W`. It does not matter whether the content looks like an instruction. |

#### Example of least-privilege violation

| Resource | Example | Explanation |
| --- | --- | --- |
| Page with data received from the network | `low`: `R`, `W`, `X` | **Need:** a program writes the data in the page and reads them.<br>**Excess:** the program can also execute the content of the page.<br>**Risk:** an attacker sends data that are in fact instructions and, by exploiting a vulnerability of the program, makes the CPU execute them.<br>**Better:** `low`: `R`, `W` |

## Operating systems

### Linux

![Linux: the kernel between processes and files](figures/linux.svg)

- **Reference monitor**: the kernel. It uses only one kind of entry of the ACL of the resource, the first that matches the subject in this order: the owner, another single identity, the groups, all the others. If the subject belongs to several groups in the ACL, one that gives all the rights requested is enough (see [below](#how-several-entries-are-combined-in-linux)).
- **Identity**: a number, called **UID**. Its real counterpart is the *user account* of a person (`alice`), of a service (`www-data` for the web server) or of the administrator (`root`, UID 0). Commands show the name instead of the number.
- **Subject**: a process. It is always associated with an identity, normally inherited from the process that created it.
- **Attributes of the subject**: the UID, the identifiers of its groups (GIDs) and the capabilities, if any.
- **Resource**: a file, a directory or a device.
- **Operation**: a system call, that is, a request from the process to the kernel, such as `open` or `unlink`.
- **Access right**: `r`, `w` or `x`. The meaning depends on the resource:
    - on a file or device: `r` read the content, `w` change the content, `x` execute (files only);
    - on a directory: `r` list the names, `w` create, rename and delete entries (only together with `x`), `x` pass through the directory to reach what is inside.
- **ACL**: every resource has one, besides an owner and a group. It always has three entries: for the **owner**, for the **group** of the resource and for **all the others**. The rights `rw-r-----` are this ACL in a compact form. Optionally, there are entries for other identities and groups. In Linux, the name ACL is normally used only for these additional entries.
- **Identity-based rights**: none. With the identity, Linux stores only the groups to which it belongs.
- **Privileges**: called *capabilities*. Each one is a part of the power of `root`: for example, avoiding the ACLs of all the files, or shutting down the computer. Normally only the processes with identity `root` have them.
- **How it is specified**: with commands: `chown` for the owner, `chmod` for the three basic entries of the ACL, `setfacl` for the additional ones, `usermod` for the groups of an identity. `ls -l` shows the basic entries in the form `-rw-r----- alice staff`, where the first character is the type.
- **Complete mediation**: the check occurs when a file is **opened**, not at each later read or write. If a right is removed, the processes that have already opened the file can continue to use it. The checks are avoided by whoever can read the disk without passing through its files, for example by connecting it to another computer.
- **Differences**: some operations depend on who **owns** the resource, not on `rwx`. For example, only the owner (or `root`) can change the ACL of a file.

#### How several entries are combined in Linux

Several entries of an ACL may concern the same process: for example, one for its identity and others for its groups. The **order in which the entries are written does not matter**. What matters is the **kind** of entry. When a process asks for some rights, for example `r` and `w` together, the kernel follows these steps:

1. If the process has the identity of the **owner**, only the entry of the owner counts.
2. Otherwise, if there is an entry for that **single identity**, only that entry counts.
3. Otherwise, if the process belongs to one or more **groups** in the ACL, only the entries of those groups count. The access is allowed if at least one of them contains **all** the rights requested.
4. Otherwise, the entry for **all the others** counts.

The first step that applies is final: if its answer is "denied", the kernel does not go on to the next ones. Two remarks:

- **Mask**: when there are additional entries, the ACL also contains a *mask*, that is, the maximum set of rights that steps 2 and 3 can give. It does not limit the owner, nor all the others.
- **`root`**: these steps do not limit its reading and writing.

Some examples of entries in conflict:

| ACL                                                       | Result                                                                          | Explanation                                                                                        |
| --------------------------------------------------------- | ------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------- |
| Two entries for `dave`                                    | Impossible                                                                      | There is at most one entry for each identity or group. `setfacl -m` replaces the existing one.     |
| `dave: r--`<br>`Editors: rw-`<br>Dave is in `Editors`     | Dave can only read                                                              | Step 2 comes before step 3: the entry for the single identity prevails, **even if it gives less**. |
| `Editors: rw-`<br>`Interns: r--`<br>Bob is in both groups | Bob can read and write                                                          | One group that gives the rights is enough. The entry of `Interns` takes nothing away.              |
| `GroupA: r--`<br>`GroupB: -w-`<br>Bob is in both groups   | Bob can open the file for reading or for writing, but **not for both together** | The rights of different groups are not added: no single entry contains both.                       |
| Owner `alice: ---`<br>`Staff: r--`<br>Alice is in `Staff` | Alice cannot read                                                               | Step 1 is final. As the owner, however, she can change the ACL.                                    |
| `Staff: ---`<br>all the others: `r--`                     | The members of `Staff` cannot read, everybody else can                          | Step 3 is final: the members of `Staff` do not reach step 4.                                       |

#### Diagrams: who and what

Two diagrams show **who** can do what on a file: [with only the three basic entries](figures/linux-simple-who.svg) and [with additional entries](figures/linux-who.svg). A third one shows [**what** each operation requires](figures/linux-what.svg). The symbols are explained in [How to read the diagrams](ACL%20Summary%20Tables.md).

#### From operations to access rights

The file is `/home/alice/report.txt`. "Path" means all the directories to pass through in order to reach the resource.

| Operation                                                                                                                            | Access rights required                                              | Explanation                                                                                                                                                                                                        |
| ------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Read a file<br>**Command:** `cat /home/alice/report.txt`<br>**Request:** `open("/home/alice/report.txt", O_RDONLY)`                  | `r` on `report.txt`<br>`x` on the path: `/`, `/home`, `/home/alice` | The right on the file is not enough: the process must also be able to reach it.                                                                                                                                    |
| List a directory<br>**Command:** `ls /home/alice`<br>**Request:** `open("/home/alice", O_RDONLY)`                                    | `r` on `/home/alice`<br>`x` on the path: `/`, `/home`               | The request is the same as for a file, but `r` on a directory gives only the names of the files. Reading their content is another operation, with its own rights.                                                  |
| Add text to a file<br>**Command:** `echo hello >> /home/alice/report.txt`<br>**Request:** `open("/home/alice/report.txt", O_WRONLY)` | `w` on `report.txt`<br>`x` on the path: `/`, `/home`, `/home/alice` | `r` is not needed: a process can write to a file that it cannot read. The same rights also allow other operations, such as replacing or emptying the content.                                                      |
| Delete a file<br>**Command:** `rm /home/alice/report.txt`<br>**Request:** `unlink("/home/alice/report.txt")`                         | `w` and `x` on `/home/alice`<br>`x` on the path: `/`, `/home`       | **No right on the file is required**: deleting a file changes the directory that contains it. If the directory has the sticky bit, as `/tmp`, the identity must also be the owner of the file or of the directory. |

#### Examples of access rights

Each example shows the basic entries of an ACL, except the second, which adds an entry.

| Resource                | Example                                | Explanation                                                                                                                                                            |
| ----------------------- | -------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| File `report.txt`       | `-rw-r----- alice staff report.txt`    | The three entries are: owner `alice` → read, write; group `staff` → read; all the others → nothing.                                                                    |
| File `report.txt`       | `setfacl -m u:bob:r report.txt`        | Adds to the ACL an entry that gives `bob` the right to read. There is no need to change the owner or the group, or to insert `bob` in `staff`.                         |
| Directory `/home/alice` | `drwx--x--x alice staff /home/alice`   | Only `alice` can list the directory. The other identities can pass through it: they can open a file inside only if they know its name and the file itself allows it.   |
| Directory `/tmp`        | `drwxrwxrwt root root /tmp`            | All identities can create files. The final `t` (sticky bit) means that a file can be deleted or renamed only by its owner, by the owner of the directory or by `root`. |
| Device `/dev/ttyUSB0`   | `crw-rw---- root dialout /dev/ttyUSB0` | `root` and the identities in group `dialout` can use this serial port, for example to program a laboratory board. A device is protected in the same way as a file.     |

#### Examples of least-privilege violations

| Resource                                           | Example                               | Explanation                                                                                                                                                                                                                                                                                                                                                                                                                  |
| -------------------------------------------------- | ------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| File `/var/www/site/index.php`                     | `-rw-rw---- alice www-data index.php` | **Need:** Alice edits the page; the web server, whose identity `www-data` is in the group with the same name, reads it.<br>**Excess:** `www-data` can also change the page.<br>**Risk:** an attacker who exploits a vulnerability in the site can insert malicious code in the page, permanently.<br>**Better:** `-rw-r----- alice www-data index.php`                                                                       |
| File `/srv/backup/students.sql`                    | `-rw-r--r-- root root students.sql`   | **Need:** only the backup program, whose identity is `root`, uses this copy of the database.<br>**Excess:** all the identities of the system can read it. This is what often happens with default rights.<br>**Risk:** the data are protected in the database, but not in its copy.<br>**Better:** `-rw------- root root students.sql`                                                                                       |
| Docker, and thus all the resources of the computer | `usermod -aG docker bob`              | **Need:** Bob runs containers for his exercises.<br>**Excess:** the identities in group `docker` can ask Docker, whose identity is `root`, to start a container that sees the whole disk. In practice, `bob` becomes equivalent to `root`.<br>**Risk:** malware executed by Bob controls the whole computer, without any password.<br>**Better:** Bob uses Docker in *rootless mode*, where Docker runs with identity `bob`. |

Sources: [file mode](https://man7.org/linux/man-pages/man7/inode.7.html), [setfacl](https://man7.org/linux/man-pages/man1/setfacl.1.html), [check of the entries](https://man7.org/linux/man-pages/man5/acl.5.html), [Docker group](https://docs.docker.com/engine/install/linux-postinstall/), [Docker security](https://docs.docker.com/engine/security/), [path and permission checks](https://man7.org/linux/man-pages/man7/path_resolution.7.html), [open](https://man7.org/linux/man-pages/man2/open.2.html), [unlink](https://man7.org/linux/man-pages/man2/unlink.2.html).

### Windows

![Windows: the kernel between processes and securable objects](figures/windows.svg)

- **Reference monitor**: a component of the kernel, which Microsoft calls *Security Reference Monitor*. For services, the program that manages them performs the same check. It examines the entries of the ACL in order, until all the rights requested are allowed or one is denied. A right that no entry mentions is denied (see [below](#how-several-entries-are-combined-in-windows)).
- **Identity**: a string called **SID**. Commands show a name instead, such as `CORP\Bob`, where `CORP` is the domain, that is, the organization. Its real counterpart is one of the following:
    - a *user account*, for a person;
    - a *service account*, for a program that works without a person; `SYSTEM` is the most powerful one;
    - a *computer account*, for a computer of the domain.
- **Subject**: a process or a thread. It is always associated with an identity.
- **Attributes of the subject**: they are in the **access token** of the process: the identity, its groups and its privileges. The token is created when the identity logs on.
- **Resource**: a *securable object*: a file, a folder, a registry key, a service and others.
- **Operation**: a call to a Windows function, such as `CreateFile` (which also opens existing files) or `DeleteFile`. When opening a resource, the process declares which access rights it wants.
- **Access right**: it depends on the kind of resource. For files and folders, `icacls` uses `R` read, `W` write, `RX` read and execute, `M` modify (read, write, execute and delete), `D` delete. A service has other rights, such as start and stop.
- **ACL**: every resource can have one. Each entry **allows** or **denies** some rights to an identity or group. Files and folders can inherit entries from the folder that contains them. The entries written directly on the resource (*explicit*) come before the inherited ones; within each of the two parts, denies normally come first. A deny thus prevails over the allows of the same part, but an explicit allow prevails over an inherited deny.
- **Identity-based rights**: none.
- **Privileges**: Windows uses exactly this name. They are stored on each computer, for identities and groups. Some avoid the ACLs, such as the privilege of backup, which allows reading any file. Others allow operations on the whole system, such as shutting down the computer.
- **How it is specified**: the ACL of files, with the command `icacls` or with the window "Properties"; `(OI)(CI)` means that files and subfolders inherit the entry. Privileges, with the security policies of the computer or by inserting an identity in a group that has them. The `icacls` commands below are written for the Command Prompt.
- **Complete mediation**: as in Linux, the check occurs when a resource is **opened**, not at each later read or write. The token is not updated: if an identity is removed from a group, the processes already started keep the old attributes. The checks are avoided by whoever reads the disk from another computer, unless the disk is encrypted.
- **Differences**: the **owner** of a resource can, by default, change its ACL, even if no entry says so. An entry for the special group `Owner Rights` can remove this right.

These rules are precise, but understanding who can do what on a given resource is difficult: see [Why it is difficult to know who can do what in Windows](Windows-ACL-complexity.md).

#### How several entries are combined in Windows

In Windows, the **order of the entries in the ACL matters**, while the kind of entry does not: an entry for a single identity has no precedence over one for a group. When a process asks for some rights, for example read and write together, the kernel examines the entries one at a time, in the order of the list. It considers only those that concern the identity of the process or one of its groups:

1. If the entry **denies** one of the rights requested, and no previous entry has allowed it, the access is denied.
2. If the entry **allows** some of the rights requested, they are added to those already allowed. When all the rights requested are allowed, the access is allowed.
3. If the list ends and some of the rights requested have not been allowed, the access is denied.

The result thus depends on who writes the list. The tools of Windows, such as `icacls`, use this order:

1. explicit entries that deny;
2. explicit entries that allow;
3. inherited entries that deny, then those that allow. The entries of the nearest folder come before those of the folders above it.

Three remarks:

- **Other programs** could write the entries in a different order. The kernel does not correct it: an allow written before a deny prevails.
- **No ACL**: a resource with no ACL at all can be accessed by everybody. If the ACL exists but is empty, no entry allows anything.
- **Privileges and owner**: some privileges avoid these steps. The owner can, by default, read and change the ACL, whatever the entries say.

Some examples of entries in conflict, similar to those of Linux. The entries are in the usual order:

| ACL                                                                                             | Result                                    | Explanation                                                                                             |
| ----------------------------------------------------------------------------------------------- | ----------------------------------------- | ------------------------------------------------------------------------------------------------------- |
| Explicit: `dave` allow Read<br>Explicit: `dave` allow Write                                     | Dave can read and write                   | There can be several entries for the same identity. Their rights are added.                             |
| Explicit: `dave` allow Read<br>Explicit: `Editors` allow Modify<br>Dave is in `Editors`         | Dave can also modify                      | The rights are added. In Linux, the entry of `dave` would prevail. Here, limiting Dave requires a deny. |
| Explicit: `Interns` **deny** Write<br>Explicit: `Editors` allow Modify<br>Bob is in both groups | Bob can read, but not write               | The deny comes first. If Bob asks for read and write together, the whole request is denied.             |
| Explicit: `frank` allow Modify<br>Inherited: `Interns` **deny** Write<br>Frank is in `Interns`  | Frank can read and write                  | The explicit allow comes before the inherited deny.                                                     |
| Explicit: `GroupA` allow Read<br>Explicit: `GroupB` allow Write<br>Bob is in both groups        | Bob can read and write, **also together** | The rights of different groups are added. In Linux they are not.                                        |
| Explicit: `Staff` allow Read<br>Alice is the owner, not in `Staff`                              | Alice cannot read                         | No entry concerns her. As the owner, however, she can change the ACL.                                   |
| Explicit: `Everyone` allow Read                                                                 | The members of `Staff` can read too       | Excluding them requires a deny. In Linux, an entry for `Staff` without rights is enough.                |

#### Diagrams: who and what

Two diagrams show **who** can do what on a file: [with a simple ACL](figures/windows-simple-who.svg) and [with explicit and inherited entries](figures/windows-who.svg). A third one shows [**what** each operation requires](figures/windows-what.svg). The symbols are explained in [How to read the diagrams](ACL%20Summary%20Tables.md).

#### From operations to access rights

| Operation | Access rights required | Explanation |
| --- | --- | --- |
| Read a file<br>**Command:** `type C:\Shared\plan.txt`<br>**Request:** `CreateFile("C:\Shared\plan.txt", GENERIC_READ)` | `R` on `plan.txt` | Unlike in Linux, no right on the folders of the path is normally required: by default, all the identities have a privilege that avoids that check. |
| Open a file for reading and writing<br>**Command** (PowerShell): `[IO.File]::Open("C:\Shared\plan.txt", "Open", "ReadWrite")`<br>**Request:** `CreateFile("C:\Shared\plan.txt", GENERIC_READ + GENERIC_WRITE)` | `R` and `W` on `plan.txt` | All the rights declared are required together. If the identity has only `R`, the whole request is denied, even if the program would then only read. |
| Delete a file<br>**Command:** `del C:\Shared\plan.txt`<br>**Request:** `DeleteFile("C:\Shared\plan.txt")` | `D` on `plan.txt`<br>**or** "delete subfolders and files" on `C:\Shared` | One of the two is enough. In Linux, instead, only the rights on the directory matter. `M` includes `D`. |
| Start a service<br>**Command:** `sc start LabService`<br>**Request:** `StartService(LabService)` | Start (`RP`) on `LabService` | The right concerns the service, not the file of its program. The command also shows the state of the service: this is another operation, with its own right (`LC`). |

#### Examples of access rights

| Resource | Example | Explanation |
| --- | --- | --- |
| File `report.docx` | `icacls report.docx /grant CORP\Bob:(R)` | Adds an entry to the ACL: `CORP\Bob` can read the file. |
| Folder `C:\Shared` | `icacls C:\Shared /grant CORP\Staff:(OI)(CI)(M)` | The identities in group `Staff` can read, change, create and delete files in the folder and in its subfolders. They cannot change the permissions of the folder. |
| Folder `C:\Shared\Exams` | `icacls C:\Shared\Exams /deny CORP\Tutors:(OI)(CI)(R)` | The identities in group `Tutors` cannot read this subfolder, even if they are also in `Staff`: this deny prevails over the right inherited from `C:\Shared`. |
| Registry key `HKLM\SOFTWARE\LabApp` | `BUILTIN\Users Allow ReadKey` | The identities in group `Users` of the computer, that is, normally all of them, can read the settings of the application, but cannot change them. This is how PowerShell (`Get-Acl`) shows the entry. |
| Service `LabService` | `(A;;LCRPWP;;;<SID of Helpdesk>)` | The identities in group `Helpdesk` can see the status of the service (`LC`), start it (`RP`) and stop it (`WP`). They cannot change its configuration. This is how `sc sdshow` shows the entry; `A` means allow. |

#### Examples of least-privilege violations

| Resource | Example | Explanation |
| --- | --- | --- |
| Folder `C:\LabApp` | `icacls C:\LabApp /grant CORP\Students:(OI)(CI)(M)` | **Need:** students run the application in this folder.<br>**Excess:** their identities can also replace its programs. One of these is executed as a service, with identity `SYSTEM`.<br>**Risk:** a student replaces the program of the service. At the next start, Windows executes the student's program with identity `SYSTEM`.<br>**Better:** `icacls C:\LabApp /grant CORP\Students:(OI)(CI)(RX)` |
| Folder `C:\Shared\Exams` | `icacls C:\Shared\Exams /grant "Authenticated Users:(OI)(CI)(R)"` | **Need:** teachers read the texts of the exams.<br>**Excess:** this group includes every identity that has been authenticated, thus also those of the students.<br>**Risk:** if the folder is shared on the network, the stolen credentials of one student are enough to read the exams.<br>**Better:** `icacls C:\Shared\Exams /grant CORP\Teachers:(OI)(CI)(R)` |
| All files of the server | `net localgroup "Backup Operators" CORP\Bob /add` | **Need:** Bob makes a copy of folder `C:\Shared` every week.<br>**Excess:** this group has the **privileges** of backup and restore. `CORP\Bob` can thus read and replace any file, whatever its ACL says.<br>**Risk:** an attacker with the credentials of `CORP\Bob` can copy the files with the password hashes, or replace operating system files.<br>**Better:** `icacls C:\Shared /grant CORP\Bob:(OI)(CI)(R)` |

Sources (Microsoft documentation): [icacls](https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/icacls), [order of entries](https://learn.microsoft.com/en-us/windows/win32/secauthz/order-of-aces-in-a-dacl), [registry keys](https://learn.microsoft.com/en-us/windows/win32/sysinfo/registry-key-security-and-access-rights), [services](https://learn.microsoft.com/en-us/windows/win32/services/service-security-and-access-rights), [security groups](https://learn.microsoft.com/en-us/windows-server/identity/ad-ds/manage/understand-security-groups), [check of the entries](https://learn.microsoft.com/en-us/windows/win32/secauthz/how-dacls-control-access-to-an-object), [file rights](https://learn.microsoft.com/en-us/windows/win32/fileio/file-security-and-access-rights), [DeleteFile](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-deletefilew), [privileges](https://learn.microsoft.com/en-us/windows/win32/secauthz/privileges).

### Windows Active Directory

Active Directory (AD) is the archive of the identities of an organization. It is stored in some servers, called **domain controllers**, and contains **objects**: persons, groups, computers. Objects are placed in containers called **organizational units** (OU), similar to folders. The organization is a **domain**, here `CORP`. This section concerns the access to AD itself; the files of the computers follow the rules of the previous section.

![Active Directory: the domain controller between requests and objects](figures/windows-active-directory.svg)

- **Reference monitor**: a part of the domain controller. It uses the same rules as Windows: it examines the entries of the ACL in order, until all the rights requested are allowed or one is denied. A right that no entry mentions is denied.
- **Identity**: a SID, as in Windows, with a name such as `CORP\Bob`. Its real counterpart is a person (*user account*), a program (*service account*) or a computer (*computer account*). These identities are valid on all the computers of the domain.
- **Subject**: a request to a domain controller, sent by a program on any computer of the domain. It is normally associated with an identity.
- **Attributes of the subject**: the identity and its groups, including the groups that contain other groups.
- **Resource**: an object of AD, or a single property of an object, such as the telephone number of a person or the members of a group.
- **Operation**: a request in the language of AD, called LDAP: search, add, modify, delete.
- **Access right**: read or write a property, create or delete an object in an OU, change the ACL. Some operations have a right of their own, such as `Reset Password`.
- **ACL**: every object has one. An entry allows or denies rights to an identity or group. It can concern the whole object or a single property. Objects inherit entries from the OU that contains them.
- **Identity-based rights**: none.
- **Privileges**: as in Windows. For example, a privilege allows adding computers to the domain. By default, every authenticated identity has it, for at most 10 computers.
- **How it is specified**: with the window "Active Directory Users and Computers" or with the command `dsacls`, used below. In `dsacls`, `/G` allows and `/D` denies; `RP` is read a property, `WP` write a property, `CC` create an object, `CA` use a special right, `GR` read everything, `GA` all the rights; `/I:S` means that the entry applies to the objects inside the OU.
- **Complete mediation**: the check occurs at each request. However:
    - a change made on one domain controller takes some time to reach the others;
    - the checks are avoided by whoever can copy the file with the archive from the disk of a domain controller.
- **Differences**: **identities and groups are themselves resources**, with their own ACLs. Whoever can modify a group, or reset the password of an identity, can thus obtain access rights on other resources.

#### Diagrams: who and what

The first diagram shows [**who** can do what on one resource](figures/active-directory-who.svg), the second [**what** each operation requires](figures/active-directory-what.svg). The symbols are explained in [How to read the diagrams](ACL%20Summary%20Tables.md).

#### From operations to access rights

The commands are PowerShell commands.

| Operation | Access rights required | Explanation |
| --- | --- | --- |
| Read the telephone number of Carol<br>**Command:** `Get-ADUser carol -Properties telephoneNumber`<br>**Request:** search `carol`, property `telephoneNumber` | Read property `telephoneNumber` on `carol` | By default, every authenticated identity can read much information on the others: AD is also the address book of the organization. |
| Insert Bob in group `Staff`<br>**Command:** `Add-ADGroupMember Staff -Members bob`<br>**Request:** modify `Staff`, property `member` | Write property `member` on **`Staff`** | No right on `bob` is required: the list of the members is a property of the group. |
| Reset the password of Bob<br>**Command:** `Set-ADAccountPassword bob -Reset`<br>**Request:** modify `bob`, password | `Reset Password` on `bob` | The old password is not required. When Bob changes his own password, instead, the operation is different: it requires the old password and has another right, `Change Password`. |
| Create the account of a computer<br>**Command:** `New-ADComputer PC7 -Path "OU=Lab,DC=corp,DC=example,DC=com"`<br>**Request:** add `PC7` in OU `Lab` | Create computer objects on OU `Lab` | The right is on the container, because the object does not exist yet. |

#### Examples of access rights

Each example adds an entry to an ACL. For brevity, `...` replaces `DC=corp,DC=example,DC=com`, that is, the name of the domain.

| Resource | Example | Explanation |
| --- | --- | --- |
| Group `Tutors` | `dsacls "CN=Tutors,OU=Groups,..." /G "CORP\Alice:WP;member"` | `CORP\Alice` can insert and remove the members of the group. It cannot change the other properties. |
| Persons in OU `Students` | `dsacls "OU=Students,..." /I:S /G "CORP\Helpdesk:CA;Reset Password;user"` | The identities in group `Helpdesk` can reset the passwords of the students, and only of those in this OU. |
| Persons in OU `Teachers` | `dsacls "OU=Teachers,..." /I:S /G "CORP\Secretaries:WP;telephoneNumber;user"` | The identities in group `Secretaries` can update the telephone number of the teachers, but no other property. |
| OU `Lab` | `dsacls "OU=Lab,..." /G "CORP\Technicians:CC;computer"` | The identities in group `Technicians` can create computer accounts in this OU, but not persons or groups. |
| OU `Servers` and its objects | `dsacls "OU=Servers,..." /G "CORP\Auditors:GR"` | The identities in group `Auditors` can read all the objects in the OU, including their ACLs. They cannot change anything. |

#### Examples of least-privilege violations

| Resource | Example | Explanation |
| --- | --- | --- |
| Persons in OU `Students` | `dsacls "OU=Students,..." /I:S /G "CORP\Helpdesk:GA;;user"` | **Need:** the helpdesk resets forgotten passwords.<br>**Excess:** `Helpdesk` has all the rights: it can also delete the accounts and change their ACLs.<br>**Risk:** a mistake, or an attacker with the credentials of a helpdesk operator, deletes the accounts of all the students.<br>**Better:** `/G "CORP\Helpdesk:CA;Reset Password;user"` |
| Persons in the whole domain | `dsacls "DC=corp,DC=example,DC=com" /I:S /G "CORP\Helpdesk:CA;Reset Password;user"` | **Need:** the helpdesk resets the passwords of the students.<br>**Excess:** the entry is on the whole domain: it also concerns teachers and administrative staff. Only the most powerful accounts have a special protection.<br>**Risk:** an attacker with the credentials of a helpdesk operator resets the password of a teacher and enters with the identity of the teacher.<br>**Better:** the same entry on `"OU=Students,..."` |
| The whole domain, **including passwords** | `dsacls "DC=corp,DC=example,DC=com" /G "CORP\svc-sync:CA;Replicating Directory Changes All"` | **Need:** a program copies names and addresses from AD to another application.<br>**Excess:** this right is meant for domain controllers, which copy the archive from each other. Together with `Replicating Directory Changes`, it allows obtaining also the secret data, that is, the **password hashes of all the identities**.<br>**Risk:** an attacker who controls the program can act with any identity, including the administrators.<br>**Better:** only the right to read the properties required, such as names and addresses. |

Sources (Microsoft documentation): [dsacls](https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-server-2012-r2-and-2012/cc771151%28v=ws.11%29), [rights on objects](https://learn.microsoft.com/en-us/windows/win32/api/iads/ne-iads-ads_rights_enum), [Reset Password](https://learn.microsoft.com/en-us/windows/win32/adschema/r-user-force-change-password), [members of a group](https://learn.microsoft.com/en-us/windows/win32/adschema/a-member), [adding computers](https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-10/security/threat-protection/security-policy-settings/add-workstations-to-domain), [protected accounts](https://learn.microsoft.com/en-us/windows-server/identity/ad-ds/plan/security-best-practices/appendix-c--protected-accounts-and-groups-in-active-directory), [replication of secret data](https://learn.microsoft.com/en-us/windows/win32/adschema/r-ds-replication-get-changes-all).

### Android

![Android between apps and personal data](figures/android.svg)

- **Reference monitor**: the components of Android that manage each resource (contacts, camera, position), together with the Linux kernel. They verify that the identity of the app has the permission required.
- **Identity**: the name of an **app**, such as `com.example.chat`, to which Android associates a Linux UID. Its real counterpart is an application, **not a person**. The person who uses the phone is not an identity for these checks.
- **Subject**: a process of an app. It is always associated with the identity of that app.
- **Attributes of the subject**: the identity, the permissions obtained, and whether the app is in use or in the background.
- **Resource**: personal data (contacts, photos, position), devices (camera, microphone), the network, and the data that an app offers to the others.
- **Operation**: a call from the app to a function of Android, such as asking for the list of contacts.
- **Access right**: called **permission**, such as `android.permission.READ_CONTACTS`. It implicitly indicates the resource (the contacts) and the right (read). The main kinds are:
    - *normal*: low risk, granted automatically at installation;
    - *dangerous* (or *runtime*): on personal data, granted by the person while the app is running;
    - *signature*: granted only to apps signed by the same developer who defined the permission.
- **ACL**: only for the data that an app offers to the others. An entry does not indicate identities, but the permission that they must have.
- **Identity-based rights**: the permissions obtained by the app. They are the main mechanism of Android.
- **Privileges**: some special rights concern the whole system and not one kind of data. For example, an *accessibility service* can read the screen of all the apps.
- **How it is specified**: in two steps. The developer lists in file `AndroidManifest.xml` the permissions that the app may request. The person grants or denies the dangerous ones on the screen, and can change the decision in the settings.
- **Complete mediation**: the check occurs at each call. However, Android does not control what an app does with the data already obtained: an app that can read the contacts and use the network can send the contacts anywhere.
- **Differences**:
    - in the other systems of this document, a program normally has all the access rights of the person who uses it. Here each app has its own;
    - declaring a dangerous permission is **not** the same as having it: the declaration only allows the app to ask;
    - an app needs no permission for its own private files.

#### Diagrams: who and what

The first diagram shows [**who** can do what on one resource](figures/android-who.svg), the second [**what** each operation requires](figures/android-what.svg). The symbols are explained in [How to read the diagrams](ACL%20Summary%20Tables.md).

#### From operations to access rights

The commands are actions of the person in the app; the requests are the calls that the app makes to Android, in simplified form.

| Operation | Access rights required | Explanation |
| --- | --- | --- |
| Read the contacts<br>**Command:** in a chat app, press "Find friends"<br>**Request:** `query(ContactsContract.Contacts.CONTENT_URI)` | `READ_CONTACTS` | The person must have granted it. Adding or changing a contact requires another permission, `WRITE_CONTACTS`. |
| Know the precise position when the app is not in use<br>**Command:** in a sports app, press "Always record my route"<br>**Request:** `requestLocationUpdates(GPS_PROVIDER)`, from the background | `ACCESS_FINE_LOCATION`<br>`ACCESS_BACKGROUND_LOCATION` (from Android 10) | The first permission concerns the precision, the second the moment. With the first alone, the app knows the position only while it is in use. |
| Contact a server<br>**Command:** in any app, open a page with data from the network<br>**Request:** `Socket("www.example.com", 443)` | `INTERNET` | The same permission is sufficient for **any** operation with **any** server. It is a normal permission: the person is not asked. |
| Take a photo by means of the camera app<br>**Command:** in a chat app, press "Take a photo"<br>**Request:** `startActivity(ACTION_IMAGE_CAPTURE)` | **None** | The chat app does not use the camera: it asks the camera app to take the photo, and the person presses the button. Using the camera **directly** requires `CAMERA`. |

#### Examples of access rights

The examples are lines of `AndroidManifest.xml`. In the first four, the prefix `android.permission.` is omitted in the explanation.

| Resource | Example | Explanation |
| --- | --- | --- |
| Contacts | `<uses-permission android:name="android.permission.READ_CONTACTS"/>` | An identity-based right. If the person agrees, the app can read all the contacts. It cannot change them. |
| Network | `<uses-permission android:name="android.permission.INTERNET"/>` | The app can communicate with any server. The permission is granted at installation, without asking the person. |
| Approximate position | `<uses-permission android:name="android.permission.ACCESS_COARSE_LOCATION"/>` | If the person agrees, the app knows the position with an uncertainty of about 3 square kilometers: the area of the town, not the building. |
| Camera | `<uses-permission android:name="android.permission.CAMERA"/>` | If the person agrees, the app can take photos and videos. By choosing "Only this time", the person grants a temporary right: later, the app must ask again. |
| Data offered by an app of the university | `<provider android:name=".GradesProvider" android:authorities="com.example.grades" android:exported="true" android:readPermission="com.example.permission.READ_GRADES"/>` | Here the app **protects** its own data: this is an entry of an ACL. Other apps can read the grades only if they have permission `READ_GRADES`, defined by the university. If its kind is *signature*, only the apps of the university can obtain it. |

#### Examples of least-privilege violations

| Resource | Example | Explanation |
| --- | --- | --- |
| Position | `<uses-permission android:name="android.permission.ACCESS_FINE_LOCATION"/>` | **Need:** an app shows the weather forecast for the area where the person is.<br>**Excess:** it knows the precise position, within some meters.<br>**Risk:** the app, or whoever obtains its data, can discover where the person lives and which places the person visits.<br>**Better:** `<uses-permission android:name="android.permission.ACCESS_COARSE_LOCATION"/>` |
| All the photos | `<uses-permission android:name="android.permission.READ_MEDIA_IMAGES"/>` | **Need:** the person chooses one photo for the profile.<br>**Excess:** if the person allows access to all the photos, the app can read them all, at any time.<br>**Risk:** the app can send to its server private photos, including photos of documents.<br>**Better:** no permission. The app opens the *photo picker* of Android, and receives only the photo chosen by the person. |
| Content of the screen, in all apps | `<service android:name=".ReaderService" android:permission="android.permission.BIND_ACCESSIBILITY_SERVICE">` | **Need:** an app for reading books reads its own pages aloud.<br>**Excess:** this line declares an *accessibility service*, designed for persons with disabilities. If the person enables it in the settings, the app obtains a **privilege**: it can read the screen of **all the apps** and press buttons in place of the person.<br>**Risk:** malicious apps use this right to read messages and to authorize bank transfers.<br>**Better:** no permission. The app uses the speech synthesis of Android (`TextToSpeech`) on its own text. |

Sources: [kinds of permissions](https://developer.android.com/guide/topics/permissions/overview), [requesting permissions](https://developer.android.com/training/permissions/requesting), [isolation of apps](https://source.android.com/docs/security/app-sandbox), [position](https://developer.android.com/develop/sensors-and-location/location/permissions), [camera](https://developer.android.com/reference/android/provider/MediaStore), [providers](https://developer.android.com/guide/topics/manifest/provider-element), [photo picker](https://developer.android.com/training/data-storage/shared/photo-picker), [accessibility services](https://developer.android.com/reference/android/accessibilityservice/AccessibilityService).

### Key remarks

- **Windows vs Linux**: some realistic security requirements can be satisfied with the ACLs of Windows, but not with those of Linux. See [Security policy requirements that Windows can express and Linux cannot](Windows-vs-Linux-ACL.md). Two drawings show the essential differences directly: [who can do what](figures/compare-who.svg) and [operations and access rights](figures/compare-what.svg).
- **Windows ACL complexity**: the rules of Windows are precise, but finding out who can access a given file is very difficult. See [Why it is difficult to know who can do what](Windows-ACL-complexity.md).
- **Windows AD complexity**: in Active Directory, an attacker can combine access rights that seem harmless, and obtain powerful ones step by step. See [From complexity to privilege escalation](Windows%20AD-ACL-complexity%201.md).

## Application servers

### PostgreSQL

PostgreSQL is a database server. All the tables below are in the schema `teaching`; a schema is a container of tables, similar to a folder.

![PostgreSQL between sessions and tables](figures/postgresql.svg)

- **Reference monitor**: a part of the PostgreSQL server. For each SQL command, it determines the rights required on all the resources involved. If one is missing, it denies the whole command.
- **Identity**: a name called **role**, such as `alice`. Its real counterpart is a person (`alice`) or an application (`webapp`). It is an identity of PostgreSQL, not of the operating system. Groups are roles too: here, `staff` is a role used as a group.
- **Subject**: a session, that is, a connection to the server. It is always associated with an identity.
- **Attributes of the subject**: the identity and its groups.
- **Resource**: a table, some columns of a table, a schema, a function and others.
- **Operation**: an SQL command, such as `UPDATE grades SET ...`.
- **Access right**: its name is often that of an SQL command: `SELECT`, `INSERT`, `UPDATE`, `DELETE`. Others have different names, such as `USAGE` on a schema. **PostgreSQL calls access rights *privileges***: it is not the meaning of this document.
- **ACL**: every resource has one. An entry says which rights an identity or group has. In addition, a table can have rules on single rows (*row-level security*).
- **Identity-based rights**: none.
- **Privileges**: some properties of the identity concern the whole server. `SUPERUSER` avoids all the checks; `BYPASSRLS` avoids the rules on rows. Some predefined groups have a similar effect, such as `pg_execute_server_program`, which allows executing programs on the server.
- **How it is specified**: with SQL commands: `GRANT` and `REVOKE` for the ACLs, `CREATE POLICY` for the rules on rows, `ALTER ROLE` for the privileges. `GRANT` is also used for inserting an identity in a group.
- **Complete mediation**: the check occurs at **each** SQL command. The checks are avoided by whoever can read the files of the database from the operating system: there, the reference monitor is the kernel, which knows nothing about tables.
- **Differences**:
    - the **owner** of a resource has all the rights on it. Some operations, such as deleting a table, depend on ownership and cannot be granted with `GRANT`;
    - in reading, the rows not allowed by the rules on rows do not cause an error: they are simply not shown.

#### Diagrams: who and what

The first diagram shows [**who** can do what on one resource](figures/postgresql-who.svg), the second [**what** each operation requires](figures/postgresql-what.svg). The symbols are explained in [How to read the diagrams](ACL%20Summary%20Tables.md).

#### From operations to access rights

Here command and request coincide: the server receives the text of the SQL command.

| Operation | Access rights required | Explanation |
| --- | --- | --- |
| Read the names of the students<br>**Command and request:** `SELECT name FROM students;` | `SELECT` on column `name` of `students`<br>`USAGE` on schema `teaching` | `SELECT` on the whole table would also be sufficient. `USAGE` is required in all the operations of this table that act on rows. |
| Change a score<br>**Command and request:** `UPDATE grades SET score = 30 WHERE student = 'carol';` | `UPDATE` on column `score`<br>`SELECT` on column `student`<br>`USAGE` on schema `teaching` | The command `UPDATE` requires more than the right `UPDATE`: to find the row to change, the server must **read** column `student`. |
| Add rows<br>**Command and request:** `INSERT INTO access_log VALUES (...);`<br>or `COPY access_log FROM STDIN;` | `INSERT` on `access_log`<br>`USAGE` on schema `teaching` | Two different commands, one right: both add rows. There is no right called `COPY`. |
| Delete a table<br>**Command and request:** `DROP TABLE grades;` | Being the owner of `grades` or of schema `teaching` | **No right in the ACL is sufficient**, not even `DELETE`, which concerns the rows and not the table. |

#### Examples of access rights

| Resource | Example | Explanation |
| --- | --- | --- |
| Table `grades` | `GRANT SELECT ON grades TO bob;` | `bob` can read all rows and columns of the table. It cannot change anything. |
| Column `score` of table `grades` | `GRANT UPDATE (score) ON grades TO alice;` | `alice` can change scores, but not the other columns, such as the student or the exam. In practice it also needs `SELECT`, to indicate which rows to change. |
| Table `access_log` | `GRANT INSERT ON access_log TO webapp;` | `webapp` can add rows to the log. It cannot read, change or delete the rows already there. |
| Schema `teaching` | `GRANT USAGE ON SCHEMA teaching TO staff;` | The identities in group `staff` can reach the objects in the schema. This is not enough to read a table: they also need a right on that table. It is similar to the `x` right on a Linux directory. |
| Rows of table `bookings` | `CREATE POLICY own_rows ON bookings FOR SELECT TO student USING (login = current_user);` | The identities in group `student` see only the rows that contain their own name. They also need `SELECT` on the table, and the table owner must have enabled row-level security on it. |

#### Examples of least-privilege violations

| Resource | Example | Explanation |
| --- | --- | --- |
| Table `access_log` | `GRANT SELECT, INSERT, UPDATE, DELETE ON access_log TO webapp;` | **Need:** the web application records each access in the log.<br>**Excess:** `webapp` can also read, change and delete the rows already there.<br>**Risk:** an attacker who takes control of the application can erase the traces of the attack.<br>**Better:** `GRANT INSERT ON access_log TO webapp;` |
| All tables in schema `teaching` | `GRANT SELECT ON ALL TABLES IN SCHEMA teaching TO mailer;` | **Need:** the program `mailer` sends a newsletter, so it reads names and email addresses from table `students`.<br>**Excess:** `mailer` can also read every other table, including `grades`, and the other columns of `students`, such as birth dates.<br>**Risk:** a vulnerability in a minor program exposes all the data on teaching.<br>**Better:** `GRANT SELECT (name, email) ON students TO mailer;` |
| Programs on the database server | `GRANT pg_execute_server_program TO importer;` | **Need:** every night, the program `importer` loads a compressed file into table `students`. The administrator inserts it in this predefined group so that the server can decompress the file, with `COPY ... FROM PROGRAM`.<br>**Excess:** the group has a **privilege**: `importer` can execute any program on the server, with the operating system identity of PostgreSQL.<br>**Risk:** an attacker who controls `importer` can go beyond the database rights, for example by reading the database files directly.<br>**Better:** `GRANT INSERT ON students TO importer;` The program decompresses the file by itself and sends the data with `COPY students FROM STDIN`. |

Sources (PostgreSQL documentation): [privileges](https://www.postgresql.org/docs/current/ddl-priv.html), [row security policies](https://www.postgresql.org/docs/current/ddl-rowsecurity.html), [predefined roles](https://www.postgresql.org/docs/current/predefined-roles.html), [COPY](https://www.postgresql.org/docs/current/sql-copy.html), [DROP TABLE](https://www.postgresql.org/docs/current/sql-droptable.html), [properties of roles](https://www.postgresql.org/docs/current/role-attributes.html).

### Tomcat web server

Tomcat is a server for web applications written in Java, i.e., for serving dynamic web documents.

![Tomcat between HTTP requests and URLs](figures/tomcat.svg)

- **Reference monitor**: a part of Tomcat, executed before the code of the application. It looks for the ACL of the URL. If the ACL mentions the method, the subject must have one of the roles accepted. **If there is no ACL, or if it does not mention the method, the request is accepted.**
- **Identity**: a user name, such as `alice`. Its real counterpart is a person who uses a web application, or a program that sends requests, such as `deployer`. It is an identity of Tomcat, not of the operating system.
- **Subject**: an HTTP request. It is associated with an identity only if it has been authenticated; otherwise it has **no identity**.
- **Attributes of the subject**: the identity, if any; the **roles** of the identity; the network address of the client. A role is a name, such as `teacher`, that represents a set of identities.
- **Resource**: a URL of a web application.
- **Operation**: an HTTP method on a URL, such as `GET /grades/os`.
- **Access right**: it does not have a name. It is implicit: "send requests with these methods to these URLs".
- **ACL**: a set of URLs can have one. An entry says which **role** can use which methods; there are no entries for single identities. Tomcat does not use the name ACL, but *security constraint*.
- **Identity-based rights**: none. With the identity, Tomcat stores only the password and the roles.
- **Privileges**: none. The administration of Tomcat is an application with its own URLs, protected by ACLs like the others.
- **How it is specified**: the ACLs, in file `web.xml` of each application, with elements `<security-constraint>`; the examples show only their decisive lines. The roles of the identities, for example in file `tomcat-users.xml` or in a database.
- **Complete mediation**: the check occurs at **each** request. However, Tomcat controls only the requests that arrive from the clients:
    - if the code of an application internally forwards a request to another URL, Tomcat does not check it again;
    - Tomcat protects URLs, not data. It can verify that the role is `teacher`, but only the code of the application can verify that a grade belongs to a course of that teacher.
- **Differences**:
    - as access rights do not have names, the table below shows the **conditions** that the request must satisfy;
    - what no ACL mentions is allowed, while in most systems it is denied.

#### Diagrams: who and what

The first diagram shows [**who** can do what on one resource](figures/tomcat-who.svg), the second [**what** each operation requires](figures/tomcat-what.svg). The symbols are explained in [How to read the diagrams](ACL%20Summary%20Tables.md).

#### From operations to access rights

The server is `www.example.com`. The ACLs are those of the next table. In the commands, `-u` indicates the identity.

| Operation | Conditions required | Explanation |
| --- | --- | --- |
| Read the grades of a course<br>**Command:** `curl -u alice https://www.example.com/grades/os`<br>**Request:** `GET /grades/os` | Role `teacher` | The ACL of `/grades/*` accepts only this role. |
| Delete a grade<br>**Command:** `curl -u alice -X DELETE https://www.example.com/grades/os/17`<br>**Request:** `DELETE /grades/os/17` | Role `teacher` | The operation is different, but the condition is the same: the ACL of `/grades/*` does not mention any method, so it applies to all of them. |
| Change the timetable<br>**Command:** `curl -u carol -X POST https://www.example.com/timetable/os`<br>**Request:** `POST /timetable/os` | None is sufficient: the request is always denied | The ACL of `/timetable/*` mentions only GET, and `<deny-uncovered-http-methods/>` blocks the rest. **Without that element, the opposite would happen**: Tomcat would accept the request from any subject, even with no identity. |
| Install an application<br>**Command:** `curl -u deployer -T lab.war "http://localhost:8080/manager/text/deploy?path=/lab"`<br>**Request:** `PUT /manager/text/deploy?path=/lab` | Role `manager-script`<br>Request sent from the server itself | Two conditions on two different attributes: the role and the network address. The second is in the standard installation of the manager, and the administrator can change it. |

#### Examples of access rights

The first three examples are entries of ACLs. The last two are stored with the identity: they give it a role, which appears in the ACLs of the manager.

| Resource | Example | Explanation |
| --- | --- | --- |
| URLs `/grades/*` | `<url-pattern>/grades/*</url-pattern>`<br>`<role-name>teacher</role-name>` | Only the identities with role `teacher` can access these URLs, with any HTTP method. |
| URLs `/library/*` | `<url-pattern>/library/*</url-pattern>`<br>`<role-name>**</role-name>` | Any identity can access these URLs, whatever its roles. Requests with no identity are rejected. |
| URLs `/timetable/*`, method GET | `<url-pattern>/timetable/*</url-pattern>`<br>`<http-method>GET</http-method>`<br>`<role-name>student</role-name>` | The identities with role `student` can read the timetable. As only GET is mentioned, the application must also contain `<deny-uncovered-http-methods/>`, which blocks the methods not mentioned. |
| Status page of the server | `<user username="monitor" password="..." roles="manager-status"/>` | `monitor` can see only the page with the state of the server, such as memory and active requests. |
| Tomcat manager, text interface | `<user username="deployer" password="..." roles="manager-script"/>` | `deployer` can install, start and stop applications by means of HTTP requests. It is suitable for an automatic installation program. |

#### Examples of least-privilege violations

| Resource | Example | Explanation |
| --- | --- | --- |
| Tomcat manager | `<user username="monitor" password="..." roles="manager-gui"/>` | **Need:** a monitoring program reads the state of the server.<br>**Excess:** its identity `monitor` can also install, stop and remove applications.<br>**Risk:** an attacker who finds this password installs an application of their own, and thus executes code on the server.<br>**Better:** `roles="manager-status"` |
| URLs `/grades/*` | `<url-pattern>/grades/*</url-pattern>`<br>`<role-name>**</role-name>` | **Need:** teachers manage grades.<br>**Excess:** every identity can access the URLs, thus also those of the students. The ACL requires only *having* an identity, no matter which one.<br>**Risk:** a student who guesses the URL can see or change grades, even if no page has a link to it.<br>**Better:** `<role-name>teacher</role-name>` |
| URLs `/grades/*`, all methods | `<url-pattern>/grades/*</url-pattern>`<br>`<http-method>GET</http-method>`<br>`<http-method>POST</http-method>`<br>`<role-name>teacher</role-name>` | **Need:** only teachers access grades.<br>**Excess:** the ACL mentions only GET and POST. All the other methods, such as PUT and DELETE, are open to every subject, **even with no identity**.<br>**Risk:** if the application handles DELETE, anyone can delete grades.<br>**Better:** remove the two `<http-method>` lines, so that the ACL applies to all methods. |

Sources: [Tomcat manager](https://tomcat.apache.org/tomcat-10.1-doc/manager-howto.html), [Servlet specification](https://jakarta.ee/specifications/servlet/6.0/jakarta-servlet-spec-6.0) (sections 13.2, forwarded requests, and 13.8, security constraints).

### Exchange Server

Exchange is a mail server. The examples are PowerShell commands for Exchange Server; Exchange Online differs in some of them.

![Exchange between sessions and mailboxes](figures/exchange.svg)

- **Reference monitor**: a part of the Exchange server. For requests on messages, it examines the ACL of the resource; for administrative commands, it examines the identity-based rights.
- **Identity**: a Windows identity of the domain, shown here with a short name, such as `bob`. Its real counterpart is a person, or an application (`svc-rooms`).
- **Subject**: the session of a mail program, of an application or of an administrator. It is associated with an identity.
- **Attributes of the subject**: the identity and its groups.
- **Resource**: a mailbox, a folder of a mailbox (messages, calendar, contacts), a sender address, or the settings of the server.
- **Operation**: a request from a mail program, or a PowerShell command of an administrator.
- **Access right**: there are three kinds:
    - on a **folder**: elementary rights, such as `ReadItems` and `CreateItems`, often given in groups with a name, such as `Reviewer` and `Author`;
    - on a **mailbox**: `FullAccess`, which concerns all its content;
    - on a **sender address**: `Send As` and `Send on Behalf`.
- **ACL**: folders, mailboxes and sender addresses have one. An entry says which rights an identity or group has. On mailboxes and sender addresses, an entry can also deny them.
- **Identity-based rights**: they concern only administrative commands. An identity or group can have some *management roles*, that is, sets of **commands**. A *scope* says **on which mailboxes** they can be used.
- **Privileges**: a management role without a limited scope concerns the whole organization. Some of these are very powerful, such as `ApplicationImpersonation`.
- **How it is specified**: with PowerShell commands: `Add-MailboxFolderPermission`, `Add-MailboxPermission` and `Add-ADPermission` for the ACLs, `New-ManagementRoleAssignment` for the identity-based rights.
- **Complete mediation**: the check occurs when a mail program asks the server for something. The messages already downloaded by the program remain on that computer, where Exchange does not control them any more.
- **Differences**:
    - **reading a mailbox and sending from it are independent**: neither right includes the other;
    - ACLs and identity-based rights are both used, but for different operations.

#### Diagrams: who and what

The first diagram shows [**who** can do what on one resource](figures/exchange-who.svg), the second [**what** each operation requires](figures/exchange-what.svg). The symbols are explained in [How to read the diagrams](ACL%20Summary%20Tables.md).

#### From operations to access rights

The requests of mail programs are shown with the names of Exchange Web Services (EWS), one of the protocols of Exchange. The subject is associated with identity `bob`.

| Operation | Access rights required | Explanation |
| --- | --- | --- |
| See the appointments of Alice<br>**Command:** in Outlook, open Alice's calendar<br>**Request:** `FindItem` on the calendar of `alice` | `ReadItems` on the calendar of `alice`, for example with `Reviewer` | A right on a single folder is enough. `FullAccess` on the mailbox would also work, but would allow much more. |
| Delete a message of mailbox `exams`<br>**Command:** in Outlook, select the message and press Delete<br>**Request:** `DeleteItem` on the message | `FullAccess` on `exams` | The same right allows many operations: reading, moving and deleting messages, and creating folders. |
| Read a message of `exams` and reply as `exams`<br>**Command:** in Outlook, open the message, reply and choose `exams` as sender<br>**Request:** `GetItem` on the message, then `CreateItem` with sender `exams` | `FullAccess` on `exams`<br>`Send As` on `exams` | For the person it is a single activity, but it consists of two operations with independent rights. With `FullAccess` alone, sending is denied. |
| Hide the mailbox of `carol` from the address list<br>**Command and request:** `Set-Mailbox carol -HiddenFromAddressListsEnabled $true` | A management role that includes this command, such as `Mail Recipients`<br>A scope that includes `carol` | `FullAccess` on the mailbox is **neither required nor sufficient**: this is an administrative operation, which requires identity-based rights and not an entry in an ACL. |

#### Examples of access rights

| Resource | Example | Explanation |
| --- | --- | --- |
| Calendar of Alice | `Add-MailboxFolderPermission -Identity alice:\Calendar -User bob -AccessRights Reviewer` | `bob` can read the calendar of `alice`, but not change it. It cannot see the messages. |
| Mailbox `exams` | `Add-MailboxPermission -Identity exams -User bob -AccessRights FullAccess` | `bob` can open the mailbox, and read and delete all its content. It cannot send messages from it. |
| Sender identity of mailbox `exams` | `Set-Mailbox exams -GrantSendOnBehalfTo @{Add="bob"}` | `bob` can send messages for the mailbox. Recipients see "Bob on behalf of Exams". It cannot read the mailbox. |
| Sender identity of mailbox `exams` | `Add-ADPermission -Identity exams -User bob -AccessRights ExtendedRight -ExtendedRights "Send As"` | `bob` can send messages that appear to come from the mailbox itself. Recipients do not see the name of Bob. |
| Mailboxes of the students | `New-ManagementRoleAssignment -SecurityGroup "Student Helpdesk" -Role "Mail Recipients" -RecipientOrganizationalUnitScope "example.com/Students"` | The identities in group `Student Helpdesk` can manage the existing mailboxes, but only those in organizational unit `Students`. This is an identity-based right, limited by a scope. |

#### Examples of least-privilege violations

| Resource | Example | Explanation |
| --- | --- | --- |
| Calendar of mailbox `room1` | `Add-MailboxFolderPermission -Identity room1:\Calendar -User bob -AccessRights Owner` | **Need:** Bob sees the bookings of the room and adds his own.<br>**Excess:** `bob` can also change and delete the bookings of the others.<br>**Risk:** a mistake, or an attacker with the credentials of `bob`, deletes the bookings of everybody.<br>**Better:** `-AccessRights Author`, which allows changing and deleting only one's own items. |
| Mailbox of Alice | `Add-MailboxPermission -Identity alice -User bob -AccessRights FullAccess` | **Need:** Bob, Alice's assistant, reads her calendar.<br>**Excess:** `bob` can also read and delete all her messages.<br>**Risk:** whoever obtains the credentials of `bob` also reads Alice's mail, including messages for resetting passwords.<br>**Better:** `Add-MailboxFolderPermission -Identity alice:\Calendar -User bob -AccessRights Reviewer` |
| All mailboxes | `New-ManagementRoleAssignment -Role "ApplicationImpersonation" -User svc-rooms` | **Need:** an application manages the calendars of the rooms.<br>**Excess:** the role allows acting **with any identity**. Without a scope, it is a privilege: it applies to all the mailboxes, including the rector's.<br>**Risk:** the password of one application gives access to the mail of the whole university.<br>**Better:** add `-CustomRecipientWriteScope "Rooms"`, a scope that contains only the mailboxes of the rooms. |

Sources (Microsoft documentation): [folder permissions](https://learn.microsoft.com/en-us/powershell/module/exchangepowershell/add-mailboxfolderpermission), [mailbox permissions](https://learn.microsoft.com/en-us/powershell/module/exchangepowershell/add-mailboxpermission), [Send As](https://learn.microsoft.com/en-us/powershell/module/exchangepowershell/add-adpermission), [Send on Behalf](https://learn.microsoft.com/en-us/powershell/module/exchangepowershell/set-mailbox), [role assignments](https://learn.microsoft.com/en-us/powershell/module/exchangepowershell/new-managementroleassignment), [impersonation](https://learn.microsoft.com/en-us/exchange/client-developer/exchange-web-services/how-to-configure-impersonation).

### Dovecot mail server

Dovecot is a server for **reading** mail with IMAP.

![Dovecot between IMAP sessions and mailboxes](figures/dovecot.svg)

- **Reference monitor**: a part of Dovecot. For each IMAP command, it determines the rights of the subject according to the ACL of the mailbox. An entry for a single identity prevails over an entry for a group.
- **Identity**: a name, such as `bob`. Its real counterpart is a person with a mailbox, or a program (`backup`).
- **Subject**: an IMAP session. After login, it is always associated with an identity.
- **Attributes of the subject**: the identity and its groups.
- **Resource**: a **mailbox**, which in IMAP means a single folder of messages.
- **Operation**: an IMAP command, such as `FETCH` (read messages) or `STORE` (change their flags, that is, marks such as "read" and "deleted").
- **Access right**: one of 11 letters:
    - `l` see the mailbox in the list, `r` read messages;
    - `s` mark as read, `t` mark as deleted, `w` change the other flags;
    - `i` add messages, `p` deliver messages, `e` expunge, that is, remove permanently the messages marked as deleted;
    - `k` create mailboxes inside this one, `x` delete the mailbox, `a` administer its ACL.
- **ACL**: each mailbox can have one, and Dovecot uses exactly this name. An entry indicates an identity (`user=`), a group (`group=`), the owner of the mailbox (`owner`), every identity (`authenticated`) or everybody (`anyone`). An initial `-` removes rights.
- **Identity-based rights**: none.
- **Privileges**: none.
- **How it is specified**: in a file `dovecot-acl` for each mailbox, with one entry per line, as in the examples below; or with IMAP commands, if the server enables them.
- **Complete mediation**: Dovecot controls the operations requested with IMAP. The checks are avoided by whoever can read the files with the messages from the operating system of the server. The messages already downloaded by a mail program are not controlled any more.
- **Differences**:
    - rights are very fine: a single action in a mail program may require several of them;
    - if a command does several things, a missing right may block only a part of it, without an error. The first operation below is an example.

#### Diagrams: who and what

The first diagram shows [**who** can do what on one resource](figures/dovecot-who.svg), the second [**what** each operation requires](figures/dovecot-what.svg). The symbols are explained in [How to read the diagrams](ACL%20Summary%20Tables.md).

#### From operations to access rights

The commands are actions in a mail program; the requests are the IMAP commands that the program sends. `12` is the number of a message.

| Operation | Access rights required | Explanation |
| --- | --- | --- |
| Read a message<br>**Command:** open a message of `Exams`<br>**Request:** `SELECT Exams`, `FETCH 12 BODY[]` | `r` on `Exams` | Reading normally also marks the message as read, which requires `s`. Without `s`, the message can be read, but it remains marked as unread. |
| See the list of mailboxes<br>**Command:** open the mail program<br>**Request:** `LIST "" "*"` | `l` on each mailbox to be shown | Without `l`, there is no error: the mailbox is just not in the list. |
| Delete a message permanently<br>**Command:** delete the message and empty the trash<br>**Request:** `STORE 12 +FLAGS (\Deleted)`, `EXPUNGE` | `r`, `t` and `e` on the mailbox | In IMAP, deleting takes two operations: marking the message (`t`) and removing it (`e`). With `t` alone, the message can still be recovered. |
| Move a message to another mailbox<br>**Command:** drag the message from `Exams` to `Archive`<br>**Request:** `MOVE 12 Archive` | `r`, `t` and `e` on `Exams`<br>`i` on `Archive` | One operation, rights on **two objects**. Moving means copying and then deleting: whoever cannot delete from `Exams` cannot move from it either. |

#### Examples of access rights

| Resource | Example | Explanation |
| --- | --- | --- |
| Mailbox `Exams` | `user=bob lr` | `bob` can see the mailbox and read its messages. It cannot change anything, not even mark a message as read. |
| Mailbox `Exams` | `group=assistants lrswti` | The identities in group `assistants` can also change flags, add messages and mark them as deleted. They cannot remove them permanently, as `e` is missing. |
| Mailbox `Exams` | `-user=dave wti` | The initial `-` removes rights. `dave` is in group `assistants`, but it can only see the mailbox, read messages and mark them as read. |
| Mailbox `Reports` | `authenticated li` | Every identity can see the mailbox and add messages to it, but not read those already there. It works like a letterbox. |
| Mailbox `Archive` | `owner lrs` | Even the owner of the mailbox can only read. This protects the archive from mistakes and from malware that acts with the owner's identity. |

#### Examples of least-privilege violations

| Resource | Example | Explanation |
| --- | --- | --- |
| Mailbox `Exams` | `user=backup lrswte` | **Need:** a program copies the messages every night.<br>**Excess:** `backup` can also mark messages as deleted and remove them permanently.<br>**Risk:** an error in the program, or an attacker who controls it, destroys the messages that it should preserve.<br>**Better:** `user=backup lr` |
| Mailbox `Complaints` | `authenticated lr` | **Need:** the members of a committee read the complaints of the students.<br>**Excess:** every identity of the server can read them.<br>**Risk:** the persons named in a complaint can discover who wrote it.<br>**Better:** `group=committee lr` |
| Mailbox `Exams` and its ACL | `user=bob lrswta` | **Need:** Bob is responsible for the mailbox: he reads messages and marks them.<br>**Excess:** with `a`, `bob` can change the ACL of the mailbox. It can thus give itself, or any other identity, **all the missing rights**.<br>**Risk:** an attacker with the credentials of `bob` gives access to another identity, and keeps it even after Bob changes password.<br>**Better:** `user=bob lrswt` |

An identity with right `a` can change the ACL by means of IMAP only if the server enables the ACL commands of IMAP (plugin `imap_acl`).

Sources: [Dovecot ACL](https://doc.dovecot.org/2.4.1/core/plugins/acl.html), [rights for IMAP commands](https://www.rfc-editor.org/rfc/rfc4314.html), [MOVE command](https://www.rfc-editor.org/rfc/rfc6851.html).

### Postfix

Postfix is a server for **sending** and **receiving** mail with SMTP. The domain of the university is `example.com`.

![Postfix between SMTP sessions, senders and recipients](figures/postfix.svg)

- **Reference monitor**: the part of Postfix that receives SMTP sessions. It evaluates some lists of rules, each in order. The first rule that accepts or rejects ends **that** list. A message must pass all the lists. **If no rule of a list decides, the request is accepted.**
- **Identity**: the name used for authentication (*login*), such as `alice`. Its real counterpart is a person or a program that sends mail (`newsletter`).
- **Subject**: an SMTP session. Often it has **no identity**: the servers of the rest of the world, which deliver mail to the university, do not authenticate.
- **Attributes of the subject**: the identity, if any, and the network address of the client. The sender address is **not** a reliable attribute, because the client can declare any address.
- **Resource**: the possibility of **relaying**, that is, of using the server to send mail to other domains; the sender addresses; the recipient addresses.
- **Operation**: an SMTP command: `MAIL FROM` declares the sender, `RCPT TO` declares a recipient.
- **Access right**: it does not have a name. It is implicit: "relay", "use this sender" and "write to this recipient".
- **ACL**: Postfix does not use this name, but its rules can be seen as ACLs of the three kinds of resources. The "who" of an entry can be an identity, any identity, or a **network address**.
- **Identity-based rights**: none.
- **Privileges**: none.
- **How it is specified**: the lists of rules are in file `main.cf`, which can refer to tables in other files.
- **Complete mediation**: the check occurs at each recipient, but it concerns only the mail that arrives with SMTP:
    - the programs on the server itself can send mail with the command `sendmail`, which does not pass through these rules;
    - the sender checked is that of `MAIL FROM`. The one shown to the reader is in the text of the message (`From:`), and is not checked.
- **Differences**: as access rights do not have names, the table below shows the **conditions** that the session must satisfy.

#### Diagrams: who and what

The first diagram shows [**who** can do what on one resource](figures/postfix-who.svg), the second [**what** each operation requires](figures/postfix-what.svg). The symbols are explained in [How to read the diagrams](ACL%20Summary%20Tables.md).

#### From operations to access rights

The rules are those of the next table, all applied together. In the commands, `swaks` is a program for testing mail servers.

| Operation | Conditions required | Explanation |
| --- | --- | --- |
| Send a message to an address of the university<br>**Command:** `swaks --server mail.example.com --from bob@partner.example --to carol@example.com`<br>**Request:** `RCPT TO:<carol@example.com>` | None, except for an IP address that is not blocked | This is normal reception of mail, not relaying. If authentication were required, nobody outside could write to the university. |
| Send a message to another domain<br>**Command:** `swaks --server mail.example.com --auth-user bob --from bob@example.com --to info@other.example`<br>**Request:** `RCPT TO:<info@other.example>` | IP address in `mynetworks`<br>**or** any identity | The SMTP command is the same as before: what changes is the domain of the recipient. This is relaying. |
| Send as Alice to another domain<br>**Command:** `swaks --server mail.example.com --auth-user alice --from alice@example.com --to info@other.example`<br>**Request:** `MAIL FROM:<alice@example.com>`, `RCPT TO:<info@other.example>` | For the sender: identity `alice`<br>For relaying: IP address in `mynetworks` **or** any identity | Two conditions, in two different lists. `bob` can relay, but not with the address of Alice. |
| Write to all the students<br>**Command:** `swaks --server mail.example.com --auth-user alice --from alice@example.com --to all-students@example.com`<br>**Request:** `RCPT TO:<all-students@example.com>` | For the sender: identity `alice`<br>For the recipient: any identity | It is a recipient of the university, but with a stricter rule. Being in `mynetworks` is **not** sufficient, although it is sufficient for relaying to the whole world. |

#### Examples of access rights

| Resource | Example | Explanation |
| --- | --- | --- |
| Relaying | `mynetworks = 127.0.0.0/8 192.0.2.25/32` | Defines the trusted clients: the server itself and one other machine, for example the web server. With the usual rule `permit_mynetworks`, they can relay even with no identity. |
| Relaying | `smtpd_relay_restrictions = permit_mynetworks, permit_sasl_authenticated, reject_unauth_destination` | Trusted clients, and sessions with an identity, can send to any domain. All the others can send only to the domains managed by this server. Rules are evaluated in order. |
| Connection to the server | `198.51.100.0/24 REJECT` | Clients with these addresses cannot send any mail. It is a line of a table used by rule `check_client_access`. |
| Sender address `alice@example.com` | `alice@example.com alice` | Only sessions with identity `alice` can use this sender address. It is a line of table `smtpd_sender_login_maps`, enforced by rule `reject_sender_login_mismatch`. |
| Recipient address `all-students@example.com` | `all-students@example.com permit_sasl_authenticated, reject` | Only sessions with an identity can write to this mailing list. It is a line of a table used by rule `check_recipient_access`. |

#### Examples of least-privilege violations

| Resource | Example | Explanation |
| --- | --- | --- |
| Sender addresses of `example.com` | `@example.com newsletter` | **Need:** the program with identity `newsletter` sends mail as `newsletter@example.com`.<br>**Excess:** in table `smtpd_sender_login_maps`, this line lets `newsletter` use every address of the domain that does not have a line of its own.<br>**Risk:** an attacker who controls the program sends credible phishing as `helpdesk@example.com`.<br>**Better:** `newsletter@example.com newsletter` |
| Relaying | `mynetworks_style = subnet` | **Need:** only the programs on the server itself send mail with no identity.<br>**Excess:** all the machines in the same subnet can do it. This was the default before Postfix 3.0.<br>**Risk:** one infected machine in the subnet sends spam through the server, which ends up on the blocklists.<br>**Better:** `mynetworks_style = host` |
| Relaying | `smtpd_relay_restrictions = permit_mynetworks, check_sender_access hash:/etc/postfix/partners, reject_unauth_destination`<br>File `partners`: `partner.example OK` | **Need:** mail from a partner university must not be blocked by the rules on senders.<br>**Excess:** in this position, `OK` also authorizes relaying to **any domain**. The sender address is declared by the client, without any proof.<br>**Risk:** anyone who declares a sender in `partner.example` can use the server to send spam everywhere.<br>**Better:** put `check_sender_access` in `smtpd_sender_restrictions`, where `OK` does not authorize relaying. |

Sources (Postfix documentation): [parameters](https://www.postfix.org/postconf.5.html), [access control](https://www.postfix.org/SMTPD_ACCESS_README.html), [access tables](https://www.postfix.org/access.5.html), [authentication and sender addresses](https://www.postfix.org/SASL_README.html), [protecting mailing lists](https://www.postfix.org/RESTRICTION_CLASS_README.html), [architecture](https://www.postfix.org/OVERVIEW.html).

## Cloud services

### GitHub personal access token (classic)

A token is a string that a program sends with its requests in place of a password. It is created by an identity, and an identity can have many tokens.

![GitHub between requests with a classic token and repositories](figures/github-classic.svg)

- **Reference monitor**: a part of the GitHub servers. It verifies two things: that the ACL of the resource allows the operation to the identity, **and** that the token has the scope required.
- **Identity**: the name of a GitHub account, such as `alice`. Its real counterpart is a person or, sometimes, a program for which an account has been created. **The token is not an identity**: it represents the identity that created it.
- **Subject**: a request that carries a token. The identity is that of the token.
- **Attributes of the subject**: the identity, its organizations and teams (groups), and the token with its scopes.
- **Resource**: repositories, organizations, packages and other data on GitHub.
- **Operation**: an HTTP request to the GitHub API, or a Git operation such as `git clone` or `git push`.
- **Access right**: there are two kinds, one for each check:
    - on a repository: levels such as *read*, *write* and *admin*;
    - in a token: **scopes**, such as `repo` or `read:org`. Each scope covers a whole category of data.
- **ACL**: every repository has one. An entry says which level an identity or team has. An organization can also give a base level to all its members, on all its repositories; the highest level counts. The examples below do not show the ACL.
- **Identity-based rights**: the scopes, stored with **each token** and not with the identity as a whole. They can only reduce what the ACLs allow, never extend it.
- **Privileges**: an *owner* of an organization has complete administrative access to it, whatever the ACLs of its repositories say.
- **How it is specified**: on the GitHub website: the scopes when creating the token, the ACL in the settings of each repository.
- **Complete mediation**: the check occurs at each request. However, the code already downloaded is not controlled any more. Moreover, the scopes limit only the requests with that token: the same identity can also use other means, such as the website or an SSH key.
- **Differences**: a scope **does not indicate a single resource**. It applies to all the repositories or organizations that the identity can access.

#### Diagrams: who and what

The diagrams are in the next section, on fine-grained tokens, because they compare the two kinds of token.

#### From operations to access rights

The repository `grades-web` is private and belongs to organization `uni-lab`. `gh api` is a command that sends a request to the GitHub API. `6dcb09b` identifies a commit.

| Operation | Access rights required | Explanation |
| --- | --- | --- |
| List the teams of an organization<br>**Command:** `gh api /orgs/uni-lab/teams`<br>**Request:** `GET /orgs/uni-lab/teams` | Token: scope `read:org`<br>Identity: member of `uni-lab` | The answer contains only the teams that the identity may see. The scope does not change this. |
| Publish the result of a test<br>**Command:** `gh api /repos/uni-lab/grades-web/statuses/6dcb09b -f state=success`<br>**Request:** `POST /repos/uni-lab/grades-web/statuses/6dcb09b` | Token: scope `repo:status`<br>Identity: *write* on `grades-web` | The scope `repo` would also work, but would also give access to the code. |
| Download private code<br>**Command:** `git clone https://github.com/uni-lab/grades-web.git`<br>**Request:** `GET /uni-lab/grades-web.git/info/refs` | Token: scope `repo`<br>Identity: *read* on `grades-web` | The operation only reads, but **there is no scope for only reading private code**. The token must have a scope that also allows writing. |
| Change a workflow<br>**Command:** `git push`, with a commit that changes `.github/workflows/test.yml`<br>**Request:** `POST /uni-lab/grades-web.git/git-receive-pack` | Token: scopes `repo` and `workflow`<br>Identity: *write* on `grades-web` | The request is that of any `git push`. The second scope is required because of the **content**: a workflow is a program that GitHub will execute. |

#### Examples of access rights

| Resource | Example | Explanation |
| --- | --- | --- |
| Organizations of the identity | `read:org` | Requests with this token can read the members and the teams of the organizations. They cannot change them. |
| Packages | `read:packages` | Requests with this token can download packages, such as container images. They cannot publish or delete them. |
| Results of tests on commits | `repo:status` | Requests with this token can read and write the status of commits, such as "tests passed", in public and private repositories. They cannot access the code. |
| Public repositories | `public_repo` | Requests with this token can read and write code and other data, but only in public repositories. |
| Public and private repositories | `repo` | Requests with this token can read and write code and other data in all the repositories that the identity can access. |

#### Examples of least-privilege violations

| Resource | Example | Explanation |
| --- | --- | --- |
| Packages | `write:packages` | **Need:** a server downloads the container image of an application, in order to run it.<br>**Excess:** it can also publish new versions of the image.<br>**Risk:** an attacker who controls this server publishes a malicious image, which is then executed by all the servers that download it.<br>**Better:** `read:packages` |
| Public and private repositories | `repo` | **Need:** a test program publishes the result "tests passed" next to each commit.<br>**Excess:** it can also read and change the code of all the repositories of the identity.<br>**Risk:** a token stolen from the test program exposes the private code of projects that have nothing to do with the tests.<br>**Better:** `repo:status` |
| Workflows, that is, the programs executed automatically by GitHub Actions | `public_repo, workflow` | **Need:** a program updates the documentation pages in a public repository.<br>**Excess:** with `workflow`, it can also change the workflow files. It can thus decide **which commands GitHub executes**, possibly with access to the secrets of the repository.<br>**Risk:** an attacker with the token adds a workflow that sends those secrets, such as passwords of other services, to the outside.<br>**Better:** `public_repo`. It still covers all the public repositories: only a fine-grained token can select one. |

Sources: [GitHub scopes](https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/scopes-for-oauth-apps), [commit statuses](https://docs.github.com/en/rest/commits/statuses), [levels on repositories](https://docs.github.com/en/organizations/managing-user-access-to-your-organizations-repositories/managing-repository-roles/repository-roles-for-an-organization), [owners of organizations](https://docs.github.com/en/organizations/managing-peoples-access-to-your-organization-with-roles/roles-in-an-organization), [base level of an organization](https://docs.github.com/en/organizations/managing-user-access-to-your-organizations-repositories/managing-repository-roles/setting-base-permissions-for-an-organization).

### GitHub fine-grained personal access token

It has the same purpose as a classic token, but its rights are more precise.

![GitHub between requests with a fine-grained token and repositories](figures/github-fine-grained.svg)

- **Reference monitor**: a part of the GitHub servers. It verifies that the ACL of the repository allows the operation to the identity, that the repository is among those selected in the token, **and** that the token has the permission required.
- **Identity**: the name of a GitHub account, as for classic tokens. The token is not an identity.
- **Subject**: a request that carries a token. The identity is that of the token.
- **Attributes of the subject**: the identity, its organizations and teams (groups), and the token with its repositories and permissions.
- **Resource**: a kind of data (code, issues, settings and others) of a repository.
- **Operation**: an HTTP request to the GitHub API, or a Git operation.
- **Access right**: in the token, it is called **permission**. It consists of a kind of data and a level, as in `Contents: Read-only` or `Issues: Read and write`. In the ACL of a repository, it is a level, as for classic tokens.
- **ACL**: every repository has one, as for classic tokens. The examples below do not show it.
- **Identity-based rights**: the permissions, stored with **each token**, for the repositories selected. They can only reduce what the ACLs allow.
- **Privileges**: those of the owners of an organization, as for classic tokens.
- **How it is specified**: on the GitHub website, when creating the token, by choosing the owner of the repositories (a person or an organization), the repositories and the permissions.
- **Complete mediation**: as for classic tokens.
- **Differences**: repositories and permissions are chosen **separately**: each permission applies to all the repositories selected.

#### Diagrams: who and what

The diagrams compare the two kinds of token, classic and fine-grained. The first shows [**who** can do what on one repository](figures/github-who.svg), the second [**what** each operation requires](figures/github-what.svg). The symbols are explained in [How to read the diagrams](ACL%20Summary%20Tables.md).

#### From operations to access rights

In all the operations, `grades-web` must be among the repositories selected, and its ACL must give the identity a sufficient level.

| Operation | Access rights required | Explanation |
| --- | --- | --- |
| Download the code<br>**Command:** `git clone https://github.com/uni-lab/grades-web.git`<br>**Request:** `GET /uni-lab/grades-web.git/info/refs` | `Contents: Read-only` | With a classic token, the same operation requires `repo`, which also allows writing. |
| Close an issue<br>**Command:** `gh api -X PATCH /repos/uni-lab/grades-web/issues/7 -f state=closed`<br>**Request:** `PATCH /repos/uni-lab/grades-web/issues/7` | `Issues: Read and write` | The same permission also allows creating, editing and commenting on issues. It is not possible to grant only one of these operations. |
| Merge a pull request<br>**Command:** `gh api -X PUT /repos/uni-lab/grades-web/pulls/12/merge`<br>**Request:** `PUT /repos/uni-lab/grades-web/pulls/12/merge` | `Contents: Read and write` | One would expect `Pull requests`. But merging changes the code, and **what counts is the data changed**, not the name of the operation. |
| Change a workflow<br>**Command:** `git push`, with a commit that changes `.github/workflows/test.yml`<br>**Request:** `POST /uni-lab/grades-web.git/git-receive-pack` | `Contents: Read and write`<br>`Workflows: Read and write` | Two permissions, for the same reason as with classic tokens: a workflow is code that GitHub will execute. |

#### Examples of access rights

| Resource | Example | Explanation |
| --- | --- | --- |
| Code of `grades-web` | `Contents: Read-only` | Requests with this token can download the code of this repository. They cannot change it. |
| Issues of `grades-web` | `Issues: Read and write` | Requests with this token can create, edit and close issues, that is, reports of problems. They cannot access the code. |
| Test executions of `grades-web` | `Actions: Read-only` | Requests with this token can see the executions of the workflows and download their logs. They cannot start or cancel them. |
| Results of tests on commits of `grades-web` | `Commit statuses: Read and write` | Requests with this token can write "tests passed" next to a commit. It is the equivalent of `repo:status`, but for one repository. |
| Pull requests of `grades-web` | `Pull requests: Read and write` | Requests with this token can open and comment on pull requests, that is, proposals of changes. They cannot merge them: merging changes the code, so it also needs `Contents: Read and write`. |

#### Examples of least-privilege violations

| Resource | Example | Explanation |
| --- | --- | --- |
| Code of `grades-web` | `Contents: Read and write` | **Need:** a server downloads the code and runs the tests.<br>**Excess:** it can also change the code.<br>**Risk:** the tests execute code written by many people. Malicious code in a test can use the token to modify the application.<br>**Better:** `Contents: Read-only` |
| Code of `grades-web` and `exam-texts` | Repositories: `grades-web`, `exam-texts`<br>`Contents: Read and write` | **Need:** one program updates `grades-web`; another one reads `exam-texts`. They share the same token.<br>**Excess:** permissions apply equally to all the selected repositories, so each program can read and change both.<br>**Risk:** a vulnerability in the first program exposes the texts of the exams.<br>**Better:** two tokens: `grades-web` with `Contents: Read and write`, and `exam-texts` with `Contents: Read-only`. |
| Settings of `grades-web` | `Administration: Read and write` | **Need:** a program checks every day that the main branch is protected, that is, that nobody can change it without a review.<br>**Excess:** it can also remove the protection, delete the repository, and add collaborators and access keys.<br>**Risk:** an attacker with the token adds a key of their own, and **keeps the access even after the token is revoked**.<br>**Better:** `Administration: Read-only` |

Sources (GitHub documentation): [permissions of fine-grained tokens](https://docs.github.com/en/rest/authentication/permissions-required-for-fine-grained-personal-access-tokens), [managing tokens](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens).

### Amazon AWS

AWS consists of many services. The examples use S3, for storage, where a **bucket** contains objects, that is, files; and EC2, for virtual machines.

![AWS authorization between API requests and resources](figures/aws.svg)

- **Reference monitor**: the authorization mechanism of AWS, which every service uses. It considers together the identity-based rights and the ACL of the resource, if any. If one denies, the request is denied; otherwise, if one allows, it is normally accepted; if none mentions it, it is denied. If the AWS account belongs to an organization, the organization can also set limits (*service control policies*): they can only reduce the rights, never give them.
- **Identity**: a string called **ARN**, such as `arn:aws:iam::123456789012:user/bob`; the number identifies the customer of AWS. There are two main real counterparts:
    - an *IAM user*: a person or an application, with permanent credentials;
    - an *IAM role*: an identity that does not belong to anybody. Persons, applications and virtual machines can take it temporarily. **A role in AWS is thus an identity**, while in Tomcat it is an attribute.
- **Subject**: a request to the AWS API, signed with the credentials of an identity. A request that is not signed has **no identity**: it can succeed only on resources open to everybody.
- **Attributes of the subject**: the identity; the network address, the time and other properties of the request.
- **Resource**: a bucket, an object, a virtual machine and others. Resources too are identified by an ARN.
- **Operation**: a call to the AWS API, such as `GetObject` or `RunInstances`.
- **Access right**: the permission to perform an **action** on a **resource**, possibly under **conditions** on the attributes. The name of an action consists of service and operation, as in `s3:GetObject`.
- **ACL**: only some kinds of resources can have one, for example buckets and roles. An entry says which identities can perform which actions, and whether it allows or denies. AWS calls it *resource-based policy*. Resources can also have tags (labels), which conditions can use. S3 also has an older mechanism called ACL, normally disabled, not considered here.
- **Identity-based rights**: they are the main mechanism of AWS. They are stored in one or more *policies*, attached to an IAM user or to an IAM role. A policy can also be attached to a group, and applies to all its members.
- **Privileges**: the *root user*, that is, the identity created together with the AWS account, has complete access to everything, without any policy.
- **How it is specified**: both kinds of policies are written in JSON, by means of the AWS website, the command `aws` or other tools.
- **Complete mediation**: the check occurs at **each** request: there is no "opening" as in Linux. However:
    - a change to a policy takes some time to reach all the data centers, during which the previous access rights may still apply;
    - AWS controls the requests to its API, not what happens inside a virtual machine: there, the reference monitor is that of the operating system.
- **Differences**:
    - actions are almost always named after operations, so the two concepts are easily confused. **They do not always coincide**, as the table shows;
    - most access rights are identity-based;
    - an access right can also be negative (`Deny`), and always prevails.

#### Diagrams: who and what

The first diagram shows [**who** can do what on one resource](figures/aws-who.svg), the second [**what** each operation requires](figures/aws-what.svg). The symbols are explained in [How to read the diagrams](ACL%20Summary%20Tables.md).

#### From operations to access rights

The access rights may be identity-based or, for buckets, in the ACL of the bucket.

| Operation | Access rights required | Explanation |
| --- | --- | --- |
| Download a report<br>**Command:** `aws s3 cp s3://course/reports/os.pdf .`<br>**Request:** `HeadObject`, then `GetObject` | `s3:GetObject` on `reports/os.pdf` | Two operations (reading the properties and reading the content), one right. There is no action `s3:HeadObject`. |
| List the reports<br>**Command:** `aws s3 ls s3://course/reports/`<br>**Request:** `ListObjectsV2` | `s3:ListBucket` on bucket `course` | The action has a different name from the operation. The right is on the bucket, not on the objects: an identity that can read all the reports cannot necessarily list them. |
| Move a report<br>**Command:** `aws s3 mv s3://course/reports/os.pdf s3://course/archive/os.pdf`<br>**Request:** `CopyObject`, then `DeleteObject` | `s3:GetObject` and `s3:DeleteObject` on `reports/os.pdf`<br>`s3:PutObject` on `archive/os.pdf` | Three rights on two resources. S3 has no operation "move": the command copies and then deletes. |
| Start a virtual machine with a role<br>**Command:** `aws ec2 run-instances --image-id ami-0abcd1234 --iam-instance-profile Name=lab-vm`<br>**Request:** `RunInstances` | `ec2:RunInstances` on the machine and on the resources that it uses, such as image, disk and network<br>`iam:PassRole` on role `lab-vm` | The programs in the machine will act with identity `lab-vm`. `iam:PassRole` **does not correspond to any operation**: it is checked when an identity is given to a service. Without this check, whoever can start a machine could obtain the rights of any role. |

#### Examples of access rights

Each example is an identity-based right of an identity called here `webapp`. None of them is an ACL.

| Resource | Example | Explanation |
| --- | --- | --- |
| Objects in `reports/` of bucket `course` | `{"Effect": "Allow", "Action": "s3:GetObject", "Resource": "arn:aws:s3:::course/reports/*"}` | `webapp` can read the reports. It cannot read the other objects of the bucket. |
| Bucket `course` | `{"Effect": "Allow", "Action": "s3:ListBucket", "Resource": "arn:aws:s3:::course"}` | `webapp` can see the names of the objects, but not read their content. The resource is the bucket, not the objects in it. |
| Objects of bucket `course` | `{"Effect": "Deny", "Action": "s3:DeleteObject", "Resource": "arn:aws:s3:::course/*"}` | `webapp` cannot delete objects, even if another policy allows it: a deny always prevails. |
| Virtual machines with tag `course=os` | `{"Effect": "Allow", "Action": "ec2:StopInstances", "Resource": "arn:aws:ec2:*:123456789012:instance/*", "Condition": {"StringEquals": {"aws:ResourceTag/course": "os"}}}` | `webapp` can stop only the virtual machines with this tag. The condition uses information stored with the resource, without listing the machines one by one. |
| Role `exam-reader` | `{"Effect": "Allow", "Action": "sts:AssumeRole", "Resource": "arn:aws:iam::123456789012:role/exam-reader"}` | `webapp` can take temporarily the identity `exam-reader`, and then has the access rights of that identity instead of its own. The **ACL of the role** must also accept `webapp`: here both places are used. |

#### Examples of least-privilege violations

The first two examples are identity-based rights of `webapp`, the third of `tutor`.

| Resource | Example | Explanation |
| --- | --- | --- |
| Objects in `reports/` of bucket `course` | `{"Effect": "Allow", "Action": ["s3:GetObject", "s3:PutObject", "s3:DeleteObject"], "Resource": "arn:aws:s3:::course/reports/*"}` | **Need:** a web application shows the reports.<br>**Excess:** `webapp` can also replace and delete them.<br>**Risk:** an attacker who controls the application replaces a report with a false one, or with a malicious file.<br>**Better:** `"Action": "s3:GetObject"` |
| All objects of bucket `course` | `{"Effect": "Allow", "Action": "s3:GetObject", "Resource": "arn:aws:s3:::course/*"}` | **Need:** the same web application shows the reports.<br>**Excess:** `webapp` can read the whole bucket, including the objects in `exams/`.<br>**Risk:** a vulnerability in the application, which lets the attacker choose the name of the object, exposes the texts of the exams.<br>**Better:** `"Resource": "arn:aws:s3:::course/reports/*"` |
| Virtual machines and all roles | `{"Effect": "Allow", "Action": ["ec2:RunInstances", "iam:PassRole"], "Resource": "*"}` | **Need:** a tutor starts virtual machines whose programs act with identity `lab-vm`.<br>**Excess:** with `iam:PassRole` on `*`, `tutor` can give a new machine **any role** that virtual machines may take, including one more powerful than `tutor`.<br>**Risk:** an attacker who obtains the credentials of `tutor` starts a machine with an administrator role, enters it and acts as administrator.<br>**Better:** a separate statement for `iam:PassRole`, with `"Resource": "arn:aws:iam::123456789012:role/lab-vm"` |

Sources (AWS documentation): [S3 policies](https://docs.aws.amazon.com/AmazonS3/latest/userguide/security_iam_service-with-iam.html), [EC2 policies](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ExamplePolicies_EC2.html), [evaluation of policies](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html), [passing a role](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_use_passrole.html), [rights for S3 operations](https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-with-s3-policy-actions.html), [identities](https://docs.aws.amazon.com/IAM/latest/UserGuide/id.html), [requests with no identity](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_elements_principal.html), [delay of changes](https://docs.aws.amazon.com/IAM/latest/UserGuide/troubleshoot.html), [root user](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_root-user.html), [limits of an organization](https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_scps.html).

### Google Cloud

Resources form a hierarchy: organization, folders, projects, single resources.

![Google Cloud authorization between API requests and resources](figures/google-cloud.svg)

- **Reference monitor**: the authorization mechanism of Google Cloud, which its services use. It considers the ACL of the resource **and those of all the levels above it**. The request is accepted if at least one gives the subject a role with the permission required, unless a *deny policy* forbids it.
- **Identity**: a string similar to a mail address. Google Cloud calls it *principal*. There are two main real counterparts:
    - a *user account*, for a person: `user:bob@example.com`;
    - a *service account*, for a program or a virtual machine: `serviceAccount:webapp@course-lab.iam.gserviceaccount.com`. Below, it is called `webapp` for short.
- **Subject**: a request to the Google Cloud API. A request may have **no identity**: it can succeed only on resources open to everybody.
- **Attributes of the subject**: the identity, its groups, and properties of the request such as the time.
- **Resource**: a bucket (a container of files), a secret, a virtual machine, a whole project and others.
- **Operation**: a call to the Google Cloud API, such as `objects.get` on a bucket.
- **Access right**: called **permission**, such as `storage.objects.get`. Permissions are not granted one by one, but in sets called **roles**. **A role is thus neither an identity**, as in AWS, **nor an attribute**, as in Tomcat: it is a set of access rights.
- **ACL**: called *allow policy*. The resources of many kinds, and all the projects, folders and organizations, have one. An entry says which role an identity or group has. An entry cannot deny: for this purpose there are separate lists, called *deny policies*, which can be attached only to projects, folders and organizations. A deny always prevails.
- **Identity-based rights**: none. This is the main difference from AWS: here access rights are stored with the resources.
- **Privileges**: none. An entry in the ACL of the organization, however, has a similar effect, because it applies to all the resources.
- **How it is specified**: on the website or with the commands `gcloud ... add-iam-policy-binding`, which add an entry to the ACL of the resource indicated.
- **Complete mediation**: the check occurs at **each** request. However, as in AWS, a change to an ACL takes some minutes to have effect everywhere, and what happens inside a virtual machine is not controlled.
- **Differences**:
    - rights are granted in groups (roles), but checked one by one (permissions). The table below shows the permission and, in parentheses, a role that includes it;
    - a role granted on a project or folder also applies to all that it contains, and the ACL of a lower level cannot remove it.

#### Diagrams: who and what

The first diagram shows [**who** can do what on one resource](figures/google-cloud-who.svg), the second [**what** each operation requires](figures/google-cloud-what.svg). The symbols are explained in [How to read the diagrams](ACL%20Summary%20Tables.md).

#### From operations to access rights

A `gcloud` command may send further requests, for example to list objects or to verify that they exist. The table shows the main request.

| Operation | Access rights required | Explanation |
| --- | --- | --- |
| Download a report<br>**Command:** `gcloud storage cp gs://course-reports/os.pdf .`<br>**Request:** `objects.get` on `os.pdf` | `storage.objects.get` on bucket `course-reports` (`roles/storage.objectViewer`) | The role also includes `storage.objects.list`, which allows another operation: listing the objects. |
| Submit homework<br>**Command:** `gcloud storage cp hw1.pdf gs://course-homework/`<br>**Request:** `objects.insert` of `hw1.pdf` | `storage.objects.create` on bucket `course-homework` (`roles/storage.objectCreator`)<br>`storage.objects.delete`, **only if `hw1.pdf` already exists** | The same request requires different rights in different situations: replacing an object also means deleting the previous one. The `gcloud` command, for its own verifications, also needs `storage.objects.get`. |
| Read a password<br>**Command:** `gcloud secrets versions access latest --secret=db-password`<br>**Request:** `versions.access` on `db-password` | `secretmanager.versions.access` on secret `db-password` (`roles/secretmanager.secretAccessor`) | Seeing that the secret exists is another operation, with another permission. |
| Start a virtual machine with a service account<br>**Command:** `gcloud compute instances create vm1 --service-account=lab-vm@course-lab.iam.gserviceaccount.com`<br>**Request:** `instances.insert` in project `course-lab` | `compute.instances.create` and others on the project (`roles/compute.instanceAdmin.v1`)<br>`iam.serviceAccounts.actAs` on service account `lab-vm` (`roles/iam.serviceAccountUser`) | Two rights on two different objects. The second has the same purpose as `iam:PassRole` in AWS: without it, creating a machine would be a way to obtain the rights of any service account. |

#### Examples of access rights

| Resource | Example | Explanation |
| --- | --- | --- |
| Bucket `course-reports` | `gcloud storage buckets add-iam-policy-binding gs://course-reports --member=user:bob@example.com --role=roles/storage.objectViewer` | `bob` can list and read the objects (files) in this bucket. |
| Bucket `course-homework` | `gcloud storage buckets add-iam-policy-binding gs://course-homework --member=group:students@example.com --role=roles/storage.objectCreator` | The identities in group `students` can add objects to the bucket. They cannot read, replace or delete those already there. |
| Secret `db-password` | `gcloud secrets add-iam-policy-binding db-password --member=serviceAccount:webapp@course-lab.iam.gserviceaccount.com --role=roles/secretmanager.secretAccessor` | `webapp` can read this password, kept in a dedicated service, and no other one. |
| Virtual machines of project `course-lab` | `gcloud projects add-iam-policy-binding course-lab --member=group:tutors@example.com --role=roles/compute.instanceAdmin.v1` | The identities in group `tutors` can create, start, stop and delete all the virtual machines of the project, including future ones. |
| Logs of all projects in a folder | `gcloud resource-manager folders add-iam-policy-binding 123456789012 --member=group:auditors@example.com --role=roles/logging.viewer` | The identities in group `auditors` can read the logs of all the projects in the folder, except the most sensitive ones, which need another role. The role is granted once and inherited. |

#### Examples of least-privilege violations

| Resource | Example | Explanation |
| --- | --- | --- |
| Bucket `course-homework` | `gcloud storage buckets add-iam-policy-binding gs://course-homework --member=group:students@example.com --role=roles/storage.objectAdmin` | **Need:** students submit their homework.<br>**Excess:** their identities can also read, replace and delete the homework of the others.<br>**Risk:** a student copies the work of another one, or deletes it.<br>**Better:** `--role=roles/storage.objectCreator` |
| All secrets of project `course-lab` | `gcloud projects add-iam-policy-binding course-lab --member=serviceAccount:webapp@course-lab.iam.gserviceaccount.com --role=roles/secretmanager.secretAccessor` | **Need:** the web application reads the password of its database.<br>**Excess:** the role is in the ACL of the project, so `webapp` can read all its secrets, including future ones.<br>**Risk:** an attacker who controls the application obtains the passwords of all the other services.<br>**Better:** grant the same role only on the secret: `gcloud secrets add-iam-policy-binding db-password ...` |
| All service accounts of project `course-lab` | `gcloud projects add-iam-policy-binding course-lab --member=group:tutors@example.com --role=roles/iam.serviceAccountUser` | **Need:** tutors, who can already create virtual machines, start machines that use service account `lab-vm`.<br>**Excess:** their identities can give a machine **any service account** of the project, including more powerful ones.<br>**Risk:** an attacker with the credentials of a tutor starts a machine with a powerful service account and acts with its rights. It is the same problem as `iam:PassRole` in AWS.<br>**Better:** grant the role only on that account: `gcloud iam service-accounts add-iam-policy-binding lab-vm@course-lab.iam.gserviceaccount.com ...` |

Sources (Google Cloud documentation): [storage roles](https://cloud.google.com/storage/docs/access-control/iam-roles), [access to secrets](https://cloud.google.com/secret-manager/docs/manage-access-to-secrets), [virtual machine roles](https://cloud.google.com/compute/docs/access/iam), [logging roles](https://cloud.google.com/logging/docs/access-control), [service account roles](https://cloud.google.com/iam/docs/service-account-permissions), [hierarchy](https://cloud.google.com/iam/docs/resource-hierarchy-access-control), [storage permissions](https://cloud.google.com/storage/docs/access-control/iam-permissions), [uploading objects](https://cloud.google.com/storage/docs/uploading-objects), [delay of changes](https://cloud.google.com/iam/docs/access-change-propagation), [deny policies](https://cloud.google.com/iam/docs/deny-overview).
