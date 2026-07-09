const API_BASE_URL = "http://localhost:8080/api";

const state = {
  accessToken: localStorage.getItem("accessToken"),
  refreshToken: localStorage.getItem("refreshToken"),
  profile: null,
  patients: [],
  selectedPatient: null,
  selectedPatientHistory: [],
  doctorHistory: [],
  dashboardPayload: null,
  currentPrediction: null,
};

const riskLabels = {
  high: "Eleve",
  moderate: "Modere",
  low: "Faible",
  pending: "En attente",
  submitted: "Soumise",
};

const riskClasses = {
  high: "risk-high",
  moderate: "risk-moderate",
  low: "risk-low",
  pending: "risk-pending",
  submitted: "risk-pending",
};

const medicalFields = [
  ["amh",                  "AMH",                 "ng/mL"],
  ["fsh",                  "FSH",                 "mIU/mL"],
  ["lh",                   "LH",                  "mIU/mL"],
  ["fsh_lh",               "Rapport FSH/LH",      ""],
  ["lh_fsh_ratio",         "Rapport LH/FSH",      ""],
  ["prolactin",            "Prolactine PRL",       "ng/mL"],
  ["follicle_left",        "Follicules gauche",    ""],
  ["follicle_right",       "Follicules droit",     ""],
  ["follicle_count",       "Total follicules",     ""],
  ["weight_gain",          "Prise de poids",       "bool"],
  ["hair_growth",          "Pilosite excessive",   "bool"],
  ["skin_darkening",       "Assombrissement peau", "bool"],
  ["pimples",              "Acne / Pimples",       "bool"],
  ["hair_loss",            "Perte de cheveux",     "bool"],
  ["cycle_irregular",      "Cycle irregulier",     "bool"],
  ["rbs",                  "Glycemie RBS",         "mg/dL"],
  ["ultrasound_available", "Echographie ovarienne","bool"],
  ["medical_comment",      "Commentaire medical",  ""],
];

function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function toNumber(value) {
  if (value === null || value === undefined || value === "") return null;
  const numeric = Number(value);
  return Number.isFinite(numeric) ? numeric : null;
}

function selectedValueOrNull(element) {
  if (!element) return null;
  const value = element.value?.trim();
  return value || null;
}

function getHeaders(withJson = true) {
  const headers = {};
  if (withJson) headers["Content-Type"] = "application/json";
  if (state.accessToken) headers.Authorization = `Bearer ${state.accessToken}`;
  return headers;
}

async function apiFetch(path, options = {}) {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers: {
      ...getHeaders(!(options.body instanceof FormData)),
      ...(options.headers || {}),
    },
  });
  const isJson = response.headers.get("content-type")?.includes("application/json");
  const payload = isJson ? await response.json() : await response.text();
  if (!response.ok) {
    const message = payload?.detail || payload?.message || "Erreur API";
    throw new Error(typeof message === "string" ? message : JSON.stringify(message));
  }
  return payload;
}

function navigate(page) {
  document.querySelectorAll(".page").forEach((element) => element.classList.remove("active"));
  document.getElementById(`page-${page}`)?.classList.add("active");
  window.scrollTo(0, 0);
}

function switchAuthTab(tab, button) {
  document.querySelectorAll(".auth-tab").forEach((element) => element.classList.remove("active"));
  button?.classList.add("active");
  document.getElementById("tab-login").style.display = tab === "login" ? "block" : "none";
  document.getElementById("tab-register").style.display = tab === "register" ? "block" : "none";
}

function switchDashboardTab(tab, button) {
  document.querySelectorAll(".tab-pill").forEach((element) => element.classList.remove("active"));
  button?.classList.add("active");
  document.querySelectorAll("#page-dashboard .dashboard-pane").forEach((element) => {
    element.classList.toggle("active", element.id === `dashboard-pane-${tab}`);
  });
}

function switchResultsTab(tab, btn) {
  document.querySelectorAll(".results-tab-pane").forEach((p) => (p.style.display = "none"));
  document.querySelectorAll(".results-tabs-bar .tab-pill").forEach((b) => b.classList.remove("active"));
  document.getElementById("results-tab-" + tab).style.display = "block";
  btn.classList.add("active");
}

function toggleAccordion(btn) {
  const body = btn.nextElementSibling;
  const isOpen = body.classList.contains("open");
  body.classList.toggle("open", !isOpen);
  body.style.display = isOpen ? "none" : "block";
  btn.querySelector(".accordion-arrow").textContent = isOpen ? "▶" : "▼";
}

function showNotif(message) {
  const notif = document.getElementById("notif");
  document.getElementById("notif-msg").textContent = message;
  notif.classList.add("show");
  setTimeout(() => notif.classList.remove("show"), 3500);
}

function doctorId() {
  return state.profile?.id;
}

function calculateAge(dateString) {
  if (!dateString) return "N/A";
  const birth = new Date(dateString);
  const now = new Date();
  let age = now.getFullYear() - birth.getFullYear();
  if (now.getMonth() < birth.getMonth() || (now.getMonth() === birth.getMonth() && now.getDate() < birth.getDate())) age -= 1;
  return age;
}

function formatDate(value) {
  if (!value) return "-";
  return new Date(value).toLocaleDateString("fr-FR", { day: "2-digit", month: "short", year: "numeric" });
}

