# Verification report

Run on 12 December 2026 in the selected cloud Linux environment. The system reported a virtual machine. Python 3.12.14, Streamlit 1.68.0, Google Gen AI 2.34.0 and pytest 9.2.0 were installed in a clean project virtual environment.

## Automated checks

| Command | Observed outcome |
| --- | --- |
| `python -m pytest -q` | 118 passed, no skips or failures |
| `python -m ruff check .` | Passed |
| `python -m pip check` | No broken requirements |
| `python -m silica.smoke` | Completed all nine provider calls as a non-root user |
| `python scripts/browser_check.py` | Passed against a running keyless demo in headless Chromium |

The tests cover the registry, malformed arguments, command and path injection, real subprocess timeouts and output limits with controlled child processes, permission failures, typed evidence, size normalization, firmware parsing, unsupported sources, guest limits, natural-language examples, context, budgets, cache expiry, redaction, isolation and provider errors. The Gemini test intercepts HTTP below the installed SDK and checks declarations and function responses. Ollama HTTP is mocked too. No live provider quality, coverage percentage or benchmark is claimed.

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

The Streamlit server started on loopback. Chromium exercised all six views, suggested and typed questions, follow-ups, history inspection, nested JSON evidence, policy rejection, audit history, refresh, dismissal, both reset paths, all three profiles, source and mode dialogs, JSON download, drawers and a fresh session. Checks included 1440 × 900, 1024 × 768, 820 × 1180, 390 × 844 and 320 × 700. The desktop workspace was also inspected at 1280 × 720. The checks found a remote favicon request, which was removed. The final demo run reported no failed browser requests or page errors.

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

CI is configured for Ubuntu and Windows with Python 3.11 and 3.12. Three Linux pipe cases are platform-specific and skip on Windows. GitHub-hosted runs, a physical laptop, a Windows installation, external model inference, full accessibility testing and Community Cloud publication were outside the verified local run.
