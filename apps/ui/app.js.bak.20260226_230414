/* dsm2cli demo UI (no framework) */

const UC_OPTIONS = [
  { key: "uc1", label: "UC1 – L2 Access Port Configuration" },
  { key: "uc2", label: "UC2 – L2 Trunk Port Configuration with Native or Untagged VLAN" },
  { key: "uc3", label: "UC3 – L3 IPv4 Configuration on SVI" },
];

const VENDOR_OPTIONS = [
  { key: "cisco", label: "Cisco (IOS-based campus switch)" },
  { key: "huawei", label: "Huawei (VRP-based campus switch)" },
  { key: "juniper", label: "Juniper (JunOS-based campus switch)" },
];

const PROVIDERS = [
  { key: "openai", label: "OPENAI", defaultModel: "gpt-5" },
  { key: "deepseek", label: "DEEPSEEK", defaultModel: "deepseek-chat" },
  { key: "gemini", label: "GEMINI", defaultModel: "gemini-2.5-flash" },
  { key: "xai", label: "XAI", defaultModel: "grok-4" },
];

const DEVICE_CATALOG = {
  cisco: {
    manufacturer: "Cisco",
    model: "2960G-48TC-L",
    platform: "IOS 15.2(1)E2",
    name: "sw-cisco-01",
  },
  huawei: {
    manufacturer: "Huawei",
    model: "S5735-L48T4X-A1",
    platform: "VRP 8 YunShan V600R024C00SPC500",
    name: "sw-huawei-01",
  },
  juniper: {
    manufacturer: "Juniper",
    model: "EX2200-C-12P-2G",
    platform: "Junos 15.1R7.9",
    name: "sw-juniper-01",
  },
};

// Template files (DSM only). Juniper UC3 uses IRB.
const TEMPLATE_FILES = {
  uc1: {
    cisco: "templates/dsm/uc1_cisco.json",
    huawei: "templates/dsm/uc1_huawei.json",
    juniper: "templates/dsm/uc1_juniper.json",
  },
  uc2: {
    cisco: "templates/dsm/uc2_cisco.json",
    huawei: "templates/dsm/uc2_huawei.json",
    juniper: "templates/dsm/uc2_juniper.json",
  },
  uc3: {
    cisco: "templates/dsm/uc3_cisco.json",
    huawei: "templates/dsm/uc3_huawei.json",
    juniper: "templates/dsm/uc3_juniper.json",
  },
};

let DSM_TEMPLATES = {}; // DSM_TEMPLATES[ucKey][vendorKey] => dsm object

function $(id) { return document.getElementById(id); }

function setBadge(el, text, kind) {
  el.textContent = text;
  el.className = "badge" + (kind ? ` ${kind}` : "");
}

function deepClone(obj) {
  return JSON.parse(JSON.stringify(obj));
}

function pretty(obj) {
  return JSON.stringify(obj, null, 2);
}

async function loadAllTemplates() {
  DSM_TEMPLATES = {};
  for (const uc of Object.keys(TEMPLATE_FILES)) {
    DSM_TEMPLATES[uc] = {};
    for (const vendor of Object.keys(TEMPLATE_FILES[uc])) {
      const path = TEMPLATE_FILES[uc][vendor];
      const r = await fetch(path);
      if (!r.ok) throw new Error(`Falha ao carregar template ${path}: HTTP ${r.status}`);
      const dsm = await r.json();
      DSM_TEMPLATES[uc][vendor] = dsm;
    }
  }
}

function getApiBase() {
  const v = $("apiBase").value.trim();
  return v !== "" ? v : "http://127.0.0.1:8000";
}

