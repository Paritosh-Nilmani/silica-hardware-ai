# Security and privacy

## Scope

Protect the inspected machine, operator credentials and other sessions from untrusted questions, model responses and device metadata. The OS, system binaries, application package and server administrator are trusted. A compromised kernel or tampered system utility is outside this boundary. The local server is for a single trusted operator.

| Threat | Control | Remaining risk |
| --- | --- | --- |
| Prompt injection | Separate instructions, early intent filter, strict registry, status-only feedback | A model can still select an irrelevant approved tool |
| Shell or argument injection | Empty Pydantic input, fixed tuples, absolute binary paths, `shell=False` | New tools need review for dangerous options or plugins |
| Privilege escalation | Root guard, no sudo, no interactive stdin or password flow | Some firmware reads fail |
| Hardware output as instructions | Selected fields only, typed ranges, escaped text, no raw output sent to the model | Firmware can report plausible but wrong values |
| Resource exhaustion | Size caps, subprocess deadline, limited history, model rounds and request rates | In-process limits do not provide distributed abuse protection |
| Data leakage | Per-session state, no database, excluded identifiers, bounded redaction, sample-only public mode | Users can type identifiers or share a report themselves |

## Execution boundary

Only `silica/execution.py` launches processes. The registry maps tool IDs to sources. The execution layer independently resolves fixed source keys. For example, the storage command requests only TYPE, SIZE, ROTA, TRAN and MODEL from lsblk. No serial, filesystem label, mount point or UUID column is requested. Executables resolve under fixed /usr/bin, /bin, /usr/sbin or /sbin paths. The child has a constant locale and PATH, root directory as its working directory, closed descriptors and disconnected stdin.

The reader drains a merged output pipe with a monotonic two-second deadline and a 256 KiB cap. The deadline includes waiting for exit after the output pipe closes. On failure SILICA closes the pipe, kills a running child and allows up to 500 ms for cleanup. If the kernel delays termination, a daemon thread waits for the child so the session can return the original failure. Raw error text is discarded. Approved files have the same byte cap and use synchronous reads. A stuck kernel file read has no independent deadline. Paths are fixed, including enumerated battery attributes. SILICA never scans arbitrary directories.

The front-door string filter is a convenience for clear rejections. Its vocabulary is incomplete and may reject benign punctuation. Even if it misses a request, there is no model-to-shell interface. A denied call stores a fixed reason without logging the supplied command. Read permission failure and policy denial are separate events.

## Firmware and administrator approval

Never start Streamlit with sudo. Native mode uses an ordinary account. It reads available kernel counters and board information independently of dmidecode, then attempts only `dmidecode --type 16,17` without elevation. A missing tool or inaccessible SMBIOS table leaves physical slot data unconfirmed.

For a manual verification on a trusted laptop, an administrator can separately run `/usr/sbin/dmidecode --type 16,17` after verifying the installed path and utility, review the output privately, and share only the relevant capacities, counts and form factors with the owner. The output can include serial numbers. Do not paste it into the assistant.

If an organization needs repeatable privileged collection, an administrator can provision an independently reviewed root-owned helper outside this app. It should accept no arguments, run exactly that fixed invocation in a clean environment and return only validated, redacted fields. Restrict callers to the approved local account. Never grant unrestricted dmidecode, shell access, raw memory capabilities or a wildcard sudo rule. This optional design adds a privileged trust boundary. SILICA does not install or invoke such a helper or edit sudoers.

## Privacy defaults

- Public deployment runs the three fixtures. Local inspection and loopback Ollama require server-side opt-in. Keep `SILICA_LOCAL` unset on hosted instances. A forged browser profile cannot enable a missing provider.
- Deterministic mode requires no model connection. Ollama uses only `127.0.0.1:11434` with environment proxies disabled. For offline use choose an installed local model and disable any cloud functionality in the separate Ollama service.
- A configured Gemini key selects the cloud planner by default. The interface discloses that the provider receives the filtered question, function schemas, recent tool names and retrieval statuses. No raw command output, structured hardware values, chat transcript or system identifiers are intentionally attached. Model protocol parts from the previous model response are returned to the same provider within the request.
- The optional Settings check sends one fixed question with one function declaration in `ANY` mode. It accepts exactly one validated `get_system_capabilities` call and never dispatches it. It uses no chat or snapshot data. Additional limits allow one check per session and three per process in a rolling minute. Shared public keys can still run out of quota.
- Chat and Settings use fixed diagnostic messages selected from structured codes, error reasons and exception types. They never render raw SDK errors, HTTP bodies, headers, URLs or rejected argument values.
- Redaction handles common identifier forms, addresses, labelled credentials, private paths and email patterns. Free-form personal details can escape pattern matching. Do not submit secrets. Review [Gemini terms](https://ai.google.dev/gemini-api/terms), particularly free service data use. Hosted Streamlit also processes the text you submit.
- The app stores no chat database or raw hardware logs. The session retains up to 12 turns and 100 audit events. The process shares only rate counters across users. Browser downloads contain model names and capacity information. Review them before sharing.
- There are at most 500 question characters, two model rounds and five tool attempts per request. The rolling limits are 24 workspace actions per session and 120 per process per minute. New sessions can evade the session limit. Keep a public demo keyless to avoid quota exposure. Gemini uses a 12-second SDK timeout and one attempt per round. Ollama has a 30-second HTTP timeout and a 128 KiB response cap.

## Review checks

Run `python -m pytest -q` and the browser checks in [TEST_REPORT.md](TEST_REPORT.md). Verify that an invalid function never reaches a provider, that profile changes drop history and that unavailable data stays visible. Keep the ignored Secrets file and any reports outside version control. Revoke any key accidentally shared and check provider activity before replacing it.