function formatMetric(value, suffix = "") {
  if (value === null || value === undefined || value === "") return "-";
  if (suffix === "bool" || typeof value === "boolean") {
    if (typeof value === "boolean") return value ? "Oui" : "Non";
    return Number(value) === 1 ? "Oui" : "Non";
  }
  return `${value}${suffix ? ` ${suffix}` : ""}`;
}

function riskBadge(level) {
  return `<span class="risk-badge ${riskClasses[level] || riskClasses.pending}">${escapeHtml(riskLabels[level] || level || "En attente")}</span>`;
}

function getStatusBadge(key, value) {
  const v = parseFloat(value);
  if (isNaN(v)) return "";
  const rules = {
    lh_fsh_ratio:   [(val) => val > 2,   "rouge", (val) => val >= 1.5, "orange"],
    amh:            [(val) => val > 3.5,  "rouge", (val) => val < 1.0,  "orange"],
    fsh:            [(val) => val > 10,   "orange"],
    prolactin:      [(val) => val > 25,   "rouge"],
    rbs:            [(val) => val > 140,  "rouge", (val) => val > 100,  "orange"],
    follicle_count: [(val) => val > 24,   "rouge", (val) => val > 18,   "orange"],
    follicle_left:  [(val) => val > 12,   "rouge"],
    follicle_right: [(val) => val > 12,   "rouge"],
  };
  const rule = rules[key];
  if (!rule) return "";
  for (let i = 0; i < rule.length; i += 2) {
    if (rule[i](v)) {
      const color = rule[i + 1];
      const label = color === "rouge" ? "Hors normes" : "Limite";
      const cls   = color === "rouge" ? "badge-red" : "badge-orange";
      return `<span class="status-badge ${cls}">${label}</span>`;
    }
  }
  return `<span class="status-badge badge-green">Normal</span>`;
}

function syncDoctorBadges() {
  const profile = state.profile;
  const fullName = profile ? `Dr. ${profile.first_name || ""} ${profile.last_name || ""}`.replace(/\s+/g, " ").trim() : "Docteur";
  const initials = profile ? `${(profile.first_name || "D")[0]}${(profile.last_name || "R")[0]}`.toUpperCase() : "DR";
  document.querySelectorAll(".doctor-name").forEach((element) => { element.textContent = fullName; });
  document.querySelectorAll(".doctor-avatar").forEach((element) => { element.textContent = initials; });
  document.querySelectorAll(".simple-nav").forEach((nav) => {
    nav.innerHTML = `
      <div class="nav-logo" onclick="navigate('dashboard')">
        <div class="logo-mark logo-mark--nav"><img src="logogyn.png" alt="Logo NissaIA"></div>
        <div class="nav-logo-text">Nissa<span>IA</span></div>
      </div>
      <div class="nav-actions">
        <div class="doctor-badge doctor-badge--clickable" onclick="openDoctorProfile()">
          <div class="doctor-avatar">${initials}</div><span class="doctor-name">${escapeHtml(fullName)}</span>
        </div>
      </div>`;
  });
}

function saveSession(payload) {
  state.accessToken = payload.access;
  state.refreshToken = payload.refresh;
  state.profile = payload.user;
  localStorage.setItem("accessToken", payload.access);
  localStorage.setItem("refreshToken", payload.refresh);
  syncDoctorBadges();
}

function clearSession() {
  Object.assign(state, {
    accessToken: null, refreshToken: null, profile: null,
    patients: [], selectedPatient: null, selectedPatientHistory: [],
    doctorHistory: [], dashboardPayload: null, currentPrediction: null,
  });
  localStorage.removeItem("accessToken");
  localStorage.removeItem("refreshToken");
}

async function hydrateSession() {
  if (!state.accessToken) { navigate("auth"); return; }
  try {
    state.profile = await apiFetch("/auth/profile");
    syncDoctorBadges();
    await Promise.all([loadDashboard(), loadDoctorHistory()]);
    navigate("dashboard");
  } catch (error) {
    clearSession();
    navigate("auth");
  }
}

async function doLogin() {
  try {
    const payload = await apiFetch("/auth/login", {
      method: "POST",
      body: JSON.stringify({
        email: document.getElementById("login-email").value.trim(),
        password: document.getElementById("login-pwd").value,
      }),
    });
    saveSession(payload);
    await Promise.all([loadDashboard(), loadDoctorHistory()]);
    showNotif("Connexion reussie.");
    navigate("dashboard");
  } catch (error) { showNotif(error.message); }
}

async function doRegister() {
  try {
    const payload = await apiFetch("/auth/register", {
      method: "POST",
      body: JSON.stringify({
        first_name: document.getElementById("register-first-name").value.trim(),
        last_name: document.getElementById("register-last-name").value.trim(),
        specialty: document.getElementById("register-specialty").value.trim(),
        rpps: document.getElementById("register-rpps").value.trim(),
        email: document.getElementById("register-email").value.trim(),
        password: document.getElementById("register-password").value,
        clinic_name: "NissaIA Clinic",
      }),
    });
    saveSession(payload);
    await Promise.all([loadDashboard(), loadDoctorHistory()]);
    navigate("dashboard");
  } catch (error) { showNotif(error.message); }
}