function buildExecutionRequest() {
  const ucKey = $("ucSelect").value;
  const vendorKey = $("vendorSelect").value;
  const translatorProvider = $("translatorSelect").value;

  const selectedJudges = Array.from(document.querySelectorAll('input[name="judgeProvider"]:checked'))
    .map(x => x.value);

  const device = deepClone(DEVICE_CATALOG[vendorKey]);
  const dsm = deepClone((DSM_TEMPLATES[ucKey] || {})[vendorKey] || {});

  // Translator
  const trInfo = PROVIDERS.find(p => p.key === translatorProvider);
  const translator = {
    role: "translator",
    provider: translatorProvider,
    model: trInfo ? trInfo.defaultModel : translatorProvider,
    params: { temperature: 0.2 },
  };

  // Judges
  const judges = selectedJudges.map((prov, idx) => {
    const info = PROVIDERS.find(p => p.key === prov);
    return {
      role: `judge${idx + 1}`,
      provider: prov,
      model: info ? info.defaultModel : prov,
      params: { temperature: 0.0 },
    };
  });

  return { device, dsm, translator, judges };
}

function renderExecutionRequest() {
  const req = buildExecutionRequest();
  $("requestPre").textContent = pretty(req);

  const judgeCount = req.judges.length;
  $("runBtn").disabled = judgeCount < 1;

  if (judgeCount < 1) {
    $("judgeHint").textContent = "Selecione pelo menos 1 juiz.";
  } else {
    $("judgeHint").textContent = `${judgeCount} juiz(es) selecionado(s).`;
  }
}

function renderVotes(votes) {
  if (!votes || votes.length === 0) {
    $("votesWrap").innerHTML = `<div class="small">Sem votos.</div>`;
    return;
  }

  const rows = votes.map(v => {
    const verdictBadge = v.verdict === "correct"
      ? `<span class="badge ok">correct</span>`
      : `<span class="badge bad">incorrect</span>`;

    const types = v.incorrect_types ? v.incorrect_types.join(", ") : "";
    const findings = (v.findings || [])
      .map(f => `- [${f.type}] ${f.dsm_path}: ${f.details}`)
      .join("\n");

    return `
      <tr>
        <td>${v.judge_role}</td>
        <td>${verdictBadge}</td>
        <td>${types || ""}</td>
        <td><pre style="white-space:pre-wrap; margin:0;">${(findings || "").replaceAll("<","&lt;")}</pre></td>
      </tr>
    `;
  }).join("");

  $("votesWrap").innerHTML = `
    <table>
      <thead>
        <tr>
          <th>Judge</th>
          <th>Verdict</th>
          <th>Types</th>
          <th>Findings</th>
        </tr>
      </thead>
      <tbody>${rows}</tbody>
    </table>
  `;
}

function renderErrors(errors) {
  const wrap = $("respErrors");
  if (!errors || errors.length === 0) {
    wrap.style.display = "none";
    wrap.innerHTML = "";
    return;
  }

  const items = errors.map(e => {
    const where = e.where ? ` (${e.where})` : "";
    const pm = (e.provider || e.model) ? ` — ${e.provider || ""} ${e.model || ""}` : "";
    return `<li><b>${e.type}</b>${where}${pm}: ${e.message}</li>`;
  }).join("");

  wrap.style.display = "block";
  wrap.innerHTML = `<div class="errorbox"><b>Errors</b><ul>${items}</ul></div>`;
}

function numberCli(cliLines) {
  if (!cliLines || cliLines.length === 0) return "";
  return cliLines.map((l, i) => `${i + 1}: ${l}`).join("\n");
}

