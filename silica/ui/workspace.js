const esc = (x) =>
  String(x ?? "Unknown").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const titles = {
  get_cpu_info: "Processor",
  get_memory_summary: "Memory",
  get_storage_devices: "Storage",
  get_os_info: "Operating system",
  get_memory_topology: "Memory topology",
  get_battery_info: "Battery",
  get_gpu_info: "Graphics",
  get_system_capabilities: "Tool availability",
  get_motherboard_info: "Motherboard",
};
const icons = ["assistant", "overview", "ram", "disk", "shield", "sliders"];
const format = (x) => (x < 1 ? x.toFixed(3) : x.toFixed(1));
const json = (value) => `<pre>${esc(JSON.stringify(value, null, 2))}</pre>`;
const option = (value, chosen) =>
  `<option ${value === chosen ? "selected" : ""}>${esc(value)}</option>`;
const select = (id, name, items, value, ico) =>
  `<label class="field"><span>${name}</span><div>${icon(ico)}<select id="${id}" aria-label="${name}">${items.map((item) => option(item, value)).join("")}</select>${icon("chevron", 15)}</div></label>`;
const control = (action, ico, title, show = true) =>
  `<button class="btn ${show ? "" : "icon"}" title="${title}" aria-label="${title}" data-do="${action}">${icon(ico)}${show ? title : ""}</button>`;
function timeline(events, d, audit = false, open = 0) {
  if (!events.length)
    return `<p class="muted">No tools called for this request.</p>`;
  return events
    .map((event, i) => {
      const { decision, evidence: e, cached, reason, duration_ms, at } = event;
      const failed = e?.status !== "Available";
      const allowed = !!e;
      const permission = allowed
        ? d.report.observations[e.tool]?.permission
        : "";
      return `<details class="event ${failed ? "warn" : ""}" ${!audit && i === open ? "open" : ""}>
      <summary>
        <span class="dot">${failed ? "!" : icon("check", 14)}</span>
        <span class="subject">${esc(e ? titles[e.tool] : "Policy rejection")}</span>
        <code>${esc(e ? e.tool : "No tool executed")}</code>
        <small>${cached ? "Cached" : format(duration_ms) + " ms"}</small>${icon("chevron", 14)}
      </summary>
      <div class="receipt"><dl>
        <dt>Selected by</dt><dd>${esc(event.selected_by)}</dd>
        <dt>Policy</dt><dd class="${allowed ? "green" : "amber"}">${esc(decision)}</dd>
        ${
          e
            ? `<dt>Source</dt><dd>${esc(e.source)}</dd><dt>Access</dt><dd>${d.report.sample ? "Simulated" : esc(permission)}</dd>
        <dt>Status</dt><dd class="${failed ? "amber" : "green"}">${esc(e.status)}</dd>`
            : ""
        }
        ${cached ? `<dt>Cache lookup</dt><dd>${format(duration_ms)} ms</dd>` : ""}
        ${audit ? `<dt>Time</dt><dd>${esc(at)}</dd>` : ""}
      </dl>
      ${reason || e?.note ? `<p>${esc(reason || e.note)}</p>` : ""}
      ${e?.data ? `<details class="raw"><summary aria-label="Structured result for ${esc(titles[e.tool])}">${icon("terminal", 15)} Structured result ${icon("chevron", 13)}</summary>${json(e.data)}</details>` : ""}
      </div>
    </details>`;
    })
    .join("");
}

