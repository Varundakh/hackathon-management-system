const state = { categories: [], events: [], teams: [], participants: [], submissions: [], schedule: [] };
const trackIcons = ["✦", "⌁", "♡", "◈", "✳", "⚡"];
let noticeTimeout;

async function api(path, options = {}) {
  const response = await fetch(`/api${path}`, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const body = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = Array.isArray(body.detail) ? body.detail.map((item) => item.msg).join(", ") : body.detail;
    throw new Error(detail || `Request failed (${response.status}).`);
  }
  return body;
}

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (character) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[character]);
}

function showNotice(message, isError = false) {
  const notice = document.querySelector("#notice");
  notice.textContent = message;
  notice.classList.toggle("error", isError);
  notice.classList.add("show");
  clearTimeout(noticeTimeout);
  noticeTimeout = setTimeout(() => notice.classList.remove("show"), 3500);
}

function formatDate(value, options = { month: "short", day: "numeric", year: "numeric" }) {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : new Intl.DateTimeFormat(undefined, options).format(date);
}

function setOptions(selector, items, { label, id = "id", empty = "Choose an option" } = {}) {
  document.querySelectorAll(selector).forEach((select) => {
    const current = select.value;
    const first = select.name === "team_id" && select.closest("#participant-form")
      ? '<option value="">Join a team later</option>'
      : `<option value="">${escapeHtml(empty)}</option>`;
    select.innerHTML = first + items.map((item) =>
      `<option value="${escapeHtml(item[id])}">${escapeHtml(item[label])}</option>`,
    ).join("");
    if ([...select.options].some((option) => option.value === current)) select.value = current;
  });
}

function renderCategories() {
  const categoryOptions = state.categories.map((category) => ({
    id: category.id,
    name: category.name,
  }));
  setOptions(".category-options", categoryOptions, { label: "name", empty: "Select a track" });
  document.querySelector("#category-list").innerHTML = state.categories.length
    ? state.categories.map((category) => `<span class="category-chip">${escapeHtml(category.name)}</span>`).join("")
    : '<div class="empty-state">No tracks yet. Add a category to get started.</div>';
  document.querySelector("#track-grid").innerHTML = state.categories.slice(0, 5).map((category, index) =>
    `<article class="track-card"><span class="track-emoji">${trackIcons[index % trackIcons.length]}</span><strong>${escapeHtml(category.name)}</strong><small>${escapeHtml(category.description)}</small></article>`,
  ).join("") || '<div class="empty-state">Tracks appear here after they are added.</div>';
}

function renderEventOptions() {
  const eventOptions = state.events.map((event) => ({ id: event.id, name: event.name }));
  setOptions(".event-options", eventOptions, { label: "name", empty: "Select a hackathon" });
}

function renderTeamOptions() {
  setOptions(".team-options", state.teams.map((team) => ({
    id: team.id,
    name: `${team.name} · ${team.event_name}`,
  })), { label: "name", empty: "Select a team" });
}

function renderEvents() {
  const list = document.querySelector("#event-list");
  document.querySelector("#event-total").textContent = state.events.length;
  list.innerHTML = state.events.length ? state.events.map((event) => `
    <article class="data-row">
      <span class="data-icon">▦</span>
      <div class="data-copy"><strong>${escapeHtml(event.name)}</strong><small>${escapeHtml(event.category_name)} · ${escapeHtml(event.venue)}</small></div>
      <span class="data-meta">${formatDate(event.starts_at, { month: "short", day: "numeric" })}</span>
    </article>`).join("") : '<div class="empty-state">No events yet. Create your first hackathon.</div>';
  renderEventOptions();
}

function renderSchedule() {
  const list = document.querySelector("#schedule-list");
  list.innerHTML = state.schedule.length ? state.schedule.map((item) => `
    <article class="data-row">
      <span class="data-icon">◷</span>
      <div class="data-copy"><strong>${escapeHtml(item.title)}</strong><small>${escapeHtml(item.event_name)} · ${escapeHtml(item.location || "Location to be announced")}</small></div>
      <span class="schedule-time">${formatDate(item.starts_at, { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" })}</span>
    </article>`).join("") : '<div class="empty-state">Add sessions to publish an event schedule.</div>';
}

