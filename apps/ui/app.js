/* dsm2cli UI (presets from /examples) */

function $(id) { return document.getElementById(id); }
function pretty(obj) { return JSON.stringify(obj, null, 2); }

const CACHE = new Map();

async function fetchJson(path) {
  if (CACHE.has(path)) return CACHE.get(path);
  const r = await fetch(path, { cache: "no-store" });
  if (!r.ok) throw new Error(`fetch ${path}: HTTP ${r.status}`);
  const j = await r.json();
  CACHE.set(path, j);
  return j;
}

function defaultApiBase() {
  const saved = localStorage.getItem("dsm2cli_api_base");
  const dflt = `http://${window.location.hostname}:8000`;
  return saved || dflt;
}

function setCatalogBadge(text, kind) {
  const el = document.getElementById("catalogStatus");
  el.textContent = text;
  el.className = "badge" + (kind ? ` badge-${kind}` : "");
}

function setRespBadge(text, kind) {
  const el = document.getElementById("respStatus");
  el.textContent = text;
  el.className = "badge" + (kind ? ` badge-${kind}` : "");
}

function toProfileFile(nameOrFile) {
  if (!nameOrFile) return "";
  return nameOrFile.endsWith(".json") ? nameOrFile : `${nameOrFile}.json`;
}

function getApiBase() {
  const v = document.getElementById("apiBase").value.trim();
  return v !== "" ? v : defaultApiBase();
}

function getPath(kind, filename) {
  return `/examples/${kind}/${filename}`;
}

function getCatalogPath() {
  return `/examples/catalog.json`;
}

const state = {
  catalog: null,
  vendorFile: null,
  dsmFile: null,
  translatorProfileFile: null,
  translatorTemp: null, // number
  judges: [], // [{ profileFile, temp }]
};

function fillSelect(selectEl, items, placeholder) {
  selectEl.innerHTML = "";
  if (placeholder) {
    const opt = document.createElement("option");
    opt.value = "";
    opt.textContent = placeholder;
    selectEl.appendChild(opt);
  }
  for (const it of items) {
    const opt = document.createElement("option");
    opt.value = it;
    opt.textContent = it;
    selectEl.appendChild(opt);
  }
}

async function refreshTranslatorDetails() {
  if (!state.translatorProfileFile) return;
  const prof = await fetchJson(getPath("llm_profiles", state.translatorProfileFile));
  document.getElementById("trProvider").textContent = prof.provider || "-";
  document.getElementById("trModel").textContent = prof.model || "-";
  const temp = (prof.params || {}).temperature;
  document.getElementById("trTempDefault").textContent = (temp === undefined) ? "-" : String(temp);

  const inp = document.getElementById("translatorTempInput");
  if (inp.value === "" || inp.value === null) {
    inp.value = (temp === undefined) ? "" : String(temp);
  }
  state.translatorTemp = inp.value === "" ? null : Number(inp.value);
}

async function refreshJudgeAddDetails() {
  const f = document.getElementById("judgeAddProfileSelect").value;
  if (!f) return;
  const prof = await fetchJson(getPath("llm_profiles", f));
  document.getElementById("jAddProvider").textContent = prof.provider || "-";
  document.getElementById("jAddModel").textContent = prof.model || "-";
  const temp = (prof.params || {}).temperature;
  document.getElementById("jAddTempDefault").textContent = (temp === undefined) ? "-" : String(temp);

  const inp = document.getElementById("judgeAddTempInput");
  if (inp.value === "" || inp.value === null) {
    inp.value = (temp === undefined) ? "" : String(temp);
  }
}

function updateJudgeCountHint() {
  document.getElementById("judgeCountHint").textContent = `${state.judges.length} / 5`;
  document.getElementById("addJudgeBtn").disabled = state.judges.length >= 5;
}

