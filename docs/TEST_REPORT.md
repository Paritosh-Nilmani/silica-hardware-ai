# Verification report

Run on 12 December 2026 in the selected cloud Linux environment. The system reported a virtual machine. Python 3.12.14, Streamlit 1.68.0, Google Gen AI 2.34.0 and pytest 9.2.0 were installed in a clean project virtual environment.

## Automated checks

| Command | Observed outcome |
| --- | --- |
| `python -m pytest -q` | 170 passed, no skips or failures |
| `python -m ruff check .` | Passed |
| `python -m pip check` | No broken requirements |
| `python -m silica.smoke` | Completed all nine provider calls as a non-root user |
| `python scripts/browser_check.py` | Passed against a running keyless demo in headless Chromium |

The tests cover the registry, malformed arguments, command and path injection, real subprocess timeouts and output limits with controlled child processes, permission failures, typed evidence, size normalization, firmware parsing, unsupported sources, guest limits, natural-language examples, context, budgets, cache expiry, redaction, isolation and provider errors. The Gemini tests intercept HTTP below the installed SDK. They check the request path for `gemini-3.1-flash-lite` and `gemini-2.5-flash-lite`, parameterless declarations, optional call IDs, preserved thought signatures, duplicate calls in either round, malformed arguments, blocked responses, error categories, probe limits and privacy. HTTP 429 is simulated in both rounds. Only status information is sent back as tool output. Ollama HTTP is mocked too. No live provider quality, coverage percentage or benchmark is claimed.

## Cleanup and deployment checks

Real Linux child processes exercised timeouts both with an open pipe and after closing their output, overflow while the child was still running, and permission failure. The suite verifies closed pipes and checks with `waitpid` that no terminated child remains to be collected. Simulated races cover exit before kill and a delayed wait after kill.

A separate clean Python 3.12.14 environment installed only `requirements.txt`. Both the keyless demo and private native app launched from `app.py` with the checked-in Streamlit configuration. The demo needed no Secrets file. The browser verified local assets, sample labels and disabled native access. Community Cloud itself was not used.

## Real Linux reads

| Function | Observed status |
| --- | --- |
| `get_cpu_info` | Available |
| `get_memory_summary` | Available |
| `get_memory_topology` | Tool unavailable |
| `get_storage_devices` | Incomplete evidence |
| `get_gpu_info` | Tool unavailable |
| `get_motherboard_info` | Tool unavailable |
| `get_os_info` | Available |
| `get_battery_info` | Unsupported |
| `get_system_capabilities` | Available |

This VM exposed whole disks without complete transport evidence. It lacked the relevant DMI, board and PCI sources and had no supported battery interface. These statuses are expected limits of the inspected host. The first run exposed an overzealous path filter that rejected Debian GNU/Linux. A regression test now covers it. The table reflects the corrected run. Actual hardware identifiers are omitted.

## Rendered app

The Streamlit server started on loopback. Chromium exercised all six views, suggested and typed questions, follow-ups, history inspection, nested JSON evidence, policy rejection, audit history, refresh, dismissal, both reset paths, all three profiles, source and mode dialogs, JSON download, drawers and a fresh session. Each view passed checks for horizontal overflow, visible control labels and sample indicators at 1440 × 900, 1081 × 700, 820 × 1180, 390 × 844, 320 × 568 and 740 × 320. The script also checks narrow drawers at 1024 × 768 and 320 × 700. It exercises Tab, Shift+Tab, Escape, focus restoration, Shift+Enter, repeated navigation, and returning to a previous answer after a panel inspection. The final demo run reported no failed browser requests or page errors.

A separate Chromium run with simulated Gemini HTTP responses exercised provider switching, the connection check by keyboard, the local check limit, duplicate calls and permission failure with local fallback. The mobile chat check verified the Atlas 14 follow-up and the conditional 32 GiB total. These checks used no live model.

Separately, a private native instance on loopback showed the VM warning and unavailable firmware. The provider selector, fallback when Ollama was unreachable and native → demo → native transitions were exercised. Long native hardware labels were constrained to avoid overlapping the illustration.

[Desktop](screenshots/overview.png) · [RAM and evidence](screenshots/upgrade.png) · [Phone](screenshots/mobile.png)

## Repeat locally

From the repository root in an activated virtual environment, install the development dependencies and run the checks above. For the optional scripted browser check, install Playwright separately in a test environment.

```sh
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m ruff check .
python -m pip install playwright
python -m playwright install chromium
python -m streamlit run app.py --server.address=127.0.0.1 --server.port=8501
```

Leave `SILICA_LOCAL` and `GEMINI_API_KEY` unset and use no Secrets file. In a second terminal in the same environment run `python scripts/browser_check.py`. Use `CHROMIUM` to supply an existing compatible browser path and `SILICA_CAPTURES` to choose the screenshot directory. Otherwise the script uses Playwright's browser and a temporary directory.

CI is configured for Ubuntu and Windows with Python 3.11 and 3.12. Four Linux pipe cases skip on Windows. See [GitHub Actions](https://github.com/Paritosh-Nilmani/silica-hardware-ai/actions) for results by commit. Physical laptop testing, live model inference, a full accessibility audit and deployment of this revision remain separate checks.
