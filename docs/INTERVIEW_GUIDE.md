# Interview guide

## Two-minute introduction

“SILICA helps someone answer a hardware question about a Linux laptop without knowing the commands or how to interpret firmware tables. It also supports a browser demo with three fictional laptops, so I can show the workflow from Windows.

Consider a RAM upgrade. Linux reports the amount of memory it can use and how much is currently available. Neither number tells us whether the laptop has an empty socket. SILICA can ask a model to choose separate tools for memory counters, the firmware topology and the motherboard. Each function has a strict empty input object. The model selects tools. Local Python code validates each request and each result, calculates the hardware facts and writes the answer. The application ignores any prose returned by the model.

A policy layer validates every request, limits the number of calls and checks the result schema. The Linux provider runs fixed utilities without a shell or elevated permissions. The demo provider returns equivalent typed sample records. Both paths feed the same calculations and trace.

When evidence is incomplete, the answer says which part is unknown. Even a reported maximum does not prove that a particular module will work. The trace shows who selected each tool, its data source, whether it came from cache, and what data supported the answer.

Gemini and a local Ollama server are optional. The keyless demo uses labelled deterministic rules. The automated tests exercise both provider protocols with mocked HTTP, and a separate smoke check used real system sources on a cloud Linux VM. Physical laptop verification and a live model session are separate follow-up checks.”

## Walk the code once

1. In `app.py`, find the per-session `Workspace`. A message from the browser is checked against actions Python supports.
2. In `chat.py`, follow `ask`. It checks the question, finds common intents and gathers context. For *“Can I upgrade it?”*, the previous topic helps resolve *it*.
3. In `llm.py`, find `FunctionDeclaration`. Think of this as a menu of named functions, each with a description and a contract. Gemini can return a `functionCall` with `{"name":"get_memory_topology","args":{}}`. SILICA maps `args` to the registry’s `arguments` field. The model does not have a shell.
4. In `audit.py`, follow `invoke` into `policy.validate` and the provider. Each action has a budget and a duplicate check. A fresh cache hit avoids another hardware read.
5. In `execution.py`, inspect the fixed executable lookup, process options, deadline and byte cap. In `parsers.py`, look for the array-handle comparison. It prevents counting a cache or an unrelated device as system RAM.
6. In `analysis.py`, compare installed, usable and available memory. The sample Atlas has 16 GiB installed and a 64 GiB firmware maximum. The 48 GiB difference is theoretical. It does not tell us the maximum module size that fits one socket.
7. Open **Inspect evidence**. The answer comes from typed results. The model receives statuses for a follow-up round and cannot rewrite the numbers.

## Likely questions

**Who decides what to inspect and who writes the answer?**

With a model enabled, Gemini or Ollama proposes tool calls. Python decides which are allowed. The trace identifies model selections and any extra reads chosen by local rules. The same `analysis.py` code writes every hardware answer from typed evidence in both native and demo modes. When a model says “128 GiB” in free text but firmware provides no maximum, SILICA reports that the maximum is unknown.

**How do you know this uses actual function calling?**

The Google Gen AI SDK receives function declarations and returns structured function calls. The app disables automatic execution, validates the response and supplies function responses on a second round when needed. `test_gemini_sdk` intercepts HTTP beneath the installed SDK. It checks the serialized function declarations, order, optional call IDs, preserved model parts and status-only responses. This verifies the client contract. Live inference requires a successful real API request. **Settings & Privacy → Test Gemini connection** uses a fixed question and requires exactly one valid capabilities call. It consumes quota and performs no hardware read. A passing check establishes that this model can return that call. Verify real chat selection separately. Show **Selected by Gemini** only if it appears in the trace. The keyless demo uses deterministic routing.

**Why not pass a model-generated command to subprocess with shell disabled?**

`shell=False` prevents a shell from expanding pipes, substitutions and redirections. An executable can still interpret unsafe flags or paths. A fixed argument tuple and zero-argument model schema remove that input channel too.

**Why use an LLM if local rules answer typical questions?**

The model can interpret varied language and coordinate multiple reads. Rules support common cases during outages, complete known evidence requirements and provide a baseline. The model has no authority over calculated values. This sacrifices unconstrained free-form answers.

**What happens if the model returns an invented tool, repeats itself or fails?**

The registry rejects unknown names and extra fields. A valid repeat reuses evidence, gets its own audit entry and still counts against the budget. Five attempts and two model rounds bound the work. Provider errors produce safe feedback and a deterministic route when possible. The interface says when a limit leaves a question incomplete.

**How does the app handle root access?**

It refuses to operate as root and never calls sudo. Some kernels restrict DMI tables. An ordinary user can still see memory counters. A denied firmware read cannot establish socket count. An administrator can separately verify the two relevant DMI types under local policy.

**What about a false claim that an SSD is NVMe?**

The parser uses the transport column. A name or non-rotational flag alone is insufficient. A USB bridge can hide the underlying transport, and a VM may present a synthetic disk.

**Where is conversation history stored?**

In the current Streamlit session. Twelve chat turns and 100 audit events are retained. The planner sees the filtered current question and only the recent tool-name context. Clearing the chat or changing the profile creates a fresh inspector.

**Could a malicious device name inject instructions?**

Only selected fields reach typed records. The UI escapes dynamic strings. Hardware strings are never copied into the system prompt or sent to the planner. Firmware is still fallible, so compatibility claims remain conditional.

**What leaves the machine?**

With a local server using deterministic mode, no model request is needed. A remote demo sends the question to its host. Gemini additionally receives filtered question text, function definitions, recent tool names and statuses. Pattern redaction can miss personal information. Use local-only operation for sensitive questions.

**What would you improve with another week?**

Test more vendor DMI tables, hybrid processors and laptops with two batteries. Evaluate model tool selection on a labelled question set, measuring valid call rate and missing evidence. Compare with the deterministic baseline before changing routing.

## Be precise about your contribution

The repository includes AI-assisted implementation and automated checks. Describe the decisions you understand, what the recorded tests actually exercised and any verification you personally perform. Do not present the sample profile, mocked provider tests or VM smoke check as physical laptop testing.
