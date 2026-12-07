const dataNode = document.getElementById("recommendations-data");
const recommendations = dataNode ? JSON.parse(dataNode.textContent) : [];

const detail = {
  avatar: document.getElementById("detail-avatar"),
  title: document.getElementById("detail-title"),
  meta: document.getElementById("detail-meta"),
  score: document.getElementById("detail-score"),
  scoreBox: document.getElementById("detail-score-box"),
  reason: document.getElementById("detail-reason"),
  strengths: document.getElementById("detail-strengths"),
  risks: document.getElementById("detail-risks"),
  json: document.getElementById("detail-json"),
  radar: document.getElementById("detail-radar-polygon"),
  points: {
    output: document.getElementById("radar-point-output"),
    role: document.getElementById("radar-point-role"),
    minutes: document.getElementById("radar-point-minutes"),
    rating: document.getElementById("radar-point-rating"),
    discipline: document.getElementById("radar-point-discipline"),
  },
};

const scoreClasses = ["score-elite", "score-strong", "score-good", "score-watch", "score-low"];
const radarCenter = { x: 160, y: 140 };
const radarVertices = {
  output: { x: 160, y: 34 },
  role: { x: 280, y: 122 },
  minutes: { x: 234, y: 244 },
  rating: { x: 86, y: 244 },
  discipline: { x: 40, y: 122 },
};

function renderList(list, values) {
  list.innerHTML = "";
  values.forEach((value) => {
    const item = document.createElement("li");
    item.textContent = value;
    list.appendChild(item);
  });
}

function applyScoreTone(element, tone) {
  if (!element) return;
  element.classList.remove(...scoreClasses);
  element.classList.add(`score-${tone || "low"}`);
}

function renderAvatar(player) {
  if (!detail.avatar) return;
  detail.avatar.classList.remove("has-photo");
  detail.avatar.classList.remove("avatar-fallback");
  detail.avatar.style.backgroundImage = "";

  if (player.use_photo && player.photo) {
    detail.avatar.textContent = "";
    detail.avatar.classList.add("has-photo");
    detail.avatar.style.backgroundImage = `url("${player.photo}")`;
  } else {
    detail.avatar.classList.add("avatar-fallback");
    detail.avatar.textContent = player.initials || "PL";
  }
}

function renderRecommendation(index) {
  const recommendation = recommendations[index];
  if (!recommendation) return;

  const player = recommendation.player;
  renderAvatar(player);
  detail.title.textContent = player.name;
  detail.meta.textContent = `${player.team.name} · ${player.position} · Age ${player.age || "n/a"}`;
  detail.score.textContent = recommendation.fit_score;
  detail.reason.textContent = recommendation.reason;
  detail.json.href = `/api/player/${player.id}`;
  renderList(detail.strengths, recommendation.strengths);
  renderList(detail.risks, recommendation.risks);
  applyScoreTone(detail.scoreBox, recommendation.score_tone);
  applyScoreTone(detail.radar, recommendation.score_tone);
  updateRadar(recommendation.score_parts);
}

function radarValuePoint(vertex, value) {
  const clamped = Math.max(0, Math.min(Number(value) || 0, 100)) / 100;
  return {
    x: radarCenter.x + (vertex.x - radarCenter.x) * clamped,
    y: radarCenter.y + (vertex.y - radarCenter.y) * clamped,
  };
}

function updateRadar(parts) {
  if (!detail.radar || !parts) return;

  const values = {
    output: Math.max(parts.goals_per_90 || 0, parts.assists_per_90 || 0, parts.goal_assist_per_90 || 0),
    role: parts.position_fit || 0,
    minutes: parts.minutes || 0,
    rating: parts.rating || 0,
    discipline: parts.discipline || 0,
  };

  const points = Object.entries(values).map(([key, value]) => {
    const point = radarValuePoint(radarVertices[key], value);
    const marker = detail.points[key];
    if (marker) {
      marker.setAttribute("cx", point.x.toFixed(1));
      marker.setAttribute("cy", point.y.toFixed(1));
    }
    return `${point.x.toFixed(1)},${point.y.toFixed(1)}`;
  });

  detail.radar.setAttribute("points", points.join(" "));
}

document.querySelectorAll(".shortlist-row").forEach((row) => {
  row.addEventListener("click", () => {
    document.querySelectorAll(".shortlist-row").forEach((item) => item.classList.remove("is-active"));
    row.classList.add("is-active");
    renderRecommendation(Number(row.dataset.index));
  });
});

if (recommendations.length) {
  renderRecommendation(0);
}

const statsTable = document.getElementById("stats-table");
const sortState = { key: "fit", direction: "desc" };

function sortRows(key, type, direction) {
  if (!statsTable) return;
  const tbody = statsTable.querySelector("tbody");
  const rows = Array.from(tbody.querySelectorAll("tr"));

  rows.sort((a, b) => {
    const aValue = a.dataset[key] || "";
    const bValue = b.dataset[key] || "";
    if (type === "number") {
      const aNumber = Number(aValue) || 0;
      const bNumber = Number(bValue) || 0;
      return direction === "asc" ? aNumber - bNumber : bNumber - aNumber;
    }
    return direction === "asc"
      ? aValue.localeCompare(bValue)
      : bValue.localeCompare(aValue);
  });

  rows.forEach((row) => tbody.appendChild(row));
}

function updateSortHeaders(activeButton, direction) {
  if (!statsTable) return;
  statsTable.querySelectorAll("th").forEach((header) => header.setAttribute("aria-sort", "none"));
  statsTable.querySelectorAll(".sort-button").forEach((button) => {
    button.classList.remove("is-active");
    const indicator = button.querySelector(".sort-indicator");
    if (indicator) indicator.textContent = "";
  });

  activeButton.classList.add("is-active");
  const header = activeButton.closest("th");
  if (header) header.setAttribute("aria-sort", direction === "asc" ? "ascending" : "descending");
  const indicator = activeButton.querySelector(".sort-indicator");
  if (indicator) indicator.textContent = direction === "asc" ? "↑" : "↓";
}

document.querySelectorAll(".sort-button").forEach((button) => {
  button.addEventListener("click", () => {
    const key = button.dataset.sort;
    const type = button.dataset.type;
    const isSameColumn = sortState.key === key;
    const defaultDirection = type === "number" ? "desc" : "asc";
    const direction = isSameColumn
      ? (sortState.direction === "desc" ? "asc" : "desc")
      : defaultDirection;

    sortState.key = key;
    sortState.direction = direction;
    sortRows(key, type, direction);
    updateSortHeaders(button, direction);
  });
});
