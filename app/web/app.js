/* ===== AI Career Assistant — Chat UI (vanilla JS + SSE) ===== */
"use strict";

const $ = (s) => document.querySelector(s);
const el = (tag, cls, html) => { const e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; };
const esc = (s) => String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");

/* ---------- API (JSON) ---------- */
async function api(path, { method = "GET", json, form } = {}) {
  const opts = { method, headers: {} };
  if (json !== undefined) { opts.headers["Content-Type"] = "application/json"; opts.body = JSON.stringify(json); }
  if (form !== undefined) opts.body = form;
  const res = await fetch(path, opts);
  let data = {};
  try { data = await res.json(); } catch (_) {}
  if (res.status === 401) { showLogin(); throw new Error("Cần đăng nhập"); }
  if (!res.ok || data.success === false) throw new Error((data.error && data.error.message) || "Có lỗi xảy ra");
  return data.data;
}

let toastTimer = null;
function toast(msg, isErr) {
  const t = $("#toast"); t.textContent = msg; t.className = "toast" + (isErr ? " err" : "");
  clearTimeout(toastTimer); toastTimer = setTimeout(() => t.classList.add("hidden"), 3500);
}

/* ---------- Auth ---------- */
function showLogin() { $("#login-overlay").classList.remove("hidden"); $("#app").classList.add("hidden"); }
function showApp(user) { $("#login-overlay").classList.add("hidden"); $("#app").classList.remove("hidden"); $("#who").textContent = user ? ("👤 " + user) : ""; }
async function checkAuth() { try { const me = await api("/auth/me"); showApp(me.username); } catch (_) { showLogin(); } }

$("#login-form").addEventListener("submit", async (e) => {
  e.preventDefault(); const errBox = $("#login-error"); errBox.classList.add("hidden");
  try {
    const me = await api("/auth/login", { method: "POST", json: { username: $("#login-user").value, password: $("#login-pass").value } });
    showApp(me.username); $("#login-pass").value = "";
  } catch (err) { errBox.textContent = err.message; errBox.classList.remove("hidden"); }
});
$("#logout-btn").addEventListener("click", async () => { try { await api("/auth/logout", { method: "POST" }); } catch (_) {} showLogin(); });

/* ---------- Render helpers (dùng chung) ---------- */
function listBlock(label, arr, cls) {
  if (!arr || !arr.length) return "";
  if (cls === "chips" || cls === "chips-miss") {
    const c = cls === "chips-miss" ? "chip miss" : "chip";
    return `<div class="section-label">${label}</div><div class="chips">` + arr.map((x) => `<span class="${c}">${esc(x)}</span>`).join("") + "</div>";
  }
  return `<div class="section-label">${label}</div><ul class="clean">` + arr.map((x) => `<li>${esc(x)}</li>`).join("") + "</ul>";
}
function validationBadge(v) {
  if (!v) return '<span class="badge info">không kiểm định</span>';
  const conf = Math.round((v.confidence || 0) * 100);
  return v.valid ? `<span class="badge ok">đã kiểm định · tin cậy ${conf}%</span>` : `<span class="badge warn">cảnh báo · tin cậy ${conf}%</span>`;
}
function statusNote(data) {
  const map = { ok_unvalidated: "Kết quả chưa qua kiểm định (validator tạm lỗi).", best_effort: "Kết quả nỗ lực tốt nhất — có thể chưa hoàn hảo." };
  const m = map[data.status]; return m ? `<div class="muted-note">${esc(m)}</div>` : "";
}