async function renderJudgesList() {
  const wrap = document.getElementById("judgesList");
  wrap.innerHTML = "";

  updateJudgeCountHint();

  if (state.judges.length === 0) {
    const d = document.createElement("div");
    d.className = "small";
    d.textContent = "Sem juízes. Adicione pelo menos 1 para executar.";
    wrap.appendChild(d);
    return;
  }

  for (let i = 0; i < state.judges.length; i++) {
    const item = state.judges[i];

    const box = document.createElement("div");
    box.className = "judge-item";

    const head = document.createElement("div");
    head.className = "judge-head";

    const title = document.createElement("b");
    title.textContent = `judge${i + 1}`;
    head.appendChild(title);

    const rm = document.createElement("button");
    rm.className = "btn btn-danger";
    rm.type = "button";
    rm.textContent = "Remove";
    rm.style.width = "92px";
    rm.onclick = () => {
      state.judges.splice(i, 1);
      renderJudgesList();
      buildAndRenderRequest();
    };
    head.appendChild(rm);

    box.appendChild(head);

    const row = document.createElement("div");
    row.className = "row";
    row.style.gridTemplateColumns = "1fr 1fr";
    row.style.gap = "8px";

    const selWrap = document.createElement("div");
    const lab1 = document.createElement("label");
    lab1.textContent = "Profile";
    const sel = document.createElement("select");
    sel.innerHTML = document.getElementById("judgeAddProfileSelect").innerHTML;
    sel.value = item.profileFile;
    sel.onchange = async () => {
      item.profileFile = sel.value;
      const prof = await fetchJson(getPath("llm_profiles", item.profileFile));
      const t = (prof.params || {}).temperature;
      item.temp = (t === undefined) ? null : Number(t);
      tempInp.value = item.temp === null ? "" : String(item.temp);
      await renderJudgesList();
      buildAndRenderRequest();
    };
    selWrap.appendChild(lab1);
    selWrap.appendChild(sel);

    const tmpWrap = document.createElement("div");
    const lab2 = document.createElement("label");
    lab2.textContent = "Temperature (override)";
    const tempInp = document.createElement("input");
    tempInp.type = "number";
    tempInp.step = "0.1";
    tempInp.min = "0";
    tempInp.max = "2";
    tempInp.value = item.temp === null ? "" : String(item.temp);
    tempInp.oninput = () => {
      item.temp = tempInp.value === "" ? null : Number(tempInp.value);
      buildAndRenderRequest();
    };
    tmpWrap.appendChild(lab2);
    tmpWrap.appendChild(tempInp);

    row.appendChild(selWrap);
    row.appendChild(tmpWrap);

    box.appendChild(row);

    const kvs = document.createElement("div");
    kvs.className = "kvs";
    kvs.style.marginTop = "8px";

    const prof = await fetchJson(getPath("llm_profiles", item.profileFile));
    const p = prof.provider || "-";
    const m = prof.model || "-";
    const t = (prof.params || {}).temperature;

    kvs.innerHTML = `
      <div><span>provider</span><code>${p}</code></div>
      <div><span>model</span><code>${m}</code></div>
      <div><span>profile.temperature</span><code>${(t===undefined) ? "-" : t}</code></div>
    `;
    box.appendChild(kvs);

    wrap.appendChild(box);
  }
}

async function applyPipeline() {
  const pf = document.getElementById("pipelineSelect").value;
  if (!pf) return;

  const pipe = await fetchJson(getPath("pipelines", pf));
  const trFile = toProfileFile(pipe.translator_profile);
  const jFile = toProfileFile(pipe.judge_profile);
  const n = Number(pipe.judges || 1);

  document.getElementById("translatorProfileSelect").value = trFile;
  state.translatorProfileFile = trFile;
  document.getElementById("translatorTempInput").value = "";
  await refreshTranslatorDetails();

  state.judges = [];
  const profJ = await fetchJson(getPath("llm_profiles", jFile));
  const jt = (profJ.params || {}).temperature;
  for (let i = 0; i < Math.min(5, n); i++) {
    state.judges.push({ profileFile: jFile, temp: (jt===undefined) ? null : Number(jt) });
  }

  await renderJudgesList();
  buildAndRenderRequest();
}

