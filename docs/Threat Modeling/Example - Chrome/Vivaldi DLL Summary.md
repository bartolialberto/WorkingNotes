# Vivaldi Loaded-DLL risk summary

Snapshot: run 001, 2026-12-21 13:30, 21 `vivaldi.exe` processes (Vivaldi 8.3.4191.64), Windows 11 (build 26300).

Write access was read from the **actual ACLs on this machine** (`Get-Acl`). They match the
default Windows permissions, except that the Vivaldi folder is a **per-user install**
(`%LOCALAPPDATA%`). A machine-wide install would be in `C:\Program Files` and not writable by users.

## 1. Overview

| Metric | Value |
|---|---:|
| Distinct DLLs/modules loaded (all processes) | **204** |
| Validly signed (Authenticode) | **204 (100 %)** |
| Distinct directories | **7** |
| Directories writable only by privileged accounts (SYSTEM / TrustedInstaller / Administrators) | **5** (199 DLLs) |
| Directories writable by the logged-in user | **2** (5 DLLs) |

## 2. By origin

| Origin | DLLs | Directories | Signed by | User can write? |
|---|---:|---:|---|---|
| Windows OS (System32, WinSxS, Speech) | 178 | 4 | Microsoft Windows | No |
| Graphics driver: Intel (DriverStore) | 21 | 1 | Microsoft Windows Hardware Compatibility Publisher (WHQL) | No |
| Vivaldi-specific (install folder) | 5 | 2 | Vivaldi Technologies AS (4), Microsoft Corporation (1) | **Yes** |
| **Total** | **204** | **7** | all valid | |

The 5 Vivaldi-folder modules are `vivaldi.exe`, `vivaldi.dll`, `vivaldi_elf.dll` and
two Microsoft shader compilers shipped with the browser: `D3DCompiler_47.dll`
(Microsoft-signed) and `dxcompiler.dll` (built by Microsoft, re-signed by Vivaldi).

## 3. By directory and write access

| Directory | DLLs | Owner | Who can write (from the ACL) | Category |
|---|---:|---|---|---|
| `C:\Windows\System32` | 175 | TrustedInstaller | TrustedInstaller, SYSTEM, Administrators | Privileged only |
| `C:\Windows\System32\DriverStore\FileRepository\iigd_dch.inf_amd64_…` | 21 | SYSTEM | SYSTEM | Privileged only |
| `C:\Windows\System32\Speech\Common` | 1 | TrustedInstaller | TrustedInstaller | Privileged only |
| `C:\Windows\WinSxS\…common-controls_…6.0.26100.10248…` | 1 | TrustedInstaller | TrustedInstaller | Privileged only |
| `C:\Windows\WinSxS\…gdiplus_…1.1.26100.10248…` | 1 | TrustedInstaller | TrustedInstaller | Privileged only |
| `%LOCALAPPDATA%\Vivaldi\Application` | 1 | user | **user**, SYSTEM, Administrators | **User-writable** |
| `%LOCALAPPDATA%\Vivaldi\Application\8.3.4191.64` | 4 | user | **user**, SYSTEM, Administrators | **User-writable** |

In both Vivaldi folders, the DLL files themselves are also writable by the user, not only the folders.
In `System32`, Administrators may create new files in the folder but cannot modify the existing system DLLs.

## 4. By process type

| Process type | Processes | Distinct DLLs | Vivaldi (user-writable) | Intel driver | Windows |
|---|---:|---:|---:|---:|---:|
| browser | 1 | 137 | 3 | 0 | 134 |
| renderer | 14 | 34 | 3 | 0 | 31 |
| gpu-process | 1 | 95 | 5 | 20 | 70 |
| utility: network | 1 | 48 | 3 | 0 | 45 |
| utility: storage | 1 | 27 | 3 | 0 | 24 |
| utility: audio | 1 | 45 | 3 | 0 | 42 |
| utility: video_capture | 1 | 101 | 3 | 13 | 85 |
| crashpad-handler | 1 | 21 | 2 | 0 | 19 |

## 5. Risk reading (for the threat model)

| Finding | STRIDE | Risk | Comment |
|---|---|---|---|
| Vivaldi binaries in a user-writable folder | Tampering, Elevation (persistence) | **Medium** | Any process running as the user (malware, a malicious installer) can replace or plant DLLs in the folder and is loaded into every browser process, including the browser process that holds the passwords. It gives no rise above the user's own privilege, but gives persistence and access to all browser data. `vivaldi_elf.dll` blocks known-bad injected modules, but it can't protect against changes to its own folder. |
| DLL search order / sideloading | Tampering | Low–medium | The application folder is searched first. Writing a DLL with a system DLL's name into it would be loaded instead of the one in System32 (only for DLLs not covered by KnownDLLs). |
| Third-party driver code in GPU and video capture processes | Elevation | Medium | 21 Intel DLLs (shader compiler, media codecs) parse attacker-influenced data (WebGL, video). They are Microsoft-WHQL-signed and sandboxed, but are a classic escape vector toward the kernel driver. |
| System DLLs (199) | – | Low | Writable only by privileged accounts. Tampering requires prior administrator/SYSTEM compromise. |
| Signatures | Spoofing | Low | 100 % valid signatures **at snapshot time**. Signatures are not enforced at load time unless code-integrity policies (e.g. WDAC, or `ProcessSignaturePolicy`) are active. |
| Renderer attack surface | – | Reduced | 34 DLLs, no networking, shell or credential APIs, so a renderer exploit needs a sandbox escape. |