function renderCV(data) {
  const r = data.result || {};
  return `<div class="result-card"><div class="result-head">
      <div class="score-big">${r.ats_score ?? 0}</div>
      <div><div class="kv"><div><b>Cấp độ:</b> ${esc(r.seniority || "—")}</div>
        <div><b>Kinh nghiệm:</b> ${r.years_experience != null ? esc(r.years_experience) + " năm" : "—"}</div></div>
        ${validationBadge(data.validation)}</div></div>
    ${r.summary ? `<p>${esc(r.summary)}</p>` : ""}
    ${listBlock("Kỹ năng chính", r.key_skills, "chips")}
    ${listBlock("Điểm mạnh", r.strengths)}
    ${listBlock("Điểm yếu", r.weaknesses)}
    ${listBlock("Kỹ năng còn thiếu", r.missing_skills, "chips-miss")}
    ${listBlock("Gợi ý cải thiện", r.recommendations)}
    ${listBlock("Vị trí phù hợp", r.suitable_roles, "chips")}
    ${statusNote(data)}</div>`;
}
function renderJD(data) {
  const r = data.result || {};
  const diffCls = { Easy: "ok", Medium: "warn", Hard: "bad" }[r.difficulty] || "info";
  return `<div class="result-card"><div class="result-head">
      <div><h3>${esc(r.title || "Job Description")}</h3>
      <div class="kv"><div><b>Cấp độ:</b> ${esc(r.seniority || "—")}</div>
        <div><b>Độ khó:</b> <span class="badge ${diffCls}">${esc(r.difficulty || "—")}</span></div></div></div>
      <div>${validationBadge(data.validation)}</div></div>
    ${r.difficulty_reason ? `<p class="muted-note">${esc(r.difficulty_reason)}</p>` : ""}
    ${listBlock("Kỹ năng yêu cầu", r.required_skills, "chips")}
    ${listBlock("Công nghệ", r.technologies, "chips")}
    ${listBlock("Trách nhiệm", r.responsibilities)}
    ${listBlock("Từ khóa ATS", r.ats_keywords, "chips")}
    ${listBlock("Yêu cầu ẩn", r.hidden_requirements)}
    ${statusNote(data)}</div>`;
}
function renderCompare(data) {
  const r = data.result || {};
  return `<div class="result-card"><div class="result-head">
      <div class="score-big">${r.match_score ?? 0}%</div>
      <div><h3>Mức độ phù hợp</h3>${validationBadge(data.validation)}</div></div>
    ${r.verdict ? `<p>${esc(r.verdict)}</p>` : ""}
    ${listBlock("Kỹ năng khớp", r.matched_skills, "chips")}
    ${listBlock("Kỹ năng còn thiếu", r.missing_skills, "chips-miss")}
    ${listBlock("Khoảng cách", r.gaps)}
    ${listBlock("Gợi ý", r.recommendations)}
    ${r.summary ? `<div class="muted-note">${esc(r.summary)}</div>` : ""}
    ${statusNote(data)}</div>`;
}
// CV đã dùng gần nhất (để so khớp lại với JD của từng job) + map job theo id
let LAST_CV = { file: null, text: "" };
const JOBS_BY_ID = {};

// 1 card việc làm (dùng chung cho panel phải). m = bản chấm AI (nếu có).
function jobCard(j, m) {
  const link = j.link ? `<a href="${esc(j.link)}" target="_blank" rel="noopener">Xem tin →</a>` : "";
  const score = m ? (m.compatibility_score ?? 0) : Math.round((j.score || 0) * 100);
  const scoreLabel = m ? `${score}% phù hợp` : `${score}% tương đồng`;
  const matchBtn = j.job_id
    ? `<button class="btn job-match-btn" data-jobid="${esc(j.job_id)}">⇄ So khớp với CV</button>`
    : "";
  return `<div class="result-card${m ? " job-top-match" : ""}"><div class="job">
    <div class="job-top"><div><div class="job-title">${m ? '<span class="badge ok">★ Phù hợp nhất</span> ' : ""}${esc(j.title || "—")}</div>
      <div class="job-co">${esc(j.company || "")}${j.location ? " · " + esc(j.location) : ""}</div></div>${link}</div>
    <div class="job-score"><div class="bar"><span style="width:${Math.max(0, Math.min(100, score))}%"></span></div><small>${scoreLabel}</small></div>
    ${m ? listBlock("Lý do", m.reasons) + listBlock("Còn thiếu", m.missing_skills, "chips-miss") : ""}
    <div class="job-actions">${matchBtn}</div></div></div>`;
}

// gộp metadata job thành đoạn JD ngắn để so khớp
function jobToJD(j) {
  return [
    j.title && `Vị trí: ${j.title}`,
    j.company && `Công ty: ${j.company}`,
    j.level && `Cấp bậc: ${j.level}`,
    j.experience && `Kinh nghiệm: ${j.experience}`,
    j.skills && `Kỹ năng yêu cầu: ${j.skills}`,
    j.location && `Địa điểm: ${j.location}`,
    j.salary && `Lương: ${j.salary}`,
  ].filter(Boolean).join("\n");
}

// input file ẩn để xin CV khi chưa có (thay vì báo lỗi)
let pendingMatchJob = null;
const cvPicker = document.createElement("input");
cvPicker.type = "file";
cvPicker.accept = ".pdf,.docx,.doc,.png,.jpg,.jpeg,.txt";
cvPicker.style.display = "none";
document.body.appendChild(cvPicker);
cvPicker.addEventListener("change", () => {
  const f = cvPicker.files && cvPicker.files[0];
  cvPicker.value = "";
  if (!f) return;
  LAST_CV = { file: f, text: "" };           // nhớ CV vừa chọn cho các lần sau
  if (pendingMatchJob) { const id = pendingMatchJob; pendingMatchJob = null; matchJobWithCv(id); }
});