async function buildExecutionRequest() {
  const device = await fetchJson(getPath("vendors", state.vendorFile));
  const dsm = await fetchJson(getPath("dsms", state.dsmFile));

  const trProf = await fetchJson(getPath("llm_profiles", state.translatorProfileFile));
  const trTemp = state.translatorTemp;

  const translator = { role: "translator", provider: trProf.provider, model: trProf.model, params: {} };
  if (trTemp !== null && !Number.isNaN(trTemp)) translator.params.temperature = trTemp;
  else if ((trProf.params || {}).temperature !== undefined) translator.params.temperature = trProf.params.temperature;

  const judges = [];
  for (let i = 0; i < state.judges.length; i++) {
    const j = state.judges[i];
    const prof = await fetchJson(getPath("llm_profiles", j.profileFile));
    const jj = { role: `judge${i + 1}`, provider: prof.provider, model: prof.model, params: {} };

    const temp = j.temp;
    if (temp !== null && !Number.isNaN(temp)) jj.params.temperature = temp;
    else if ((prof.params || {}).temperature !== undefined) jj.params.temperature = prof.params.temperature;

    judges.push(jj);
  }

  return { device, dsm, translator, judges };
}

async function buildAndRenderRequest() {
  try {
    const req = await buildExecutionRequest();
    document.getElementById("requestJson").value = pretty(req);
    document.getElementById("runBtn").disabled = req.judges.length < 1;
  } catch (e) {
    document.getElementById("requestJson").value = pretty({ error: String(e) });
    document.getElementById("runBtn").disabled = true;
  }
}