function doLogout() { clearSession(); navigate("auth"); }

async function createPatient(event) {
  event.preventDefault();
  try {
    const payload = await apiFetch("/patients", {
      method: "POST",
      body: JSON.stringify({
        doctor_id: doctorId(),
        first_name: document.getElementById("np-prenom").value.trim(),
        last_name: document.getElementById("np-nom").value.trim(),
        date_of_birth: document.getElementById("np-dob").value,
        blood_group: selectedValueOrNull(document.getElementById("np-blood")),
        marital_status: selectedValueOrNull(document.getElementById("np-marital-status")),
        region: document.getElementById("np-region").value.trim() || null,
        city: document.getElementById("np-city").value.trim() || null,
        profession: document.getElementById("np-profession").value.trim() || null,
        wants_pregnancy: selectedValueOrNull(document.getElementById("np-wants-pregnancy")),
        children_count: toNumber(document.getElementById("np-children-count").value),
        infertility_history: selectedValueOrNull(document.getElementById("np-infertility-history")),
        irregular_cycles: selectedValueOrNull(document.getElementById("np-irregular-cycles")),
        antecedents: document.getElementById("np-antecedents").value.trim(),
        consultation_reason: document.getElementById("np-motif").value.trim(),
      }),
    });
    await loadDashboard();
    await openPatient(payload.id);
  } catch (error) { showNotif(error.message); }
}

async function loadDashboard() {
  if (!state.profile) return;
  const [stats, patients] = await Promise.all([
    apiFetch(`/dashboard/${state.profile.id}`),
    apiFetch(`/patients?doctor_id=${state.profile.id}`),
  ]);
  const histories = await Promise.all(patients.map((p) => apiFetch(`/patients/${p.id}/history`).catch(() => [])));
  state.patients = patients.map((patient, index) => {
    const latest = histories[index]?.[0];
    return {
      ...patient,
      score: latest ? Math.round(latest.probability * 100) : null,
      risk_level: latest?.risk_level || "pending",
      lastAnalysis: latest ? formatDate(latest.analyzed_at) : "-",
    };
  });
  state.dashboardPayload = stats;
  renderPatients(state.patients);
  renderDashboard(stats);
}

function renderPatients(list) {
  const tbody = document.getElementById("patients-tbody");
  if (!tbody) return;
  tbody.innerHTML = list.length
    ? list.map((patient) => {
        const id = JSON.stringify(patient.id);
        return `<tr>
          <td><div class="patient-name-cell"><div class="patient-avatar">${escapeHtml((patient.first_name||"P")[0])}${escapeHtml((patient.last_name||"T")[0])}</div><div><div class="patient-name">${escapeHtml(patient.first_name)} ${escapeHtml(patient.last_name)}</div><div class="patient-id">${escapeHtml(patient.medical_record_number)}</div></div></div></td>
          <td>${calculateAge(patient.date_of_birth)} ans</td>
          <td>${escapeHtml(patient.lastAnalysis||"-")}</td>
          <td>${patient.score!=null?`${patient.score}%`:"-"}</td>
          <td>${riskBadge(patient.risk_level)}</td>
          <td><div class="action-btns"><button class="btn btn-outline btn-sm" onclick='openPatient(${id})'>Dossier</button><button class="btn btn-teal btn-sm" onclick='startAnalysisForPatient(${id})'>Analyser</button></div></td>
        </tr>`;
      }).join("")
    : `<tr><td colspan="6">Aucune patiente enregistree.</td></tr>`;
}

function filterPatients(query) {
  const q = query.toLowerCase();
  renderPatients(state.patients.filter((p) => `${p.first_name} ${p.last_name} ${p.medical_record_number}`.toLowerCase().includes(q)));
}

function renderDashboard(stats) {
  document.getElementById("stat-total-patients").textContent = stats.total_patients ?? 0;
  document.getElementById("stat-total-analyses").textContent = stats.total_analyses ?? 0;
  document.getElementById("stat-high-risk").textContent = stats.high_risk_cases ?? 0;
  document.getElementById("dashboard-subtitle").textContent = `${new Date().toLocaleDateString("fr-FR")} - ${state.profile?.clinic_name || "NissaIA"}`;
  if (!window.AppUI) return;
  const kpis = stats.kpis || {};
  AppUI.mountKpis("dashboard-kpi-grid", [
    { icon: "PAT",  value: kpis.total_patients ?? stats.total_patients ?? 0, label: "Total patientes",    trend: "Cohorte" },
    { icon: "SOPK", value: kpis.pcos_diagnoses ?? stats.high_risk_cases ?? 0, label: "Diagnostics SOPK", trend: "Modele PKL" },
    { icon: "IMC",  value: kpis.average_bmi ?? 0,  label: "IMC moyen",  trend: "Profil" },
    { icon: "AGE",  value: kpis.average_age ?? 0,  label: "Age moyen",  trend: "Cohorte" },
  ]);
  const charts = stats.charts || {};
  AppUI.drawLineChart("chart-consultations",   charts.monthly_consultations || []);
  AppUI.drawDonutChart("chart-pcos-split",     charts.pcos_split || []);
  AppUI.drawBarChart("chart-age-distribution", charts.age_distribution || []);
  AppUI.drawBarChart("chart-hormones",         charts.hormone_distribution || []);
  AppUI.mountMiniList("recommendation-stat-list", (charts.recommendation_stats||[]).map((i)=>({title:i.label,value:String(i.value)})), "Aucune recommandation.");
  const doctor = stats.doctor_insights || {};
  AppUI.mountKpis("doctor-kpi-grid", [
    { icon: "PAT",   value: doctor.total_followed_patients ?? state.patients.length, label: "Patientes suivies",    trend: "Personnel" },
    { icon: "DX",    value: doctor.diagnoses_made ?? stats.total_analyses ?? 0,     label: "Diagnostics realises", trend: "Activite" },
    { icon: "SCORE", value: doctor.average_score ?? 0,                              label: "Score moyen",          trend: "Risque" },
  ]);
  AppUI.drawLineChart("chart-doctor-activity", doctor.monthly_activity || []);
  AppUI.drawDonutChart("chart-case-mix",       doctor.case_mix || []);
  AppUI.mountMiniList("doctor-recent-patients", (doctor.recent_patients||[]).map((i)=>({title:i.name,subtitle:i.region,value:formatDate(i.created_at)})), "Aucune patiente recente.");
  renderDoctorHistoryCards("doctor-recent-history");
}