// bấm "So khớp CV với JD này" trên 1 job -> chạy cv_jd_match (CV đã có + JD của job)
function matchJobWithCv(jobid) {
  const j = JOBS_BY_ID[jobid];
  if (!j) return;
  // chưa có CV trong phiên -> MỞ hộp chọn CV ngay (chọn xong tự so khớp), không báo lỗi cụt
  if (!LAST_CV.file && !LAST_CV.text) {
    pendingMatchJob = jobid;
    toast("Chọn file CV của bạn để so khớp với việc này nhé");
    cvPicker.click();
    return;
  }
  const fd = new FormData();
  fd.append("message", "So khớp CV với JD");
  if (LAST_CV.file) fd.append("file", LAST_CV.file);
  else fd.append("file", new Blob([LAST_CV.text], { type: "text/plain" }), "cv.txt");
  fd.append("jd_text", jobToJD(j));
  addUserMsg(`So khớp CV với: ${j.title || "việc làm"}${j.company ? " @ " + j.company : ""}`,
             LAST_CV.file ? LAST_CV.file.name : "CV");
  streamChat(fd);
}

// render panel việc làm bên phải. items = danh sách việc; matches = bản AI chấm (optional); scoring = đang chấm?
function renderJobsPanel(items, matches, scoring) {
  const panel = $("#jobs-panel");
  const count = $("#jobs-count");
  if (!items || !items.length) {
    panel.innerHTML = '<div class="jobs-empty">Chưa tìm thấy việc làm phù hợp.<br>Hãy thử "Crawl thêm" hoặc đổi từ khóa.</div>';
    count.textContent = ""; return;
  }
  const byId = {};
  (matches || []).forEach((m) => { if (m.job_id) byId[m.job_id] = m; });
  const ranked = items.filter((j) => byId[j.job_id]);
  const others = items.filter((j) => !byId[j.job_id]);
  count.textContent = `${items.length} việc`;

  // lưu job theo id để nút "So khớp" tra cứu metadata (gộp JD)
  items.forEach((j) => { if (j.job_id) JOBS_BY_ID[j.job_id] = j; });

  let html = "";
  if (scoring) html += '<div class="jobs-loading"><span class="sp"></span> Đang chấm điểm mức độ phù hợp...</div>';
  ranked.forEach((j) => { html += jobCard(j, byId[j.job_id]); });
  if (ranked.length && others.length) html += `<div class="section-label" style="margin:6px 0">Việc làm khác (theo độ tương đồng)</div>`;
  others.forEach((j) => { html += jobCard(j, null); });
  panel.innerHTML = html;
  panel.scrollTop = 0;
  // gắn sự kiện cho nút so khớp từng job
  panel.querySelectorAll(".job-match-btn").forEach((b) =>
    b.addEventListener("click", () => matchJobWithCv(b.dataset.jobid)));
}

// tóm tắt ngắn cho bong bóng chat trái (job_matching) — chi tiết ở panel phải
function renderMatchSummary(data) {
  const r = data.result || {};
  const n = (data.retrieved || []).length || (r.matches || []).length;
  const m = (r.matches || []).length;
  if (data.status === "no_candidates" || !n)
    return '<div class="result-card empty-state">Chưa tìm thấy công việc phù hợp.</div>';
  return `<div class="result-card">Đã tìm <b>${n}</b> việc làm, <b>${m}</b> việc phù hợp nhất được AI phân tích kỹ.
    <div class="muted-note">→ Xem chi tiết ở bảng <b>Việc làm</b> bên phải.</div>
    ${r.summary ? `<p style="margin-top:8px">${esc(r.summary)}</p>` : ""}${r.career_fit ? `<div class="muted-note">${esc(r.career_fit)}</div>` : ""}</div>`;
}
function renderChitchat(data) { return `<div class="result-card">${esc(data.reply || "").replace(/\n/g, "<br>")}</div>`; }

// renderer cho bong bóng chat (job_matching dùng summary; chi tiết ở panel)
const RENDERERS = { cv_analysis: renderCV, jd_analysis: renderJD, cv_jd_match: renderCompare, job_matching: renderMatchSummary, chitchat: renderChitchat,
  cv: renderCV, jd: renderJD };

/* ---------- Chat UI ---------- */
const scroll = $("#chat-scroll");
const inner = $("#chat-inner");
function scrollBottom() { scroll.scrollTop = scroll.scrollHeight; }