async function runOnce() {
  setRespBadge("status: executando…", "warn");
  document.getElementById("respMeta").textContent = "";
  document.getElementById("responseJson").value = "{}";

  try {
    const req = await buildExecutionRequest();
    document.getElementById("requestJson").value = pretty(req);

    const apiBase = getApiBase();
    const r = await fetch(`${apiBase}/v1/translate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(req),
    });
    const data = await r.json();

    const ok = (data.translation && data.translation.status === "ok");
    const st = ok ? "ok" : ((data.translation && data.translation.status) ? data.translation.status : "unknown");
    setRespBadge(`status: ${st}`, ok ? "ok" : "bad");

    document.getElementById("respMeta").textContent = data.request_id ? `request_id: ${data.request_id}` : "";
    document.getElementById("responseJson").value = pretty(data);

    // summary panel
    renderSummary(data);
  } catch (e) {
    setRespBadge("status: erro", "bad");
    document.getElementById("responseJson").value = pretty({ error: String(e) });
  }
}


function fmt(n, digits=2) {
  if (n === null || n === undefined) return "-";
  if (typeof n === "number") return n.toFixed(digits);
  return String(n);
}
function fmtInt(n) {
  if (n === null || n === undefined) return "-";
  return String(Math.trunc(Number(n)));
}
function safe(obj, path, dflt=null) {
  try {
    let cur = obj;
    for (const k of path) cur = cur[k];
    return (cur === undefined) ? dflt : cur;
  } catch {
    return dflt;
  }
}
function usageLine(u) {
  if (!u) return "tokens: -";
  const p = (u.prompt_tokens ?? "-");
  const c = (u.completion_tokens ?? "-");
  const t = (u.total_tokens ?? "-");
  return `tokens: prompt=${p} completion=${c} total=${t}`;
}
function getTemp(spec) {
  const t = spec && spec.params ? spec.params.temperature : undefined;
  return (t === undefined || t === null) ? "-" : String(t);
}
function computeOverallVerdict(resp) {
  const s = resp && resp.summary;
  if (!s) return "-";
  const c = safe(s, ["correct", "count"], 0);
  const ic = safe(s, ["incorrect", "count"], 0);
  if (c > ic) return "correct";
  if (ic > c) return "incorrect";
  return "-";
}

function renderSummary(resp) {
  // General
  const verdict = computeOverallVerdict(resp);
  const maj = safe(resp, ["policy", "majority_threshold"], null);
  const totalTokens = safe(resp, ["tokens_usage", "total", "total_tokens"], null);

  const trMs = safe(resp, ["timing_ms", "translator"], null);
  const judMs = safe(resp, ["timing_ms", "total_judging"], null);
  const totalMs = (trMs !== null && judMs !== null) ? (Number(trMs) + Number(judMs)) : null;

  const totalTps = safe(resp, ["tokens_per_sec", "total"], null);

  const elVerd = document.getElementById("sumVerdict");
  const elMaj = document.getElementById("sumMajority");
  const elTok = document.getElementById("sumTokens");
  const elMs = document.getElementById("sumTimeMs");
  const elTps = document.getElementById("sumTps");
  const wrap = document.getElementById("summaryRoles");

  if (!elVerd || !wrap) return; // UI sem Summary

  elVerd.textContent = verdict;
  elMaj.textContent = (maj === null) ? "-" : String(maj);
  elTok.textContent = (totalTokens === null) ? "-" : String(totalTokens);
  elMs.textContent = (totalMs === null) ? "-" : fmtInt(totalMs);
  elTps.textContent = (totalTps === null) ? "-" : fmt(totalTps, 2);

  wrap.innerHTML = "";

  if (!resp || typeof resp !== "object") {
    wrap.innerHTML = `<div class="small">Sem resposta.</div>`;
    return;
  }

  // Translator block
  const tr = safe(resp, ["input", "translator"], null);
  const trUsage = safe(resp, ["tokens_usage", "translator"], null);
  const trTps = safe(resp, ["tokens_per_sec", "translator"], null);
  const trTime = safe(resp, ["timing_ms", "translator"], null);

  if (tr) {
    const div = document.createElement("div");
    div.className = "judge-item";
    div.innerHTML = `
      <div class="judge-head">
        <b>Translator</b>
        <span class="badge">provider=${tr.provider || "-"} model=${tr.model || "-"}</span>
      </div>
      <div class="kvs">
        <div><span>temperature</span><code>${getTemp(tr)}</code></div>
        <div><span>time_ms</span><code>${fmtInt(trTime)}</code></div>
        <div><span>${usageLine(trUsage)}</span><code></code></div>
        <div><span>tokens/sec</span><code>${fmt(trTps, 2)}</code></div>
      </div>
    `;
    wrap.appendChild(div);
  }

  // Judges blocks
  const judges = safe(resp, ["input", "judges"], []) || [];
  const votes = resp.votes || [];

  for (const j of judges) {
    const role = j.role || "-";
    const vote = votes.find(v => v.judge_role === role);
    const verdictJ = vote ? vote.verdict : "-";
    const types = (vote && vote.incorrect_types) ? vote.incorrect_types : [];
    const findings = (vote && vote.findings) ? vote.findings : [];

    const jUsage = safe(resp, ["tokens_usage", "judges", role], null);
    const jTps = safe(resp, ["tokens_per_sec", "judges", role], null);
    const jTime = safe(resp, ["timing_ms", "judges", role], null);

    const typesText = (types && types.length) ? types.join(", ") : "-";
    const findingText = (findings && findings.length) ? (findings[0].details || findings[0].type || "") : "";

    const div = document.createElement("div");
    div.className = "judge-item";
    div.innerHTML = `
      <div class="judge-head">
        <b>${role}</b>
        <span class="badge">verdict=${verdictJ}</span>
      </div>

      <div class="small" style="margin-bottom:6px;">
        provider=${j.provider || "-"} · model=${j.model || "-"} · temperature=${getTemp(j)}
      </div>

      <div class="kvs">
        <div><span>error_types</span><code>${typesText}</code></div>
        <div><span>time_ms</span><code>${fmtInt(jTime)}</code></div>
        <div><span>${usageLine(jUsage)}</span><code></code></div>
        <div><span>tokens/sec</span><code>${fmt(jTps, 2)}</code></div>
      </div>

      ${findingText ? `<div class="hint"><b>finding:</b> ${findingText}</div>` : ``}
    `;
    wrap.appendChild(div);
  }

  if (!judges.length) {
    wrap.innerHTML = `<div class="small">Sem judges no request.</div>`;
  }
}


async function init() {
  document.getElementById("apiBase").value = defaultApiBase();
  document.getElementById("apiBase").addEventListener("change", () => {
    localStorage.setItem("dsm2cli_api_base", getApiBase());
  });

  try {
    const catalog = await fetchJson(getCatalogPath());
    state.catalog = catalog;
    setCatalogBadge("catalog: ok", "ok");

    fillSelect(document.getElementById("vendorSelect"), catalog.vendors || [], null);
    fillSelect(document.getElementById("dsmSelect"), catalog.dsms || [], null);
    fillSelect(document.getElementById("translatorProfileSelect"), catalog.llm_profiles || [], null);
    fillSelect(document.getElementById("judgeAddProfileSelect"), catalog.llm_profiles || [], null);
    fillSelect(document.getElementById("pipelineSelect"), catalog.pipelines || [], "(nenhum)");

    state.vendorFile = (catalog.vendors || [])[0] || null;
    state.dsmFile = (catalog.dsms || [])[0] || null;

    const profs = catalog.llm_profiles || [];
    const trDefault = profs.includes("gemini_25_flash.json") ? "gemini_25_flash.json" : (profs[0] || null);
    state.translatorProfileFile = trDefault;

    const jDefault = profs.includes("deepseek_chat.json") ? "deepseek_chat.json" : (profs[0] || null);

    document.getElementById("vendorSelect").value = state.vendorFile || "";
    document.getElementById("dsmSelect").value = state.dsmFile || "";
    document.getElementById("translatorProfileSelect").value = state.translatorProfileFile || "";
    document.getElementById("judgeAddProfileSelect").value = jDefault || "";

    if (jDefault) {
      const jp = await fetchJson(getPath("llm_profiles", jDefault));
      const jt = (jp.params || {}).temperature;
      state.judges = [{ profileFile: jDefault, temp: (jt===undefined) ? null : Number(jt) }];
    }

    const pipes = catalog.pipelines || [];
    const pDefault = pipes.includes("baseline_1judge.json") ? "baseline_1judge.json" : (pipes[0] || "");
    document.getElementById("pipelineSelect").value = pDefault;

    document.getElementById("vendorSelect").addEventListener("change", async () => {
      state.vendorFile = document.getElementById("vendorSelect").value;
      await buildAndRenderRequest();
    });

    document.getElementById("dsmSelect").addEventListener("change", async () => {
      state.dsmFile = document.getElementById("dsmSelect").value;
      await buildAndRenderRequest();
    });

    document.getElementById("translatorProfileSelect").addEventListener("change", async () => {
      state.translatorProfileFile = document.getElementById("translatorProfileSelect").value;
      document.getElementById("translatorTempInput").value = "";
      await refreshTranslatorDetails();
      await buildAndRenderRequest();
    });

    document.getElementById("translatorTempInput").addEventListener("input", async () => {
      const v = document.getElementById("translatorTempInput").value;
      state.translatorTemp = v === "" ? null : Number(v);
      await buildAndRenderRequest();
    });

    document.getElementById("judgeAddProfileSelect").addEventListener("change", async () => {
      document.getElementById("judgeAddTempInput").value = "";
      await refreshJudgeAddDetails();
    });

    document.getElementById("addJudgeBtn").addEventListener("click", async () => {
      if (state.judges.length >= 5) return;
      const f = document.getElementById("judgeAddProfileSelect").value;
      if (!f) return;

      const prof = await fetchJson(getPath("llm_profiles", f));
      const defT = (prof.params || {}).temperature;
      const v = document.getElementById("judgeAddTempInput").value;
      const temp = v === "" ? ((defT===undefined) ? null : Number(defT)) : Number(v);

      state.judges.push({ profileFile: f, temp });
      await renderJudgesList();
      await buildAndRenderRequest();
    });

    document.getElementById("clearJudgesBtn").addEventListener("click", async () => {
      state.judges = [];
      await renderJudgesList();
      await buildAndRenderRequest();
    });

    document.getElementById("applyPipelineBtn").addEventListener("click", applyPipeline);
    document.getElementById("buildBtn").addEventListener("click", buildAndRenderRequest);
    document.getElementById("runBtn").addEventListener("click", runOnce);

    await refreshTranslatorDetails();
    await refreshJudgeAddDetails();
    await renderJudgesList();
    await buildAndRenderRequest();

    setRespBadge("status: pronto", "");
    document.getElementById("responseJson").value = "{}";

  } catch (e) {
    setCatalogBadge("catalog: erro", "bad");
    document.getElementById("requestJson").value = pretty({
      error: String(e),
      hint: "Gere /examples/catalog.json rodando: python -m scripts.build_ui_catalog"
    });
    document.getElementById("runBtn").disabled = true;
  }
}

document.addEventListener("DOMContentLoaded", init);
