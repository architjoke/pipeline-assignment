const EXAMPLE_PROMPT =
  "Build a CRM with login, contacts, dashboard, role-based access, and premium plan with payments. Admins can see analytics.";

const promptEl = document.getElementById("prompt");
const generateBtn = document.getElementById("generateBtn");
const exampleBtn = document.getElementById("exampleBtn");
const clearBtn = document.getElementById("clearBtn");
const copyBtn = document.getElementById("copyBtn");
const downloadBtn = document.getElementById("downloadBtn");
const statusEl = document.getElementById("status");
const outputEl = document.getElementById("output");

let lastJson = null;

function setStatus(text, kind = "") {
  statusEl.textContent = text;
  statusEl.className = "status" + (kind ? ` ${kind}` : "");
}

function highlightJson(obj) {
  const raw = JSON.stringify(obj, null, 2);
  return raw
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(
      /("(\\u[a-zA-Z0-9]{4}|\\[^u]|[^\\"])*"(\s*:)?|\b(true|false|null)\b|-?\d+(?:\.\d*)?(?:[eE][+\-]?\d+)?)/g,
      (match) => {
        let cls = "json-number";
        if (/^"/.test(match)) {
          cls = /:$/.test(match) ? "json-key" : "json-string";
        } else if (/true|false/.test(match)) {
          cls = "json-bool";
        } else if (/null/.test(match)) {
          cls = "json-null";
        }
        return `<span class="${cls}">${match}</span>`;
      }
    );
}

function showOutput(data) {
  lastJson = data;
  outputEl.innerHTML = `<code>${highlightJson(data)}</code>`;
  copyBtn.disabled = false;
  downloadBtn.disabled = false;
}

function setLoading(loading) {
  generateBtn.disabled = loading;
  exampleBtn.disabled = loading;
  if (loading) {
    setStatus("Running 4-stage pipeline…", "loading");
    generateBtn.querySelector(".btn-label").textContent = "Generating…";
  } else {
    generateBtn.querySelector(".btn-label").textContent = "Generate configuration";
  }
}

async function generate() {
  const prompt = promptEl.value.trim();
  if (prompt.length < 10) {
    setStatus("Enter at least 10 characters describing your app.", "err");
    return;
  }

  setLoading(true);
  try {
    const res = await fetch("/api/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ prompt, verbose: true }),
    });

    const body = await res.json();
    if (!res.ok) {
      const detail = body.detail || body.message || res.statusText;
      setStatus(typeof detail === "string" ? detail : JSON.stringify(detail), "err");
      return;
    }

    showOutput(body.result);
    const ok = body.success;
    const dur = body.duration_seconds;
    const stages = body.result?.pipeline_stages || {};
    const s3 = stages.stage_3_schema_generation || {};
    const summary = ok
      ? `Done in ${dur}s — ${s3.database_tables ?? "?"} tables, ${s3.api_endpoints ?? "?"} endpoints`
      : `Completed with issues (${dur}s) — see contradiction/errors in JSON`;
    setStatus(summary, ok ? "ok" : "warn");
  } catch (err) {
    setStatus(`Network error: ${err.message}. Is the API running?`, "err");
  } finally {
    setLoading(false);
  }
}

generateBtn.addEventListener("click", generate);
exampleBtn.addEventListener("click", () => {
  promptEl.value = EXAMPLE_PROMPT;
  setStatus("Example loaded. Click Generate.", "");
});
clearBtn.addEventListener("click", () => {
  promptEl.value = "";
  outputEl.innerHTML = '<code class="placeholder">Submit a prompt to see the full pipeline result here.</code>';
  lastJson = null;
  copyBtn.disabled = true;
  downloadBtn.disabled = true;
  setStatus("", "");
});

copyBtn.addEventListener("click", async () => {
  if (!lastJson) return;
  await navigator.clipboard.writeText(JSON.stringify(lastJson, null, 2));
  setStatus("Copied to clipboard.", "ok");
});

downloadBtn.addEventListener("click", () => {
  if (!lastJson) return;
  const blob = new Blob([JSON.stringify(lastJson, null, 2)], { type: "application/json" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `pipeline-output-${Date.now()}.json`;
  a.click();
  URL.revokeObjectURL(a.href);
  setStatus("Download started.", "ok");
});

promptEl.addEventListener("keydown", (e) => {
  if (e.ctrlKey && e.key === "Enter") {
    e.preventDefault();
    generate();
  }
});
