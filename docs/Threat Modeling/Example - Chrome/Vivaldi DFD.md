# Vivaldi (Chromium) processes

## Process Architecture

![Processes](Pasted%20image%2020261221153158.png)
Multiple processes, each with its own address space.

## DFD

```mermaid
flowchart TB
    web["Web servers"]:::actor
    crashsrv["Crash report server"]:::actor

    subgraph sandbox["Trust boundary: sandbox (restricted token, low integrity)"]
        direction LR
        net(("Network<br/>service")):::process
        rend(("Renderer<br/>×14")):::process
        gpu(("GPU<br/>process")):::process
        stor(("Storage<br/>service")):::process
        media(("Media<br/>services")):::process
    end

    subgraph usr["Trust boundary: user session (full user rights)"]
        direction LR
        browser(("Browser<br/>process")):::process
        crash(("Crashpad<br/>handler")):::process
        profile@{ shape: text, label: "━━━━━━━━━━━━━━━━<br/>Profile on disk<br/>━━━━━━━━━━━━━━━━" }
        dumps@{ shape: text, label: "━━━━━━━━━━━━<br/>Crash dumps<br/>━━━━━━━━━━━━" }
    end

    user["User"]:::actor

    web <-->|"HTTPS"| net
    net -->|"response body"| rend
    rend -->|"draw commands"| gpu

    rend <-->|"IPC"| browser
    gpu <-->|"IPC"| browser
    net <-->|"IPC"| browser
    stor <-->|"IPC"| browser
    media <-->|"IPC"| browser

    stor <-->|"site data"| profile
    browser <-->|"cookies, passwords"| profile

    user <-->|"input / display"| browser

    browser -->|"crash signal"| crash
    crash -->|"minidump"| dumps
    dumps -->|"upload (HTTPS)"| crashsrv

    classDef actor fill:#ffffff,stroke:#333333,stroke-width:1.5px,color:#000000
    classDef process fill:#ffffff,stroke:#333333,stroke-width:1.5px,color:#000000
    style profile fill:none,stroke:none,color:#000000
    style dumps fill:none,stroke:none,color:#000000
    style sandbox fill:none,stroke:#E24B4A,stroke-width:2px,stroke-dasharray:8 5,color:#E24B4A
    style usr fill:none,stroke:#E24B4A,stroke-width:2px,stroke-dasharray:8 5,color:#E24B4A
```


- **Network → renderer:** the browser process sets up the request, but the response
  body streams directly from the network service to the renderer through a Mojo data pipe.
- **Renderer → GPU:** renderers do not touch the graphics driver; they send command
  buffers to the GPU process (a frequent sandbox-escape target).
- **Storage → profile:** the storage service writes site data (IndexedDB, Cache
  Storage, localStorage) directly to the profile folder.
- **Crashpad:** every process is monitored by the crashpad handler; the minidumps it
  writes can contain memory contents (possible information disclosure) and are uploaded
  if crash reporting is enabled.
- Simplified: the crash signal comes from every process, not only the browser process.


## DFD Zoom (Renderer)

Level-2 DFD zooms into the single "Renderer ×14" process of the level-1 diagram. One renderer instance is shown; all 14 are identical.

**Two processes in one OS process.** Blink and V8 share the renderer's address space
  and privileges. They are drawn apart only because V8 is enclosed by an extra
  **in-process** isolation mechanism, the V8 sandbox, which confines JavaScript-controlled
  memory (the JS heap) to a reserved region.

Grey dashed elements belong to level 1 and are shown only as context.

```mermaid
flowchart TB
    net(("Network<br/>service")):::context

    subgraph rproc["Trust boundary: renderer OS process (OS sandbox)"]
        direction TB
        blink(("Blink<br/>HTML, CSS, DOM")):::process

        subgraph v8sb["Trust boundary: V8 sandbox (in-process)"]
            direction TB
            v8(("V8<br/>JavaScript, Wasm")):::process
            heap@{ shape: text, label: "━━━━━━━━━━━━━━<br/>JS heap<br/>━━━━━━━━━━━━━━" }
        end
    end

    browser(("Browser<br/>process")):::context
    gpu(("GPU<br/>process")):::context

    net -->|"page resources: HTML, CSS, JS, images"| blink
    blink -->|"scripts to run"| v8
    v8 <-->|"DOM API calls (bindings)"| blink
    v8 <-->|"JS objects"| heap
    blink <-->|"IPC"| browser
    blink -->|"draw commands"| gpu

    classDef process fill:#ffffff,stroke:#333333,stroke-width:1.5px,color:#000000
    classDef context fill:#ffffff,stroke:#999999,stroke-width:1px,stroke-dasharray:4 3,color:#666666
    style heap fill:none,stroke:none,color:#000000
    style rproc fill:none,stroke:#E24B4A,stroke-width:2px,stroke-dasharray:8 5,color:#E24B4A
    style v8sb fill:none,stroke:#E24B4A,stroke-width:2px,stroke-dasharray:8 5,color:#E24B4A
```

### What this level adds

- **A new trust boundary, so new threats.** Untrusted page code runs inside V8. The flows
  that cross the V8 sandbox (scripts in, DOM API calls) are where a V8 bug is turned into
  control of the whole renderer (Elevation of Privilege, Tampering with renderer memory).
- **An attack chain made visible:** web page → V8 bug → V8 sandbox escape → renderer
  compromised → OS sandbox escape (via IPC to the browser process or draw commands to
  the GPU process) → user account compromised. Level 1 shows only the last two steps.
