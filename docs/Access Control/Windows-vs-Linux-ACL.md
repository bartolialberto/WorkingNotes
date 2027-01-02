# Security policy requirements that Windows can express and Linux cannot

This document describes 5 realistic security policy requirements on files that can be satisfied with the ACLs of Windows, but not with those of Linux.

The terms are those of [ACL Framework](ACL%20Framework.md), sections "Linux" and "Windows". The examples are simplified: they illustrate the idea, not all the details.

The main reason is that Windows has **more granular access rights**: operations that in Linux depend on the same access right, or on being the owner, correspond to separate access rights in Windows. A second reason is that Windows can **limit the power of the owner**, while Linux cannot.

The possibility of specifying *who* has the access rights is instead more or less equivalent, if the additional entries of Linux are used: both systems can mention any identity and any group.

Key examples are summarized in the table below. In Linux, certain abilities belong to the owner or to `root` and **cannot be assigned**. In Windows, those abilities can be given or denied to **any identity**.


| Ability required                      | In Linux                      | In Windows       |
| ------------------------------------- | ----------------------------- | ---------------- |
| Append to a file without modifying it | Included in `w`               | A separate right |
| Create files in a folder              | Included in `w` on the folder | A separate right |
| Delete files from a folder            | Included in `w` on the folder | A separate right |
| Change the ACL                        | Only the owner and `root`     | A separate right |

Another key point is that ACL in Windows may refer to a special group `Owner Rights` that represents whoever is the owner of the resource at that moment:

- if the ACL **does not** mention `Owner Rights`, the owner can read and change the ACL, even if no entry says so;
- if the ACL **mentions** `Owner Rights`, this automatic right disappears: the owner has only the rights given by the entries of the ACL. 

Linux has nothing similar.

## The two systems side by side

The first diagram compares [**who** can do what on the same file](figures/compare-who.svg), with the same identities and groups, except for the administrator (the identity `root` in Linux, a member of the group `Administrators` in Windows): a yellow ring marks the identities that obtain a different result. The second compares [**what** each operation requires](figures/compare-what.svg). The other symbols are explained in [How to read the diagrams](ACL%20Summary%20Tables.md).

## Overview

| Requirement                                     | Kind of file or folder | Why it is not possible in Linux                                                               |
| ----------------------------------------------- | ---------------------- | --------------------------------------------------------------------------------------------- |
| 1. Adding without modifying, with an exception  | Log                    | The attribute "only append" is valid for everybody (the exception cannot be specified)        |
| 2. Creating without deleting, with an exception | Archive                | The same attribute, on the folder, is valid for everybody (the exception cannot be specified) |
| 3. Several managers of the access rights        | Project document       | Only the owner can change the ACL, and there is only one owner                                |
| 4. The author cannot exclude the auditor        | Accounting folder      | The author is the owner, and the owner can change the permissions                             |
| 5. Deleting without any other power             | Archive                | Whoever can delete can also create and rename                                                 |

## The five requirements

The commands for Windows use `icacls`. They show only the entries that matter; no other entry must give further rights to the same identities.

### 1. Adding without modifying, with an exception

> Technicians can add lines to the maintenance log, but cannot modify or delete the existing ones. The head of the laboratory, who is not an administrator, can correct them.

- **Example**: Bob, a technician, forgot a check. He would like to modify a line written last week, so that nobody notices.
- **In Windows**: "append data" (`AD`) and "write data" (`WD`) are two different rights. Technicians receive only the first, the head receives both:
    - `icacls log.txt /grant "Technicians:(RD,RA,AD,S)"`
    - `icacls log.txt /grant "Head:(M)"`
- **In Linux**: The file could be configured with the `a` attribute, meaning that writes can only be executed in append mode. However, only `root` can normally set or remove the attribute `a`: being the owner of the file is not enough. Thus, if the file has this attribute then the head cannot correct existing entries. If the file does not have the `a` attribute, then technicians can write at arbitrary positions, not only at the end.

### 2. Creating without deleting, with an exception

> Assistants can put files in the archive, but cannot delete any, not even their own. The head of the office, who is not an administrator, can delete them.

- **Example**: Dave, an assistant, archived a wrong report. He would like to delete it before the head sees it.
- **In Windows**: creating and deleting are different rights. "Write" (`W`) does not include deleting, "Modify" (`M`) does. The entry for `Owner Rights` prevents assistants from giving themselves further rights on their own files:
    - `icacls C:\Archive /grant "Assistants:(OI)(CI)(RX,W)"`
    - `icacls C:\Archive /grant "OWNER RIGHTS:(OI)(CI)(RX,W)"`
    - `icacls C:\Archive /grant "Head:(OI)(CI)(M)"`
- **In Linux**: creating and deleting both require `w` (and `x`) on the folder. If the folder has the *sticky bit*, assistants can delete their own files. If the folder does not have the *sticky bit*, assistants can delete any file in the folder, irrespective of its owner.

### 3. Several managers of the access rights

> Carol and Dave, who are not administrators, can both decide who accesses the project document.