async function runOnce() {
  const apiBase = getApiBase();
  const req = buildExecutionRequest();

  setBadge($("respStatus"), "executando…", "warn");
  renderErrors([]);
  $("respDsm").textContent = "{}";
  $("respCli").textContent = "";
  $("respSummary").textContent = "{}";
  $("votesWrap").innerHTML = `<div class="small">Aguardando…</div>`;

  try {
    const r = await fetch(`${apiBase}/v1/translate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(req),
    });

    const data = await r.json();

    // Basic status
    const ok = (data.translation && data.translation.status === "ok");
    setBadge($("respStatus"), ok ? "ok" : "unsupported", ok ? "ok" : "bad");

    renderErrors(data.errors || []);

    // DSM + CLI
    $("respDsm").textContent = pretty((data.input && data.input.dsm) ? data.input.dsm : req.dsm);
    $("respCli").textContent = numberCli((data.translation && data.translation.cli) ? data.translation.cli : []);

    // Votes + summary
    renderVotes(data.votes || []);
    $("respSummary").textContent = pretty({
      request_id: data.request_id,
      timestamp: data.timestamp,
      summary: data.summary,
      timing_ms: data.timing_ms,
    });

  } catch (err) {
    setBadge($("respStatus"), "erro de rede", "bad");
    renderErrors([{ type: "transport", message: String(err), where: "ui->api" }]);
  }
}

function resetUI() {
  // Defaults: UC1 + Cisco + Gemini translator + DeepSeek judge
  $("ucSelect").value = "uc1";
  $("vendorSelect").value = "cisco";
  $("translatorSelect").value = "gemini";

  // Judges: only deepseek selected
  document.querySelectorAll('input[name="judgeProvider"]').forEach(cb => {
    cb.checked = (cb.value === "deepseek");
  });

  renderExecutionRequest();
  setBadge($("respStatus"), "aguardando…", "");
  renderErrors([]);
  $("respDsm").textContent = "{}";
  $("respCli").textContent = "";
  $("respSummary").textContent = "{}";
  $("votesWrap").innerHTML = `<div class="small">Aguardando…</div>`;
}

function setupSelectors() {
  // UC
  $("ucSelect").innerHTML = UC_OPTIONS.map(o => `<option value="${o.key}">${o.label}</option>`).join("");

  // Vendor
  $("vendorSelect").innerHTML = VENDOR_OPTIONS.map(o => `<option value="${o.key}">${o.label}</option>`).join("");

  // Translator provider
  $("translatorSelect").innerHTML = PROVIDERS.map(p => `<option value="${p.key}">${p.label}</option>`).join("");

  // Judges (checkbox list)
  $("judgeChecks").innerHTML = PROVIDERS.map(p => `
    <label class="checkline">
      <input type="checkbox" name="judgeProvider" value="${p.key}">
      <span>${p.label}</span>
    </label>
  `).join("");

  // Limit to 5 judges
  document.querySelectorAll('input[name="judgeProvider"]').forEach(cb => {
    cb.addEventListener("change", () => {
      const checked = document.querySelectorAll('input[name="judgeProvider"]:checked');
      if (checked.length > 5) {
        cb.checked = false;
        $("judgeHint").textContent = "Limite: até 5 juízes.";
      }
      renderExecutionRequest();
    });
  });

  // Changes -> rerender request preview
  $("ucSelect").addEventListener("change", renderExecutionRequest);
  $("vendorSelect").addEventListener("change", renderExecutionRequest);
  $("translatorSelect").addEventListener("change", renderExecutionRequest);

  $("runBtn").addEventListener("click", runOnce);
  $("resetBtn").addEventListener("click", resetUI);

  $("apiBase").addEventListener("change", () => {
    localStorage.setItem("dsm2cli_api_base", getApiBase());
  });
}

async function init() {
  // API base default
  const saved = localStorage.getItem("dsm2cli_api_base");
  const defaultApi = `http://${window.location.hostname}:8000`;
  $("apiBase").value = saved || defaultApi;

  setupSelectors();

  try {
    await loadAllTemplates();
    setBadge($("templateStatus"), "templates OK", "ok");
  } catch (e) {
    setBadge($("templateStatus"), "falha templates", "bad");
    $("requestPre").textContent = pretty({ error: String(e) });
    $("runBtn").disabled = true;
    return;
  }

  resetUI();
}

document.addEventListener("DOMContentLoaded", init);