function addUserMsg(text, fileName) {
  $("#welcome")?.remove();
  const m = el("div", "msg user");
  m.innerHTML = `<div class="msg-avatar">Tôi</div><div class="msg-body">
    <div class="msg-text">${esc(text || "(đính kèm tài liệu)")}</div>
    ${fileName ? `<div class="msg-file">📎 ${esc(fileName)}</div>` : ""}</div>`;
  inner.appendChild(m); scrollBottom();
}
function addAIMsg() {
  const m = el("div", "msg ai");
  m.innerHTML = `<div class="msg-avatar">CA</div><div class="msg-body"><div class="steps"></div><div class="result"></div></div>`;
  inner.appendChild(m); scrollBottom();
  return { steps: m.querySelector(".steps"), result: m.querySelector(".result") };
}
function pushStep(stepsEl, label) {
  // đánh dấu step trước đó là xong
  const prev = stepsEl.lastElementChild;
  if (prev) { prev.classList.remove("active"); prev.classList.add("done"); prev.querySelector(".ico").textContent = "✓"; }
  const s = el("div", "step active", `<span class="ico"><span class="sp"></span></span><span>${esc(label)}</span>`);
  stepsEl.appendChild(s); scrollBottom();
}
function finishSteps(stepsEl) {
  const last = stepsEl.lastElementChild;
  if (last) { last.classList.remove("active"); last.classList.add("done"); last.querySelector(".ico").textContent = "✓"; }
}

/* ---------- SSE stream ---------- */
async function streamChat(formData) {
  const bubble = addAIMsg();
  let res;
  try {
    res = await fetch("/chat/stream", { method: "POST", body: formData });
  } catch (_) { bubble.result.innerHTML = '<div class="err-msg">Không kết nối được máy chủ.</div>'; return; }
  if (res.status === 401) { showLogin(); return; }
  if (!res.body) { bubble.result.innerHTML = '<div class="err-msg">Trình duyệt không hỗ trợ streaming.</div>'; return; }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buf = "";
  while (true) {
    let chunk;
    try { chunk = await reader.read(); } catch (_) { break; }
    if (chunk.done) break;
    buf += decoder.decode(chunk.value, { stream: true });
    // tách theo từng sự kiện SSE (ngăn cách bằng dòng trống)
    const parts = buf.split("\n\n");
    buf = parts.pop();
    for (const part of parts) {
      const line = part.split("\n").find((l) => l.startsWith("data:"));
      if (!line) continue;
      let ev; try { ev = JSON.parse(line.slice(5).trim()); } catch (_) { continue; }
      handleEvent(ev, bubble);
    }
  }
  finishSteps(bubble.steps);
}

function handleEvent(ev, bubble) {
  if (ev.type === "step") { pushStep(bubble.steps, ev.label); }
  else if (ev.type === "candidates") {
    // việc làm về SỚM (trước khi LLM chấm) -> hiện ngay panel phải, đang chấm điểm
    bubble.candidates = ev.items || [];
    renderJobsPanel(bubble.candidates, null, true);
  } else if (ev.type === "result") {
    finishSteps(bubble.steps);
    const data = ev.data || {};
    // câu trả lời tự nhiên (node compose) — hiện như lời nhắn của trợ lý, trên card chi tiết
    const ans = data.answer ? `<div class="answer-text">${esc(data.answer)}</div>` : "";
    if (ev.task === "job_matching") {
      const items = (data.retrieved && data.retrieved.length) ? data.retrieved
        : (bubble.candidates && bubble.candidates.length) ? bubble.candidates
        : ((data.result || {}).matches || []);
      renderJobsPanel(items, (data.result || {}).matches, false);
      bubble.result.innerHTML = ans + renderMatchSummary(data);
    } else {
      const fn = RENDERERS[ev.task] || ((d) => `<div class="result-card">${esc(JSON.stringify(d))}</div>`);
      bubble.result.innerHTML = ans + fn(data);
    }
    scrollBottom();
  } else if (ev.type === "error") {
    finishSteps(bubble.steps);
    bubble.result.innerHTML = `<div class="err-msg">${esc(ev.message || "Có lỗi xảy ra")}</div>`;
    scrollBottom();
  }
}

/* ---------- Composer ---------- */
let attachedFile = null;
const input = $("#chat-input");
const fileInput = $("#chat-file");

input.addEventListener("input", () => { input.style.height = "auto"; input.style.height = Math.min(input.scrollHeight, 160) + "px"; });
input.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); $("#chat-form").requestSubmit(); } });

fileInput.addEventListener("change", () => {
  attachedFile = fileInput.files[0] || null;
  if (attachedFile) { $("#attach-name").textContent = "📎 " + attachedFile.name; $("#attach-chip").classList.remove("hidden"); }
});
$("#attach-clear").addEventListener("click", () => { attachedFile = null; fileInput.value = ""; $("#attach-chip").classList.add("hidden"); });