function sidebar(d) {
  const { sample, profile } = d.report;
  const count = Object.values(d.available).filter(Boolean).length;
  return `<aside class="left" aria-label="SILICA navigation">
  <div class="brand">${mark} SILICA ${control("close", "close", "Close navigation", false)}</div>
  <div class="rail">
    <div class="eyebrow">Workspace</div>
    <nav aria-label="Workspace">${d.pages
      .slice(0, 5)
      .map(
        (name, i) =>
          `<button data-page="${i}" ${d.page === name ? 'aria-current="page"' : ""}>${icon(icons[i], 19)}${name}</button>`,
      )
      .join("")}</nav>
    <section class="environment">
      <div class="eyebrow">Environment</div>
      <button data-do="mode" class="mode">${icon(sample ? "flask" : "laptop")}${sample ? "Demo mode" : "Native Linux"}${icon("chevron", 15)}</button>
      ${sample ? select("profile", "Hardware profile", d.profiles.slice(0, 3), profile, "laptop") : `<p>Inspecting the Linux host.</p>`}
    </section>
  </div>
  <footer class="leftFoot">
    <button data-do="sources" class="tools"><span class="signal"></span>${count} of ${Object.keys(d.available).length} tools detected ${icon("arrow", 14)}</button>
    <div class="secure">${icon("shield", 17)}Read-only access</div>
    <nav aria-label="Preferences"><button data-page="5" ${d.page === d.pages[5] ? 'aria-current="page"' : ""}>${icon("sliders", 19)} Settings &amp; Privacy</button></nav>
  </footer>
 </aside>`;
}
function snapshot(d) {
  const { sample, profile } = d.report;
  return `<section class="snapshot">
    <div class="sheet">
      <div class="eyebrow"><span class="signal"></span>System snapshot</div>
      <h2>${esc(profile)}</h2>
      <dl>${Object.entries(d.summary)
        .map(
          ([name, value], i) =>
            `<dt>${icon(["cpu", "ram", "disk", "laptop"][i], 16)}${name}</dt><dd>${esc(value)}</dd>`,
        )
        .join("")}</dl>
    </div>
    <div class="drawing">${laptop()}</div>
  </section>`;
}
function conversation(d) {
  const started = d.turns.length > 0;
  return `${started ? `<div class="strip">${icon("laptop")}<b>${esc(d.report.profile)}</b><span>${esc(d.summary.Memory)}</span><button data-page="1">Overview ${icon("arrow", 14)}</button></div>` : snapshot(d)}
 ${
   started
     ? d.turns
         .map(
           (t, index) => `<article class="turn">
   <div class="question">${esc(t.question)}</div>
   <div class="response"><div class="byline">${mark}<b>SILICA</b><small>${esc(t.engine)}</small></div>
   ${t.notice ? `<p class="warning">${esc(t.notice)}</p>` : ""}
   ${t.answers.map((a) => `<div class="answer"><strong>${titles[a.tool]}</strong><p>${esc(a.text)}</p></div>`).join("")}
   ${t.events.length ? `<button class="evidenceLink" data-turn="${index}" aria-label="Inspect evidence for answer ${index + 1}">${icon("trace", 16)} Inspect evidence (${t.events.length}) ${icon("arrow", 14)}</button>` : ""}
   </div>
 </article>`,
         )
         .join("")
     : `<div class="intro"><div class="mini">${mark}</div><div><h2>Understand your machine.</h2><p>Every answer backed by evidence.</p></div></div>`
 }
 <div class="suggestions ${started ? "follow" : ""}">
 ${d.suggestions.map((q, i) => `<button data-ask="${i}">${icon(started ? "assistant" : ["ram", "disk", "cpu", "battery"][i], 19)}<span>${esc(q)}</span>${icon("arrow", 16)}</button>`).join("")}
 </div>`;
}
function composer(d) {
  const cloud = d.engine === "Gemini";
  return `<div class="compose">
    <form>
      <textarea aria-label="Ask a hardware question" rows="2" maxlength="500" placeholder="Ask about your hardware…"></textarea>
      <div class="formFoot"><button type="button" data-page="5" title="Change answer engine">${icon("terminal", 16)}${d.engine === "Deterministic" ? "Deterministic mode" : d.engine + " tools"} ${icon("chevron", 13)}</button>
      <button class="send" type="submit" aria-label="Send question" disabled>${icon("up", 21)}</button></div>
    </form>
    <div class="disclosure">${icon(cloud ? "info" : "lock", 13)}${cloud ? "Gemini receives your filtered question, tool names and statuses." : d.engine === "Ollama" ? "Ollama receives your filtered question on the local server." : d.report.sample ? "Demo mode uses sample data. Your device is never scanned." : "Queries stay on the local server."}</div>
  </div>`;
}
function settings(d) {
  return `<h2>Answer engine</h2>
  ${d.engines.length > 1 ? select("engine", "Choose a provider", d.engines, d.engine, "terminal") : "<p>Deterministic mode is the only engine configured.</p>"}
  <p>Deterministic mode uses local rules. Gemini and Ollama select read-only tools. SILICA calculates the facts locally in every mode.</p>
  <section class="connection">
    <h3>Gemini connection</h3>
    ${d.gemini.model ? `<code>${esc(d.gemini.model)}</code>` : ""}
    <p class="${d.gemini.state === "CONNECTED" ? "green" : ""}" role="status">${esc(d.gemini.message)}</p>
    ${d.engine === "Gemini" ? `<p>Send one fixed test question to Gemini. This uses API quota and sends no chat history or hardware data.</p>${control("probe", "activity", "Test Gemini connection")}` : d.gemini.model ? "<p>Select Gemini above to run a connection test.</p>" : ""}
  </section>
  <h3>Cloud privacy</h3>
  <p>When selected, Gemini receives your filtered question, recent tool names and retrieval statuses. Filtering is imperfect. Never enter secrets or personal information. Free-tier provider data policies apply.</p>
  <h3>Local operation</h3>
  <p>${d.engines.includes("Ollama") ? "Ollama connects to the local model server on port 11434. Use a downloaded model for offline operation." : "Native inspection and Ollama require a private installation with SILICA_LOCAL=1."}</p>
  <h3>Session data</h3><p>The server keeps up to 12 turns and 100 events in this session. Switching profiles or starting a new chat clears them and reads a fresh snapshot. JSON reports exclude your questions.</p>
  ${control("clear", "refresh", "Clear session and restart")}`;
}
function page(d) {
  const i = d.pages.indexOf(d.page);
  if (i === 0) return conversation(d);
  if (i === 5) return settings(d);
  if (i === 4)
    return `<h2>Session activity</h2><p>Newest first. Open an event for the decision, source, time and validated result.</p>${timeline(d.audit, d, true)}`;
  return `${i === 1 ? snapshot(d) : `<h2>${esc(d.report.profile)}</h2>`}
 <div class="sectionTitle"><div class="eyebrow">Inspection results</div>${control("refresh", "refresh", "Refresh")}</div>
 ${d.panel
   .map((a) => {
     const obs = d.report.observations[a.tool];
     return `<section class="finding">
 <h3>${titles[a.tool]}<small class="${obs.status === "Available" ? "green" : "amber"}">${esc(obs.status)}</small></h3>
 <p>${esc(a.text)}</p>
 ${obs.note && !a.text.includes(obs.note) ? `<p class="muted">${esc(obs.note)}</p>` : ""}
 <details><summary>${icon("terminal", 16)}${esc(a.tool)} ${icon("chevron", 15)}</summary>${json(obs)}</details></section>`;
   })
   .join("")}`;
}
function trace(d, events, turnIndex) {
  const total = events.reduce((n, e) => n + e.duration_ms, 0);
  return `<aside class="right" aria-label="Execution trace">
   <header>${icon("activity", 20)}Execution trace<div class="push"></div>${control("audit", "clock", "Open security audit", false)}${control("close", "close", "Close trace", false)}</header>
   <section class="traceScroll">
    <div class="traceContext">${turnIndex == null ? "Latest activity" : `Answer ${turnIndex + 1}`} · ${d.report.sample ? "Sample data" : "Native Linux"}</div>
    <div class="traceMeta"><div class="eyebrow">${events.length} event${events.length === 1 ? "" : "s"}</div><code title="Sum of event durations, including policy and cache checks">${format(total)} ms recorded</code></div>
    ${timeline(events, d)}
   </section>
   <footer><button class="btn" data-do="download" title="Download the latest observations for this profile as JSON">${icon("download")} Export report</button></footer>
 </aside>`;
}

