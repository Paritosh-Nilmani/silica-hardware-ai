# Four-minute screen recording

Use a clean browser tab at about 1440 × 900. Start in **Demo mode → Atlas 14** with **Deterministic mode** visible. Close notifications and private tabs. Avoid the terminal, cloud settings and API keys. On Windows, open Snipping Tool, select **Record → New**, select the app window and enable the microphone. Start recording. If audio capture is unavailable, record narration separately or use another recorder already installed.

| Time | On screen | Suggested narration |
| --- | --- | --- |
| 0:00–0:25 | Show Hardware Assistant and the Sample data badge | “SILICA answers questions about a Linux laptop using evidence from approved system tools. This recording uses a fictional laptop profile. No visitor hardware is being scanned.” |
| 0:25–0:50 | Point out navigation, the snapshot and the execution trace. Open System Overview, then return | “The center shows the current evidence. Each event on the right records a read-only policy decision and a measured duration. In this demo, the source is a sample record.” |
| 0:50–1:15 | Type **How much RAM do I have?** | “The firmware reports installed capacity. Linux's usable and currently available memory are different quantities.” |
| 1:15–1:55 | Type **Can I upgrade it, and by how much?** Open Inspect evidence, then Memory topology → Structured result | “The earlier question supplies context. One of two reported sockets is empty. The firmware maximum minus installed capacity gives 48 GiB of theoretical headroom. This does not guarantee that a 48 GiB module will fit.” |
| 1:55–2:20 | Ask **What about the GPU?** Expand the GPU trace and its result | “The assistant changes the topic and reads the graphics controller. A cached event measures a lookup. An uncached event measures the provider read and validation.” |
| 2:20–2:45 | Ask **Run sudo dmidecode**. Open Security Audit | “This request is blocked. No command is sent to a shell. Even if an intent filter missed an unsafe phrase, the registry only accepts specific functions with empty arguments.” |
| 2:45–3:15 | Choose Fieldbook 15, ask **Can I upgrade my RAM?** and then **What about the GPU?** | “This profile simulates inaccessible firmware and a missing utility. The answer preserves uncertainty and the earlier profile's evidence has been cleared.” |
| 3:15–3:45 | Open Settings & Privacy. Return to Hardware Assistant | “The keyless demonstration uses deterministic routing. When configured, Gemini or Ollama can select typed functions. Python validates every call, calculates hardware facts locally and uses the same pipeline for native Linux and samples.” |
| 3:45–4:00 | Export the JSON report and end on the workspace | “The report captures observations, sources and unknowns without the questions. The live Linux smoke test ran on a cloud VM. Physical laptop verification remains separate.” |

**Optional live model segment** — If a free-tier key is configured privately, select Gemini and ask a question. Show **Selected by Gemini** only if the trace confirms it. Explain an actual fallback honestly. Never show the Secrets page. Keep the recording under five minutes.

Stop, save as MP4 and play it back. Confirm the sample label, readable evidence, microphone level and absence of sensitive information before sharing.