async function openPatient(patientId) {
  try {
    const [patient, history] = await Promise.all([apiFetch(`/patients/${patientId}`), apiFetch(`/patients/${patientId}/history`)]);
    state.selectedPatient = patient;
    state.selectedPatientHistory = history;
    state.currentPrediction = history[0] ? normalizeHistoryPrediction(history[0]) : null;
    renderPatientDetails();
    navigate("patient");
    return true;
  } catch (error) { showNotif(error.message); return false; }
}

async function startAnalysisForPatient(patientId) {
  if (await openPatient(patientId)) { resetClinicalForm(); navigate("import"); }
}

function normalizeHistoryPrediction(analysis) {
  return {
    ...analysis,
    engineered_features: analysis.features || analysis.engineered_features || {},
    xai: analysis.xai_payload || analysis.xai || {},
    clinical_rules: analysis.clinical_rules || {},
    treatment_plan: { recommendations: analysis.treatment_recommendations || [] },
  };
}

function renderPatientDetails() {
  const patient = state.selectedPatient;
  if (!patient) return;
  document.getElementById("ph-avatar").textContent = `${(patient.first_name||"P")[0]}${(patient.last_name||"T")[0]}`.toUpperCase();
  document.getElementById("ph-name").textContent = `${patient.first_name} ${patient.last_name}`;
  document.getElementById("ph-age").textContent = `${calculateAge(patient.date_of_birth)} ans`;
  document.getElementById("ph-id").textContent = patient.medical_record_number || "-";
  document.getElementById("analysis-patient-name").textContent = `${patient.first_name} ${patient.last_name}`;
  const latest = state.selectedPatientHistory[0];
  const risk = latest?.risk_level || "pending";
  const riskEl = document.getElementById("ph-risk-badge");
  riskEl.className = `risk-badge ${riskClasses[risk] || riskClasses.pending}`;
  riskEl.textContent = latest ? `Risque ${riskLabels[risk]}` : "Aucune analyse";
  renderPatientSummary();
  renderPatientHistory();
  renderPatientAnalysisOverview();
}

function renderPatientSummary() {
  const patient = state.selectedPatient;
  const blocks = [
    ["Identite",  [["Age", `${calculateAge(patient.date_of_birth)} ans`], ["Dossier", patient.medical_record_number], ["Region", patient.region||"-"], ["Ville", patient.city||"-"]]],
    ["Fertilite", [["Desir grossesse", patient.wants_pregnancy||"-"], ["Enfants", patient.children_count??"0"], ["Infertilite", patient.infertility_history||"-"], ["Cycles irreguliers", patient.irregular_cycles||"-"]]],
    ["Contexte",  [["Profession", patient.profession||"-"], ["Statut marital", patient.marital_status||"-"], ["Antecedents", patient.antecedents||"-"], ["Motif", patient.consultation_reason||"-"]]],
  ];
  document.getElementById("patient-info-body").innerHTML = blocks.map(([title, rows]) => `
    <article class="patient-summary-card"><div class="patient-summary-title">${escapeHtml(title)}</div>
    ${rows.map(([label, value]) => `<div class="info-row"><span class="info-key">${escapeHtml(label)}</span><span class="info-val">${escapeHtml(value)}</span></div>`).join("")}
    </article>`).join("");
}

function renderPatientHistory() {
  if (!window.AppUI) return;
  AppUI.mountHistoryCards("patient-history", state.selectedPatientHistory.map((item) => ({
    title: `Analyse SOPK ${Math.round(item.probability * 100)}%`,
    subtitle: item.model_version,
    date: formatDate(item.analyzed_at),
    score: `${Math.round(item.probability * 100)}%`,
    badge: riskLabels[item.risk_level],
    riskClass: riskClasses[item.risk_level],
    onClick: `openAnalysisFromHistory(${JSON.stringify(item.id)})`,
  })), { emptyMessage: "Aucune analyse." });
}