export default function (component) {
  const { parentElement: root, data: d, setTriggerValue } = component;
  const el = root.querySelector("#silica");
  const find = (selector) => el.querySelector(selector);
  const sample = d.report.sample,
    chat = d.page === d.pages[0];
  el.innerHTML = `<div class="wrap">
   ${sidebar(d)}
   <main>
     <header>${control("menu", "menu", "Open navigation", false)}<h1 tabindex="-1">${d.page}</h1>
       <span class="badge ${sample ? "sample" : ""}">${sample ? "Sample data" : "Native Linux"}</span>
       <div class="push"></div>
       ${chat ? control("clear", "plus", "New chat") : ""}
       ${control("trace", "activity", "Open execution trace", false)}
     </header>
     ${d.notice ? `<div role="status" class="banner">${esc(d.notice)}${control("dismiss", "close", "Dismiss", false)}</div>` : ""}
     ${d.report.visibility ? `<div class="banner">${esc(d.report.visibility)}</div>` : ""}
     <div class="scroll" aria-live="polite" tabindex="0"><div class="content ${chat ? "" : "panel"}">${page(d)}</div></div>
     ${chat ? composer(d) : ""}
   </main>
   ${trace(d, d.events, chat && d.turns.length ? d.turns.length - 1 : null)}
   <button class="curtain" tabindex="-1" aria-label="Close panel" data-do="close"></button>
   <dialog aria-labelledby="dialog-title"></dialog>
   <div class="busy" role="status" hidden></div>
 </div>`;
  const wrap = find(".wrap"),
    dialog = find("dialog"),
    input = find("textarea");
  if (d.revision && !chat) find("h1").focus({ preventScroll: true });
  let pending = false;
  function action(kind, value = "") {
    if (pending) return;
    pending = true;
    wrap
      .querySelectorAll("button, select, textarea")
      .forEach((node) => (node.disabled = true));
    dialog.close();
    find(".busy").hidden = false;
    find(".busy").textContent =
      kind === "ask"
        ? "Checking evidence…"
        : kind === "probe"
          ? "Testing Gemini…"
          : "Updating workspace…";
    setTriggerValue("action", { kind, value });
  }
  function modal(title, body) {
    dialog.innerHTML = `<header><span id="dialog-title">${title}</span><div class="push"></div>${control("close", "close", "Close dialog", false)}</header><section>${body}</section>`;
    dialog.showModal();
  }
  let drawer, opener;
  function closePanel() {
    delete wrap.dataset.open;
    if (!drawer) return;
    drawer.removeAttribute("role");
    drawer.removeAttribute("aria-modal");
    drawer = null;
    opener.focus({ preventScroll: true });
  }
  function openPanel(which, source) {
    opener = source;
    drawer = find(which === "menu" ? ".left" : ".right");
    wrap.dataset.open = which;
    drawer.setAttribute("role", "dialog");
    drawer.setAttribute("aria-modal", "true");
    drawer.querySelector("[data-do=close]").focus();
  }
  function showTrace(index, source) {
    find(".right").outerHTML = trace(d, d.turns[index].events, index);
    if (find("[data-do=trace]").getClientRects().length)
      openPanel("trace", source);
    else find(".right summary")?.focus();
  }
  if (input) {
    if (d.turns.length) {
      find(".turn:last-of-type").scrollIntoView({ block: "start" });
      if (window.innerWidth > 850) input.focus({ preventScroll: true });
    }
    input.oninput = () => {
      find(".send").disabled = !input.value.trim();
    };
    input.onkeydown = (e) => {
      if (e.key === "Enter" && !e.shiftKey && !e.isComposing) {
        e.preventDefault();
        find("form").requestSubmit();
      }
    };
    find("form").onsubmit = (e) => {
      e.preventDefault();
      if (input.value.trim()) action("ask", input.value.trim());
    };
  }
  el.onchange = (e) => {
    if (e.target.matches("select")) action(e.target.id, e.target.value);
  };
  el.onkeydown = (e) => {
    if (dialog.open || !drawer) return;
    if (e.key === "Escape") return closePanel();
    if (e.key !== "Tab") return;
    const tabs = [...drawer.querySelectorAll("button, select, summary")].filter(
      (node) => !node.disabled && node.checkVisibility(),
    );
    const first = tabs[0],
      last = tabs.at(-1);
    if (e.shiftKey ? e.target === first : e.target === last) {
      e.preventDefault();
      (e.shiftKey ? last : first).focus();
    }
  };
  el.onclick = (e) => {
    const b = e.target.closest("button");
    if (!b || pending) return;
    const { page, ask, turn, do: cmd } = b.dataset;
    if (page !== undefined) {
      if (d.pages[+page] === d.page) return closePanel();
      return action("page", d.pages[+page]);
    }
    if (ask !== undefined) return action("ask", d.suggestions[+ask]);
    if (turn !== undefined) return showTrace(+turn, b);
    if (cmd === "menu" || cmd === "trace") return openPanel(cmd, b);
    if (cmd === "close") return dialog.open ? dialog.close() : closePanel();
    if (cmd === "dismiss") b.parentElement.remove();
    if (cmd === "clear" || cmd === "refresh") action(cmd);
    if (cmd === "probe") action("probe");
    if (cmd === "audit") action("page", d.pages[4]);
    if (cmd === "mode") {
      modal(
        "Operating mode",
        `<h3>Demo mode</h3><p>Explore three sample laptops. No host commands are executed. Switching profiles clears this session.</p>
       ${sample ? "" : control("demo", "flask", "Use demo mode")}
       <h3>Native Linux</h3><p>${d.profiles.length === 3 ? "Disabled on this server. On a private Linux installation, set SILICA_LOCAL=1 and run as a regular user." : "Read approved hardware sources on this Linux host as a regular user."}</p>
       ${sample && d.profiles.length > 3 ? control("native", "laptop", "Inspect local Linux") : ""}`,
      );
    }
    if (cmd === "demo" || cmd === "native")
      action("profile", d.profiles[cmd === "demo" ? 0 : 3]);
    if (cmd === "sources")
      modal(
        "Tool availability",
        `<p>${sample ? "Simulated availability for " + esc(d.report.profile) + "." : "Detected Linux sources."} Presence does not guarantee permission to read.</p>${Object.entries(
          d.available,
        )
          .map(
            ([name, ok]) =>
              `<div class="source"><code>${esc(name)}</code><span class="${ok ? "green" : "amber"}">${ok ? "Detected" : "Missing"}</span></div>`,
          )
          .join("")}`,
      );
    if (cmd === "download") {
      const link = document.createElement("a");
      link.href = URL.createObjectURL(
        new Blob([JSON.stringify(d.report, null, 2)], {
          type: "application/json",
        }),
      );
      link.download = "silica-report.json";
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 5000);
    }
  };
  // Don't leave a mobile focus trap active when rotating to a wide layout.
  function resized() {
    if (drawer && !find(".curtain").getClientRects().length) closePanel();
  }
  window.addEventListener("resize", resized);
  return () => window.removeEventListener("resize", resized);
}