function renderParticipants() {
  const list = document.querySelector("#participant-list");
  document.querySelector("#participant-total").textContent = state.participants.length;
  list.innerHTML = state.participants.length ? state.participants.map((person) => `
    <article class="data-row">
      <span class="data-icon orange-bg">${escapeHtml(person.full_name.trim().charAt(0).toUpperCase())}</span>
      <div class="data-copy"><strong>${escapeHtml(person.full_name)}</strong><small>${escapeHtml(person.email)} · ${escapeHtml(person.event_name)}</small></div>
      <span class="data-meta">${escapeHtml(person.team_name || person.institution || "Solo")}</span>
    </article>`).join("") : '<div class="empty-state">Registrations will show up here.</div>';
}

function renderTeams() {
  const list = document.querySelector("#team-list");
  document.querySelector("#team-total").textContent = state.teams.length;
  list.innerHTML = state.teams.length ? state.teams.map((team) => `
    <article class="data-row">
      <span class="data-icon blue-bg">♧</span>
      <div class="data-copy"><strong>${escapeHtml(team.name)}</strong><small>${escapeHtml(team.category_name)} · ${escapeHtml(team.event_name)}</small></div>
      <span class="data-meta">${team.member_count} ${team.member_count === 1 ? "member" : "members"}</span>
    </article>`).join("") : '<div class="empty-state">Create a team to start collaborating.</div>';
  renderTeamOptions();
}

function renderSubmissions() {
  const list = document.querySelector("#submission-list");
  document.querySelector("#submission-total").textContent = state.submissions.length;
  list.innerHTML = state.submissions.length ? state.submissions.map((submission) => `
    <article class="data-row submission-row">
      <span class="data-icon green-bg">↗</span>
      <div class="data-copy"><strong>${escapeHtml(submission.title)}</strong><small>${escapeHtml(submission.team_name)} · ${escapeHtml(submission.category_name)}</small></div>
      <div class="score-editor">
        <input type="number" aria-label="Score for ${escapeHtml(submission.title)}" min="0" max="100" step="0.5" placeholder="Score" value="${submission.score ?? ""}" data-score="${submission.id}">
        <button type="button" data-evaluate="${submission.id}">Save</button>
      </div>
    </article>`).join("") : '<div class="empty-state">No projects submitted yet.</div>';
}

function renderDashboard(dashboard) {
  document.querySelector("#count-events").textContent = dashboard.counts.events;
  document.querySelector("#count-participants").textContent = dashboard.counts.participants;
  document.querySelector("#count-teams").textContent = dashboard.counts.teams;
  document.querySelector("#count-submissions").textContent = dashboard.counts.submissions;
  document.querySelector("#upcoming-events").innerHTML = dashboard.upcoming_events.length
    ? dashboard.upcoming_events.map((event) => {
      const date = new Date(event.starts_at);
      return `<article class="event-row">
        <span class="date-tile"><b>${Number.isNaN(date.getTime()) ? "—" : date.getDate()}</b><small>${Number.isNaN(date.getTime()) ? "" : date.toLocaleString(undefined, { month: "short" })}</small></span>
        <div class="event-summary"><strong>${escapeHtml(event.name)}</strong><small>${escapeHtml(event.venue)}</small></div>
        <span class="event-tag">${escapeHtml(event.category_name)}</span>
      </article>`;
    }).join("")
    : '<div class="empty-state">Your first event is one click away.</div>';
  document.querySelector("#leaderboard").innerHTML = dashboard.leaderboard.length
    ? dashboard.leaderboard.map((project, index) => `
      <article class="leader-row"><span class="rank ${index === 0 ? "first" : ""}">${String(index + 1).padStart(2, "0")}</span>
        <div class="leader-info"><strong>${escapeHtml(project.title)}</strong><small>${escapeHtml(project.team_name)} · ${escapeHtml(project.category_name)}</small></div>
        <span class="score">${Number(project.score).toFixed(1)}</span>
      </article>`).join("")
    : '<div class="empty-state">Judge a submission to start the leaderboard.</div>';
}