function renderPatientAnalysisOverview() {
  const latest = state.selectedPatientHistory[0];
  const bio = document.getElementById("patient-latest-bio-results");
  const factors = document.getElementById("patient-ai-factors");
  if (!latest) {
    document.getElementById("patient-latest-analysis-date").textContent = "Aucune analyse";
    document.getElementById("patient-ai-score-chip").textContent = "Score : -";
    document.getElementById("patient-ai-score-value").textContent = "-";
    document.getElementById("patient-ai-score-ring").setAttribute("stroke-dashoffset", "339.3");
    bio.innerHTML = `<div class="patient-bio-grid-empty">Aucun resultat biologique enregistre.</div>`;
    factors.innerHTML = `<div class="factors-title">Aucune explication disponible</div>`;
    return;
  }
  const prediction = normalizeHistoryPrediction(latest);
  const percent = Math.round(prediction.probability * 100);
  document.getElementById("patient-latest-analysis-date").textContent = formatDate(latest.analyzed_at);
  document.getElementById("patient-ai-score-chip").textContent = `Score : ${percent}%`;
  document.getElementById("patient-ai-score-value").textContent = `${percent}%`;
  document.getElementById("patient-ai-score-ring").setAttribute("stroke-dashoffset", (339.3 - 339.3 * percent / 100).toFixed(1));
  bio.innerHTML = renderClinicalGrid(prediction.engineered_features);
  factors.innerHTML = renderFactors(prediction.xai?.top_factors || [], prediction.clinical_rules?.clinical_alerts || []);
}

function openAnalysisFromHistory(id) {
  const item = state.selectedPatientHistory.find((a) => a.id === id);
  if (!item) return;
  state.currentPrediction = normalizeHistoryPrediction(item);
  renderPredictionResults(state.currentPrediction);
  navigate("results");
}

function resetClinicalForm() {
  document.getElementById("clinical-analysis-form")?.reset();
  calcClinicalMarkers();
}

function gatherManualFeatures() {
  const lh  = toNumber(document.getElementById("manual-lh")?.value);
  const fsh = toNumber(document.getElementById("manual-fsh")?.value);
  const fl  = toNumber(document.getElementById("manual-follicle-left")?.value);
  const fr  = toNumber(document.getElementById("manual-follicle-right")?.value);
  return {
    amh:                  toNumber(document.getElementById("manual-amh")?.value),
    fsh:                  fsh,
    lh:                   lh,
    fsh_lh:               (fsh !== null && lh !== null && lh > 0)  ? parseFloat((fsh / lh).toFixed(2))  : null,
    lh_fsh_ratio:         (lh  !== null && fsh !== null && fsh > 0) ? parseFloat((lh / fsh).toFixed(2)) : null,
    prolactin:            toNumber(document.getElementById("manual-prolactin")?.value),
    follicle_left:        fl,
    follicle_right:       fr,
    follicle_count:       (fl !== null && fr !== null) ? fl + fr : null,
    weight_gain:          toNumber(document.getElementById("manual-weight-gain")?.value),
    hair_growth:          toNumber(document.getElementById("manual-hair-growth")?.value),
    skin_darkening:       toNumber(document.getElementById("manual-skin-darkening")?.value),
    pimples:              toNumber(document.getElementById("manual-pimples")?.value),
    hair_loss:            toNumber(document.getElementById("manual-hair-loss")?.value),
    cycle_irregular:      toNumber(document.getElementById("manual-cycle")?.value),
    rbs:                  toNumber(document.getElementById("manual-rbs")?.value),
    ultrasound_available: document.getElementById("manual-ultrasound-available")?.checked || false,
    medical_comment:      document.getElementById("manual-medical-comment")?.value.trim() || null,
  };
}

function validateClinicalFeatures(features) {
  const required = ["amh", "fsh", "lh", "prolactin", "follicle_count", "rbs",
                    "weight_gain", "hair_growth", "skin_darkening", "pimples", "hair_loss", "cycle_irregular"];
  const missing = required.filter((key) => features[key] === null || features[key] === undefined || Number.isNaN(features[key]));
  if (features.fsh === 0) missing.push("FSH ne peut pas etre 0");
  if (missing.length) throw new Error(`Champs obligatoires manquants : ${missing.join(", ")}`);
}

