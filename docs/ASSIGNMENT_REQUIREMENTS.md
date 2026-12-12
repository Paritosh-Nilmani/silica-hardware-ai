# Assignment traceability

Problem 2 asks for a local Linux laptop assistant that chooses inspection tools, parses results and answers hardware questions. The Windows and public demonstration path uses fictional data to exercise the same application safely.

| Requirement | Implementation | How to verify |
| --- | --- | --- |
| Chat and follow-ups | `silica/chat.py`, `silica/ui/` | Ask about RAM, then *Can I upgrade it?* and *What about the GPU?* |
| Genuine LLM tool selection | `silica/llm.py` | SDK and Ollama protocol tests in `tests/test_chat.py`. Live calls require configuration |
| Read-only tool registry | `silica/policy.py`, `schema.py` | Nine closed functions. Extra keys, unsupported names and invalid arguments fail |
| Safe command execution | `silica/execution.py` | `tests/test_policy.py` exercises fixed arguments, root checks, output overflow and timeout |
| Native Linux sources | `silica/providers.py` | Run `python -m silica.smoke` as an ordinary Linux user |
| Normalization and typed evidence | `silica/parsers.py`, `schema.py` | `tests/test_parsers.py` covers CPU, RAM, storage, firmware, GPU, guest detection and batteries |
| Accurate answers and uncertainty | `silica/analysis.py` | Compare installed and usable RAM, then check incomplete firmware on Fieldbook 15 |
| Multi-step limits and caching | `silica/audit.py` | Two model rounds, five attempts, per-source cache and duplicate suppression |
| Privacy and isolation | `silica/config.py`, `workspace.py` | Browser cannot enable disabled sources. Profile changes discard prior readings |
| Portability and free demo | `app.py`, `requirements.txt`, `.streamlit/config.toml` | Use keyless samples on Windows or a hosted app. Native reads require Linux |
| Trace, upgrade analysis, report and audit | `silica/ui/workspace.js`, `report.py` | Expand a turn, open analysis views and download the JSON report |
| Failure and request limits | `silica/chat.py`, `workspace.py` | Missing provider, malformed calls and rate limits have explicit outcomes |
| Repeatable checks | `.github/workflows/ci.yml`, `scripts/browser_check.py` | See [verified results](TEST_REPORT.md) |

## Decisions and boundaries

Public inspection of the hosting server was optional. It is deliberately excluded because that machine belongs to the hosting environment and reveals little about a visitor's laptop. Native operation is available on a private Linux installation. Dark mode was omitted to keep the workstation legible and consistent. The public demo needs no paid service. Publishing requires the owner's Community Cloud authorization.

Real external provider inference, physical compatibility checks and Windows execution require separate verification. The automated suite verifies the actual Gemini SDK request and response path using mocked HTTP.
