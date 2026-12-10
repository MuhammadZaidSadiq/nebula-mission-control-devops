const missionGrid = document.querySelector("#missionGrid");
const emptyState = document.querySelector("#emptyState");
const missionForm = document.querySelector("#missionForm");
const searchInput = document.querySelector("#searchMissions");
const statusFilter = document.querySelector("#statusFilter");
const toast = document.querySelector("#toast");

let toastTimer;

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function showToast(message, isError = false) {
  toast.textContent = message;
  toast.className = `toast show${isError ? " error" : ""}`;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove("show"), 3600);
}

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.error || "Mission Control could not complete that request.");
  }
  return data;
}

function badgeClass(mission) {
  if (mission.status === "Completed") return "badge completed";
  if (mission.priority === "Critical") return "badge critical";
  if (mission.priority === "High") return "badge high";
  return "badge";
}

function missionCard(mission) {
  const launchDate = mission.launch_date
    ? new Date(`${mission.launch_date}T00:00:00`).toLocaleDateString(undefined, {
        day: "numeric",
        month: "short",
        year: "numeric",
      })
    : "Awaiting window";

  return `
    <article class="mission-card" data-mission-id="${mission.id}">
      <div class="mission-top">
        <div>
          <h3>${escapeHtml(mission.name)}</h3>
          <p class="spacecraft">${escapeHtml(mission.spacecraft)} · ${escapeHtml(mission.destination)}</p>
        </div>
        <span class="${badgeClass(mission)}">${escapeHtml(mission.status)}</span>
      </div>
      <p class="objective">${escapeHtml(mission.objective)}</p>
      <div class="mission-meta">
        <div><small>COMMANDER</small>${escapeHtml(mission.commander)}</div>
        <div><small>LAUNCH WINDOW</small>${escapeHtml(launchDate)}</div>
        <div><small>PRIORITY</small>${escapeHtml(mission.priority)}</div>
        <div><small>SIGNAL / RISK</small>${mission.signal_strength}% · ${escapeHtml(mission.risk_level)}</div>
      </div>
      <div class="progress-row">
        <span>Mission progress</span><strong>${mission.progress}%</strong>
      </div>
      <div class="progress-track" aria-label="${mission.progress}% complete">
        <div class="progress-fill" style="width: ${mission.progress}%"></div>
      </div>
      <div class="card-actions">
        <button class="card-button advance-mission" type="button"
          data-id="${mission.id}" data-progress="${mission.progress}"
          ${mission.progress >= 100 ? "disabled" : ""}>
          ${mission.progress >= 100 ? "Objective complete" : "Advance +10%"}
        </button>
        <button class="card-button delete delete-mission" type="button"
          data-id="${mission.id}" data-name="${escapeHtml(mission.name)}"
          aria-label="Delete ${escapeHtml(mission.name)}">✕</button>
      </div>
    </article>`;
}

async function loadStats() {
  const stats = await api("/api/stats");
  document.querySelector("#totalMissions").textContent = stats.total_missions;
  document.querySelector("#activeMissions").textContent = stats.active_missions;
  document.querySelector("#completedMissions").textContent = stats.completed_missions;
  document.querySelector("#criticalMissions").textContent = stats.critical_missions;
  document.querySelector("#averageProgress").textContent = `${stats.average_progress}%`;
}

async function loadMissions() {
  const params = new URLSearchParams({
    search: searchInput.value.trim(),
    status: statusFilter.value,
  });
  const { missions } = await api(`/api/missions?${params}`);
  missionGrid.innerHTML = missions.map(missionCard).join("");
  emptyState.hidden = missions.length !== 0;

  const averageSignal = missions.length
    ? Math.round(missions.reduce((sum, mission) => sum + mission.signal_strength, 0) / missions.length)
    : 0;
  document.querySelector("#telemetrySignal").textContent = `${averageSignal}%`;
}

async function refreshDashboard() {
  try {
    await Promise.all([loadMissions(), loadStats()]);
    document.querySelector("#statusDot").className = "status-dot online";
    document.querySelector("#systemStatus").textContent = "All three tiers connected";
  } catch (error) {
    document.querySelector("#statusDot").className = "status-dot offline";
    document.querySelector("#systemStatus").textContent = "Backend connection unavailable";
    showToast(error.message, true);
  }
}

missionForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const button = document.querySelector("#launchMission");
  button.disabled = true;
  button.firstElementChild.textContent = "Launching…";

  const payload = Object.fromEntries(new FormData(missionForm).entries());
  try {
    const { mission } = await api("/api/missions", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    missionForm.reset();
    document.querySelector("#destination").value = "Mars";
    document.querySelector("#priority").value = "Medium";
    searchInput.value = "";
    statusFilter.value = "All";
    await refreshDashboard();
    showToast(`${mission.name} has joined the operations board.`);
  } catch (error) {
    showToast(error.message, true);
  } finally {
    button.disabled = false;
    button.firstElementChild.textContent = "Launch mission";
  }
});

missionGrid.addEventListener("click", async (event) => {
  const advanceButton = event.target.closest(".advance-mission");
  const deleteButton = event.target.closest(".delete-mission");

  try {
    if (advanceButton) {
      const nextProgress = Math.min(100, Number(advanceButton.dataset.progress) + 10);
      await api(`/api/missions/${advanceButton.dataset.id}`, {
        method: "PATCH",
        body: JSON.stringify({
          progress: nextProgress,
          status: nextProgress === 100 ? "Completed" : "In Transit",
        }),
      });
      await refreshDashboard();
      showToast(nextProgress === 100 ? "Mission objective completed." : "Mission progress updated.");
    }

    if (deleteButton) {
      const confirmed = window.confirm(`Remove ${deleteButton.dataset.name} from Mission Control?`);
      if (!confirmed) return;
      await api(`/api/missions/${deleteButton.dataset.id}`, { method: "DELETE" });
      await refreshDashboard();
      showToast("Mission removed from the operations board.");
    }
  } catch (error) {
    showToast(error.message, true);
  }
});

let searchTimer;
searchInput.addEventListener("input", () => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(refreshDashboard, 250);
});
statusFilter.addEventListener("change", refreshDashboard);
document.querySelector("#refreshMissions").addEventListener("click", refreshDashboard);

refreshDashboard();
