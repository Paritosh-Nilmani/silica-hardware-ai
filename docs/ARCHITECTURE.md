# Architecture

[Diagrams](../README.md#how-a-question-becomes-an-answer) · [Security](SECURITY.md)

## One session, one provider

`app.py` mounts a Streamlit v2 component with local CSS, JavaScript, fonts and a vector illustration. The browser receives a serialized view model. It can request an action, but the Python `Workspace` decides which pages, profiles and engines exist. The browser never receives a key or a command specification. JavaScript escapes dynamic text before rendering it.

Each session owns one `Conversation`, its provider and an `Inspector`. The initial snapshot reads CPU, memory counters, storage, OS and memory topology. Other views ask for their own named tools. Switching provider or sample discards the complete conversation, cached results and audit history. New chat also starts a fresh snapshot. No user data is kept in a process-wide Streamlit cache.

## A tool request

1. `Conversation.ask` checks length and common unsafe intent. It retains the most recent three sets of tool names for context. No model is needed for a standard page refresh.
2. `llm.select` limits the advertised functions to sources the selected provider can detect. A source may still fail at read time. The question passes through the redactor and stays separate from system instructions.
3. Gemini receives one `FunctionDeclaration` per offered tool, with a name and description. As allowed by [Google’s Gemini API contract](https://github.com/googleapis/googleapis/blob/master/google/ai/generativelanguage/v1beta/content.proto) and the installed SDK, zero-argument functions omit both optional parameter schemas. SILICA disables automatic execution. Chat uses `AUTO`. An omitted `args` maps to `{}`. Ollama receives the closed JSON schema through its loopback API.
4. `Request.invoke` checks the attempt budget, validates the closed input schema, verifies the offered set and reuses evidence for a valid repeat within the same request. Repeats consume attempts. For a new read, it dispatches a registered identifier to the session's provider. The validator checks the evidence type against the tool's declared result class.
5. If the first batch covers all known dependencies, selection ends. Otherwise, within budget, Gemini can receive the original model parts including thought signatures, plus a status-only function response for each call in order with any supplied ID. The model can request missing evidence in this second round.
6. Local rules supply any remaining common-question dependencies within the same budget. This also explains a missing utility when that tool could not be offered to the model. The trace records who selected each tool. A model error, rate limit or invalid choice is visible to the user.
7. `analysis.py` constructs factual text, with no model editing step. The turn retains its own events. Later refreshes cannot rewrite the evidence behind an older answer.

## Registry and caching

Every function takes `{}`. A fixed schema leaves no flag, path or command parameter to sanitize. Each response includes a source, status, optional typed payload and a safe note.

| Function | Native source | Lifetime |
| --- | --- | --- |
| `get_cpu_info` | lscpu JSON, then /proc/cpuinfo | 300 s |
| `get_memory_summary` | /proc/meminfo | 10 s |
| `get_memory_topology` | dmidecode types 16 and 17 | 300 s |
| `get_storage_devices` | lsblk JSON, whole disks | 60 s |
| `get_gpu_info` | lspci machine-readable output | 300 s |
| `get_motherboard_info` | DMI board vendor and name | 300 s |
| `get_os_info` | os-release, kernel, virtualization signals | 300 s |
| `get_battery_info` | BAT0 or BAT1 power supply attributes | 15 s |
| `get_system_capabilities` | Fixed source presence checks | 300 s |

Lookups use monotonic time and cache explicit failures too. Refresh bypasses the cache for the current analysis view. A report contains the most recent observation of each inspected source, even if its next lookup would refresh it. Timestamps are UTC. Trace totals sum measured request events, excluding model latency, rendering and network transit. A cached event measures lookup time.

## Interpretation rules

- Linux `MemTotal` describes usable memory. `MemAvailable` estimates headroom for applications. Missing availability stays unknown. The kernel's kB counters use 1,024 bytes.
- Installed capacity requires a complete set of named type-17 records belonging to a single type-16 system memory array. The parser uses the memory array handle and ignores other arrays and cache records. Firmware MB and GB values use binary units. A missing form factor cannot prove a socket or solder joint.
- Capacity difference is reported only for consistent totals. An empty socket and a stated maximum still leave module density, memory generation, board revision and firmware compatibility open.
- Storage sizes are decimal GB. Transport comes from `TRAN`, media classification from rotation and transport. Unknown transport remains unknown even if a device name looks familiar.
- Battery health is full divided by design capacity times 100, using matched energy or charge units. Charge percentage is a separate observation.
- Guest detection checks WSL markers, container markers, cgroups, systemd detection and CPU flags. Positive detection suppresses physical upgrade advice. Absence of indicators cannot prove bare metal.

## Extending the system

Add a closed output model, register its description, sources and TTL, and implement both providers. Add the native source to the internal table only after reviewing its permissions and output. Then implement the parser, presentation, fallback route and representative failure tests. Keep model selection independent of command execution.
