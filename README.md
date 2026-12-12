# SILICA · Hardware Intelligence Assistant

**Understand your machine. Every answer backed by evidence.**

Paritosh Nilmani · Asama.ai · Problem 2, a local Linux hardware Q&A assistant

Ask **“Can I add more RAM?”** and SILICA distinguishes the RAM Linux can use from the modules firmware reports. It shows which tools supplied the answer, how long they took, and where the evidence stops. A missing firmware table leaves the upgrade limit unknown.

![SILICA showing the fictional Atlas 14 profile and the measured execution trace](docs/screenshots/overview.png)

[Deployment guide](docs/DEPLOYMENT.md) · [Four-minute demo](docs/DEMO_SCRIPT.md) · [Interview guide](docs/INTERVIEW_GUIDE.md) · [Test report](docs/TEST_REPORT.md)

## Try it

Use Python 3.11 or 3.12. Run commands in the repository root. No application account, API key or paid service is required. Clone the repository with

```sh
git clone https://github.com/Paritosh-Nilmani/silica-hardware-ai.git
cd silica-hardware-ai
```

**Windows PowerShell · sample laptops**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address=127.0.0.1
```

**Linux · real hardware visible to the local user**

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
SILICA_LOCAL=1 python -m streamlit run app.py --server.address=127.0.0.1
```