async function refresh() {
  const [categories, events, participants, teams, submissions, schedule, dashboard] = await Promise.all([
    api("/categories"), api("/events"), api("/participants"), api("/teams"), api("/submissions"), api("/schedule"), api("/dashboard"),
  ]);
  Object.assign(state, { categories, events, participants, teams, submissions, schedule });
  renderCategories();
  renderEvents();
  renderParticipants();
  renderTeams();
  renderSubmissions();
  renderSchedule();
  renderDashboard(dashboard);
}

function showView(view) {
  document.querySelectorAll(".view-panel").forEach((panel) => panel.classList.toggle("active", panel.id === `view-${view}`));
  document.querySelectorAll(".nav-item").forEach((item) => item.classList.toggle("active", item.dataset.view === view));
  const active = document.querySelector(`.nav-item[data-view="${view}"]`);
  document.querySelector("#page-title").textContent = active?.textContent.trim() || "Overview";
}

function formData(form) {
  return Object.fromEntries(new FormData(form).entries());
}

function wireForm(id, path, transform = (data) => data, successText) {
  document.querySelector(id).addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const submit = form.querySelector('[type="submit"]');
    submit.disabled = true;
    try {
      const data = transform(formData(form));
      await api(path, { method: "POST", body: JSON.stringify(data) });
      form.reset();
      await refresh();
      showNotice(successText);
    } catch (error) {
      showNotice(error.message, true);
    } finally {
      submit.disabled = false;
    }
  });
}

document.querySelectorAll(".nav-item").forEach((item) => item.addEventListener("click", () => showView(item.dataset.view)));
document.querySelectorAll("[data-go]").forEach((button) => button.addEventListener("click", () => showView(button.dataset.go)));

wireForm("#event-form", "/events", (data) => ({
  ...data,
  category_id: Number(data.category_id),
  starts_at: new Date(data.starts_at).toISOString(),
  ends_at: new Date(data.ends_at).toISOString(),
}), "Hackathon event created.");
wireForm("#participant-form", "/participants", (data) => ({
  ...data,
  event_id: Number(data.event_id),
  team_id: data.team_id ? Number(data.team_id) : null,
}), "Participant registered.");
wireForm("#team-form", "/teams", (data) => ({
  ...data,
  event_id: Number(data.event_id),
  category_id: Number(data.category_id),
}), "Team created.");
wireForm("#submission-form", "/submissions", (data) => ({ ...data, team_id: Number(data.team_id) }), "Project submitted.");
wireForm("#category-form", "/categories", (data) => data, "Track added.");
wireForm("#schedule-form", "/schedule", (data) => ({
  ...data,
  event_id: Number(data.event_id),
  starts_at: new Date(data.starts_at).toISOString(),
  ends_at: new Date(data.ends_at).toISOString(),
}), "Schedule session added.");

document.querySelector("#submission-list").addEventListener("click", async (event) => {
  const button = event.target.closest("[data-evaluate]");
  if (!button) return;
  const id = button.dataset.evaluate;
  const input = document.querySelector(`[data-score="${id}"]`);
  if (input.value === "") {
    showNotice("Enter a score from 0 to 100.", true);
    return;
  }
  button.disabled = true;
  try {
    await api(`/submissions/${id}/evaluation`, {
      method: "PATCH",
      body: JSON.stringify({ score: Number(input.value), judge_notes: "" }),
    });
    await refresh();
    showNotice("Judging score saved.");
  } catch (error) {
    showNotice(error.message, true);
  } finally {
    button.disabled = false;
  }
});

refresh().catch((error) => showNotice(`Could not load workspace: ${error.message}`, true));