function calcClinicalMarkers() {
  const lh  = toNumber(document.getElementById("manual-lh")?.value);
  const fsh = toNumber(document.getElementById("manual-fsh")?.value);
  const fl  = toNumber(document.getElementById("manual-follicle-left")?.value);
  const fr  = toNumber(document.getElementById("manual-follicle-right")?.value);

  const fshLhEl    = document.getElementById("manual-fsh-lh");
  const fshLhBadge = document.getElementById("manual-fsh-lh-badge");
  if (fshLhEl) {
    if (fsh !== null && lh !== null && lh > 0) {
      const val = fsh / lh;
      fshLhEl.value = val.toFixed(2);
      if (fshLhBadge) { fshLhBadge.textContent = val < 1 ? "Bas" : "Standard"; fshLhBadge.className = `chip ${val < 1 ? "chip--rose" : "chip--teal"}`; }
    } else {
      fshLhEl.value = "";
      if (fshLhBadge) { fshLhBadge.textContent = "En attente"; fshLhBadge.className = "chip"; }
    }
  }

  const ratioEl    = document.getElementById("manual-lh-fsh-ratio");
  const ratioBadge = document.getElementById("manual-lh-fsh-badge");
  if (ratioEl) {
    if (lh !== null && fsh !== null && fsh > 0) {
      const ratio = lh / fsh;
      ratioEl.value = ratio.toFixed(2);
      if (ratioBadge) { ratioBadge.textContent = ratio >= 2 ? "Eleve" : "Standard"; ratioBadge.className = `chip ${ratio >= 2 ? "chip--rose" : "chip--teal"}`; }
    } else {
      ratioEl.value = "";
      if (ratioBadge) { ratioBadge.textContent = fsh === 0 ? "FSH=0" : "En attente"; ratioBadge.className = "chip"; }
    }
  }

  const ftEl    = document.getElementById("manual-follicle-total");
  const ftBadge = document.getElementById("manual-follicle-badge");
  if (ftEl) {
    if (fl !== null && fr !== null) {
      const total = fl + fr;
      ftEl.value = total;
      if (ftBadge) { ftBadge.textContent = total > 24 ? "Eleve" : "Standard"; ftBadge.className = `chip ${total > 24 ? "chip--rose" : "chip--teal"}`; }
    } else {
      ftEl.value = "";
      if (ftBadge) { ftBadge.textContent = "En attente"; ftBadge.className = "chip"; }
    }
  }
}

async function launchAI(event) {
  event?.preventDefault();
  if (!state.selectedPatient) { showNotif("Selectionnez une patiente avant l'analyse."); return; }
  try {
    const features = gatherManualFeatures();
    validateClinicalFeatures(features);
    document.getElementById("modal-ai").classList.add("open");
    document.getElementById("ai-progress-text").textContent = "Prediction PKL, SHAP et recommandations...";
    const prediction = await apiFetch("/predictions", {
      method: "POST",
      body: JSON.stringify({
        patient_id: state.selectedPatient.id,
        doctor_id: doctorId(),
        features,
        patient_profile: state.selectedPatient,
        symptoms: [state.selectedPatient.consultation_reason, state.selectedPatient.antecedents].filter(Boolean),
      }),
    });
    state.currentPrediction = prediction;
    state.selectedPatientHistory = await apiFetch(`/patients/${state.selectedPatient.id}/history`);
    await Promise.all([loadDashboard(), loadDoctorHistory()]);
    renderPatientDetails();
    renderPredictionResults(prediction);
    navigate("results");
  } catch (error) { showNotif(error.message); }
  finally { document.getElementById("modal-ai").classList.remove("open"); }
}

function renderClinicalGrid(features) {
  const groups = [
    ["Analyse hormonale",        ["amh", "fsh", "lh", "fsh_lh", "lh_fsh_ratio", "prolactin"]],
    ["Echographie & Fertilite",  ["follicle_left", "follicle_right", "follicle_count", "ultrasound_available"]],
    ["Symptomes",                ["weight_gain", "hair_growth", "skin_darkening", "pimples", "hair_loss"]],
    ["Gynecologique & Metabolique", ["cycle_irregular", "rbs", "medical_comment"]],
  ];
  return groups.map(([title, keys]) => `
    <article class="patient-bio-card">
      <div class="bio-group-title">${title}</div>
      ${keys.map((key) => {
        const [, label, unit] = medicalFields.find(([name]) => name === key) || [key, key, ""];
        const val = features[key];
        const badge = getStatusBadge(key, val);
        return `<div class="info-row"><span class="info-key">${label}</span><span class="info-val">${escapeHtml(formatMetric(val, unit))} ${badge}</span></div>`;
      }).join("")}
    </article>`).join("");
}

function renderClinicalAccordion(features) {
  const groups = {
    "result-clinical-hormonal":  ["amh", "fsh", "lh", "fsh_lh", "lh_fsh_ratio", "prolactin"],
    "result-clinical-metabolic": ["rbs", "weight_gain", "hair_growth", "skin_darkening", "pimples", "hair_loss", "cycle_irregular"],
    "result-clinical-fertility": ["follicle_left", "follicle_right", "follicle_count", "ultrasound_available", "medical_comment"],
  };
  Object.entries(groups).forEach(([containerId, keys]) => {
    const container = document.getElementById(containerId);
    if (!container) return;
    container.innerHTML = keys.map((key) => {
      const [, label, unit] = medicalFields.find(([name]) => name === key) || [key, key, ""];
      const val = features[key];
      const badge = getStatusBadge(key, val);
      return `<div class="info-row"><span class="info-key">${label}</span><span class="info-val">${escapeHtml(formatMetric(val, unit))} ${badge}</span></div>`;
    }).join("");
  });
}