Open [localhost:8501](http://127.0.0.1:8501). Run as a regular user. Omitting `SILICA_LOCAL=1` launches the sample-only deployment. Keep the local version bound to loopback. Native mode reads the machine running Python. WSL, containers and VMs can obscure the physical machine. A website cannot inspect the visitor’s laptop.

Typical Linux dependencies are util-linux (`lscpu` and `lsblk`), pciutils (`lspci`) and optionally `dmidecode`. The app detects missing sources. It never requests a root password.

| Sample profile | Try asking | What to look for |
| --- | --- | --- |
| Atlas 14 | Can I add more RAM? | One reported empty socket, a theoretical capacity difference and a compatibility warning |
| Slate Air 13 | Is my memory upgradeable? | Firmware describes onboard memory |
| Fieldbook 15 | What about the GPU? | Missing PCI utility, denied firmware access and incomplete battery evidence |

Open **Inspect evidence** on any answered turn, expand **Structured result**, or use **Security Audit**. **Export report** downloads a JSON snapshot of inspected tools, observation times, errors and outstanding tools. The questions stay out of the file.

![RAM analysis and an expanded structured result in sample mode](docs/screenshots/upgrade.png)

## How a question becomes an answer

**The LLM selects tools. Local Python code validates the results, calculates hardware facts and writes the answer.** Gemini and Ollama can request several reads. SILICA discards any free-form answer the model returns. In the keyless demo, local rules also handle tool selection.

For example, a model can request `get_memory_topology`. On the Atlas 14 sample, `analysis.py` subtracts 16 GiB installed from a 64 GiB firmware maximum. It reports 48 GiB of theoretical headroom and explicitly leaves module compatibility unverified. If the same tool returns permission denied, SILICA has no capacity calculation to display.

```mermaid
flowchart LR
  UI[Streamlit workspace] --> C[Conversation]
  C --> M[Gemini or Ollama]
  C --> R[Local rules]
  M --> T[Typed tool registry]
  R --> T
  T --> P{Policy and budget}
  P -->|allowed| D[Sample provider]
  P -->|allowed| L[Linux provider]
  L --> X[Fixed reads] --> N[Parsers]
  D --> E[Validated evidence]
  N --> E
  P -->|denied| A[Audit]
  E --> A
  E --> G[Local calculations and prose]
  A --> UI
  G --> UI
```

```mermaid
sequenceDiagram
  actor User
  participant Chat
  participant Model
  participant Policy
  participant Provider
  User->>Chat: Can I add more RAM?
  Chat->>Model: Filtered question, recent tool names, offered schemas
  Model-->>Chat: Function calls with empty arguments
  loop At most five attempts per request
    Chat->>Policy: Validate name, arguments, availability and budget
    alt Allowed
      Policy->>Provider: Fetch on cache miss
      Provider-->>Policy: Typed result or explicit failure
      Policy-->>Chat: Evidence and audit event
    else Rejected
      Policy-->>Chat: Safe reason
    end
  end
  opt Second round if needed and budget remains
    Chat->>Model: Function responses containing statuses only
    Model-->>Chat: Related calls or finish
  end
  Chat-->>User: Evidence-based answer and trace
```

The SDK's automatic execution is disabled. The trace identifies each selection under **Selected by**. A model can request a subset of nine zero-argument tools. Local rules can supplement missing checks within the same budget of five attempts. A repeated valid call counts toward this limit and reuses the same evidence. SILICA skips a second model request when the first batch covers the question. If a later request fails, the trace preserves successful selections and the response explains the failure.

Try asking Atlas 14 *How much RAM is installed?* followed by *Can I add another 16 GB RAM module?* SILICA uses the reported free socket and calculates **16 GiB + 16 GiB = 32 GiB**. The proposed total is below the reported 64 GiB maximum. Module compatibility still needs confirmation in the service manual.

## Optional models

- **Gemini** — Set `GEMINI_API_KEY` and optionally `GEMINI_MODEL` as environment variables or in `.streamlit/secrets.toml`. A configured key selects Gemini by default. The suggested model ID is `gemini-3.1-flash-lite`. Confirm current free-tier eligibility for your project before enabling it. Gemini receives the filtered question, recent tool names, tool schemas and statuses. Do not enter identifying or confidential information.
- **Ollama** — On a private installation, install Ollama and pull a tool-capable local model with `ollama pull qwen3:4b`. Start the local service if necessary, enable `SILICA_LOCAL=1` and select Ollama in **Settings & Privacy**. Choose another installed model via `OLLAMA_MODEL`. Once downloaded, a local model can work offline.
- **Deterministic** — Available in every mode. Select it to avoid model calls. The application does not load `.env` files automatically.

With Gemini selected, open **Settings & Privacy → Test Gemini connection**. This sends one fixed question, uses quota and checks that the configured model returns one valid tool call. It sends no hardware data or chat history and runs no inspection. For a real question, check **Selected by** in the execution trace to distinguish Gemini selections from local rules. The [troubleshooting table](docs/DEPLOYMENT.md#troubleshooting) explains the results.

[Configuration and free deployment](docs/DEPLOYMENT.md) includes Streamlit Community Cloud steps. Deploy `app.py` from the reviewed branch, choose Python 3.12 and leave Secrets empty for the public demo. Never enable local mode on a public server.

## Assignment coverage

| Requirement | Implementation |
| --- | --- |
| Chat and follow-ups | Six responsive views, 12-turn session, recent tool context |
| Actual function calling | Google Gen AI SDK and local Ollama tools with two bounded rounds |
| Read-only Linux inspection | Fixed executable paths and arguments, scoped file reads, non-root guard, size and time bounds |
| Grounding and uncertainty | Pydantic schemas, typed failures, source attribution, deterministic calculations |
| Portability and privacy | Keyless Windows demo, Linux source detection, guest warnings, session-scoped cache and redaction |
| Review and quality | Pytest, Chromium acceptance script, Ubuntu and Windows CI configuration |

[Detailed mapping](docs/ASSIGNMENT_REQUIREMENTS.md) · [Architecture](docs/ARCHITECTURE.md) · [Security model and privilege handling](docs/SECURITY.md) · [Mobile screenshot](docs/screenshots/mobile.png)

## Code map

| Path | Purpose |
| --- | --- |
| `app.py`, `silica/ui/`, `workspace.py` | Streamlit entry, scoped component, server-side actions |
| `silica/config.py`, `llm.py`, `chat.py` | Configuration, function calling, follow-ups, limits and fallback |
| `silica/schema.py`, `policy.py`, `audit.py` | Contracts, registry, validation, cache and execution trace |
| `silica/execution.py`, `providers.py`, `parsers.py` | Linux reads, sample records and normalization |
| `silica/analysis.py`, `report.py` | Grounded answers and JSON export |
| `tests/`, `scripts/`, `.github/workflows/` | Unit, integration, browser and CI checks |

## Verification and limits

```sh
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m ruff check .
# Linux only, non-root
python -m silica.smoke
```

**170 tests passed** under Python 3.12 on the cloud Linux VM. The smoke check obtained CPU, memory, OS and capability data. Storage lacked complete transport evidence. PCI, firmware and board sources were unavailable, and no supported battery was exposed. Browser checks covered the demo and a private native instance. The installed Google Gen AI SDK serialized the requests in tests using mocked HTTP. Live Gemini inference, an installed Ollama model, a physical laptop and deployment of these changes remain unverified in this run. See [GitHub Actions](https://github.com/Paritosh-Nilmani/silica-hardware-ai/actions) for the separate Ubuntu and Windows matrix.

Firmware may be missing or incorrect. The parser deliberately supports one unambiguous system memory array. Battery inspection covers the first detected BAT0/BAT1 device. The rule-based fallback has limited vocabulary. Future work includes consented fixtures from more laptop vendors, hybrid CPU topology checks and multilingual intent evaluation. Public server inspection is deliberately disabled to protect the host.

MIT © 2026 Paritosh Nilmani. [License](LICENSE). Bundled Inter and IBM Plex Mono fonts retain their [Inter](static/Inter-LICENSE.txt) and [Plex](static/Plex-LICENSE.txt) licenses.