$("#chat-form").addEventListener("submit", (e) => {
  e.preventDefault();
  const text = input.value.trim();
  if (!text && !attachedFile) { toast("Hãy nhập tin nhắn hoặc đính kèm tài liệu", true); return; }
  const fd = new FormData();
  if (text) fd.append("message", text);
  if (attachedFile) fd.append("file", attachedFile);
  // nhớ CV đã dùng (file đính kèm) để so khớp lại với JD của từng job
  if (attachedFile) LAST_CV = { file: attachedFile, text: "" };
  addUserMsg(text, attachedFile ? attachedFile.name : null);
  // reset composer
  input.value = ""; input.style.height = "auto";
  attachedFile = null; fileInput.value = ""; $("#attach-chip").classList.add("hidden");
  streamChat(fd);
});

document.querySelectorAll(".suggest").forEach((b) => b.addEventListener("click", () => {
  input.value = b.dataset.msg; input.focus(); input.dispatchEvent(new Event("input"));
}));

/* ---------- Drawer: compare ---------- */
const fileOf = (id) => { const f = $(id).files; return f && f.length ? f[0] : null; };
function openDrawer(name) { $(`#${name}-drawer`).classList.remove("hidden"); }
function closeDrawer(name) { $(`#${name}-drawer`).classList.add("hidden"); }
$("#compare-toggle").addEventListener("click", () => openDrawer("compare"));
$("#history-toggle").addEventListener("click", () => { openDrawer("history"); loadHistory(); });
document.querySelectorAll("[data-close]").forEach((x) => x.addEventListener("click", () => closeDrawer(x.dataset.close)));

$("#cmp-submit").addEventListener("click", () => {
  const cvFile = fileOf("#cmp-cv-file"), cvText = $("#cmp-cv-text").value.trim();
  const jdFile = fileOf("#cmp-jd-file"), jdText = $("#cmp-jd-text").value.trim();
  if ((!cvFile && !cvText) || (!jdFile && !jdText)) { toast("Cần cả CV và JD", true); return; }
  const fd = new FormData();
  fd.append("message", "So khớp CV với JD");
  if (cvFile) fd.append("file", cvFile);
  else fd.append("file", new Blob([cvText], { type: "text/plain" }), "cv.txt");
  if (jdFile) fd.append("jd_file", jdFile);
  else fd.append("jd_text", jdText);
  closeDrawer("compare");
  addUserMsg("So khớp CV ↔ JD", cvFile ? cvFile.name : "CV (dán)");
  streamChat(fd);
});

/* ---------- Drawer: history ---------- */
async function loadHistory() {
  const box = $("#history-body");
  box.innerHTML = '<div class="empty-state">Đang tải...</div>';
  try {
    const items = await api("/history?limit=50");
    if (!items.length) { box.innerHTML = '<div class="empty-state">Chưa có lịch sử.</div>'; return; }
    box.innerHTML = "";
    const tbl = el("table", null, `<thead><tr><th>Thời gian</th><th>Loại</th><th>Nhãn</th></tr></thead><tbody>${
      items.map((it) => `<tr class="clickable" data-id="${it.id}"><td>${esc(it.created_at)}</td><td>${esc(it.kind_label)}</td><td>${esc(it.title)}</td></tr>`).join("")}</tbody>`);
    box.appendChild(tbl);
    tbl.querySelectorAll("tr.clickable").forEach((tr) => tr.addEventListener("click", () => openHistory(tr.dataset.id)));
  } catch (e) { box.innerHTML = `<div class="empty-state">${esc(e.message)}</div>`; }
}
async function openHistory(id) {
  try {
    const item = await api("/history/" + id);
    closeDrawer("history");
    addUserMsg("Xem lại: " + item.title, null);
    const bubble = addAIMsg(); finishSteps(bubble.steps);
    const data = { result: (item.result_json || {}).result, validation: (item.result_json || {}).validation, status: item.status };
    if (item.kind === "job_matching") {
      // lịch sử chỉ lưu matches (đã chấm) -> đổ ra panel phải
      const matches = (data.result || {}).matches || [];
      renderJobsPanel(matches, matches, false);
      bubble.result.innerHTML = renderMatchSummary(data);
    } else {
      const fn = RENDERERS[item.kind] || (() => '<div class="result-card empty-state">—</div>');
      bubble.result.innerHTML = fn(data);
    }
    scrollBottom();
  } catch (e) { toast(e.message, true); }
}

/* ---------- Init ---------- */
checkAuth();