- **Example**: Carol is on holiday, and a new colleague needs the document. Dave must be able to give access.
- **In Windows**: changing the ACL is a right like the others (`WDAC`), and can be given to several identities:
    - `icacls plan.txt /grant "Carol:(RC,WDAC)" "Dave:(RC,WDAC)"`
- **In Linux**: only the owner can change the permissions and the ACL, and a file has only one owner. A group cannot receive this right. 

### 4. The author cannot exclude the auditor

> The internal auditor, who is not an administrator, must be able to read all the files in the accounting folder, whoever creates them. Employees cannot prevent it.

- **Example**: Alice creates `invoices.xlsx` in the accounting folder and removes the access of the auditor, by mistake or because she does not want the file to be checked.
- **In Windows**: the files inherit from the folder an entry that allows the auditor to read. The employees receive "Modify", which does not include changing the ACL. The entry for `Owner Rights` removes this right from the author too:
    - `icacls C:\Accounting /grant "Auditor:(OI)(CI)(R)"`
    - `icacls C:\Accounting /grant "Employees:(OI)(CI)(M)"`
    - `icacls C:\Accounting /grant "OWNER RIGHTS:(OI)(CI)(M)"`
- **In Linux**: the files can inherit from the folder an ACL entry that allows the auditor to read. However, Alice is the owner of the file that she creates, and can change its ACL. If she executes `chmod u=rw,go= invoices.xlsx`, then the auditor cannot read the file.

### 5. Deleting without any other power

> Carol, who is responsible for cleaning the archive, can delete old files, but cannot read them, modify them, or put others in their place.

- **Example**: an attacker obtains the credentials of Carol, and would like to replace an authentic report with a false one that has the same name.
- **In Windows**: "delete subfolders and files" (`DC`) is a right on the folder, separate from the right to create files. Carol receives it together with the right to see the names of the files (`RD`), and has no right on the files themselves:
    - `icacls C:\Archive /grant "Carol:(RD,RA,DC,S)"`
- **In Linux**: deleting requires `w` on the folder, which also allows creating and renaming. Carol cannot read the reports, but can delete one and create another with the same name, or exchange the names of two reports. No attribute separates the two operations.

This requirement is the opposite of the second one: there, creating without deleting; here, deleting without creating. In Linux, no ACL can separate the two powers. If the folder has the attribute `a` (which can only be set by `root` ), files can be created but nobody can delete them. No attribute provides the opposite, that is, deleting without creating.

## Not only files

In Windows, not only files and folders have an ACL. For example, each **process** has one, and "terminate" is a separate right: Bob can allow Carol to terminate one of his programs, without any other power on it. In Linux, processes have no ACL: only their owner and `root` can terminate them.

In practice this possibility is used rarely. The ACL of a process exists only as long as the process, and there is no command similar to `icacls`: normally the program that creates the process must define it.

## Cautions

- **An ACL can be defined at creation.** A program that creates a file can specify its ACL, instead of accepting that inherited from the folder. Moreover, a file moved from another folder of the same disk can keep its old ACL. In requirements 2 and 4, the inherited entries protect from normal use and from most mistakes, but not from a program written on purpose.
- **Administrators are not limited** by these ACLs: they can become owners of any file.
- **More expressive does not mean more secure.** Many separate rights, inheritance and special groups are also the reasons why it is difficult to know who can do what: see [Windows ACL complexity](Windows-ACL-complexity.md).

## Sources

### Windows

- [Rights on files and folders](https://learn.microsoft.com/en-us/windows/win32/fileio/file-access-rights-constants)
- [ACL of files and inheritance](https://learn.microsoft.com/en-us/windows/win32/fileio/file-security-and-access-rights)
- [Owner Rights and the other special groups](https://learn.microsoft.com/en-us/windows-server/identity/ad-ds/manage/understand-special-identities-groups)
- [Deleting a file](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-deletefilew)
- [Permissions of files that are copied or moved](https://learn.microsoft.com/en-us/troubleshoot/windows-client/windows-security/permissions-on-copying-moving-files)
- [Command icacls](https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/icacls)
- [Rights on processes](https://learn.microsoft.com/en-us/windows/win32/procthread/process-security-and-access-rights)

### Linux

- [Permissions and sticky bit](https://man7.org/linux/man-pages/man7/inode.7.html)
- [ACL](https://man7.org/linux/man-pages/man5/acl.5.html)
- [Changing the permissions](https://man7.org/linux/man-pages/man2/chmod.2.html)
- [Changing the owner](https://man7.org/linux/man-pages/man2/chown.2.html)
- [Deleting a file](https://man7.org/linux/man-pages/man2/unlink.2.html)
- [Command chattr](https://man7.org/linux/man-pages/man1/chattr.1.html)
- [Attributes of files and folders](https://man7.org/linux/man-pages/man2/FS_IOC_GETFLAGS.2const.html)
- [Privileges (capabilities)](https://man7.org/linux/man-pages/man7/capabilities.7.html)
