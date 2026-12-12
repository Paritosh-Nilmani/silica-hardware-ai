# Deploy a public demo at zero required cost

## Streamlit Community Cloud

Use an account with access to the GitHub repository. Visitors to a public app need no SILICA login. The repository owner needs a Streamlit account to publish.

1. Sign in at [Streamlit Community Cloud](https://share.streamlit.io/) with GitHub. Authorize repository access if required. Choose **Create app** and the GitHub deployment option.
2. Set the repository to `Paritosh-Nilmani/silica-hardware-ai`, the branch to `feature/silica-workstation` and the main file to `app.py`. Use the default app address or choose an available name. After review, you can deploy the merged branch instead.
3. In **Advanced settings**, choose Python **3.12**. Leave **Secrets** empty. In particular, keep `SILICA_LOCAL` unset. Streamlit may expose top-level secrets as environment variables. Never configure local mode on a public server.
4. Choose **Deploy** on Community Cloud. The service installs `requirements.txt`. There are no system package requirements for sample mode. Confirm that sharing is **Public**. If the repository is private, review the account's available visibility options before sharing. Changing repository visibility requires the owner's decision.
5. Open the actual URL in a signed-out window. Check **Sample data**, **Atlas 14**, and **Deterministic mode**. Ask *Can I upgrade my RAM?* and *What about the GPU?* Check that Native Linux is disabled in the mode dialog. Try Fieldbook 15 and export a report. Share only the URL that passed these checks.

Community Cloud may sleep when idle. Wake it before recording. No public site was published in the development run. A cloud workspace preview and a Community Cloud deployment have different access rules.

## Optional Gemini setup

For the lowest exposure, demonstrate the real model on a private installation and leave the public instance keyless.

1. Check the current [Gemini API pricing table](https://ai.google.dev/gemini-api/docs/pricing), [rate limits](https://ai.google.dev/gemini-api/docs/rate-limits), region and model eligibility. Use only a project on the free tier with billing disabled. If a billing link or upgrade is required, stop setup and use deterministic mode or Ollama.
2. In [Google AI Studio](https://aistudio.google.com/apikey), create an API key for that eligible project. Restrict it to the Gemini API if your account offers that control. Keep it private.
3. Set the two fields below in **local** `.streamlit/secrets.toml`, or in the deployment's Secrets settings if you explicitly want cloud model access for visitors. The example key value is deliberately empty. Replace it privately. Confirm the exact supported, tool-capable model ID for the project.

```toml
GEMINI_API_KEY = ""
GEMINI_MODEL = "gemini-3.1-flash-lite"
```

4. Restart the app and start a new browser session. With the key present, **Gemini tools** is selected. Ask about RAM. Check **Selected by** on each trace item. A successful model call is marked **Gemini**. Supplemental reads may say **Local rules**. A failed or rate-limited call produces a visible fallback message.
5. Remove the key and restart to return the installation to keyless operation. A public key can exhaust its free quota even when hidden from the browser. Never paste a key into a question, screenshot, shell history or Git commit.

Regular environment variables are also supported. `.env.example` lists names only. There is no automatic dotenv loader.

## Local models and operating systems

Follow the [Windows or Linux quick start](../README.md#try-it). In Windows PowerShell, `$env:SILICA_LOCAL="1"` enables the optional Ollama choice while retaining sample hardware. On Linux it also enables native inspection, which starts by default. Use a private loopback-bound server only.

Install [Ollama](https://ollama.com/) and choose a local, tool-capable model that fits your machine. For example, run `ollama pull qwen3:4b` once with an internet connection. Check `ollama list`. Start `ollama serve` if the local service is not running. Set `OLLAMA_MODEL` to the installed tag if it differs, then select Ollama in Settings & Privacy. A refused connection or unsupported tool response falls back to rules.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Empty or stale workspace | Restart the app, refresh the browser and ensure the pinned Streamlit version installed |
| Native mode disabled | Verify the server is private Linux, non-root, and started with the environment flag |
| PCI or DMI data unavailable | Verify the utility exists and the OS exposes its source. Keep the app unprivileged |
| Gemini does not select tools | Verify the key, model, supported region, quota and network access. Never enable paid billing to fix a demo |
| Login required for a visitor | Check app sharing and Community Cloud account restrictions in a signed-out browser |

See the [official deployment guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app) for changes to the hosting interface.