// =====================================================================
// renderFactors — SHAP + alertes cliniques dans le meme onglet
// =====================================================================
function renderFactors(factors, clinicalAlerts = []) {
  let html = "";

  // Section alertes cliniques (regles medicales)
  if (clinicalAlerts?.length) {
    html += `<div class="clinical-alerts-block">
      <div class="factors-title">Alertes cliniques <span class="chip chip--rose">Regles medicales</span></div>
      ${clinicalAlerts.map((alert) => {
        const css = alert.severity === "high" ? "alert-rule--high" : "alert-rule--medium";
        return `<div class="alert-rule ${css}">
          <div class="alert-rule-feature">${escapeHtml(alert.feature)}</div>
          <div class="alert-rule-message">${escapeHtml(alert.message)}</div>
        </div>`;
      }).join("")}
    </div>
    <div class="factors-separator"></div>`;
  }

  // Section facteurs SHAP
  if (!factors?.length) {
    html += `<div class="factors-title">Aucun facteur SHAP disponible</div>`;
  } else {
    html += `<div class="factors-title">Facteurs SHAP <span class="chip chip--teal">Modele IA</span></div>
    ${factors.slice(0, 6).map((factor) => `
      <div class="factor-item">
        <div class="factor-name">${escapeHtml(factor.feature)}</div>
        <div class="factor-bar-wrap">
          <div class="factor-bar ${factor.direction === "positive" ? "factor-bar--positive" : "factor-bar--negative"}"
               style="width:${Math.min(Math.abs(factor.impact) * 120, 100)}%"></div>
        </div>
        <div class="factor-value">${factor.impact >= 0 ? "+" : ""}${factor.impact}</div>
      </div>`).join("")}`;
  }

  return html;
}

function renderRecommendationList(items) {
  if (!items?.length) return `<div class="recommendation recommendation--info"><div class="recommendation-level">Suivi</div><div class="recommendation-text">Aucune recommandation specifique.</div></div>`;
  return items.map((item) => {
    const priority = item.priority || "medium";
    const css = priority === "high" ? "recommendation--alert" : priority === "medium" ? "recommendation--warn" : "recommendation--info";
    return `<div class="recommendation ${css}"><div class="recommendation-level">${escapeHtml(item.title||item.category||"Recommandation")}</div><div class="recommendation-text">${escapeHtml(item.details||item)}</div></div>`;
  }).join("");
}

function renderPredictionResults(prediction) {
  const percent  = Math.round(prediction.probability * 100);
  const features = prediction.engineered_features || prediction.features || {};
  const alerts   = prediction.clinical_rules?.clinical_alerts || [];

  document.getElementById("results-subtitle").innerHTML = `Patiente : <strong>${escapeHtml(state.selectedPatient?.first_name||"")} ${escapeHtml(state.selectedPatient?.last_name||"")}</strong>`;
  document.getElementById("result-score-value").textContent = `${percent}%`;
  document.getElementById("result-score-ring").setAttribute("stroke-dashoffset", (414.7 - 414.7 * percent / 100).toFixed(1));

  const badge = document.getElementById("result-risk-badge");
  badge.className = `risk-badge ${riskClasses[prediction.risk_level]||riskClasses.pending} risk-badge--lg`;
  badge.textContent = `Risque ${riskLabels[prediction.risk_level]||prediction.risk_level}`;

  document.getElementById("result-model").textContent      = prediction.model_version || "-";
  document.getElementById("result-confidence").textContent = `${Math.round((prediction.confidence||0)*100)}%`;
  document.getElementById("result-variables").textContent  = `${Object.keys(features).filter((k)=>features[k]!==null&&features[k]!=="").length} variables`;
  document.getElementById("result-date").textContent       = formatDate(new Date());

  renderClinicalAccordion(features);

  // Onglet XAI : alertes cliniques + SHAP
  document.getElementById("result-factors-body").innerHTML = renderFactors(
    prediction.xai?.top_factors || [],
    alerts
  );

  document.getElementById("result-recommendations-body").innerHTML = renderRecommendationList(
    (prediction.recommendations||[]).map((text)=>({title:"Clinique",details:text,priority:"medium"}))
  );
  document.getElementById("result-treatment-body").innerHTML = renderRecommendationList(
    prediction.treatment_plan?.recommendations || prediction.treatment_recommendations || []
  );

  // Reset onglet 1 par defaut
  document.querySelectorAll(".results-tab-pane").forEach((p)=>(p.style.display="none"));
  const firstPane = document.getElementById("results-tab-clinical");
  if (firstPane) firstPane.style.display = "block";
  document.querySelectorAll(".results-tabs-bar .tab-pill").forEach((b,i)=>b.classList.toggle("active",i===0));
}

async function loadDoctorHistory() {
  if (!doctorId()) return;
  try {
    state.doctorHistory = await apiFetch(`/doctor/history?doctor_id=${doctorId()}`);
    renderDoctorHistoryCards("doctor-history-list");
    renderDoctorHistoryCards("doctor-recent-history");
  } catch (error) { showNotif(error.message); }
}

function renderDoctorHistoryCards(containerId) {
  if (!window.AppUI || !document.getElementById(containerId)) return;
  AppUI.mountHistoryCards(containerId, (state.doctorHistory||[]).map((item)=>({
    title:     item.patient_name || item.title,
    subtitle:  item.subtitle || item.title,
    date:      formatDate(item.created_at),
    score:     item.score != null ? `${Math.round(item.score)}%` : "-",
    badge:     riskLabels[item.status] || item.status,
    riskClass: riskClasses[item.status] || riskClasses.pending,
  })), { emptyMessage: "Aucune analyse." });
}

async function openDoctorProfile() {
  await loadDoctorHistory();
  fillDoctorProfileForm();
  navigate("doctor-profile");
}

