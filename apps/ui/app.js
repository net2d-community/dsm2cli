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
  const el = $("catalogStatus");
  el.textContent = text;
  el.className = "badge" + (kind ? ` badge-${kind}` : "");
}

function setBadge(el, text, kind) {
  el.textContent = text;
  el.className = "badge" + (kind ? ` badge-${kind}` : "");
}

function toProfileFile(nameOrFile) {
  if (!nameOrFile) return "";
  return nameOrFile.endsWith(".json") ? nameOrFile : `${nameOrFile}.json`;
}

function getApiBase() {
  const v = $("apiBase").value.trim();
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

function fmt(n, digits=2) {
  if (n === null || n === undefined) return "-";
  if (typeof n === "number") return n.toFixed(digits);
  return String(n);
}

function fmtInt(n) {
  if (n === null || n === undefined) return "-";
  return String(Math.trunc(Number(n)));
}

function getTemp(spec) {
  const t = spec && spec.params ? spec.params.temperature : undefined;
  return (t === undefined || t === null) ? "-" : String(t);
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

function computeOverallVerdict(resp) {
  const s = resp && resp.summary;
  if (!s) return "-";
  const c = safe(s, ["correct", "count"], 0);
  const ic = safe(s, ["incorrect", "count"], 0);
  if (c > ic) return "correct";
  if (ic > c) return "incorrect";
  return "-";
}

function verdictKind(v) {
  if (v === "correct") return "ok";
  if (v === "incorrect") return "bad";
  return "warn";
}

function renderSummary(resp) {
  const st = safe(resp, ["translation", "status"], "-");
  setBadge($("sumTranslationBadge"), `translation: ${st}`, st === "ok" ? "ok" : (st === "unsupported" ? "bad" : "warn"));
  $("respMeta").textContent = resp.request_id ? `request_id: ${resp.request_id}` : "";

  $("sumVerdict").textContent = computeOverallVerdict(resp);

  const maj = safe(resp, ["policy", "majority_threshold"], null);
  $("sumMajority").textContent = (maj === null) ? "-" : String(maj);

  const totalTokens = safe(resp, ["tokens_usage", "total", "total_tokens"], null);
  $("sumTokens").textContent = (totalTokens === null) ? "-" : String(totalTokens);

  const trMs = safe(resp, ["timing_ms", "translator"], null);
  const judMs = safe(resp, ["timing_ms", "total_judging"], null);
  const totalMs = (trMs !== null && judMs !== null) ? (Number(trMs) + Number(judMs)) : null;
  $("sumTimeMs").textContent = (totalMs === null) ? "-" : fmtInt(totalMs);

  const totalTps = safe(resp, ["tokens_per_sec", "total"], null);
  $("sumTps").textContent = (totalTps === null) ? "-" : fmt(totalTps, 2);

  // Translator
  const tr = safe(resp, ["input", "translator"], null);
  $("trSumProvider").textContent = tr ? (tr.provider || "-") : "-";
  $("trSumModel").textContent = tr ? (tr.model || "-") : "-";
  $("trSumTemp").textContent = tr ? getTemp(tr) : "-";
  $("trSumTokens").textContent = fmtInt(safe(resp, ["tokens_usage", "translator", "total_tokens"], null));
  $("trSumTime").textContent = fmtInt(safe(resp, ["timing_ms", "translator"], null));
  $("trSumTps").textContent = fmt(safe(resp, ["tokens_per_sec", "translator"], null), 2);

  // Judges accordion
  const wrap = $("judgesSummary");
  wrap.innerHTML = "";

  const judges = safe(resp, ["input", "judges"], []) || [];
  const votes = resp.votes || [];

  if (!judges.length) {
    wrap.innerHTML = `<div class="small">Sem judges no request.</div>`;
    return;
  }

  for (const j of judges) {
    const role = j.role || "-";
    const vote = votes.find(v => v.judge_role === role);
    const v = vote ? vote.verdict : "-";
    const kind = verdictKind(v);

    const types = (vote && vote.incorrect_types) ? vote.incorrect_types : [];
    const findings = (vote && vote.findings) ? vote.findings : [];

    const tokens = safe(resp, ["tokens_usage", "judges", role, "total_tokens"], null);
    const tms = safe(resp, ["timing_ms", "judges", role], null);
    const tps = safe(resp, ["tokens_per_sec", "judges", role], null);

    const typesText = (types && types.length) ? types.join(", ") : "-";

    let findingsHtml = "<div class='small'>Sem findings.</div>";
    if (findings && findings.length) {
      const items = findings.map(f => `<li>${(f.details || f.type || "").toString()}</li>`).join("");
      findingsHtml = `<ul class="mono">${items}</ul>`;
    }

    const d = document.createElement("details");
    d.open = true;

    d.innerHTML = `
      <summary>
        <span><b>${role}</b> <span class="badge badge-${kind}">${v}</span></span>
        <span class="small nowrap">${j.provider || "-"} / ${j.model || "-"}</span>
      </summary>

      <div class="kvs" style="margin-top:8px;">
        <div><span>temperature</span><code>${getTemp(j)}</code></div>
        <div><span>error_types</span><code>${typesText}</code></div>
        <div><span>tokens</span><code>${fmtInt(tokens)}</code></div>
        <div><span>time ms</span><code>${fmtInt(tms)}</code></div>
        <div><span>tokens/sec</span><code>${fmt(tps, 2)}</code></div>
      </div>

      <div class="line"></div>
      <div>
        <div class="mono"><b>Findings</b></div>
        ${findingsHtml}
      </div>
    `;
    wrap.appendChild(d);
  }
}

// ------- existing UI logic (unchanged) -------

async function refreshTranslatorDetails() {
  if (!state.translatorProfileFile) return;
  const prof = await fetchJson(getPath("llm_profiles", state.translatorProfileFile));
  $("trProvider").textContent = prof.provider || "-";
  $("trModel").textContent = prof.model || "-";
  const temp = (prof.params || {}).temperature;
  $("trTempDefault").textContent = (temp === undefined) ? "-" : String(temp);

  const inp = $("translatorTempInput");
  if (inp.value === "" || inp.value === null) {
    inp.value = (temp === undefined) ? "" : String(temp);
  }
  state.translatorTemp = inp.value === "" ? null : Number(inp.value);
}

async function refreshJudgeAddDetails() {
  const f = $("judgeAddProfileSelect").value;
  if (!f) return;
  const prof = await fetchJson(getPath("llm_profiles", f));
  $("jAddProvider").textContent = prof.provider || "-";
  $("jAddModel").textContent = prof.model || "-";
  const temp = (prof.params || {}).temperature;
  $("jAddTempDefault").textContent = (temp === undefined) ? "-" : String(temp);

  const inp = $("judgeAddTempInput");
  if (inp.value === "" || inp.value === null) {
    inp.value = (temp === undefined) ? "" : String(temp);
  }
}

function updateJudgeCountHint() {
  $("judgeCountHint").textContent = `${state.judges.length} / 5`;
  $("addJudgeBtn").disabled = state.judges.length >= 5;
}

async function renderJudgesList() {
  const wrap = $("judgesList");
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
    sel.innerHTML = $("judgeAddProfileSelect").innerHTML;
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
  const pf = $("pipelineSelect").value;
  if (!pf) return;

  const pipe = await fetchJson(getPath("pipelines", pf));
  const trFile = toProfileFile(pipe.translator_profile);
  const jFile = toProfileFile(pipe.judge_profile);
  const n = Number(pipe.judges || 1);

  $("translatorProfileSelect").value = trFile;
  state.translatorProfileFile = trFile;
  $("translatorTempInput").value = "";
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
    $("requestJson").value = pretty(req);
    $("runBtn").disabled = req.judges.length < 1;
  } catch (e) {
    $("requestJson").value = pretty({ error: String(e) });
    $("runBtn").disabled = true;
  }
}

async function runOnce() {
  $("responseJson").value = "{}";
  setBadge($("sumTranslationBadge"), "translation: running…", "warn");
  $("respMeta").textContent = "";

  try {
    const req = await buildExecutionRequest();
    $("requestJson").value = pretty(req);

    const apiBase = getApiBase();
    const r = await fetch(`${apiBase}/v1/translate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(req),
    });
    const data = await r.json();

    $("responseJson").value = pretty(data);
    renderSummary(data);
  } catch (e) {
    $("responseJson").value = pretty({ error: String(e) });
    setBadge($("sumTranslationBadge"), "translation: error", "bad");
    $("judgesSummary").innerHTML = `<div class="small">Erro: ${String(e)}</div>`;
  }
}

async function init() {
  $("apiBase").value = defaultApiBase();
  $("apiBase").addEventListener("change", () => {
    localStorage.setItem("dsm2cli_api_base", getApiBase());
  });

  try {
    const catalog = await fetchJson(getCatalogPath());
    state.catalog = catalog;
    setCatalogBadge("catalog: ok", "ok");

    fillSelect($("vendorSelect"), catalog.vendors || [], null);
    fillSelect($("dsmSelect"), catalog.dsms || [], null);
    fillSelect($("translatorProfileSelect"), catalog.llm_profiles || [], null);
    fillSelect($("judgeAddProfileSelect"), catalog.llm_profiles || [], null);
    fillSelect($("pipelineSelect"), catalog.pipelines || [], "(nenhum)");

    state.vendorFile = (catalog.vendors || [])[0] || null;
    state.dsmFile = (catalog.dsms || [])[0] || null;

    const profs = catalog.llm_profiles || [];
    const trDefault = profs.includes("gemini_25_flash.json") ? "gemini_25_flash.json" : (profs[0] || null);
    state.translatorProfileFile = trDefault;

    const jDefault = profs.includes("deepseek_chat.json") ? "deepseek_chat.json" : (profs[0] || null);

    $("vendorSelect").value = state.vendorFile || "";
    $("dsmSelect").value = state.dsmFile || "";
    $("translatorProfileSelect").value = state.translatorProfileFile || "";
    $("judgeAddProfileSelect").value = jDefault || "";

    if (jDefault) {
      const jp = await fetchJson(getPath("llm_profiles", jDefault));
      const jt = (jp.params || {}).temperature;
      state.judges = [{ profileFile: jDefault, temp: (jt===undefined) ? null : Number(jt) }];
    }

    const pipes = catalog.pipelines || [];
    const pDefault = pipes.includes("baseline_1judge.json") ? "baseline_1judge.json" : (pipes[0] || "");
    $("pipelineSelect").value = pDefault;

    $("vendorSelect").addEventListener("change", async () => {
      state.vendorFile = $("vendorSelect").value;
      await buildAndRenderRequest();
    });

    $("dsmSelect").addEventListener("change", async () => {
      state.dsmFile = $("dsmSelect").value;
      await buildAndRenderRequest();
    });

    $("translatorProfileSelect").addEventListener("change", async () => {
      state.translatorProfileFile = $("translatorProfileSelect").value;
      $("translatorTempInput").value = "";
      await refreshTranslatorDetails();
      await buildAndRenderRequest();
    });

    $("translatorTempInput").addEventListener("input", async () => {
      const v = $("translatorTempInput").value;
      state.translatorTemp = v === "" ? null : Number(v);
      await buildAndRenderRequest();
    });

    $("judgeAddProfileSelect").addEventListener("change", async () => {
      $("judgeAddTempInput").value = "";
      await refreshJudgeAddDetails();
    });

    $("addJudgeBtn").addEventListener("click", async () => {
      if (state.judges.length >= 5) return;
      const f = $("judgeAddProfileSelect").value;
      if (!f) return;

      const prof = await fetchJson(getPath("llm_profiles", f));
      const defT = (prof.params || {}).temperature;
      const v = $("judgeAddTempInput").value;
      const temp = v === "" ? ((defT===undefined) ? null : Number(defT)) : Number(v);

      state.judges.push({ profileFile: f, temp });
      await renderJudgesList();
      await buildAndRenderRequest();
    });

    $("clearJudgesBtn").addEventListener("click", async () => {
      state.judges = [];
      await renderJudgesList();
      await buildAndRenderRequest();
    });

    $("applyPipelineBtn").addEventListener("click", applyPipeline);
    $("buildBtn").addEventListener("click", buildAndRenderRequest);
    $("runBtn").addEventListener("click", runOnce);

    await refreshTranslatorDetails();
    await refreshJudgeAddDetails();
    await renderJudgesList();
    await buildAndRenderRequest();

    setBadge($("sumTranslationBadge"), "translation: -", "warn");
    $("respMeta").textContent = "";
    $("judgesSummary").innerHTML = `<div class="small">Execute uma tradução para ver o resumo dos juízes.</div>`;

  } catch (e) {
    setCatalogBadge("catalog: erro", "bad");
    $("requestJson").value = pretty({
      error: String(e),
      hint: "Gere /examples/catalog.json rodando: python -m scripts.build_ui_catalog"
    });
    $("runBtn").disabled = true;
  }
}

document.addEventListener("DOMContentLoaded", init);