function fillDoctorProfileForm() {
  const profile = state.profile;
  if (!profile) return;
  document.getElementById("doctor-profile-name").textContent     = `Dr. ${profile.first_name||""} ${profile.last_name||""}`.trim();
  document.getElementById("doctor-profile-email").textContent    = profile.email || "-";
  document.getElementById("doctor-profile-specialty").textContent= profile.specialty || "-";
  document.getElementById("doctor-profile-username").textContent = profile.username || "-";
  document.getElementById("profile-first-name").value  = profile.first_name || "";
  document.getElementById("profile-last-name").value   = profile.last_name  || "";
  document.getElementById("profile-username").value    = profile.username   || "";
  document.getElementById("profile-email").value       = profile.email      || "";
  document.getElementById("profile-specialty").value   = profile.specialty  || "";
  document.getElementById("profile-clinic").value      = profile.clinic_name|| "";
}

async function saveDoctorProfile(event) {
  event.preventDefault();
  const status = document.getElementById("doctor-profile-status");
  try {
    state.profile = await apiFetch("/doctor/profile", {
      method: "PUT",
      body: JSON.stringify({
        first_name:  document.getElementById("profile-first-name").value.trim(),
        last_name:   document.getElementById("profile-last-name").value.trim(),
        username:    document.getElementById("profile-username").value.trim(),
        email:       document.getElementById("profile-email").value.trim(),
        specialty:   document.getElementById("profile-specialty").value.trim(),
        clinic_name: document.getElementById("profile-clinic").value.trim(),
      }),
    });
    syncDoctorBadges();
    fillDoctorProfileForm();
    status.textContent = "Profil mis a jour.";
  } catch (error) { status.textContent = error.message; }
}

async function deleteDoctorProfile() {
  if (!confirm("Supprimer definitivement ce profil ?")) return;
  await apiFetch("/doctor/profile", { method: "DELETE" });
  clearSession();
  navigate("auth");
}

function buildReportLines() {
  const patient    = state.selectedPatient || {};
  const prediction = state.currentPrediction || {};
  const features   = prediction.engineered_features || gatherManualFeatures();
  const alerts     = prediction.clinical_rules?.clinical_alerts || [];
  return [
    "NissaIA - Rapport medical SOPK",
    `Patiente: ${patient.first_name||""} ${patient.last_name||""}`,
    `Date: ${new Date().toLocaleString("fr-FR")}`,
    "",
    "Resultat du modele",
    `Prediction: ${prediction.risk_level||"non lancee"}`,
    `Score: ${prediction.probability!=null?Math.round(prediction.probability*100)+"%":"-"}`,
    `Confiance: ${prediction.confidence!=null?Math.round(prediction.confidence*100)+"%":"-"}`,
    "",
    "Informations cliniques",
    ...medicalFields.map(([key,label,unit])=>`${label}: ${formatMetric(features[key],unit)}`),
    "",
    ...(alerts.length ? ["Alertes cliniques", ...alerts.map((a)=>`${a.feature}: ${a.message}`), ""] : []),
    "Explication IA (KernelExplainer)",
    ...(prediction.xai?.top_factors||[]).map((f)=>`${f.feature}: ${f.impact} (${f.label})`),
    "",
    "Recommandations",
    ...(prediction.treatment_plan?.recommendations||[]).map((item)=>`${item.title}: ${item.details}`),
  ];
}

function downloadMedicalReport() {
  try {
    const lines = buildReportLines();
    const pdf   = createSimplePdf(lines);
    const blob  = new Blob([pdf], { type: "application/pdf" });
    const url   = URL.createObjectURL(blob);
    const link  = document.createElement("a");
    link.href = url;
    link.download = `rapport-nissaia-${Date.now()}.pdf`;
    link.click();
    URL.revokeObjectURL(url);
  } catch (error) { showNotif(error.message); }
}

function createSimplePdf(lines) {
  const sanitize = (text) => String(text).replace(/[()\\]/g," ").replace(/[^\x20-\x7E]/g," ");
  const content = ["BT", "/F1 11 Tf", "50 790 Td"];
  lines.slice(0,60).forEach((line,index)=>{
    if (index>0) content.push("0 -15 Td");
    content.push(`(${sanitize(line)}) Tj`);
  });
  content.push("ET");
  const stream = content.join("\n");
  const objects = [
    "1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj",
    "2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj",
    "3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >> endobj",
    "4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj",
    `5 0 obj << /Length ${stream.length} >> stream\n${stream}\nendstream endobj`,
  ];
  let pdf = "%PDF-1.4\n";
  const offsets = [0];
  objects.forEach((obj)=>{ offsets.push(pdf.length); pdf+=`${obj}\n`; });
  const xref = pdf.length;
  pdf += `xref\n0 ${objects.length+1}\n0000000000 65535 f \n`;
  offsets.slice(1).forEach((offset)=>{ pdf+=`${String(offset).padStart(10,"0")} 00000 n \n`; });
  pdf += `trailer << /Root 1 0 R /Size ${objects.length+1} >>\nstartxref\n${xref}\n%%EOF`;
  return pdf;
}

document.addEventListener("input", (event) => {
  if (["manual-lh","manual-fsh","manual-follicle-left","manual-follicle-right"].includes(event.target.id)) {
    calcClinicalMarkers();
  }
});

document.addEventListener("DOMContentLoaded", () => {
  syncDoctorBadges();
  hydrateSession();
});
