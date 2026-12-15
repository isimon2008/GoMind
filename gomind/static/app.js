// Draws the board in the browser and sends clicks to the Python server.

const CELL = 30;
const MARGIN = 30;
const COLUMN_LETTERS = "ABCDEFGHJKLMNOPQRST"; // Go skips the letter I
const STAR_POINTS = { 9: [2, 4, 6], 13: [3, 6, 9], 19: [3, 9, 15] };
const SVG_NS = "http://www.w3.org/2000/svg";
const MAX_WRONG_TRIES = 3;
const LEVELS_KYU = ["9k", "8k", "7k", "6k", "5k", "4k", "3k", "2k", "1k"];
const LEVELS_DAN = ["1d", "2d", "3d", "4d", "5d", "6d", "7d", "8d", "9d"];
const SOLVED_STORAGE_KEY = "gomind.solvedProblems.v5"; // v5: stable problem ids

const ENCOURAGEMENTS = [
  "Not quite, but good try! Read the position again and think about White's best answer.",
  "Close! Every strong player missed this shape once. Try another point.",
  "That move doesn't work yet, and that's how we learn. Give it another go!",
];
const COMFORT =
  "Don't worry. These shapes are hard at first, and now you've seen the answer, you'll recognize it next time. Here is the solution:";

let lessonSolved = false;

let currentLevel = null;
let currentCategory = null;
let problemList = [];
let currentProblem = null;
let playerMoves = [];
let wrongTries = 0;
let problemFinished = false;

function svgElement(tag, attributes) {
  const element = document.createElementNS(SVG_NS, tag);
  for (const [name, value] of Object.entries(attributes)) {
    element.setAttribute(name, value);
  }
  return element;
}

function svgText(content, attributes) {
  const text = svgElement("text", attributes);
  text.textContent = content;
  return text;
}

// labels: optional list of {x, y, number} drawn on top of the stones.
// marks: optional list of [x, y] points that get a triangle (the stones the problem is about).
// highlights: optional list of [x, y] empty points shown with a green dot (for example, found liberties).
// overlay.preview: [x, y] of a move waiting for a second click, drawn as a see-through black stone.
// overlay.previewColor: "W" to draw the see-through stone white instead.
// overlay.forbidden: [x, y] of a move the rules do not allow, crossed out in red.
// overlay.ownership: a row per board line of numbers from -1 (White's) to +1 (Black's), drawn as small squares.
// overlay.best: [x, y] of KataGo's suggested move, drawn as a blue ring.
// overlay.zone: [x, y] points to shade lightly (for example, a group's eye space).
// overlay.view: {x0, y0, x1, y1} to show only that part of the board, zoomed in.
// overlay.lastMove: [x, y] of the last stone played, marked with a red dot.
function drawBoard(containerId, grid, onPointClick, labels = [], marks = [], highlights = [], overlay = {}) {
  noticeBoardChange(containerId, grid); // a click when a stone lands (sounds.js)
  const boardSize = grid.length;
  const pixels = MARGIN * 2 + CELL * (boardSize - 1);
  const view = overlay.view || { x0: 0, y0: 0, x1: boardSize - 1, y1: boardSize - 1 };
  const left = view.x0 * CELL;
  const top = view.y0 * CELL;
  const width = MARGIN * 2 + CELL * (view.x1 - view.x0);
  const height = MARGIN * 2 + CELL * (view.y1 - view.y0);
  const svg = svgElement("svg", { viewBox: `${left} ${top} ${width} ${height}`, role: "img", "aria-label": "Go board" });
  svg.appendChild(svgElement("rect", { width: pixels, height: pixels, fill: "var(--board)" }));
  svg.appendChild(svgElement("rect", { width: pixels, height: pixels, fill: "url(#board-shine)" }));

  for (let i = 0; i < boardSize; i++) {
    const position = MARGIN + i * CELL;
    const end = MARGIN + (boardSize - 1) * CELL;
    svg.appendChild(svgElement("line", { x1: MARGIN, y1: position, x2: end, y2: position, stroke: "var(--board-line)" }));
    svg.appendChild(svgElement("line", { x1: position, y1: MARGIN, x2: position, y2: end, stroke: "var(--board-line)" }));
    // Coordinates along the top and left, only for lines inside the part that is shown:
    // a label for a line just past the edge would be cut in half.
    if (i >= view.x0 && i <= view.x1) {
      svg.appendChild(svgText(COLUMN_LETTERS[i], { x: position, y: top + 12, "text-anchor": "middle", "font-size": 11, fill: "var(--board-line)" }));
    }
    if (i >= view.y0 && i <= view.y1) {
      svg.appendChild(svgText(boardSize - i, { x: left + 8, y: position + 4, "text-anchor": "middle", "font-size": 11, fill: "var(--board-line)" }));
    }
  }

  for (const x of STAR_POINTS[boardSize] || []) {
    for (const y of STAR_POINTS[boardSize] || []) {
      svg.appendChild(svgElement("circle", { cx: MARGIN + x * CELL, cy: MARGIN + y * CELL, r: 3.5 }));
    }
  }

  grid.forEach((row, y) => {
    row.forEach((point, x) => {
      if (point === ".") return;
      // A soft shadow below and to the right, then the shiny stone itself.
      svg.appendChild(svgElement("circle", {
        cx: MARGIN + x * CELL + 1.2, cy: MARGIN + y * CELL + 1.6, r: CELL * 0.47, fill: "black", opacity: 0.25,
      }));
      svg.appendChild(svgElement("circle", {
        cx: MARGIN + x * CELL,
        cy: MARGIN + y * CELL,
        r: CELL * 0.47,
        fill: point === "B" ? "url(#stone-black)" : "url(#stone-white)",
        stroke: point === "B" ? "#000" : "#8f887c",
        "stroke-width": 0.6,
      }));
    });
  });

  for (const [x, y] of overlay.zone || []) {
    const size = CELL * 0.9;
    svg.appendChild(svgElement("rect", {
      x: MARGIN + x * CELL - size / 2, y: MARGIN + y * CELL - size / 2, width: size, height: size,
      rx: 4, fill: "#5aa9e6", opacity: 0.35,
    }));
  }

  if (overlay.ownership) {
    overlay.ownership.forEach((row, y) => {
      row.forEach((value, x) => {
        if (Math.abs(value) < 0.25) return;
        const owner = value > 0 ? "B" : "W";
        if (grid[y][x] === owner) return; // a living stone on its own side needs no square
        const size = CELL * 0.42;
        svg.appendChild(svgElement("rect", {
          x: MARGIN + x * CELL - size / 2,
          y: MARGIN + y * CELL - size / 2,
          width: size,
          height: size,
          fill: value > 0 ? "black" : "white",
          stroke: value > 0 ? "white" : "black",
          "stroke-width": 0.5,
          opacity: Math.min(1, Math.abs(value) + 0.15),
        }));
      });
    });
  }

  if (overlay.preview) {
    const [x, y] = overlay.preview;
    const white = overlay.previewColor === "W";
    svg.appendChild(svgElement("circle", {
      cx: MARGIN + x * CELL, cy: MARGIN + y * CELL, r: CELL * 0.47,
      fill: white ? "white" : "black", opacity: white ? 0.6 : 0.45, stroke: white ? "#8f887c" : "none",
    }));
  }

  if (overlay.forbidden) {
    const [x, y] = overlay.forbidden;
    const size = CELL * 0.3;
    for (const direction of [1, -1]) {
      svg.appendChild(svgElement("line", {
        x1: MARGIN + x * CELL - size, y1: MARGIN + y * CELL - size * direction,
        x2: MARGIN + x * CELL + size, y2: MARGIN + y * CELL + size * direction,
        stroke: "var(--wrong)", "stroke-width": 4, "stroke-linecap": "round",
      }));
    }
  }

  if (overlay.best) {
    const [x, y] = overlay.best;
    svg.appendChild(svgElement("circle", {
      cx: MARGIN + x * CELL, cy: MARGIN + y * CELL, r: CELL * 0.4,
      fill: "none", stroke: "#1565c0", "stroke-width": 3, "stroke-dasharray": "4 3",
    }));
  }

  for (const [x, y] of marks) {
    const cx = MARGIN + x * CELL;
    const cy = MARGIN + y * CELL;
    const size = CELL * 0.22;
    svg.appendChild(svgElement("polygon", {
      points: `${cx},${cy - size} ${cx - size},${cy + size * 0.8} ${cx + size},${cy + size * 0.8}`,
      fill: "none",
      stroke: grid[y][x] === "B" ? "white" : "var(--wrong)",
      "stroke-width": 2,
    }));
  }

  for (const [x, y] of highlights) {
    svg.appendChild(svgElement("circle", {
      cx: MARGIN + x * CELL, cy: MARGIN + y * CELL, r: CELL * 0.25, fill: "var(--correct)",
    }));
  }

  if (overlay.lastMove && !labels.some((label) => label.x === overlay.lastMove[0] && label.y === overlay.lastMove[1])) {
    const [x, y] = overlay.lastMove;
    svg.appendChild(svgElement("circle", { cx: MARGIN + x * CELL, cy: MARGIN + y * CELL, r: CELL * 0.16, fill: "#e0342b" }));
  }

  for (const { x, y, number } of labels) {
    const onBlack = grid[y][x] === "B";
    svg.appendChild(svgText(number, {
      x: MARGIN + x * CELL,
      y: MARGIN + y * CELL + 5,
      "text-anchor": "middle",
      "font-size": 15,
      "font-weight": "bold",
      fill: onBlack ? "white" : "black",
    }));
  }

  svg.addEventListener("click", (event) => {
    const point = svg.createSVGPoint();
    point.x = event.clientX;
    point.y = event.clientY;
    const local = point.matrixTransform(svg.getScreenCTM().inverse());
    const x = Math.round((local.x - MARGIN) / CELL);
    const y = Math.round((local.y - MARGIN) / CELL);
    if (x >= 0 && y >= 0 && x < boardSize && y < boardSize) onPointClick(x, y);
  });
  document.getElementById(containerId).replaceChildren(svg);
}

function pointName(x, y, size = 19) {
  return `${COLUMN_LETTERS[x]}${size - y}`;
}

function showFeedback(elementId, message, isCorrect) {
  const feedback = document.getElementById(elementId);
  feedback.textContent = message;
  feedback.className = isCorrect ? "correct" : "wrong";
}

function showScreen(screenId) {
  if (screenId !== "game-screen" && clockTimer) {
    saveGame(); // keep the time left, and pause the clocks while away from the game
    stopClock();
  }
  for (const screen of document.querySelectorAll("main > section")) {
    screen.hidden = screen.id !== screenId;
  }
  closeProfilePanel();
}

async function fetchJson(url, options = {}) {
  const response = await fetch(url, { ...options, headers: { ...languageHeader(), ...(options.headers || {}) } });
  if (!response.ok) throw new Error(`Server answered ${response.status}`);
  return response.json();
}

function postJson(url, body) {
  return fetchJson(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

function levelName(level) {
  const number = level.slice(0, -1);
  if (LANGUAGE === "zh") return level.endsWith("k") ? `${number}级` : `${number}段`;
  return level.endsWith("k") ? `${number} kyu` : `${number} dan`;
}

// ---------- Accounts and saved progress ----------
// Logged in: progress lives on the server. Not logged in: it lives in this browser.

const EXPERIENCED_KEY = "gomind.experienced";
let currentUser = null;
let accountSolved = new Set();
let accountMissed = []; // the player's mistake list, most recently added first
let allMistakes = []; // the whole mistake list while it is shown, before choosing one type
let accountLessons = new Set();
let accountExperienced = false;
let accountJoseki = new Set();
let accountJosekiMissed = []; // the player's joseki mistake list, most recently added first
let accountTours = new Set(); // page tours this account has been shown
let accountMarks = {}; // lesson id → "finished", "understood", or "confused"
const JOSEKI_LEARNED_KEY = "gomind.joseki";
const MISSED_STORAGE_KEY = "gomind.missedProblems";
const JOSEKI_MISSED_KEY = "gomind.josekiMistakes";
const LESSON_MARKS_KEY = "gomind.lessonMarks";

function loadJosekiLearned() {
  return currentUser ? accountJoseki : readLocalSet(JOSEKI_LEARNED_KEY);
}

function markJosekiLearned(key) {
  if (currentUser) {
    if (!accountJoseki.has(key)) showToast(t("+{coins} coins! {name} is happy.", { coins: 10, name: petName() }));
    accountJoseki.add(key);
    saveProgress({ joseki: [key] });
  } else {
    writeLocalSet(JOSEKI_LEARNED_KEY, readLocalSet(JOSEKI_LEARNED_KEY).add(key));
  }
}

// The answer to "Are you new to Go?": experienced players start on the level page.
function isExperienced() {
  if (currentUser) return accountExperienced;
  try {
    return localStorage.getItem(EXPERIENCED_KEY) === "true";
  } catch (error) {
    return false;
  }
}

function setExperienced(experienced) {
  if (currentUser) {
    accountExperienced = experienced;
    saveProgress({ experienced });
  }
  try {
    localStorage.setItem(EXPERIENCED_KEY, String(experienced));
  } catch (error) {
    // Private browsing can block storage; the choice still holds for this visit.
  }
}

function goHome() {
  if (!isExperienced()) showWelcome();
  else if (currentUser && currentProfile && !currentProfile.rank) showRankScreen();
  else showMainMenu();
}

function readLocalSet(key) {
  try {
    return new Set(JSON.parse(localStorage.getItem(key)) || []);
  } catch (error) {
    return new Set();
  }
}

function writeLocalSet(key, set) {
  try {
    localStorage.setItem(key, JSON.stringify([...set]));
  } catch (error) {
    // Private browsing can block storage; progress still counts for this visit.
  }
}

function loadSolvedProblems() {
  return currentUser ? accountSolved : readLocalSet(SOLVED_STORAGE_KEY);
}

function loadMissedProblems() {
  return currentUser ? accountMissed : [...readLocalSet(MISSED_STORAGE_KEY)];
}

// The player adds problems to their mistake list from the problem page; the newest goes first.
function addToMistakeList(problemId) {
  if (currentUser) {
    accountMissed = [problemId, ...accountMissed.filter((id) => id !== problemId)];
    saveProgress({ missed: [problemId] });
  } else {
    writeLocalSet(MISSED_STORAGE_KEY, new Set([problemId, ...readLocalSet(MISSED_STORAGE_KEY)]));
  }
}

function removeFromMistakeList(problemId) {
  if (currentUser) {
    accountMissed = accountMissed.filter((id) => id !== problemId);
    saveProgress({ unmissed: [problemId] });
  } else {
    const missed = readLocalSet(MISSED_STORAGE_KEY);
    missed.delete(problemId);
    writeLocalSet(MISSED_STORAGE_KEY, missed);
  }
}

function showMistakeListToggle() {
  const inList = loadMissedProblems().includes(currentProblem.id);
  const button = document.getElementById("mistake-list-toggle");
  button.textContent = inList ? t("✓ In my mistake list") : t("＋ Add to mistake list");
  button.setAttribute("aria-pressed", String(inList));
}

function toggleMistakeList() {
  if (!currentProblem) return;
  const inList = loadMissedProblems().includes(currentProblem.id);
  if (inList) removeFromMistakeList(currentProblem.id);
  else addToMistakeList(currentProblem.id);
  showToast(inList ? t("Taken off your mistake list.") : t("Added to your mistake list."));
  showMistakeListToggle();
}

function loadLessonsDone() {
  return currentUser ? accountLessons : readLocalSet(LESSONS_DONE_KEY);
}

function readLocalMarks() {
  try {
    return JSON.parse(localStorage.getItem(LESSON_MARKS_KEY)) || {};
  } catch (error) {
    return {};
  }
}

// The player's own mark for a lesson, if they chose one.
function chosenLessonMark(lessonId) {
  return (currentUser ? accountMarks : readLocalMarks())[lessonId] || null;
}

// The mark shown for a lesson: the player's own choice, or Finished once they have solved it.
function lessonMark(lessonId) {
  return chosenLessonMark(lessonId) || (loadLessonsDone().has(lessonId) ? "finished" : null);
}

function setLessonMark(lessonId, mark) {
  if (currentUser) {
    accountMarks[lessonId] = mark;
    saveProgress({ marks: { [lessonId]: mark } });
    return;
  }
  const marks = readLocalMarks();
  marks[lessonId] = mark;
  try {
    localStorage.setItem(LESSON_MARKS_KEY, JSON.stringify(marks));
  } catch (error) {
    // Private browsing can block storage; the mark is lost when the page closes.
  }
}

function saveProgress(update) {
  postJson("/api/progress", update).catch(() => {
    // The next login merges browser progress again, so a missed save is not lost for good.
  });
}

function markProblemSolved(problemId) {
  if (currentUser) {
    if (!accountSolved.has(problemId)) showToast(t("+{coins} coins! {name} is happy.", { coins: 10, name: petName() }));
    accountSolved.add(problemId);
    saveProgress({ solved: [problemId] });
  } else {
    writeLocalSet(SOLVED_STORAGE_KEY, readLocalSet(SOLVED_STORAGE_KEY).add(problemId));
  }
}

function markLessonDone(lessonId) {
  if (currentUser) {
    if (!accountLessons.has(lessonId)) showToast(t("+{coins} coins! {name} is happy.", { coins: 5, name: petName() }));
    accountLessons.add(lessonId);
    saveProgress({ lessons: [lessonId] });
  } else {
    writeLocalSet(LESSONS_DONE_KEY, readLocalSet(LESSONS_DONE_KEY).add(lessonId));
  }
}

function showAccountBar() {
  const accountButton = document.getElementById("account-button");
  accountButton.hidden = Boolean(currentUser);
  accountButton.title = t("Not logged in: progress is saved in this browser only.");
  document.getElementById("profile-button").hidden = !currentUser;
  if (currentUser) refreshProfile();
  showPetButton();
}

// Once the account holds this browser's progress, the browser forgets it, so an account made later in
// the same browser does not inherit it. (Lingxi's new account once started with 19 lessons it never did.)
function forgetBrowserProgress() {
  for (const key of [SOLVED_STORAGE_KEY, MISSED_STORAGE_KEY, LESSONS_DONE_KEY, JOSEKI_LEARNED_KEY, JOSEKI_MISSED_KEY, LESSON_MARKS_KEY]) {
    try {
      localStorage.removeItem(key);
    } catch (error) {
      // Without storage there is nothing to forget.
    }
  }
}

async function loggedIn(username) {
  currentUser = username;
  // Copy anything solved in this browser before logging in into the account.
  const update = {
    solved: [...readLocalSet(SOLVED_STORAGE_KEY)],
    missed: [...readLocalSet(MISSED_STORAGE_KEY)].reverse(), // oldest first, so the newest ends up first
    lessons: [...readLocalSet(LESSONS_DONE_KEY)],
    joseki: [...readLocalSet(JOSEKI_LEARNED_KEY)],
    joseki_missed: [...readLocalSet(JOSEKI_MISSED_KEY)].reverse(), // oldest first, so the newest ends up first
  };
  try {
    if (localStorage.getItem(EXPERIENCED_KEY) === "true") update.experienced = true;
  } catch (error) {
    // Without storage there is no browser choice to copy.
  }
  const progress = await postJson("/api/progress", update);
  accountSolved = new Set(progress.solved);
  accountMissed = progress.missed;
  accountLessons = new Set(progress.lessons);
  accountExperienced = progress.experienced;
  accountJoseki = new Set(progress.joseki);
  accountJosekiMissed = progress.joseki_missed;
  // Tours are not copied from the browser: a new account sees each one, even where the browser has.
  accountTours = new Set(progress.tours);
  // Browser marks are copied only for lessons the account has no mark for yet.
  const browserMarks = Object.entries(readLocalMarks()).filter(([lessonId]) => !(lessonId in progress.marks));
  accountMarks = browserMarks.length
    ? (await postJson("/api/progress", { marks: Object.fromEntries(browserMarks) })).marks
    : progress.marks;
  forgetBrowserProgress();
  try {
    currentProfile = await fetchJson("/api/profile");
  } catch (error) {
    currentProfile = null;
  }
  showAccountBar();
}

async function checkLogin() {
  try {
    const { username } = await fetchJson("/api/me");
    if (username) await loggedIn(username);
  } catch (error) {
    // The site still works without an account.
  }
  showAccountBar();
}

async function submitAccountForm(event, url) {
  event.preventDefault();
  const form = event.target;
  const credentials = { username: form.username.value.trim(), password: form.password.value };
  try {
    const response = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json", ...languageHeader() },
      body: JSON.stringify(credentials),
    });
    const result = await response.json();
    if (!response.ok) {
      showFeedback("account-feedback", result.detail || t("Something went wrong. Please try again."), false);
      return;
    }
    form.reset();
    await loggedIn(result.username);
    showFeedback("account-feedback", t("Welcome, {name}! Your progress will be saved from now on.", { name: result.username }), true);
    // A new account first answers "Are you new to Go?": most new players don't know their level yet.
    setTimeout(url === "/api/register" ? showWelcome : goHome, 1200);
  } catch (error) {
    showFeedback("account-feedback", t("Could not reach the server. Check that it is running and try again."), false);
  }
}

async function logOut() {
  try {
    await postJson("/api/logout", {});
  } catch (error) {
    // Even if the server is unreachable, forget the login here.
  }
  currentUser = null;
  currentProfile = null;
  accountSolved = new Set();
  accountMissed = [];
  accountJosekiMissed = [];
  accountTours = new Set();
  accountLessons = new Set();
  accountMarks = {};
  accountExperienced = false;
  showAccountBar();
  goHome();
}

function describeDate(seconds) {
  const locale = LANGUAGE === "zh" ? "zh-CN" : "en-US";
  return new Date(seconds * 1000).toLocaleDateString(locale, { month: "short", day: "numeric", year: "numeric" });
}

// ---------- Exercise and game records ----------

let recordsKind = "exercise";
let recordsItems = []; // each has a time (seconds) and a kind: "problem", "lesson", or "game"
let recordsMonth = new Date();
let recordsDay = null; // "YYYY-MM-DD" of the selected day

function dayKey(seconds) {
  const date = new Date(seconds * 1000);
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`;
}

function locale() {
  return LANGUAGE === "zh" ? "zh-CN" : "en-US";
}

function gameRow(game) {
  const item = document.createElement("li");
  item.className = "game-row";
  const label = document.createElement("span");
  const state = game.status === "playing" ? t("Not finished") : game.result || t("Finished");
  const opponent = game.level === "human"
    ? t("vs {name} (you were {color})", { name: game.opponent, color: t(game.color === "B" ? "Black" : "White") })
    : levelName(game.level);
  label.textContent = `${opponent} · ${game.size}×${game.size} · ${t("{count} moves", { count: game.move_count })} · ${state}`;
  const review = document.createElement("button");
  review.className = "secondary small";
  review.textContent = t("Review");
  review.addEventListener("click", () => openReview(game.id));
  item.append(label, review);
  if (game.status === "playing") {
    const resume = document.createElement("button");
    resume.className = "small";
    resume.textContent = t("Continue");
    resume.addEventListener("click", () => openSavedGame(game.id));
    item.appendChild(resume);
  }
  return item;
}

function showRecordStats(stats) {
  const activeDays = new Set(recordsItems.map((item) => dayKey(item.time))).size;
  document.getElementById("records-stats").replaceChildren(...[...stats, [t("Active days"), activeDays]].map(([label, value]) => {
    const tile = document.createElement("div");
    tile.className = "stat-tile";
    const number = document.createElement("strong");
    number.textContent = value;
    const name = document.createElement("span");
    name.textContent = label;
    tile.append(number, name);
    return tile;
  }));
}

async function showRecords(kind) {
  recordsKind = kind;
  showScreen("records-screen");
  document.getElementById("records-title").textContent = t(kind === "exercise" ? "Exercise records" : "Game records");
  const list = document.getElementById("records-list");
  list.textContent = t("Loading…");
  try {
    const profile = currentProfile || (await fetchJson("/api/profile"));
    const since = t("Member since {date}", { date: describeDate(profile.member_since) });
    const last = profile.last_visit
      ? t("Last visit: {date}", { date: describeDate(profile.last_visit) })
      : t("This is your first visit.");
    document.getElementById("records-member").textContent = `${since} · ${last}`;
    if (kind === "exercise") {
      const records = await fetchJson("/api/records/exercise");
      recordsItems = [
        ...records.problems.map((problem) => ({ ...problem, kind: "problem" })),
        ...records.lessons.filter((lesson) => lesson.time).map((lesson) => ({ ...lesson, kind: "lesson" })),
      ];
      showRecordStats([
        [t("Problems solved"), records.problems.length],
        [t("Lesson steps"), `${records.lessons.length}/${profile.lesson_steps}`],
      ]);
    } else {
      const games = await fetchJson("/api/games");
      recordsItems = games.map((game) => ({ ...game, time: game.created_at, kind: "game" }));
      showRecordStats([[t("Games played"), games.length]]);
    }
  } catch (error) {
    list.textContent = t("Could not load your records. Try again in a moment.");
    return;
  }
  // Start on the most recent active day, or today.
  const latest = recordsItems.reduce((newest, item) => Math.max(newest, item.time), 0);
  const start = latest ? new Date(latest * 1000) : new Date();
  recordsMonth = new Date(start.getFullYear(), start.getMonth(), 1);
  recordsDay = latest ? dayKey(latest) : null;
  renderCalendar();
  renderRecordsDay();
}

function renderCalendar() {
  const counts = {};
  for (const item of recordsItems) counts[dayKey(item.time)] = (counts[dayKey(item.time)] || 0) + 1;
  document.getElementById("calendar-month").textContent =
    recordsMonth.toLocaleDateString(locale(), { year: "numeric", month: "long" });

  const grid = document.getElementById("calendar-grid");
  const cells = [];
  const mondayFirst = LANGUAGE === "zh"; // Chinese calendars start on Monday, American ones on Sunday
  for (let i = 0; i < 7; i++) {
    const weekday = new Date(2026, 0, (mondayFirst ? 5 : 4) + i); // Jan 4, 2026 was a Sunday
    const cell = document.createElement("div");
    cell.className = "calendar-weekday";
    cell.textContent = weekday.toLocaleDateString(locale(), { weekday: "short" });
    cells.push(cell);
  }
  const firstWeekday = (recordsMonth.getDay() + (mondayFirst ? 6 : 0)) % 7;
  for (let i = 0; i < firstWeekday; i++) cells.push(document.createElement("div"));
  const daysInMonth = new Date(recordsMonth.getFullYear(), recordsMonth.getMonth() + 1, 0).getDate();
  const today = dayKey(Date.now() / 1000);
  for (let day = 1; day <= daysInMonth; day++) {
    const date = new Date(recordsMonth.getFullYear(), recordsMonth.getMonth(), day);
    const key = dayKey(date.getTime() / 1000);
    const count = counts[key] || 0;
    const button = document.createElement("button");
    const activity = count === 0 ? "" : count === 1 ? " activity-1" : count <= 4 ? " activity-2" : " activity-3";
    button.className = `calendar-day${activity}${key === today ? " today" : ""}${key === recordsDay ? " selected" : ""}`;
    button.innerHTML = `<span>${day}</span>${count ? `<small>${count}</small>` : ""}`;
    button.setAttribute("aria-label", `${date.toLocaleDateString(locale(), { month: "long", day: "numeric" })}: ${count}`);
    button.addEventListener("click", () => {
      recordsDay = key;
      renderCalendar();
      renderRecordsDay();
    });
    cells.push(button);
  }
  grid.replaceChildren(...cells);
}

function changeRecordsMonth(step) {
  recordsMonth = new Date(recordsMonth.getFullYear(), recordsMonth.getMonth() + step, 1);
  renderCalendar();
}

function renderRecordsDay() {
  const title = document.getElementById("records-day-title");
  const list = document.getElementById("records-list");
  if (!recordsDay) {
    title.textContent = "";
    list.textContent = t(recordsKind === "exercise"
      ? "No exercise yet. Solve a problem and it will appear on the calendar."
      : "No games yet. Pick your level and click Play a game against the AI.");
    return;
  }
  const [year, month, day] = recordsDay.split("-").map(Number);
  title.textContent = new Date(year, month - 1, day).toLocaleDateString(locale(), { weekday: "long", month: "long", day: "numeric" });
  const items = recordsItems.filter((item) => dayKey(item.time) === recordsDay).sort((a, b) => a.time - b.time);
  if (items.length === 0) {
    list.textContent = t("Nothing on this day.");
    return;
  }
  problemList = items.filter((item) => item.kind === "problem").map((item) => ({ id: item.problem_id }));
  list.replaceChildren(...items.map((item) => {
    if (item.kind === "game") return gameRow(item);
    const row = document.createElement("li");
    if (item.kind === "lesson") {
      row.textContent = t("Lesson step: {title}", { title: item.title });
      row.className = "record-lesson";
      return row;
    }
    const button = document.createElement("button");
    button.className = "secondary record-problem";
    button.textContent = `✓ ${levelName(item.level)} · ${item.category} · ${item.goal}`;
    button.addEventListener("click", () => openProblem(item.problem_id));
    row.appendChild(button);
    return row;
  }));
}

// ---------- Profile ----------

const DAY_SECONDS = 24 * 60 * 60;
let currentProfile = null;

function showAvatar(elementId, profile) {
  const avatar = document.getElementById(elementId);
  if (profile.has_photo) {
    const image = document.createElement("img");
    image.src = `/api/profile/photo?updated=${Date.now()}`;
    image.alt = "";
    avatar.replaceChildren(image);
  } else {
    avatar.textContent = (profile.display_name || profile.username).charAt(0).toUpperCase();
  }
}

function showRank(badgeId, nameId, rank, size) {
  document.getElementById(badgeId).innerHTML = rank ? rankBadge(rank, size) : "";
  document.getElementById(nameId).textContent = rank ? levelName(rank) : t("Level not chosen yet");
}

// An encouraging sentence chosen from the player's own progress.
function encouragement(profile) {
  const now = Date.now() / 1000;
  const daysAway = profile.last_visit ? Math.floor((now - profile.last_visit) / DAY_SECONDS) : 0;
  if (!profile.last_visit && profile.solved === 0 && profile.games_played === 0) {
    return t("Welcome to GoMind! Start with a few problems at your level, or play a game against the AI.");
  }
  if (daysAway >= 3) {
    return t("Welcome back! It's been {days} days. A few problems will warm you up.", { days: daysAway });
  }
  if (profile.solved === 0) return t("Your first problem is waiting. Pick your level and give it a try!");
  if (profile.games_played === 0) return t("You haven't played the AI yet. Try a game at your level!");
  const target = Math.ceil((profile.solved + 1) / 10) * 10;
  const choices = [
    t("You've solved {solved} problems. {left} more and you reach {target}!", { solved: profile.solved, left: target - profile.solved, target }),
    t("Every strong player solved thousands of problems. Keep going!"),
    t("A little practice every day makes a big difference."),
    t("Review your last game to find the move that changed it."),
  ];
  return choices[Math.floor(now / DAY_SECONDS) % choices.length]; // a new sentence each day
}

// Load the profile and show it on the top-right button and in the panel.
async function refreshProfile() {
  try {
    currentProfile = await fetchJson("/api/profile");
  } catch (error) {
    return;
  }
  const profile = currentProfile;
  showAvatar("profile-button-avatar", profile);
  document.getElementById("profile-button-badge").innerHTML = profile.rank ? rankBadge(profile.rank, 30) : "";
  document.getElementById("profile-button-name").textContent = profile.display_name || profile.username;
  document.getElementById("profile-button-rank").textContent = profile.rank ? levelName(profile.rank) : t("My profile");
  document.getElementById("profile-button").setAttribute("aria-label", t("Profile of {name}", { name: profile.display_name || profile.username }));
  showAvatar("profile-avatar", profile);
  document.getElementById("profile-name").textContent = profile.display_name || profile.username;
  document.getElementById("profile-username").textContent = `@${profile.username}`;
  showRank("profile-badge", "profile-rank", profile.rank, 88);
  document.getElementById("profile-encouragement").textContent = encouragement(profile);
}

function closeProfilePanel() {
  document.getElementById("profile-panel").hidden = true;
  document.getElementById("profile-button").setAttribute("aria-expanded", "false");
}

async function toggleProfilePanel(event) {
  event.stopPropagation();
  const panel = document.getElementById("profile-panel");
  closeSettingsPanel();
  if (!panel.hidden) {
    closeProfilePanel();
    return;
  }
  await refreshProfile();
  panel.hidden = false;
  document.getElementById("profile-button").setAttribute("aria-expanded", "true");
}

// Choosing a level: shown to experienced players without one, and from the profile.
let afterRankChosen = null;

function showRankScreen(next = null) {
  afterRankChosen = next;
  showScreen("rank-screen");
  document.getElementById("rank-feedback").textContent = "";
  const current = currentProfile && currentProfile.rank;
  for (const [containerId, levels] of [["kyu-badges", LEVELS_KYU], ["dan-badges", LEVELS_DAN]]) {
    document.getElementById(containerId).replaceChildren(...levels.map((level) => {
      const button = document.createElement("button");
      button.className = level === current ? "selected" : "";
      button.innerHTML = `${rankBadge(level, 96)}<span>${levelName(level)}</span>`;
      if (level === current) {
        const tag = document.createElement("span");
        tag.className = "rank-current";
        tag.textContent = t("Current");
        button.appendChild(tag);
      }
      button.setAttribute("aria-label", levelName(level));
      button.addEventListener("click", () => chooseRank(level));
      return button;
    }));
  }
}

async function chooseRank(level) {
  if (!currentUser) {
    showLevelScreen().then(() => selectLevel(level));
    return;
  }
  try {
    const response = await fetch("/api/profile/rank", {
      method: "PUT",
      headers: { "Content-Type": "application/json", ...languageHeader() },
      body: JSON.stringify({ rank: level }),
    });
    if (!response.ok) throw new Error(`Server answered ${response.status}`);
    currentProfile = await response.json();
    await refreshProfile();
  } catch (error) {
    showFeedback("rank-feedback", t("Could not save your level. Try again in a moment."), false);
    return;
  }
  if (afterRankChosen) {
    afterRankChosen();
  } else {
    await showLevelScreen();
    selectLevel(level);
  }
}

async function showProfileEditor() {
  showScreen("profile-screen");
  document.getElementById("profile-feedback").textContent = "";
  try {
    currentProfile = await fetchJson("/api/profile");
  } catch (error) {
    showFeedback("profile-feedback", t("Could not load your profile. Try again in a moment."), false);
    return;
  }
  const form = document.getElementById("profile-form");
  form.display_name.value = currentProfile.display_name;
  form.gender.value = currentProfile.gender;
  form.birth_date.value = currentProfile.birth_date;
  form.birth_date.max = new Date().toISOString().slice(0, 10);
  showAvatar("profile-photo-preview", currentProfile);
  showRank("edit-rank-badge", "edit-rank-name", currentProfile.rank, 88);
  document.getElementById("remove-photo-button").hidden = !currentProfile.has_photo;
}

async function saveProfile(event) {
  event.preventDefault();
  const form = event.target;
  const update = { display_name: form.display_name.value, gender: form.gender.value, birth_date: form.birth_date.value };
  try {
    const response = await fetch("/api/profile", {
      method: "PUT",
      headers: { "Content-Type": "application/json", ...languageHeader() },
      body: JSON.stringify(update),
    });
    const result = await response.json();
    if (!response.ok) {
      showFeedback("profile-feedback", result.detail || t("Something went wrong. Please try again."), false);
      return;
    }
    currentProfile = result;
    showAvatar("profile-photo-preview", result);
    showFeedback("profile-feedback", t("Your profile is saved."), true);
  } catch (error) {
    showFeedback("profile-feedback", t("Could not reach the server. Check that it is running and try again."), false);
  }
}

async function uploadPhoto(event) {
  const file = event.target.files[0];
  event.target.value = "";
  if (!file) return;
  if (file.size > 2 * 1024 * 1024) {
    showFeedback("profile-feedback", t("Photos can be at most 2 MB."), false);
    return;
  }
  try {
    const response = await fetch("/api/profile/photo", {
      method: "PUT",
      headers: { "Content-Type": file.type || "application/octet-stream", ...languageHeader() },
      body: file,
    });
    const result = await response.json();
    if (!response.ok) {
      showFeedback("profile-feedback", result.detail || t("Something went wrong. Please try again."), false);
      return;
    }
    currentProfile.has_photo = true;
    showAvatar("profile-photo-preview", currentProfile);
    document.getElementById("remove-photo-button").hidden = false;
    showFeedback("profile-feedback", t("Your new photo is saved."), true);
  } catch (error) {
    showFeedback("profile-feedback", t("Could not reach the server. Check that it is running and try again."), false);
  }
}

async function removePhoto() {
  try {
    await fetchJson("/api/profile/photo", { method: "DELETE" });
    currentProfile.has_photo = false;
    showAvatar("profile-photo-preview", currentProfile);
    document.getElementById("remove-photo-button").hidden = true;
    showFeedback("profile-feedback", t("Your photo was removed."), true);
  } catch (error) {
    showFeedback("profile-feedback", t("Could not reach the server. Check that it is running and try again."), false);
  }
}

// ---------- Pet ----------

const FOOD_ICONS = { fish: "🐟", chicken: "🍗", carrot: "🥕", strawberry: "🍓", cake: "🧁", milk: "🥛" };
const FOOD_NAMES = {
  fish: "Fish snack", chicken: "Chicken leg", carrot: "Carrot", strawberry: "Strawberry", cake: "Little cake", milk: "Milk",
};
let pet = null;
let petBusy = false; // true while it is eating or playing

function petName() {
  return (pet && pet.name) || t("Tuanzi");
}

function petIsAsleep() {
  const hour = new Date().getHours();
  return hour >= 0 && hour < 6; // it sleeps from 12 AM to 6 AM, your local time
}

function petState() {
  if (petIsAsleep()) return "sleep";
  if (pet.fullness < 30 || pet.mood < 30) return "sad";
  if (pet.mood >= 70 && pet.fullness >= 50) return "happy";
  return "normal";
}

function petSays(text) {
  document.getElementById("pet-speech").textContent = text;
}

function idleSpeech() {
  const owner = currentProfile ? currentProfile.display_name || currentProfile.username : t("you");
  if (petIsAsleep()) return t("Zzz… {name} is sleeping. Come back after 6 AM.", { name: petName() });
  if (pet.fullness < 30) return t("I'm hungry… can I have a snack?");
  if (pet.mood < 30) return t("I'm bored. Play with me!");
  const lines = [
    t("Did {owner} eat well today?", { owner }),
    t("Let's solve a problem together!"),
    t("I love watching you play Go!"),
    t("One more problem? I'll cheer for you!"),
  ];
  return lines[Math.floor(Math.random() * lines.length)];
}

function drawPet(state = petState()) {
  document.getElementById("pet-body").innerHTML = petSvg(state, 220);
  document.getElementById("pet-body").setAttribute("aria-label", t("Pet {name}", { name: petName() }));
  document.getElementById("pet-stage").classList.toggle("night", state === "sleep");
  document.getElementById("pet-fullness").value = pet.fullness;
  document.getElementById("pet-mood").value = pet.mood;
  document.getElementById("pet-coins").textContent = `🪙 ${pet.coins}`;
  document.getElementById("pet-button").innerHTML = petSvg(state === "sleep" ? "sleep" : petState(), 44);
}

function showPetButton() {
  document.getElementById("pet-button").hidden = !currentUser;
  document.getElementById("pet-button").setAttribute("aria-label", t("Pet"));
  if (currentUser) fetchJson("/api/pet").then((loaded) => {
    pet = loaded;
    document.getElementById("pet-button").innerHTML = petSvg(petState(), 44);
  }).catch(() => {});
}

async function showPetScreen() {
  showScreen("pet-screen");
  try {
    pet = await fetchJson("/api/pet");
  } catch (error) {
    petSays(t("Could not reach the server. Check that it is running and try again."));
    return;
  }
  document.getElementById("pet-name").value = pet.name;
  document.getElementById("pet-name").placeholder = t("Tuanzi");
  document.getElementById("food-shop").replaceChildren(...pet.foods.map((food) => {
    const button = document.createElement("button");
    button.innerHTML = `<span class="food-icon">${FOOD_ICONS[food.id]}</span><span>${t(FOOD_NAMES[food.id])}</span><small>🪙 ${food.price}</small>`;
    button.addEventListener("click", (event) => feedPet(food.id, event.currentTarget));
    return button;
  }));
  drawPet();
  petSays(idleSpeech());
}

function floatHearts(count = 3) {
  const effects = document.getElementById("pet-effects");
  for (let i = 0; i < count; i++) {
    const heart = document.createElement("span");
    heart.className = "heart";
    heart.textContent = "💗";
    heart.style.left = `${45 + (i - count / 2) * 6}%`;
    heart.style.top = "45%";
    heart.style.setProperty("--drift", `${(i - (count - 1) / 2) * 30}px`);
    heart.style.animationDelay = `${i * 0.15}s`;
    effects.appendChild(heart);
    setTimeout(() => heart.remove(), 2000);
  }
}

async function petAction(url, body) {
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...languageHeader() },
    body: JSON.stringify(body),
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.detail || t("Something went wrong. Please try again."));
  return result;
}

async function feedPet(food, button) {
  if (petBusy) return;
  if (petIsAsleep()) {
    petSays(t("Shh, {name} is sleeping. Come back after 6 AM.", { name: petName() }));
    return;
  }
  petBusy = true;
  try {
    const updated = await petAction("/api/pet/feed", { food });
    // The food flies from the shop into its mouth.
    const stage = document.getElementById("pet-stage").getBoundingClientRect();
    const from = button.getBoundingClientRect();
    const flying = document.createElement("span");
    flying.className = "flying-food";
    flying.textContent = FOOD_ICONS[food];
    flying.style.left = `${from.left - stage.left + from.width / 2 - 14}px`;
    flying.style.top = `${from.top - stage.top}px`;
    document.getElementById("pet-effects").appendChild(flying);
    const mouthX = stage.width / 2 - 14;
    const mouthY = stage.height * 0.55;
    await flying.animate([
      { transform: "translate(0, 0) scale(1)" },
      { transform: `translate(${mouthX - parseFloat(flying.style.left)}px, ${mouthY - parseFloat(flying.style.top)}px) scale(0.4)` },
    ], { duration: 700, easing: "ease-in" }).finished;
    flying.remove();
    pet = { ...pet, ...updated };
    drawPet("eat");
    petSays(t("Yummy! Thank you!"));
    await new Promise((done) => setTimeout(done, 1300));
    floatHearts(4);
    drawPet();
  } catch (error) {
    petSays(error.message);
  } finally {
    petBusy = false;
  }
}

async function playWithPet(play) {
  if (petBusy) return;
  if (petIsAsleep()) {
    petSays(t("Shh, {name} is sleeping. Come back after 6 AM.", { name: petName() }));
    return;
  }
  petBusy = true;
  try {
    pet = { ...pet, ...(await petAction("/api/pet/play", { play })) };
    const body = document.getElementById("pet-body");
    if (play === "ball") {
      const ball = document.createElement("span");
      ball.className = "ball";
      ball.textContent = "⚽";
      ball.style.left = "50%";
      ball.style.top = "55%";
      document.getElementById("pet-effects").appendChild(ball);
      setTimeout(() => ball.remove(), 1300);
      petSays(t("Again! Again!"));
    } else {
      petSays(t("Hehe, that tickles!"));
    }
    drawPet("happy");
    body.classList.remove("wiggle");
    void body.offsetWidth; // restart the wiggle animation
    body.classList.add("wiggle");
    floatHearts(play === "ball" ? 3 : 2);
    await new Promise((done) => setTimeout(done, 1200));
    drawPet();
  } catch (error) {
    petSays(error.message);
  } finally {
    petBusy = false;
  }
}

async function renamePet() {
  const input = document.getElementById("pet-name");
  if (!pet || input.value.trim() === pet.name) return;
  try {
    const response = await fetch("/api/pet/name", {
      method: "PUT",
      headers: { "Content-Type": "application/json", ...languageHeader() },
      body: JSON.stringify({ name: input.value }),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.detail);
    pet = { ...pet, ...result };
    input.value = pet.name;
    petSays(t("I love my name! Call me {name}.", { name: petName() }));
  } catch (error) {
    petSays(error.message || t("Something went wrong. Please try again."));
  }
}

let toastTimer = null;

function showToast(text) {
  const toast = document.getElementById("toast");
  toast.textContent = text;
  toast.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { toast.hidden = true; }, 2500);
}

// ---------- Settings panel: theme, layout, text size, and background music ----------

function renderMusicPanel() {
  const settings = musicSettings();
  document.getElementById("music-on").checked = settings.on;
  document.getElementById("stone-sounds-on").checked = stoneSoundsOn();
  document.getElementById("music-volume").value = settings.volume;
  document.getElementById("settings-button").setAttribute("aria-label", t("Settings"));
  document.getElementById("music-tracks").replaceChildren(...Object.entries(TRACKS).map(([key, track]) => {
    const button = document.createElement("button");
    button.setAttribute("role", "radio");
    button.setAttribute("aria-checked", String(key === settings.track));
    button.textContent = t(track.name);
    button.addEventListener("click", () => {
      saveMusicSettings({ ...musicSettings(), track: key, on: true });
      startMusic();
      renderMusicPanel();
    });
    return button;
  }));
}

function closeSettingsPanel() {
  document.getElementById("settings-panel").hidden = true;
  document.getElementById("settings-button").setAttribute("aria-expanded", "false");
}

function toggleSettingsPanel(event) {
  event.stopPropagation();
  const panel = document.getElementById("settings-panel");
  closeProfilePanel();
  if (!panel.hidden) {
    closeSettingsPanel();
    return;
  }
  renderMusicPanel();
  panel.hidden = false;
  document.getElementById("settings-button").setAttribute("aria-expanded", "true");
}

// Browsers only allow sound after the visitor interacts with the page, so music that was on
// last time starts with the first click.
function resumeMusicOnFirstClick() {
  if (!musicSettings().on) return;
  document.addEventListener("pointerdown", () => { if (!musicTimer) startMusic(); }, { once: true });
}

// ---------- Welcome page ----------

let famousMoments = null;

function showWelcome() {
  showScreen("welcome-screen");
  showFamousMoment();
}

// A famous move from a real game, a different one at random each visit, with why it is famous.
async function showFamousMoment() {
  const figure = document.getElementById("famous-moment");
  try {
    famousMoments = famousMoments || await fetchJson("/api/famous-moments");
  } catch (error) {
    return; // the page works without its picture
  }
  if (famousMoments.length === 0) return;
  const moment = famousMoments[Math.floor(Math.random() * famousMoments.length)];
  document.getElementById("welcome-board").replaceChildren(boardThumbnail({ ...moment.preview, mark: moment.point }));
  document.getElementById("famous-title").textContent = moment.title;
  document.getElementById("famous-story").textContent = moment.story;
  document.getElementById("famous-open").onclick = () => openProGame(moment.game, moment.move);
  figure.hidden = false;
}

// ---------- Rules course ----------

const LESSONS_DONE_KEY = "gomind.lessonsDone";
let lessonList = [];
let lessonIndex = 0;
let currentLesson = null;
let foundPoints = [];

// The 15 rules in the order the server lists them, under headings a beginner can scan.
const RULE_GROUPS = [
  { title: "The basics", count: 3 },
  { title: "Liberties and capturing", count: 4 },
  { title: "Territory and scoring", count: 4 },
  { title: "Special situations", count: 4 },
];

function ruleCard(rule) {
  const item = document.createElement("li");
  item.className = "rule-card";
  const number = document.createElement("span");
  number.className = "rule-number";
  number.textContent = rule.number;
  number.setAttribute("aria-hidden", "true");
  const words = document.createElement("div");
  const title = document.createElement("strong");
  title.textContent = rule.title;
  const text = document.createElement("p");
  text.textContent = rule.text;
  words.append(title, text);
  item.append(number, words);
  return item;
}

function ruleGroupSections(rules) {
  let start = 0;
  return RULE_GROUPS.map((group) => {
    const section = document.createElement("section");
    section.className = "rule-group";
    const heading = document.createElement("h3");
    heading.textContent = t(group.title);
    const cards = document.createElement("ul");
    cards.className = "rule-cards";
    cards.replaceChildren(...rules.slice(start, start + group.count).map(ruleCard));
    start += group.count;
    section.append(heading, cards);
    return section;
  });
}

async function showRules() {
  showScreen("rules-screen");
  const list = document.getElementById("rules-list");
  list.textContent = t("Loading rules…");
  try {
    const rules = await fetchJson("/api/rules");
    list.replaceChildren(...ruleGroupSections(rules));
    const started = loadLessonsDone().size > 0;
    document.getElementById("start-exercises-button").textContent = started ? t("Continue the exercises") : t("Start the exercises");
  } catch (error) {
    list.textContent = t("Could not load the rules. Refresh the page to try again.");
  }
}

// ---------- Animations: the "What is Go?" game and each rule's demo ----------

const ANIMATION_STEP_DELAY = 1100; // ms between steps that keep the same caption
const MINIMUM_READING_DELAY = 3000; // ms to read a new caption, at least

// Territory as an ownership grid (+1 Black, -1 White), so drawBoard marks it with small squares.
function territoryGrid(territory, size) {
  const grid = Array.from({ length: size }, () => Array(size).fill(0));
  for (const [x, y] of territory.B) grid[y][x] = 1;
  for (const [x, y] of territory.W) grid[y][x] = -1;
  return grid;
}

function readingDelay(caption) {
  const perCharacter = LANGUAGE === "zh" ? 120 : 40;
  return Math.max(MINIMUM_READING_DELAY, caption.length * perCharacter);
}

// Plays board pictures one after another, each with a caption. `ids` names the page elements it uses.
function createFramePlayer(ids, onLastFrame = () => {}) {
  const element = (name) => document.getElementById(ids[name]);
  let frames = [];
  let view = null;
  let step = 0;
  let playing = false;
  let timer = null;

  function draw() {
    const frame = frames[step];
    const overlay = { view, lastMove: frame.move };
    if (frame.territory) overlay.ownership = territoryGrid(frame.territory, frame.board.length);
    if (frame.tried) {
      overlay.preview = frame.tried.point;
      overlay.previewColor = frame.tried.color;
      overlay.forbidden = frame.tried.point;
    }
    drawBoard(ids.board, frame.board, () => {}, [], [], frame.liberties, overlay);
    element("caption").textContent = frame.caption;
    element("step").textContent = t("Step {step} of {steps}", { step: step + 1, steps: frames.length });
    element("progress").style.width = `${((step + 1) / frames.length) * 100}%`;
    element("pause").textContent = playing ? t("Pause") : t("Play");
    element("previous").disabled = step === 0;
    element("next").disabled = step === frames.length - 1;
  }

  function schedule() {
    clearTimeout(timer);
    if (step === frames.length - 1) playing = false;
    draw();
    if (step === frames.length - 1) onLastFrame(frames[step]);
    if (!playing) return;
    const newCaption = step === 0 || frames[step].caption !== frames[step - 1].caption;
    timer = setTimeout(() => {
      if (document.getElementById(ids.screen).hidden) return; // stop when the player leaves the page
      step += 1;
      schedule();
    }, newCaption ? readingDelay(frames[step].caption) : ANIMATION_STEP_DELAY);
  }

  function playFrom(start) {
    step = start;
    playing = true;
    schedule();
  }

  function stepBy(change) {
    playing = false;
    clearTimeout(timer);
    step = Math.max(0, Math.min(frames.length - 1, step + change));
    draw();
    if (step === frames.length - 1) onLastFrame(frames[step]);
  }

  element("previous").addEventListener("click", () => stepBy(-1));
  element("next").addEventListener("click", () => stepBy(1));
  element("replay").addEventListener("click", () => playFrom(0));
  element("pause").addEventListener("click", () => {
    if (playing) stepBy(0);
    else playFrom(step === frames.length - 1 ? 0 : step);
  });

  return {
    start(newFrames, newView = null) {
      frames = newFrames;
      view = newView;
      playFrom(0);
    },
    stop() {
      playing = false;
      clearTimeout(timer);
    },
  };
}

const introPlayer = createFramePlayer({
  screen: "intro-screen", board: "intro-board", caption: "intro-caption", step: "intro-step", progress: "intro-progress",
  previous: "intro-previous", pause: "intro-pause", next: "intro-next", replay: "intro-replay",
});
const lessonDemoPlayer = createFramePlayer({
  screen: "lesson-screen", board: "board-container", caption: "demo-caption", step: "demo-step", progress: "demo-progress",
  previous: "demo-previous", pause: "demo-pause", next: "demo-next", replay: "demo-replay",
});

// The one-minute beginner tutorials ("capture", then "atari"): the animation ends by handing the board to the beginner.
const TUTORIAL_ORDER = ["capture", "atari", "suicide"];
const NEXT_TUTORIAL_LABELS = { atari: "Next lesson: Atari ▶", suicide: "Next lesson: No suicide ▶" };
const tutorialPlayer = createFramePlayer({
  screen: "tutorial-screen", board: "tutorial-board", caption: "tutorial-caption",
  step: "tutorial-step", progress: "tutorial-progress", previous: "tutorial-previous",
  pause: "tutorial-pause", next: "tutorial-next", replay: "tutorial-replay",
}, startTutorialTry);
let tutorialName = "capture";
let tutorialTryBoard = null;
let tutorialSolved = false;

function showTutorialResult(kind, text) {
  const card = document.getElementById("tutorial-result");
  card.className = `problem-result ${kind}`;
  card.hidden = false;
  document.getElementById("tutorial-feedback").textContent = text;
  showSeal("tutorial-seal", kind === "correct");
}

// The dots are hidden here, so the beginner has to find the point; a wrong click reveals it.
function startTutorialTry(frame) {
  tutorialTryBoard = frame.board;
  document.getElementById("tutorial-watching").hidden = true;
  drawBoard("tutorial-board", tutorialTryBoard, playTutorialMove);
}

async function playTutorialMove(x, y) {
  if (tutorialSolved) return;
  try {
    const result = await postJson(`/api/tutorials/${tutorialName}/move`, { x, y });
    showTutorialResult(result.correct ? "correct" : "wrong", result.message);
    if (result.correct) {
      tutorialSolved = true;
      markIntroWatched(tutorialName);
      document.getElementById("tutorial-caption-card").hidden = true; // "Your turn" is over
      const next = TUTORIAL_ORDER[TUTORIAL_ORDER.indexOf(tutorialName) + 1];
      const hasNext = Boolean(next);
      if (next) document.getElementById("tutorial-next-lesson").textContent = t(NEXT_TUTORIAL_LABELS[next]);
      document.getElementById("tutorial-next-lesson").hidden = !hasNext;
      document.getElementById("tutorial-continue").hidden = hasNext;
      drawBoard("tutorial-board", result.board, () => {}, [], [], result.liberties, { lastMove: [x, y] });
    } else {
      drawBoard("tutorial-board", tutorialTryBoard, playTutorialMove, [], [], result.liberties);
    }
  } catch (error) {
    showTutorialResult("wrong", t("Could not check your move. Refresh the page to try again."));
  }
}

function resetTutorial() {
  tutorialSolved = false;
  document.getElementById("tutorial-caption-card").hidden = false;
  document.getElementById("tutorial-watching").hidden = false;
  document.getElementById("tutorial-result").hidden = true;
  document.getElementById("tutorial-next-lesson").hidden = true;
  document.getElementById("tutorial-continue").hidden = true;
}

async function showTutorial(name) {
  tutorialPlayer.stop();
  tutorialName = name;
  showScreen("tutorial-screen");
  resetTutorial();
  try {
    const tutorial = await fetchJson(`/api/tutorials/${name}`);
    document.getElementById("tutorial-title").textContent = tutorial.title;
    document.getElementById("tutorial-goal").textContent = tutorial.goal;
    tutorialPlayer.start(tutorial.frames);
  } catch (error) {
    document.getElementById("tutorial-caption").textContent = t("Could not load the animation. Refresh the page to try again.");
  }
}

async function showIntro() {
  showScreen("intro-screen");
  markIntroWatched("intro");
  try {
    const intro = await fetchJson("/api/intro");
    document.getElementById("intro-goal").textContent = intro.goal;
    introPlayer.start(intro.frames);
  } catch (error) {
    document.getElementById("intro-caption").textContent = t("Could not load the introduction. Refresh the page to try again.");
  }
}

const DEMOS_SEEN_KEY = "gomind.demosSeen";

function loadDemosSeen() {
  try {
    return new Set(JSON.parse(localStorage.getItem(DEMOS_SEEN_KEY) || "[]"));
  } catch (error) {
    return new Set();
  }
}

function markDemoSeen(lessonId) {
  const seen = loadDemosSeen();
  seen.add(lessonId);
  try {
    localStorage.setItem(DEMOS_SEEN_KEY, JSON.stringify([...seen]));
  } catch (error) {
    // Without storage the animation simply plays again next time.
  }
}

// While the animation plays, the exercise's prompt, answers, and buttons step aside.
function showLessonDemoMode(on) {
  for (const id of ["lesson-task-card", "quiz-options", "lesson-hint", "lesson-task-buttons"]) {
    document.getElementById(id).hidden = on;
  }
  if (on) hideLessonResult();
  document.getElementById("demo-caption").hidden = !on;
  document.getElementById("demo-controls").hidden = !on;
  if (on) document.getElementById("life-status").hidden = true;
}

async function watchLessonDemo() {
  try {
    const demo = await fetchJson(`/api/lessons/${currentLesson.id}/demo`);
    markDemoSeen(currentLesson.id);
    showLessonDemoMode(true);
    document.getElementById("board-container").hidden = false;
    lessonDemoPlayer.start(demo.frames, demo.view);
  } catch (error) {
    showLessonResult("wrong", t("Could not load the animation. Refresh the page to try again."));
  }
}

function tryLessonYourself() {
  lessonDemoPlayer.stop();
  loadLesson(lessonIndex);
}

let lessonCourse = "rules";
let lessonProblemMoves = []; // Black's moves so far in a "problem" step
let lessonLife = null; // the latest life-and-death status from the solver

const LESSON_MARK_LABELS = { finished: "Done", understood: "Got it", confused: "Confused" };

// Open a course at its list of lessons, or straight at one lesson.
async function startCourse(course = "rules", lessonId = null) {
  if (lessonId === null) {
    showCourseList(course);
    return;
  }
  lessonCourse = course;
  showScreen("lesson-screen");
  try {
    lessonList = await fetchJson(`/api/lessons?course=${course}`);
    loadLesson(Math.max(0, lessonList.findIndex((lesson) => lesson.id === lessonId)));
  } catch (error) {
    showLessonResult("wrong", t("Could not load the lessons. Refresh the page to try again."));
  }
}

// The first lesson not yet finished or understood (a confused lesson still counts as one to study).
function nextLessonToStudy() {
  return lessonList.findIndex((lesson) => !["finished", "understood"].includes(lessonMark(lesson.id)));
}

// One lesson: a numbered circle coloured by its mark, the title, which rule it teaches, and the mark.
function courseListRow(lesson, index, mark, isNext) {
  const item = document.createElement("li");
  const button = document.createElement("button");
  button.className = `lesson-row ${mark || ""}`;
  button.classList.toggle("current", isNext);
  const number = document.createElement("span");
  number.className = "lesson-row-number";
  number.textContent = mark === "finished" || mark === "understood" ? "✓" : `${index + 1}`;
  const text = document.createElement("span");
  text.className = "lesson-row-text";
  const title = document.createElement("strong");
  title.textContent = lesson.title;
  const detail = document.createElement("span");
  detail.className = "note";
  detail.textContent = lesson.rule ? `${t("Step {step}", { step: index + 1 })} · ${t("Rule {rule}", { rule: lesson.rule })}` : `${t("Step {step}", { step: index + 1 })} · ${lesson.section}`;
  text.append(title, detail);
  if (isNext) {
    const next = document.createElement("span");
    next.className = "lesson-row-next";
    next.textContent = t("Up next");
    text.appendChild(next);
  }
  button.append(number, text);
  if (mark) {
    const tag = document.createElement("span");
    tag.className = `lesson-mark-tag ${mark}`;
    tag.textContent = t(LESSON_MARK_LABELS[mark]);
    button.appendChild(tag);
  }
  button.addEventListener("click", () => openLessonFromList(index));
  item.appendChild(button);
  return item;
}

// "Introducing the rules": the "What is Go?" animation and the three one-minute tutorials, above lesson 1,
// in one section that folds. It starts open and folds once all four are watched, unless the player chose.
const INTRO_PARTS = ["intro", ...TUTORIAL_ORDER];
const INTROS_WATCHED_KEY = "gomind.introsWatched";
const INTROS_FOLDED_KEY = "gomind.introsFolded"; // set only when the player folds or unfolds it

function markIntroWatched(name) {
  writeLocalSet(INTROS_WATCHED_KEY, new Set([...readLocalSet(INTROS_WATCHED_KEY), name]));
}

function introsFolded() {
  try {
    const chosen = localStorage.getItem(INTROS_FOLDED_KEY);
    if (chosen !== null) return chosen === "true";
  } catch (error) {
    // Without storage, fall back to whether all four were watched this visit.
  }
  const watched = readLocalSet(INTROS_WATCHED_KEY);
  return INTRO_PARTS.every((name) => watched.has(name));
}

function introSection() {
  const item = document.createElement("li");
  item.className = "lesson-list-intro";
  const toggle = document.createElement("button");
  toggle.id = "intro-section-toggle";
  toggle.className = "intro-section-toggle";
  const rows = document.createElement("div");
  rows.id = "intro-section-rows";
  rows.className = "intro-section-rows";
  const row = (label, open) => {
    const button = document.createElement("button");
    button.className = "lesson-row intro-row";
    button.textContent = label;
    button.addEventListener("click", open);
    return button;
  };
  rows.append(
    row(t("▶ What is Go? (animation)"), showIntro),
    row(t("▶ Liberties and capturing (1 minute)"), () => showTutorial("capture")),
    row(t("▶ Atari: save your stone (1 minute)"), () => showTutorial("atari")),
    row(t("▶ No suicide (1 minute)"), () => showTutorial("suicide")),
  );
  const show = (folded) => {
    rows.hidden = folded;
    toggle.setAttribute("aria-expanded", String(!folded));
    toggle.textContent = `${folded ? "▶" : "▼"} ${t("Introducing the rules (4 short animations)")}`;
  };
  toggle.addEventListener("click", () => {
    const folded = !rows.hidden;
    try {
      localStorage.setItem(INTROS_FOLDED_KEY, String(folded));
    } catch (error) {
      // It still folds for this visit.
    }
    show(folded);
  });
  show(introsFolded());
  item.append(toggle, rows);
  return item;
}

async function showCourseList(course = lessonCourse) {
  lessonCourse = course;
  lessonDemoPlayer.stop();
  showScreen("course-list-screen");
  // Experienced players come here from the menu, so the button says where it really goes.
  document.getElementById("course-list-home").textContent = t(isExperienced() ? "◀ Menu" : "◀ Home");
  document.getElementById("course-list-title").textContent = t(course === "rules" ? "Beginner course" : "Techniques course");
  const list = document.getElementById("course-list");
  const summary = document.getElementById("course-list-summary");
  const continueButton = document.getElementById("course-continue-button");
  list.textContent = t("Loading lessons…");
  summary.textContent = "";
  continueButton.hidden = true;
  try {
    lessonList = await fetchJson(`/api/lessons?course=${course}`);
  } catch (error) {
    list.textContent = t("Could not load the lessons. Refresh the page to try again.");
    return;
  }
  const marks = lessonList.map((lesson) => lessonMark(lesson.id));
  const next = nextLessonToStudy();
  list.replaceChildren(...lessonList.map((lesson, index) => courseListRow(lesson, index, marks[index], index === next)));
  if (course === "rules") {
    list.prepend(introSection());
    // The course tour waits until the "What is Go?" animation has been watched (Lingxi's choice).
    if (readLocalSet(INTROS_WATCHED_KEY).has("intro")) showPageTourOnce("course");
  }
  const learned = marks.filter((mark) => mark === "finished" || mark === "understood").length;
  const confused = marks.filter((mark) => mark === "confused").length;
  summary.textContent = learned || confused
    ? t("{learned} of {total} lessons done · {confused} marked confused", { learned, total: lessonList.length, confused })
    : t("{count} short lessons", { count: lessonList.length });
  const percent = lessonList.length ? Math.round((learned / lessonList.length) * 100) : 0;
  document.getElementById("course-ring").hidden = learned === 0;
  document.getElementById("course-ring").style.setProperty("--percent", `${percent}%`);
  document.getElementById("course-ring-text").textContent = `${percent}%`;
  document.getElementById("course-list-note").textContent = next === -1
    ? t("You finished the whole course!")
    : t("Next: {number}. {title}", { number: next + 1, title: lessonList[next].title });
  const start = next === -1 ? 0 : next;
  continueButton.textContent = next === -1
    ? t("Review from lesson 1")
    : t(marks.some(Boolean) ? "Continue: {number}. {title}" : "Start: {number}. {title}", {
      number: start + 1, title: lessonList[start].title,
    });
  continueButton.onclick = () => openLessonFromList(start);
  continueButton.hidden = false;
}

function openLessonFromList(index) {
  showScreen("lesson-screen");
  loadLesson(index);
}

function showLessonMarkButtons() {
  const mark = lessonMark(currentLesson.id);
  for (const button of document.querySelectorAll("#lesson-mark button")) {
    button.setAttribute("aria-pressed", String(button.dataset.mark === mark));
  }
}

function markCurrentLesson(mark) {
  setLessonMark(currentLesson.id, mark);
  showLessonMarkButtons();
  showLessonDots();
  showToast(t("Marked “{mark}”. You can see it in the course list.", { mark: t(LESSON_MARK_LABELS[mark]) }));
}

function lessonSolvedNow(message) {
  lessonSolved = true;
  markLessonDone(currentLesson.id);
  showLessonMarkButtons();
  showLessonResult("correct", message);
  showLessonDots();
  document.getElementById("next-lesson-button").hidden = false;
}

// The same result card and quiet hint line as the problem screen.
function showLessonResult(kind, text) {
  const card = document.getElementById("lesson-result");
  card.className = `problem-result ${kind}`;
  card.hidden = false;
  document.getElementById("feedback").textContent = text;
  showSeal("lesson-seal", kind === "correct");
  showLessonHint("");
}

function hideLessonResult() {
  document.getElementById("lesson-result").hidden = true;
}

function showLessonHint(text) {
  document.getElementById("lesson-hint").textContent = text;
}

// One dot per lesson in the course: filled when done, red when marked confused, ringed for this one.
function showLessonDots() {
  document.getElementById("lesson-dots").replaceChildren(...lessonList.map((lesson, index) => {
    const item = document.createElement("li");
    const dot = document.createElement("button");
    const mark = lessonMark(lesson.id);
    dot.className = `lesson-dot ${mark || ""}`;
    dot.classList.toggle("current", index === lessonIndex);
    dot.title = `${index + 1}. ${lesson.title}`;
    dot.setAttribute("aria-label", dot.title);
    if (index === lessonIndex) dot.setAttribute("aria-current", "step");
    dot.addEventListener("click", () => loadLesson(index));
    item.appendChild(dot);
    return item;
  }));
}

function drawLessonBoard(grid, marks = currentLesson.marks) {
  const zone = lessonLife ? lessonLife.eye_space : [];
  drawBoard("board-container", grid, playLessonMove, [], marks, foundPoints, { zone, view: currentLesson.view });
}

function showLife(life) {
  lessonLife = life;
  const box = document.getElementById("life-status");
  box.hidden = !life;
  if (!life) return;
  box.className = `life-status ${life.status}`;
  document.getElementById("life-text").textContent = life.text;
  document.getElementById("life-space").textContent = life.space_text;
}

async function loadLesson(index) {
  lessonDemoPlayer.stop();
  showLessonDemoMode(false);
  lessonIndex = index;
  lessonSolved = false;
  foundPoints = [];
  document.getElementById("next-lesson-button").hidden = true;
  document.getElementById("previous-lesson-button").hidden = index === 0;
  document.getElementById("all-lessons-button").textContent = t(lessonCourse === "rules" ? "◀ Beginner course" : "◀ Techniques course");
  hideLessonResult();
  showLessonHint(t("Loading…"));
  showLessonDots();
  try {
    currentLesson = await fetchJson(`/api/lessons/${lessonList[index].id}`);
    lessonProblemMoves = [];
    showLife(currentLesson.life);
    document.getElementById("lesson-progress").textContent = lessonCourse === "rules"
      ? t("Rule {rule} of {rules} · Step {step} of {steps}", {
        rule: currentLesson.rule, rules: currentLesson.rule_count, step: index + 1, steps: lessonList.length,
      })
      : t("{section} · Step {step} of {steps}", { section: currentLesson.section, step: index + 1, steps: lessonList.length });
    document.getElementById("lesson-title").textContent = currentLesson.title;
    document.getElementById("lesson-explanation").textContent = currentLesson.text;
    document.getElementById("lesson-why-text").textContent = currentLesson.why;
    document.getElementById("lesson-why").hidden = !currentLesson.why;
    showLessonMarkButtons();
    document.getElementById("lesson-prompt").textContent = currentLesson.prompt;
    document.getElementById("lesson-task-card").hidden = !currentLesson.prompt;
    showLessonHint("");

    const options = document.getElementById("quiz-options");
    options.replaceChildren(...currentLesson.options.map((option, choice) => {
      const button = document.createElement("button");
      button.className = "quiz-option";
      const letter = document.createElement("span");
      letter.className = "quiz-letter";
      letter.textContent = String.fromCharCode(65 + choice); // A, B, C…
      letter.setAttribute("aria-hidden", "true");
      button.append(letter, option);
      button.addEventListener("click", () => answerQuiz(choice));
      return button;
    }));

    const boardContainer = document.getElementById("board-container");
    boardContainer.hidden = !currentLesson.show_board;
    boardContainer.closest(".play-layout").classList.toggle("no-board", !currentLesson.show_board);
    if (currentLesson.show_board) drawLessonBoard(currentLesson.board);
    document.getElementById("reset-button").hidden = currentLesson.task === "quiz";
    document.getElementById("demo-watch").hidden = !currentLesson.has_demo;
    document.getElementById("lesson-title").scrollIntoView({ behavior: "smooth" });
    if (currentLesson.has_demo && !loadDemosSeen().has(currentLesson.id)) watchLessonDemo();
  } catch (error) {
    showLessonResult("wrong", t("Could not load the lesson. Refresh the page to try again."));
  }
}

async function answerQuiz(choice) {
  if (lessonSolved) return;
  try {
    const result = await postJson(`/api/lessons/${currentLesson.id}/answer`, { choice });
    const button = document.querySelectorAll("#quiz-options .quiz-option")[choice];
    button.classList.remove("wrong");
    void button.offsetWidth; // restart the shake when the same wrong answer is clicked again
    button.classList.add(result.correct ? "right" : "wrong");
    if (result.correct) lessonSolvedNow(result.message);
    else showLessonResult("wrong", result.message);
  } catch (error) {
    showLessonResult("wrong", t("Could not reach the server. Check that it is running and try again."));
  }
}

async function playLessonProblemMove(x, y) {
  // A solver-checked position: White answers, and the status line shows life or death.
  const moves = [...lessonProblemMoves, [x, y]].map(([mx, my]) => ({ x: mx, y: my }));
  const result = await postJson(`/api/problems/${currentLesson.problem_id}/moves`, { moves });
  if (result.status === "illegal") {
    showLessonHint(result.message);
    return;
  }
  lessonProblemMoves.push([x, y]);
  showLife(result.life || null);
  const marks = currentLesson.marks.filter(([mx, my]) => result.board[my][mx] !== ".");
  drawLessonBoard(result.board, marks);
  if (result.status === "solved") {
    lessonSolvedNow(currentLesson.success);
  } else if (result.status === "continue") {
    showLessonHint(t("White answered. Your move."));
  } else {
    lessonSolved = true; // wait for Start over
    const why = result.life && result.life.status !== "unsettled" ? ` ${result.life.text}` : "";
    showLessonResult("wrong", `${t("Not quite. White answered and got away.")}${why} ${t("Click Start over to try again.")}`);
  }
}

async function playLessonMove(x, y) {
  if (lessonSolved || currentLesson.task === "quiz") return;
  try {
    if (currentLesson.task === "problem") {
      await playLessonProblemMove(x, y);
      return;
    }
    const result = await postJson(`/api/lessons/${currentLesson.id}/move`, { x, y });
    if (currentLesson.task === "click_points") {
      if (!result.correct) {
        showLessonResult("wrong", result.message);
        return;
      }
      hideLessonResult();
      if (!foundPoints.some(([fx, fy]) => fx === x && fy === y)) foundPoints.push([x, y]);
      drawLessonBoard(currentLesson.board);
      if (foundPoints.length === currentLesson.target_count) {
        lessonSolvedNow(t("You found them all!"));
      } else {
        showLessonHint(`${result.message} ${t("{found} of {total} found.", { found: foundPoints.length, total: currentLesson.target_count })}`);
      }
      return;
    }
    if (result.correct) {
      drawLessonBoard(result.board);
      lessonSolvedNow(result.message);
    } else {
      showLessonResult("wrong", result.message);
    }
  } catch (error) {
    showLessonResult("wrong", t("Could not reach the server. Check that it is running and try again."));
  }
}

function nextLesson() {
  if (lessonIndex + 1 < lessonList.length) {
    loadLesson(lessonIndex + 1);
    return;
  }
  showScreen("course-done-screen");
  const rules = lessonCourse === "rules";
  document.getElementById("course-done-title").textContent = t(rules ? "You know the rules of Go!" : "You know the techniques!");
  document.getElementById("course-done-text").textContent = t(rules
    ? "You've learned all 15 basic rules."
    : "You've learned eyes, ladders, nets, snapbacks, and capturing races.");
  document.getElementById("first-game-button").hidden = !rules;
  document.getElementById("next-course-button").hidden = !rules;
  // After the rules, the first game is the main next step; after the techniques, practice is.
  document.getElementById("start-practice-button").classList.toggle("primary", !rules);
  document.getElementById("start-practice-title").textContent = t(rules ? "Practice problems (9 kyu)" : "Practice problems (7 kyu)");
}

// Which part of the courses teaches the knowledge a problem type needs.
const TECHNIQUE_FOR_CATEGORY = {
  capture: ["rules", 7], escape: ["rules", 9], ladder: ["techniques", 113], net: ["techniques", 115],
  snapback: ["techniques", 116], false_eye: ["techniques", 106], vital_point: ["techniques", 104],
  race: ["techniques", 117], qjzm: ["techniques", 104], xxqj: ["techniques", 104],
};

// ---------- 死活题 trainer ----------

// How the player browses problems: "level", "type", or null until they choose. Remembered for next time.
const PROBLEM_MODE_KEY = "gomind.problemMode";
let chosenProblemMode = null;
try {
  chosenProblemMode = localStorage.getItem(PROBLEM_MODE_KEY);
} catch (error) {
  // Without storage the player chooses again on each visit.
}

function problemMode() {
  return chosenProblemMode;
}

function showProblemMode() {
  const mode = problemMode();
  document.getElementById("problem-mode-cards").hidden = Boolean(mode);
  document.getElementById("problem-mode-switch").hidden = !mode;
  document.getElementById("level-view").hidden = mode !== "level";
  document.getElementById("type-view").hidden = mode !== "type";
  document.getElementById("mode-switch-level").setAttribute("aria-pressed", String(mode === "level"));
  document.getElementById("mode-switch-type").setAttribute("aria-pressed", String(mode === "type"));
  setProblemPickerOpen(mode === "type" ? !currentCategory : !(currentLevel || (currentProfile && currentProfile.rank)));
}

// The level or type cards fold away once one is chosen, so the problems come first.
function setProblemPickerOpen(open) {
  const mode = problemMode();
  document.getElementById("level-picker").hidden = !open;
  document.getElementById("type-picker").hidden = !open;
  const button = document.getElementById("change-choice-button");
  button.hidden = open || !mode;
  button.textContent = mode === "type" ? t("Change type") : t("Change level");
}

function chooseProblemMode(mode) {
  chosenProblemMode = mode;
  try {
    localStorage.setItem(PROBLEM_MODE_KEY, mode);
  } catch (error) {
    // The choice still lasts until the page closes.
  }
  // A list from the other view would be confusing, so start the new view without one.
  if (mode === "level") currentCategory = null;
  else currentLevel = null;
  document.getElementById("problem-list-area").hidden = true;
  showLevelScreen();
}

async function showLevelScreen() {
  showScreen("level-screen");
  showTab("problems");
  showProblemMode();
  const container = document.getElementById("level-buttons");
  container.textContent = t("Loading levels…");
  try {
    const levels = await fetchJson("/api/levels");
    const solved = loadSolvedProblems();
    const kyu = levels.filter(({ level }) => level.endsWith("k"));
    const dan = levels.filter(({ level }) => level.endsWith("d"));
    // Kyu cards are light paper and dan cards dark ink, each a little darker than the one before.
    const shade = (group, start, range) => group.map((level, index) =>
      levelCard(level, solved, start + (range * index) / Math.max(1, group.length - 1)));
    container.replaceChildren(
      levelGroup(t("Kyu"), t("Beginner to strong amateur"), shade(kyu, 4, 22)),
      levelGroup(t("Dan"), t("Expert"), shade(dan, 66, 26)),
    );
    showProblemsBanner(levels, solved);
  } catch (error) {
    container.textContent = t("Could not load the levels. Refresh the page to try again.");
  }
  const categoryContainer = document.getElementById("category-buttons");
  try {
    const categories = await fetchJson("/api/categories");
    const solved = loadSolvedProblems();
    const group = (title, classical) => levelGroup(title, "",
      categories.filter((category) => category.classical === classical).map((category) => typeCard(category, solved)));
    categoryContainer.replaceChildren(group(t("Techniques"), false), group(t("Classical collections"), true));
    for (const grid of categoryContainer.querySelectorAll(".level-card-grid")) grid.className = "type-card-grid";
  } catch (error) {
    categoryContainer.textContent = t("Could not load the library. Refresh the page to try again.");
  }
  const mode = problemMode();
  showPracticeView();
  if (practiceView === "mistakes") showMistakeList();
  else if (practiceView === "speed") showSpeedPanel();
  else if (mode === "level" && currentLevel) selectLevel(currentLevel);
  else if (mode === "type" && currentCategory) showProblemList(`/api/problems?category=${currentCategory}`, "");
  else if (mode === "level" && currentProfile && currentProfile.rank) selectLevel(currentProfile.rank); // the player's own level
  showPageTourOnce("problems");
}

// A card with a name, a progress bar, and a shade (percent of ink) that darkens with difficulty.
function shadedCard(name, done, total, countText, depth) {
  const button = document.createElement("button");
  button.className = "level-card";
  button.classList.toggle("deep", depth > 50);
  button.style.setProperty("--depth", `${Math.round(depth)}%`);
  button.disabled = total === 0;
  const nameText = document.createElement("span");
  nameText.className = "level-card-name";
  nameText.textContent = name;
  const bar = document.createElement("span");
  bar.className = "level-card-bar";
  bar.hidden = done === 0; // no empty progress bars before the player has started (Lingxi's choice)
  const fill = document.createElement("span");
  fill.style.width = `${total ? (done / total) * 100 : 0}%`;
  bar.appendChild(fill);
  const count = document.createElement("span");
  count.className = "level-card-count";
  count.textContent = countText;
  button.append(nameText, bar, count);
  return button;
}

// One level as a card: its name and how many of its problems are solved.
function levelCard({ level, problem_count, problem_ids }, solved, depth) {
  const solvedCount = problem_ids.filter((id) => solved.has(id)).length;
  const button = shadedCard(levelName(level), solvedCount, problem_count,
    solvedCount ? t("{solved} / {total} solved", { solved: solvedCount, total: problem_count })
      : t("{count} problems", { count: problem_count }), depth);
  button.dataset.level = level;
  button.title = problem_count === 0 ? t("Problems for this level are coming soon") : "";
  if (currentProfile && currentProfile.rank === level) {
    const tag = document.createElement("span");
    tag.className = "level-card-tag";
    tag.textContent = t("Your level");
    button.appendChild(tag);
  }
  button.addEventListener("click", () => selectLevel(level));
  return button;
}

function levelGroup(title, description, cards) {
  const group = document.createElement("div");
  group.className = "level-group";
  const heading = document.createElement("h3");
  heading.textContent = title;
  const note = document.createElement("span");
  note.className = "note";
  note.textContent = description;
  heading.append(" ", note);
  const grid = document.createElement("div");
  grid.className = "level-card-grid";
  grid.append(...cards);
  group.append(heading, grid);
  return group;
}

function highlightSelection() {
  for (const card of document.querySelectorAll("#level-buttons .level-card")) {
    card.classList.toggle("selected", card.dataset.level === currentLevel);
  }
  for (const card of document.querySelectorAll("#category-buttons .type-card")) {
    card.classList.toggle("selected", card.dataset.category === currentCategory);
  }
}

const CLASSICAL_NOTES = { qjzm: "A classic Japanese collection from 1812", xxqj: "A classic Chinese collection from 1349" };

// One type of problem: a sample picture, its name in English and Chinese, and how many are solved.
function typeCard(category, solved) {
  const button = document.createElement("button");
  button.className = "type-card";
  button.classList.toggle("selected", category.id === currentCategory);
  button.dataset.category = category.id;
  const solvedCount = category.problem_ids.filter((id) => solved.has(id)).length;
  const text = document.createElement("span");
  text.className = "type-card-text";
  const name = document.createElement("strong");
  name.textContent = category.name.replace(/^(Classical|古典)[:：]\s*/, "");
  const bar = document.createElement("span");
  bar.className = "level-card-bar";
  bar.hidden = solvedCount === 0;
  const fill = document.createElement("span");
  fill.style.width = `${category.problem_count ? (solvedCount / category.problem_count) * 100 : 0}%`;
  bar.appendChild(fill);
  const count = document.createElement("span");
  count.className = "level-card-count";
  count.textContent = solvedCount
    ? t("{solved} / {total} solved", { solved: solvedCount, total: category.problem_count })
    : t("{count} problems", { count: category.problem_count });
  text.appendChild(name);
  if (CLASSICAL_NOTES[category.id]) {
    const note = document.createElement("span");
    note.className = "type-card-note";
    note.textContent = t(CLASSICAL_NOTES[category.id]);
    text.appendChild(note);
  }
  text.append(bar, count);
  if (category.preview) button.appendChild(boardThumbnail(category.preview));
  button.appendChild(text);
  button.addEventListener("click", () => selectCategory(category));
  return button;
}

// How many problems are solved in all, and the next unsolved one at the player's level.
function showProblemsBanner(levels, solved) {
  const total = levels.reduce((sum, level) => sum + level.problem_count, 0);
  const solvedCount = levels.reduce((sum, level) => sum + level.problem_ids.filter((id) => solved.has(id)).length, 0);
  const own = (currentProfile && currentProfile.rank) || currentLevel;
  const nextLevel = nextUnsolvedLevel(levels, solved);
  const percent = total ? Math.round((solvedCount / total) * 100) : 0;
  document.getElementById("problems-ring").style.setProperty("--percent", `${percent}%`);
  document.getElementById("problems-ring-text").textContent = `${percent}%`;
  document.getElementById("problems-ring").hidden = solvedCount === 0; // no 0% before the first problem
  const title = document.getElementById("problems-banner-title");
  title.textContent = t("You've solved {solved} of {total} problems", { solved: solvedCount, total });
  title.hidden = solvedCount === 0;
  const button = document.getElementById("problems-continue-button");
  button.hidden = !nextLevel;
  if (nextLevel) {
    const index = nextLevel.problem_ids.findIndex((id) => !solved.has(id));
    document.getElementById("problems-banner-note").textContent =
      t("Next: {level} · problem {number}", { level: levelName(nextLevel.level), number: index + 1 });
    button.onclick = () => continueAtProblem(nextLevel.level, nextLevel.problem_ids[index]);
  } else {
    document.getElementById("problems-banner-note").textContent = t("Every problem is solved. Amazing!");
  }
  document.getElementById("problems-banner").hidden = false;
  playerProblemLevel = own && levels.some((level) => level.level === own) ? own : levels[0].level;
}

let playerProblemLevel = "9k"; // the player's own level, for Speed mode

// The player's own level if it still has an unsolved problem, otherwise the first level that does.
function nextUnsolvedLevel(levels, solved) {
  const own = (currentProfile && currentProfile.rank) || currentLevel;
  const unsolved = (level) => level.problem_ids.some((id) => !solved.has(id));
  return levels.find((level) => level.level === own && unsolved(level)) || levels.find(unsolved);
}

// Open one problem with its level's list behind it, so ◀ ▶ and "Back to list" work as usual.
async function continueAtProblem(level, problemId) {
  currentLevel = level;
  currentCategory = null;
  await showProblemList(`/api/problems?level=${level}`, t("{name} problems", { name: levelName(level) }));
  openProblem(problemId);
}

// ---------- Regular · Mistake list · Speed mode ----------
// The player chooses how to practise first; only that part of the page shows.

let practiceView = "regular";

function showPracticeView() {
  document.getElementById("regular-practice").hidden = practiceView !== "regular";
  document.getElementById("speed-panel").hidden = practiceView !== "speed";
  if (practiceView !== "mistakes") document.getElementById("problem-list-area").hidden = true; // a chosen list shows it again
  for (const button of document.querySelectorAll("[data-practice-view]")) {
    button.setAttribute("aria-pressed", String(button.dataset.practiceView === practiceView));
  }
}

function choosePracticeView(view) {
  practiceView = view;
  showLevelScreen();
}

async function showMistakeList() {
  const ids = loadMissedProblems();
  const area = document.getElementById("problem-list-area");
  if (!ids.length) {
    area.hidden = false;
    document.getElementById("problem-list-title").textContent = t("My mistake list");
    document.getElementById("problem-list-summary").textContent = "";
    document.getElementById("problem-continue-button").hidden = true;
    document.getElementById("change-choice-button").hidden = true;
    document.getElementById("mistake-types").hidden = true;
    const empty = document.createElement("p");
    empty.className = "empty-list";
    empty.textContent = t("Your mistake list is empty. Open any problem and click ＋ Add to mistake list to keep it here.");
    document.getElementById("problem-list").replaceChildren(empty);
    return;
  }
  await showProblemList(`/api/problems?ids=${ids.join(",")}`, t("My mistake list"), { mistakes: true });
  document.getElementById("change-choice-button").hidden = true;
}

function showSpeedPanel() {
  document.getElementById("speed-panel-level").textContent = t("Level: {level}", { level: levelName(playerProblemLevel) });
  const best = readSpeedBest()[playerProblemLevel];
  document.getElementById("speed-panel-best").textContent = best === undefined
    ? t("No best score yet at this level.")
    : t("Your best: {best}", { best: `${best} / ${SPEED_PROBLEMS}` });
}

// The progress column folds to just its ring; the choice is kept in this browser.
const PROGRESS_FOLDED_KEY = "gomind.progressFolded";

function setProgressFolded(folded) {
  document.querySelector(".problems-layout").classList.toggle("progress-folded", folded);
  const button = document.getElementById("progress-fold-button");
  button.textContent = folded ? "▶" : "◀";
  button.setAttribute("aria-expanded", String(!folded));
  button.setAttribute("aria-label", folded ? t("Show progress") : t("Fold progress"));
  try {
    localStorage.setItem(PROGRESS_FOLDED_KEY, String(folded));
  } catch (error) {
    // The column still folds for this visit.
  }
}

function selectCategory(category) {
  currentCategory = category.id;
  setProblemPickerOpen(false);
  currentLevel = null;
  highlightSelection();
  const categoryName = category.name;
  showProblemList(`/api/problems?category=${category.id}`, t("{name} problems", { name: categoryName }));
}

function selectLevel(level) {
  currentLevel = level;
  currentCategory = null;
  setProblemPickerOpen(false);
  highlightSelection();
  showProblemList(`/api/problems?level=${level}`, t("{name} problems", { name: levelName(level) }));
}

async function showProblemList(url, title, { mistakes = false } = {}) {
  document.getElementById("problem-list-area").hidden = false;
  if (title) document.getElementById("problem-list-title").textContent = title;
  const list = document.getElementById("problem-list");
  const summary = document.getElementById("problem-list-summary");
  const continueButton = document.getElementById("problem-continue-button");
  continueButton.hidden = true;
  try {
    problemList = await fetchJson(url);
  } catch (error) {
    list.textContent = t("Could not load the problems. Try choosing again.");
    summary.textContent = "";
    return;
  }
  allMistakes = mistakes ? problemList : [];
  showMistakeTypes(null);
}

// The type of a problem as a short name: "Ladder", or "Gokyo Shumyo" without "Classical:".
function problemTypeName(problem) {
  return problem.category.replace(/^(Classical|古典)[:：]\s*/, "");
}

// Above "My mistakes": which type is missed most, and buttons to show one type at a time.
function showMistakeTypes(type) {
  const area = document.getElementById("mistake-types");
  area.hidden = allMistakes.length === 0;
  if (area.hidden) {
    renderProblemList(false);
    return;
  }
  const counts = new Map();
  for (const problem of allMistakes) counts.set(problemTypeName(problem), (counts.get(problemTypeName(problem)) || 0) + 1);
  const ranked = [...counts].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
  const [topName, topCount] = ranked[0];
  document.getElementById("mistake-types-summary").textContent = ranked.length === 1 || ranked[1][1] < topCount
    ? t("Most missed: {type} ({count}). Practise those first!", { type: topName, count: topCount })
    : t("Your mistakes by type:");
  const chip = (label, value) => {
    const button = document.createElement("button");
    button.textContent = label;
    button.setAttribute("aria-pressed", String(value === type));
    button.addEventListener("click", () => showMistakeTypes(value));
    return button;
  };
  document.getElementById("mistake-type-chips").replaceChildren(
    chip(t("All ({count})", { count: allMistakes.length }), null),
    ...ranked.map(([name, count]) => chip(`${name} (${count})`, name)),
  );
  problemList = type ? allMistakes.filter((problem) => problemTypeName(problem) === type) : allMistakes;
  renderProblemList(true);
}

function renderProblemList(mistakes) {
  const list = document.getElementById("problem-list");
  const summary = document.getElementById("problem-list-summary");
  const continueButton = document.getElementById("problem-continue-button");
  const solved = loadSolvedProblems();
  const solvedCount = problemList.filter((problem) => solved.has(problem.id)).length;
  // Tiles name their collection only when the list mixes collections.
  const oneCategory = currentLevel && new Set(problemList.map((problem) => problem.category)).size === 1;
  summary.textContent = solvedCount
    ? t("{solved} of {total} solved", { solved: solvedCount, total: problemList.length })
    : t("{count} problems", { count: problemList.length });
  list.replaceChildren(...problemList.map((problem, index) => pictureTile({
    preview: problem.preview,
    title: `${index + 1}`,
    detail: mistakes ? problemTypeName(problem) : currentLevel ? (oneCategory ? "" : problem.category) : levelName(problem.level),
    done: solved.has(problem.id),
    label: `${t("Problem {number}", { number: index + 1 })} · ${problem.goal}`,
    onClick: () => openProblem(problem.id),
  })));
  const next = problemList.findIndex((problem) => !solved.has(problem.id));
  if (problemList.length) {
    continueButton.textContent = next === -1
      ? t("Review from problem 1")
      : t(solvedCount ? "Continue: problem {number}" : "Start: problem {number}", { number: next + 1 });
    continueButton.onclick = () => openProblem(problemList[Math.max(next, 0)].id);
    continueButton.hidden = false;
  }
}

// A list's progress bar, shown only once something in the list is done.
function showListProgress(id, done, total) {
  const fill = document.getElementById(id);
  fill.style.width = `${total ? (done / total) * 100 : 0}%`;
  fill.parentElement.hidden = done === 0;
}

// A small picture of part of a board (19×19 unless given): grid lines and stones, no labels.
// Lines stop at the board's real edges and run off the picture where the board goes on.
// mark: [x, y] of one stone to circle in red, such as a famous move.
function boardThumbnail({ view, black, white, size = 19, mark = null }) {
  const svgNamespace = "http://www.w3.org/2000/svg";
  const side = view.x1 - view.x0 + 1;
  const width = side * 10;
  const svg = document.createElementNS(svgNamespace, "svg");
  svg.setAttribute("viewBox", `0 0 ${width} ${width}`);
  svg.setAttribute("aria-hidden", "true");
  const add = (name, attributes) => {
    const element = document.createElementNS(svgNamespace, name);
    for (const [key, value] of Object.entries(attributes)) element.setAttribute(key, value);
    svg.appendChild(element);
  };
  const left = view.x0 === 0 ? 5 : 0;
  const lastLine = size - 1;
  const right = view.x1 === lastLine ? width - 5 : width;
  const top = view.y0 === 0 ? 5 : 0;
  const bottom = view.y1 === lastLine ? width - 5 : width;
  add("rect", { width, height: width, class: "thumbnail-wood" });
  for (let line = 0; line < side; line += 1) {
    const at = line * 10 + 5;
    add("line", { x1: left, y1: at, x2: right, y2: at, class: "thumbnail-line" });
    add("line", { x1: at, y1: top, x2: at, y2: bottom, class: "thumbnail-line" });
  }
  for (const x of STAR_POINTS[size] || []) {
    for (const y of STAR_POINTS[size] || []) {
      if (x >= view.x0 && x <= view.x1 && y >= view.y0 && y <= view.y1) {
        add("circle", { cx: (x - view.x0) * 10 + 5, cy: (y - view.y0) * 10 + 5, r: 1.3, class: "thumbnail-star" });
      }
    }
  }
  for (const [color, stones] of [["black", black], ["white", white]]) {
    for (const [x, y] of stones) {
      add("circle", { cx: (x - view.x0) * 10 + 5, cy: (y - view.y0) * 10 + 5, r: 4.5, class: `thumbnail-${color}` });
    }
  }
  if (mark) {
    add("circle", { cx: (mark[0] - view.x0) * 10 + 5, cy: (mark[1] - view.y0) * 10 + 5, r: 6.5, class: "thumbnail-mark" });
  }
  return svg;
}

// A whole board (rows of "B", "W", ".") as a preview for boardThumbnail.
function wholeBoardPreview(board) {
  const size = board.length;
  const stones = (color) => board.flatMap((row, y) => row.flatMap((point, x) => (point === color ? [[x, y]] : [])));
  return { view: { x0: 0, y0: 0, x1: size - 1, y1: size - 1 }, black: stones("B"), white: stones("W"), size };
}

// A square tile: a board picture, a short title with ✓ once done, and an optional line under it.
function pictureTile({ preview, title, detail, done, label, onClick }) {
  const item = document.createElement("li");
  const button = document.createElement("button");
  button.className = "picture-tile";
  button.classList.toggle("done", done);
  button.setAttribute("aria-label", `${label}${done ? " ✓" : ""}`);
  const caption = document.createElement("span");
  caption.className = "picture-tile-caption";
  const titleText = document.createElement("span");
  titleText.textContent = title;
  caption.appendChild(titleText);
  if (done) {
    const check = document.createElement("span");
    check.className = "picture-tile-check";
    check.textContent = "✓";
    caption.appendChild(check);
  }
  button.append(boardThumbnail(preview), caption);
  if (detail) {
    const note = document.createElement("span");
    note.className = "picture-tile-detail";
    note.textContent = detail;
    button.appendChild(note);
  }
  button.addEventListener("click", onClick);
  item.appendChild(button);
  return item;
}

let problemBoardNow = null;
let problemMarksNow = [];
let problemLastMove = null; // White's latest answer, marked with a red dot
let pendingProblemPoint = null; // [x, y] waiting for a second click to confirm

// The tries left before the answer can be shown, as dots that empty with each wrong move.
function updateTriesLeft() {
  const box = document.getElementById("tries-left");
  const left = MAX_WRONG_TRIES - wrongTries;
  box.hidden = problemFinished;
  if (left <= 0) {
    box.textContent = t("You can show the answer whenever you want.");
    return;
  }
  const label = document.createElement("span");
  label.textContent = t("Tries before the answer");
  const dots = document.createElement("span");
  dots.className = "tries-dots";
  dots.setAttribute("aria-label", t("{left} left", { left }));
  for (let index = 0; index < MAX_WRONG_TRIES; index += 1) {
    const dot = document.createElement("span");
    dot.className = index < left ? "tries-dot full" : "tries-dot";
    dots.appendChild(dot);
  }
  box.replaceChildren(label, dots);
}

// A quiet line under the board: how to play, and what White just did.
function showProblemHint(text) {
  document.getElementById("problem-hint").textContent = text;
}

// The stamp on a result card: 正解 on the Chinese page, "Correct" on the English one.
function showSeal(id, show) {
  const seal = document.getElementById(id);
  seal.hidden = !show;
  seal.querySelector(".result-seal").textContent = LANGUAGE === "zh" ? "正解" : "Correct";
  seal.classList.remove("stamp");
  void seal.offsetWidth; // restart the stamp animation
  seal.classList.add("stamp");
}

// The result of a try as a coloured card: "correct" (with the stamp), "wrong", or "answer".
// `why` explains a wrong move under the card's first line.
function showProblemResult(kind, text, why = "") {
  const card = document.getElementById("problem-result");
  card.className = `problem-result ${kind}`;
  card.hidden = false;
  document.getElementById("problem-feedback").textContent = text;
  document.getElementById("problem-why").textContent = why;
  showSeal("problem-seal", kind === "correct");
  showProblemHint("");
}

function hideProblemResult() {
  document.getElementById("problem-result").hidden = true;
}

// Where this problem is in its list, with arrows to the ones before and after.
function showProblemPosition(index) {
  const solved = loadSolvedProblems();
  const solvedCount = problemList.filter((problem) => solved.has(problem.id)).length;
  document.getElementById("problem-position").textContent = solvedCount
    ? t("{number} of {total} · {solved} solved", { number: index + 1, total: problemList.length, solved: solvedCount })
    : t("{number} of {total}", { number: index + 1, total: problemList.length });
  showListProgress("problem-progress", solvedCount, problemList.length);
  document.getElementById("previous-problem-arrow").disabled = index <= 0;
  document.getElementById("next-problem-arrow").disabled = index < 0 || index + 1 >= problemList.length;
}

function openNeighbourProblem(step) {
  const index = problemList.findIndex((problem) => problem.id === currentProblem.id);
  const neighbour = problemList[index + step];
  if (neighbour) openProblem(neighbour.id);
}

function setProblemButtons({ retry, next, solveAgain = false }) {
  document.getElementById("retry-button").hidden = !retry;
  document.getElementById("solve-again-button").hidden = !solveAgain;
  document.getElementById("answer-button").hidden = problemFinished || wrongTries < MAX_WRONG_TRIES;
  document.getElementById("next-problem-button").hidden = !next;
}

function drawProblem() {
  drawBoard("problem-board", problemBoardNow, clickProblemPoint, [], problemMarksNow, [],
    { preview: pendingProblemPoint, view: currentProblem.view, lastMove: problemLastMove });
}

function showProblemStart() {
  playerMoves = [];
  pendingProblemPoint = null;
  problemBoardNow = currentProblem.board;
  problemMarksNow = currentProblem.marks;
  problemLastMove = null;
  setProblemButtons({ retry: false, next: false });
  hideProblemResult();
  showProblemHint(t("Click a point, then click it again to play Black's move."));
  drawProblem();
}

async function openProblem(problemId) {
  showScreen("problem-screen");
  document.getElementById("mistake-list-toggle").textContent = "";
  wrongTries = 0;
  problemFinished = false;
  setProblemButtons({ retry: false, next: false });
  hideProblemResult();
  showProblemHint(t("Loading…"));
  try {
    currentProblem = await fetchJson(`/api/problems/${problemId}`);
    const index = problemList.findIndex((problem) => problem.id === problemId);
    document.getElementById("problem-title").textContent = `${levelName(currentProblem.level)} · ${t("Problem {number}", { number: index + 1 })}`;
    showProblemPosition(index);
    const category = currentProblem.category.replace(/^(Classical|古典)[:：]\s*/, "");
    document.getElementById("problem-category").textContent = category;
    showMistakeListToggle();
    document.getElementById("problem-hint-card").open = false;
    document.getElementById("problem-introduction").textContent = currentProblem.introduction;
    document.getElementById("problem-goal").textContent = currentProblem.goal;
    document.getElementById("answer-notes").textContent = "";
    updateTriesLeft();
    showProblemStart();
  } catch (error) {
    showProblemResult("wrong", t("Could not load this problem. Go back and try again."));
  }
}

// After seeing the answer, clear the board so the player can solve the problem themselves.
function solveProblemAgain() {
  problemFinished = false;
  document.getElementById("answer-notes").textContent = "";
  updateTriesLeft();
  retryProblem();
}

function retryProblem() {
  showProblemStart();
  document.getElementById("problem-title").scrollIntoView({ behavior: "smooth" });
}

// A move needs two clicks on the same point, so a slip of the mouse never costs a try.
function clickProblemPoint(x, y) {
  if (problemFinished || !document.getElementById("retry-button").hidden) return;
  if (problemBoardNow[y][x] !== ".") {
    showProblemHint(t("That point already has a stone on it."));
    return;
  }
  if (pendingProblemPoint && pendingProblemPoint[0] === x && pendingProblemPoint[1] === y) {
    pendingProblemPoint = null;
    playProblemMove(x, y);
    return;
  }
  pendingProblemPoint = [x, y];
  drawProblem();
  showProblemHint(t("Click {point} again to play there, or click another point.", { point: pointName(x, y) }));
}

async function playProblemMove(x, y) {
  showProblemHint(t("White is thinking…"));
  try {
    const result = await postJson(`/api/problems/${currentProblem.id}/moves`, {
      moves: [...playerMoves, { x, y }].map(({ x, y }) => ({ x, y })),
    });
    if (result.status === "illegal") {
      drawProblem();
      showProblemHint(result.message);
      return;
    }
    playerMoves.push({ x, y });
    problemBoardNow = result.board;
    problemMarksNow = currentProblem.marks.filter(([mx, my]) => result.board[my][mx] !== ".");
    problemLastMove = result.reply;
    drawProblem();

    if (result.status === "continue") {
      showProblemHint(t("White answered. Your move."));
    } else if (result.status === "solved") {
      problemFinished = true;
      markProblemSolved(currentProblem.id);
      showProblemResult("correct", `${t("Correct!")} ${result.message}`);
      if (speedRun) {
        finishSpeedProblem(true);
        return;
      }
      setProblemButtons({ retry: false, next: true });
      showProblemPosition(problemList.findIndex((problem) => problem.id === currentProblem.id));
    } else {
      wrongTries += 1;
      if (speedRun) {
        problemFinished = true;
        showProblemResult("wrong", `✗ ${t("Not this time.")}`, result.why);
        finishSpeedProblem(false);
        return;
      }
      const encouragement = wrongTries >= MAX_WRONG_TRIES
        ? t("Don't give up! You can keep trying, or click Show the answer to see the solution.")
        : t(ENCOURAGEMENTS[(wrongTries - 1) % ENCOURAGEMENTS.length]);
      showProblemResult("wrong", `✗ ${encouragement}`, result.why); // the encouragement already says it was not right
      setProblemButtons({ retry: true, next: false });
    }
    updateTriesLeft();
  } catch (error) {
    showProblemResult("wrong", t("Could not reach the server. Check that it is running and try again."));
  }
}

async function showAnswer() {
  problemFinished = true;
  const answer = await fetchJson(`/api/problems/${currentProblem.id}/answer`);
  const finalBoard = answer.board.map((row) => [...row]);
  for (const move of answer.moves) finalBoard[move.y][move.x] = move.color;
  drawBoard("problem-board", finalBoard, () => {}, answer.moves.filter((move) => !move.repeat), [], [], { view: currentProblem.view });
  document.getElementById("answer-notes").textContent = answer.notes.join(LANGUAGE === "zh" ? "；" : ". ");
  showProblemResult("answer", `${t(COMFORT)} ${answer.lesson}`);
  setProblemButtons({ retry: false, next: true, solveAgain: true });
  updateTriesLeft();
}

function openNextProblem() {
  const index = problemList.findIndex((problem) => problem.id === currentProblem.id);
  if (index + 1 < problemList.length) {
    openProblem(problemList[index + 1].id);
  } else {
    showLevelScreen();
  }
}

// ---------- Speed mode ----------
// Ten problems at the player's level, 30 seconds each. A wrong move or running out of time counts as a miss.

const SPEED_PROBLEMS = 10;
const SPEED_SECONDS = 30;
const SPEED_PAUSE_MS = 1800; // time to read the result before the next problem
const SPEED_BEST_KEY = "gomind.speedBest"; // best score per level, in this browser
let speedRun = null; // { level, problems, index, results: [{ solved, seconds }], startedAt, timer }

function shuffled(items) {
  const copy = [...items];
  for (let index = copy.length - 1; index > 0; index -= 1) {
    const other = Math.floor(Math.random() * (index + 1));
    [copy[index], copy[other]] = [copy[other], copy[index]];
  }
  return copy;
}

async function startSpeedRun(level) {
  let problems;
  try {
    problems = await fetchJson(`/api/problems?level=${level}`);
  } catch (error) {
    showToast(t("Could not load the problems. Try choosing again."));
    return;
  }
  problemList = shuffled(problems).slice(0, SPEED_PROBLEMS);
  speedRun = { level, problems: problemList, index: 0, results: [], startedAt: 0, timer: null };
  document.body.classList.add("speed-mode");
  openSpeedProblem();
}

async function openSpeedProblem() {
  await openProblem(speedRun.problems[speedRun.index].id);
  if (!speedRun) return; // stopped while loading
  speedRun.startedAt = Date.now();
  document.getElementById("speed-count").textContent =
    t("Problem {number} of {total}", { number: speedRun.index + 1, total: speedRun.problems.length });
  tickSpeedTimer();
  speedRun.timer = setInterval(tickSpeedTimer, 250);
}

function tickSpeedTimer() {
  if (document.getElementById("problem-screen").hidden) {
    stopSpeedRun(); // the player went somewhere else
    return;
  }
  const left = Math.max(0, SPEED_SECONDS - (Date.now() - speedRun.startedAt) / 1000);
  document.getElementById("speed-seconds").textContent = t("{seconds} s", { seconds: Math.ceil(left) });
  const fill = document.getElementById("speed-timer-fill");
  fill.style.width = `${(left / SPEED_SECONDS) * 100}%`;
  fill.classList.toggle("hurry", left <= 10);
  if (left === 0 && !problemFinished) {
    problemFinished = true;
    pendingProblemPoint = null;
    drawProblem();
    showProblemResult("wrong", t("Time's up!"));
    finishSpeedProblem(false);
  }
}

function finishSpeedProblem(solved) {
  if (speedRun.results.length > speedRun.index) return; // the clock and a late answer from the server can both finish it
  clearInterval(speedRun.timer);
  const seconds = Math.min(SPEED_SECONDS, Math.round((Date.now() - speedRun.startedAt) / 1000));
  speedRun.results.push({ solved, seconds });
  const run = speedRun;
  setTimeout(() => {
    if (speedRun !== run) return; // stopped meanwhile
    if (document.getElementById("problem-screen").hidden) {
      stopSpeedRun(); // the player left during the pause, so the round ends instead of pulling them back
      return;
    }
    run.index += 1;
    if (run.index < run.problems.length) openSpeedProblem();
    else showSpeedResult();
  }, SPEED_PAUSE_MS);
}

function stopSpeedRun() {
  if (speedRun) clearInterval(speedRun.timer);
  speedRun = null;
  document.body.classList.remove("speed-mode");
}

function readSpeedBest() {
  try {
    return JSON.parse(localStorage.getItem(SPEED_BEST_KEY)) || {};
  } catch (error) {
    return {};
  }
}

function showSpeedResult() {
  const run = speedRun;
  stopSpeedRun();
  const solvedTimes = run.results.filter((result) => result.solved).map((result) => result.seconds);
  const score = solvedTimes.length;
  const best = readSpeedBest();
  const previousBest = best[run.level];
  if (previousBest === undefined || score > previousBest) {
    best[run.level] = score;
    try {
      localStorage.setItem(SPEED_BEST_KEY, JSON.stringify(best));
    } catch (error) {
      // Private browsing can block storage; the score still shows.
    }
  }
  showScreen("speed-result-screen");
  document.getElementById("speed-score").textContent =
    t("{score} of {total} solved in time", { score, total: run.problems.length });
  const parts = [levelName(run.level)];
  if (score) {
    const average = Math.round(solvedTimes.reduce((sum, seconds) => sum + seconds, 0) / score);
    parts.push(average <= 1
      ? t("about 1 second per solved problem")
      : t("about {seconds} seconds per solved problem", { seconds: average }));
  }
  parts.push(previousBest === undefined || score > previousBest
    ? t("New best!")
    : t("Your best: {best}", { best: previousBest }));
  document.getElementById("speed-detail").textContent = parts.join(" · ");
  problemList = run.problems; // so the tiles below open with ◀ ▶ between them
  document.getElementById("speed-result-list").replaceChildren(...run.problems.map((problem, index) => pictureTile({
    preview: problem.preview,
    title: `${index + 1} ${run.results[index].solved ? "" : "✗"}`.trim(),
    detail: run.results[index].solved ? t("{seconds} s", { seconds: run.results[index].seconds }) : problemTypeName(problem),
    done: run.results[index].solved,
    label: `${t("Problem {number}", { number: index + 1 })} · ${problem.goal}`,
    onClick: () => openProblem(problem.id),
  })));
  document.getElementById("speed-again-button").onclick = () => startSpeedRun(run.level);
}

// ---------- 定式 (joseki) ----------

const JOSEKI_LEVEL_NAMES = { beginner: "Beginner", basic: "Basic", advanced: "Advanced" };
let josekiIndex = null; // the list from the server
let josekiData = null; // the joseki being learned
let josekiStep = 0; // how many of its moves are on the board
let josekiMode = "watch";
let josekiWrongTries = 0;
let josekiGrid = null;

function showTab(tab) {
  for (const button of document.querySelectorAll(".section-tabs .tab")) {
    button.setAttribute("aria-selected", String(button.dataset.tab === tab));
  }
}

async function showJosekiHome() {
  showScreen("joseki-home-screen");
  showTab("joseki");
  const levels = document.getElementById("joseki-levels");
  levels.textContent = t("Loading…");
  try {
    josekiIndex = await fetchJson("/api/joseki");
  } catch (error) {
    levels.textContent = t("Could not reach the server. Check that it is running and try again.");
    return;
  }
  const learned = loadJosekiLearned();
  const learnedIn = (filter) => josekiIndex.joseki.filter((joseki) => filter(joseki) && learned.has(joseki.id)).length;
  levels.replaceChildren(...josekiIndex.levels.map((level, index) => {
    const done = learnedIn((joseki) => joseki.level === level.id);
    const button = shadedCard(t(JOSEKI_LEVEL_NAMES[level.id]), done, level.count,
      done ? t("{learned} / {total} learned", { learned: done, total: level.count }) : t("{count} joseki", { count: level.count }),
      8 + (78 * index) / Math.max(1, josekiIndex.levels.length - 1));
    button.addEventListener("click", () => showJosekiList((j) => j.level === level.id, t(JOSEKI_LEVEL_NAMES[level.id]), button));
    return button;
  }));
  document.getElementById("joseki-families").replaceChildren(...josekiIndex.families.map((family) => {
    const button = document.createElement("button");
    button.className = "family-card";
    button.disabled = family.count === 0;
    const corner = { view: josekiIndex.joseki[0].preview.view, black: family.stone ? [family.stone] : [], white: [] };
    const name = document.createElement("strong");
    name.textContent = family.name;
    const count = document.createElement("span");
    count.className = "level-card-count";
    const familyLearned = learnedIn((j) => j.family === family.id);
    count.textContent = familyLearned
      ? t("{learned} / {total} learned", { learned: familyLearned, total: family.count })
      : t("{count} joseki", { count: family.count });
    const text = document.createElement("span");
    text.className = "family-card-text";
    text.append(name, count);
    button.append(boardThumbnail(corner), text);
    button.addEventListener("click", () => showJosekiList((j) => j.family === family.id, family.name, button));
    return button;
  }));
  showJosekiView();
  showPageTourOnce("joseki");
}

function showJosekiList(filter, title, selected) {
  for (const button of document.querySelectorAll("#joseki-levels button, #joseki-families button")) {
    button.classList.toggle("selected", button === selected);
  }
  document.getElementById("joseki-list-area").hidden = false;
  document.getElementById("joseki-list-title").textContent = title;
  const learned = loadJosekiLearned();
  const shown = josekiIndex.joseki.filter(filter);
  const learnedCount = shown.filter((joseki) => learned.has(joseki.id)).length;
  document.getElementById("joseki-list-summary").textContent = learnedCount
    ? `${t("{count} joseki", { count: shown.length })} · ${t("{count} learned", { count: learnedCount })}`
    : t("{count} joseki", { count: shown.length });
  showListProgress("joseki-list-progress", learnedCount, shown.length);
  document.getElementById("joseki-list").replaceChildren(...shown.map((joseki) => pictureTile({
    preview: joseki.preview,
    title: joseki.name,
    detail: `${t(JOSEKI_LEVEL_NAMES[joseki.level])} · ${t("{count} moves", { count: joseki.moves })}`,
    done: learned.has(joseki.id),
    label: joseki.name,
    onClick: () => openJoseki(joseki.id),
  })));
  const next = shown.find((joseki) => !learned.has(joseki.id));
  const continueButton = document.getElementById("joseki-continue-button");
  continueButton.hidden = !shown.length;
  continueButton.textContent = next ? t(learnedCount ? "Continue: {name}" : "Start: {name}", { name: next.name }) : t("Review from the first one");
  continueButton.onclick = () => openJoseki((next || shown[0]).id);
  document.getElementById("joseki-list-area").scrollIntoView({ behavior: "smooth", block: "start" });
}

// ---------- Joseki: Regular · Mistake list · Speed mode ----------

let josekiView = "regular";

function loadJosekiMistakes() {
  return currentUser ? accountJosekiMissed : [...readLocalSet(JOSEKI_MISSED_KEY)];
}

function toggleJosekiMistake() {
  const key = josekiData.id;
  const inList = loadJosekiMistakes().includes(key);
  if (currentUser) {
    accountJosekiMissed = inList
      ? accountJosekiMissed.filter((id) => id !== key)
      : [key, ...accountJosekiMissed.filter((id) => id !== key)];
    saveProgress(inList ? { joseki_unmissed: [key] } : { joseki_missed: [key] });
  } else {
    const list = readLocalSet(JOSEKI_MISSED_KEY);
    if (inList) list.delete(key);
    writeLocalSet(JOSEKI_MISSED_KEY, inList ? list : new Set([key, ...list]));
  }
  showToast(inList ? t("Taken off your mistake list.") : t("Added to your mistake list."));
  showJosekiMistakeToggle();
}

function showJosekiMistakeToggle() {
  const inList = loadJosekiMistakes().includes(josekiData.id);
  const button = document.getElementById("joseki-mistake-toggle");
  button.textContent = inList ? t("✓ In my mistake list") : t("＋ Add to mistake list");
  button.setAttribute("aria-pressed", String(inList));
}

function showJosekiView() {
  document.getElementById("joseki-regular").hidden = josekiView !== "regular";
  document.getElementById("joseki-speed-panel").hidden = josekiView !== "speed";
  if (josekiView !== "regular") document.getElementById("joseki-list-area").hidden = true;
  for (const button of document.querySelectorAll("[data-joseki-view]")) {
    button.setAttribute("aria-pressed", String(button.dataset.josekiView === josekiView));
  }
  if (josekiView === "mistakes") showJosekiMistakeList();
  if (josekiView === "speed") {
    const best = readJosekiQuizBest();
    document.getElementById("joseki-speed-best").textContent = best === null
      ? t("No best score yet.")
      : t("Your best: {best}", { best: `${best} / ${JOSEKI_QUIZ_LENGTH}` });
  }
}

function showJosekiMistakeList() {
  const keys = loadJosekiMistakes();
  if (keys.length) {
    showJosekiList((joseki) => keys.includes(joseki.id), t("My mistake list"), null);
    return;
  }
  document.getElementById("joseki-list-area").hidden = false;
  document.getElementById("joseki-list-title").textContent = t("My mistake list");
  document.getElementById("joseki-list-summary").textContent = "";
  document.getElementById("joseki-continue-button").hidden = true;
  showListProgress("joseki-list-progress", 0, 0);
  const empty = document.createElement("p");
  empty.className = "empty-list";
  empty.textContent = t("Your mistake list is empty. Open any joseki and click ＋ Add to mistake list to keep it here.");
  document.getElementById("joseki-list").replaceChildren(empty);
}

// ---------- Joseki speed mode: find the next move ----------

const JOSEKI_QUIZ_LENGTH = 10;
const JOSEKI_QUIZ_SECONDS = 15;
const JOSEKI_QUIZ_BEST_KEY = "gomind.josekiSpeedBest";
let josekiQuiz = null; // { questions, index, score, startedAt, timer, answered }

function readJosekiQuizBest() {
  try {
    const best = localStorage.getItem(JOSEKI_QUIZ_BEST_KEY);
    return best === null ? null : Number(best);
  } catch (error) {
    return null;
  }
}

async function startJosekiQuiz() {
  let questions;
  try {
    questions = (await fetchJson("/api/joseki-quiz")).questions;
  } catch (error) {
    showToast(t("Could not reach the server. Check that it is running and try again."));
    return;
  }
  stopJosekiQuizTimer();
  josekiQuiz = { questions, index: 0, score: 0, startedAt: 0, timer: null, answered: false };
  showScreen("joseki-quiz-screen");
  document.getElementById("joseki-quiz-play").hidden = false;
  document.getElementById("joseki-quiz-result").hidden = true;
  showJosekiQuestion();
}

function josekiQuestion() {
  return josekiQuiz.questions[josekiQuiz.index];
}

function drawJosekiQuestion(ring = null) {
  const question = josekiQuestion();
  drawBoard("joseki-quiz-board", question.board, answerJosekiQuestion, [], [], [], { view: question.view, best: ring });
}

function showJosekiQuestion() {
  const question = josekiQuestion();
  josekiQuiz.answered = false;
  const color = t(question.color === "B" ? "Black" : "White");
  document.getElementById("joseki-quiz-count").textContent =
    t("Question {number} of {total}", { number: josekiQuiz.index + 1, total: josekiQuiz.questions.length });
  document.getElementById("joseki-quiz-stone").className = `stone-icon ${question.color === "B" ? "black" : "white"}`;
  document.getElementById("joseki-quiz-goal").textContent = t("{color} to play. What is the next move in this joseki?", { color });
  showJosekiQuizNote("", "");
  drawJosekiQuestion();
  josekiQuiz.startedAt = Date.now();
  tickJosekiQuiz();
  josekiQuiz.timer = setInterval(tickJosekiQuiz, 250);
}

function showJosekiQuizNote(text, kind) {
  const note = document.getElementById("joseki-quiz-note");
  note.textContent = text;
  note.className = `joseki-note ${kind}`;
}

// A player who leaves the quiz page partway (for example to log in) ends the round, as Stop does:
// nothing keeps running and nothing is saved. 死活题 Speed mode works the same way.
function leftJosekiQuiz() {
  if (!document.getElementById("joseki-quiz-screen").hidden) return false;
  stopJosekiQuizTimer();
  josekiQuiz = null;
  return true;
}

function tickJosekiQuiz() {
  if (leftJosekiQuiz()) return;
  const left = Math.max(0, JOSEKI_QUIZ_SECONDS - (Date.now() - josekiQuiz.startedAt) / 1000);
  const fill = document.getElementById("joseki-quiz-timer");
  fill.style.width = `${(left / JOSEKI_QUIZ_SECONDS) * 100}%`;
  fill.classList.toggle("hurry", left <= 5);
  document.getElementById("joseki-quiz-seconds").textContent = t("{seconds} s", { seconds: Math.ceil(left) });
  if (left === 0 && !josekiQuiz.answered) finishJosekiQuestion(false, t("Time's up!"));
}

function answerJosekiQuestion(x, y) {
  if (!josekiQuiz || josekiQuiz.answered) return;
  const question = josekiQuestion();
  if (question.board[y][x] !== ".") return;
  if (samePoint(question.answer, [x, y])) {
    finishJosekiQuestion(true, `${t("Right!")} ${question.name}`);
  } else if (question.alternatives.some((point) => samePoint(point, [x, y]))) {
    finishJosekiQuestion(true, t("Also a good move. This joseki ({name}) plays at the blue ring.", { name: question.name }));
  } else {
    finishJosekiQuestion(false, t("Not this move. The blue ring shows the joseki move ({name}).", { name: question.name }));
  }
}

function finishJosekiQuestion(correct, message) {
  josekiQuiz.answered = true;
  stopJosekiQuizTimer();
  if (correct) josekiQuiz.score += 1;
  drawJosekiQuestion(josekiQuestion().answer);
  showJosekiQuizNote(message, correct ? "correct" : "wrong");
  const quiz = josekiQuiz;
  setTimeout(() => {
    if (josekiQuiz !== quiz || leftJosekiQuiz()) return; // stopped or left meanwhile
    quiz.index += 1;
    if (quiz.index < quiz.questions.length) showJosekiQuestion();
    else showJosekiQuizResult();
  }, SPEED_PAUSE_MS);
}

function stopJosekiQuizTimer() {
  if (josekiQuiz) clearInterval(josekiQuiz.timer);
}

function stopJosekiQuiz() {
  stopJosekiQuizTimer();
  josekiQuiz = null;
  showJosekiHome();
}

function showJosekiQuizResult() {
  const { score, questions } = josekiQuiz;
  josekiQuiz = null;
  const best = readJosekiQuizBest();
  const newBest = best === null || score > best;
  if (newBest) {
    try {
      localStorage.setItem(JOSEKI_QUIZ_BEST_KEY, String(score));
    } catch (error) {
      // Private browsing can block storage; the score still shows.
    }
  }
  document.getElementById("joseki-quiz-play").hidden = true;
  document.getElementById("joseki-quiz-result").hidden = false;
  document.getElementById("joseki-quiz-score").textContent =
    t("{score} of {total} correct", { score, total: questions.length });
  document.getElementById("joseki-quiz-detail").textContent = newBest
    ? t("New best!")
    : t("Your best: {best}", { best: `${best} / ${JOSEKI_QUIZ_LENGTH}` });
}

async function openJoseki(key) {
  try {
    josekiData = await fetchJson(`/api/joseki/${key}`);
  } catch (error) {
    showToast(t("Could not reach the server. Check that it is running and try again."));
    return;
  }
  showScreen("joseki-screen");
  document.getElementById("joseki-title").textContent = josekiData.name;
  document.getElementById("joseki-family").textContent = josekiData.family;
  const chips = [josekiData.family, t(JOSEKI_LEVEL_NAMES[josekiData.level]), t("{count} moves", { count: josekiData.moves.length })];
  if (loadJosekiLearned().has(josekiData.id)) chips.push(`✓ ${t("Learned")}`);
  document.getElementById("joseki-chips").replaceChildren(...chips.map((text) => {
    const chip = document.createElement("span");
    chip.className = "chip";
    chip.textContent = text;
    return chip;
  }));
  document.getElementById("joseki-intro").textContent = josekiData.introduction;
  document.getElementById("joseki-idea").textContent = josekiData.idea;
  showJosekiMistakeToggle();
  setJosekiMode("watch");
}

function setJosekiMode(mode) {
  josekiMode = mode;
  document.getElementById("joseki-watch-button").setAttribute("aria-pressed", String(mode === "watch"));
  document.getElementById("joseki-practice-button").setAttribute("aria-pressed", String(mode === "practice"));
  document.getElementById("joseki-watch-controls").hidden = mode !== "watch";
  josekiWrongTries = 0;
  goToJosekiStep(0);
  if (mode === "practice") {
    showJosekiNote(t("Play every move of the joseki yourself, for both colors. Black starts."), "");
  }
}

async function goToJosekiStep(step) {
  josekiStep = Math.max(0, Math.min(josekiData.moves.length, step));
  const moves = josekiData.moves.slice(0, josekiStep).map(({ move }) => ({ x: move[0], y: move[1] }));
  try {
    josekiGrid = (await postJson("/api/game/position", { moves })).board;
  } catch (error) {
    showJosekiNote(t("Could not show this position."), "wrong");
    return;
  }
  drawJoseki();
  document.getElementById("joseki-move-progress").style.width = `${(josekiStep / josekiData.moves.length) * 100}%`;
  const next = josekiData.moves[josekiStep];
  document.getElementById("joseki-progress").textContent = josekiStep === josekiData.moves.length
    ? t("Joseki finished ({count} moves)", { count: josekiData.moves.length })
    : t("Move {count}: {color} to play", { count: josekiStep + 1, color: t(next.color === "B" ? "Black" : "White") });
  if (josekiMode === "watch") {
    if (josekiStep === 0) showJosekiNote(t("Press ▶ to see the first move."), "");
    else if (josekiStep === josekiData.moves.length) showJosekiNote(`${josekiData.moves[josekiStep - 1].note} ${josekiData.summary}`, "correct");
    else showJosekiNote(josekiData.moves[josekiStep - 1].note, "");
  }
}

function drawJoseki(hint = null) {
  const labels = josekiData.moves.slice(0, josekiStep)
    .map(({ move }, index) => ({ x: move[0], y: move[1], number: index + 1 }))
    .filter(({ x, y }) => josekiGrid[y][x] !== ".");
  drawBoard("joseki-board", josekiGrid, clickJosekiPoint, labels, [], [], { view: josekiData.view, best: hint });
}

function showJosekiNote(text, kind) {
  const note = document.getElementById("joseki-note");
  note.textContent = text;
  note.className = `joseki-note ${kind}`;
}

function samePoint(a, b) {
  return a[0] === b[0] && a[1] === b[1];
}

async function clickJosekiPoint(x, y) {
  if (josekiMode !== "practice" || josekiStep >= josekiData.moves.length) return;
  const expected = josekiData.moves[josekiStep];
  if (josekiGrid[y][x] !== ".") {
    showJosekiNote(t("That point already has a stone on it."), "wrong");
    return;
  }
  if (samePoint(expected.move, [x, y])) {
    josekiWrongTries = 0;
    await goToJosekiStep(josekiStep + 1);
    if (josekiStep === josekiData.moves.length) {
      markJosekiLearned(josekiData.id);
      showJosekiNote(`${t("Well done! You played the whole joseki.")} ${josekiData.summary}`, "correct");
    } else {
      showJosekiNote(`${t("Right!")} ${josekiData.moves[josekiStep - 1].note}`, "correct");
    }
    return;
  }
  if (expected.alternatives.some((point) => samePoint(point, [x, y]))) {
    showJosekiNote(t("That is also a good move (KataGo agrees), but this joseki continues differently. Try again."), "");
    return;
  }
  josekiWrongTries += 1;
  const color = t(expected.color === "B" ? "Black" : "White");
  if (josekiWrongTries >= 2) {
    drawJoseki(expected.move);
    showJosekiNote(t("Not this move. The blue ring shows where {color} plays in this joseki.", { color }), "wrong");
  } else {
    showJosekiNote(t("Not this move. Think about what {color} needs here: a base, the corner, or to stop the opponent?", { color }), "wrong");
  }
}

// ---------- Game clocks ----------
// Main time, then byoyomi: each move must be played within one period; running over uses up a
// period, and when the last one is used up the player loses on time.

const TIME_CONTROLS = {
  blitz: { name: "Blitz", main: 10 * 60, periods: 3, period: 30 },
  regular: { name: "Regular", main: 30 * 60, periods: 5, period: 30 },
  slow: { name: "Slow", main: 90 * 60, periods: 5, period: 60 },
  "": { name: "No time limit", main: 0, periods: 0, period: 0 },
};

let gameTimeControl = "";
let clocks = null; // {B: {main, periods, periodLeft}, W: {...}}
let clockTurn = null; // "B" or "W" while a clock is running
let clockTimer = null;
let lastTick = 0;

function timeControlText(key) {
  const control = TIME_CONTROLS[key];
  if (!control.main) return t("Think as long as you like");
  return t("{minutes} min + {periods}×{seconds}s", { minutes: control.main / 60, periods: control.periods, seconds: control.period });
}

function setUpClocks(key, saved = null) {
  stopClock();
  gameTimeControl = key;
  const control = TIME_CONTROLS[key];
  if (!control.main) {
    clocks = null;
    return;
  }
  const fresh = (side) => ({
    main: saved ? saved[side].main : control.main,
    periods: saved ? saved[side].periods : control.periods,
    periodLeft: control.period,
  });
  clocks = { B: fresh("black"), W: fresh("white") };
}

function clockForSaving() {
  if (!clocks) return null;
  return {
    black: { main: Math.max(0, clocks.B.main), periods: clocks.B.periods },
    white: { main: Math.max(0, clocks.W.main), periods: clocks.W.periods },
  };
}

function startClock(side) {
  if (!clocks || gameOver) return;
  clockTurn = side;
  lastTick = performance.now();
  if (!clockTimer) clockTimer = setInterval(tickClock, 200);
  renderPlayers();
}

function stopClock() {
  if (clockTimer) clearInterval(clockTimer);
  clockTimer = null;
  clockTurn = null;
  renderPlayers();
}

// A move was played: a byoyomi period that was not used up is given back in full.
function finishTurn(side) {
  if (!clocks) return;
  clocks[side].periodLeft = TIME_CONTROLS[gameTimeControl].period;
}

function tickClock() {
  const now = performance.now();
  const elapsed = (now - lastTick) / 1000;
  lastTick = now;
  const clock = clocks && clocks[clockTurn];
  if (!clock) return;
  if (clock.main > 0) {
    clock.main -= elapsed;
    if (clock.main < 0) clock.periodLeft += clock.main; // carry the extra time into byoyomi
  } else {
    clock.periodLeft -= elapsed;
  }
  while (clock.main <= 0 && clock.periodLeft <= 0) {
    clock.periods -= 1;
    if (clock.periods <= 0) {
      clock.periods = 0;
      loseOnTime(clockTurn);
      return;
    }
    clock.periodLeft += TIME_CONTROLS[gameTimeControl].period;
  }
  renderClocks();
}

function loseOnTime(side) {
  stopClock();
  gameOver = true;
  pendingGameAction = null;
  gameResult = side === "B" ? t("You lost on time. White wins.") : t("White lost on time. You win!");
  saveGame();
  setGameButtons();
  showFeedback("game-feedback", gameResult, side === "W");
}

function formatSeconds(seconds) {
  const total = Math.max(0, Math.ceil(seconds));
  const hours = Math.floor(total / 3600);
  const minutes = Math.floor((total % 3600) / 60);
  const rest = String(total % 60).padStart(2, "0");
  return hours ? `${hours}:${String(minutes).padStart(2, "0")}:${rest}` : `${String(minutes).padStart(2, "0")}:${rest}`;
}

function renderClocks() {
  for (const [side, id] of [["B", "black"], ["W", "white"]]) {
    const element = document.getElementById(`${id}-clock`);
    const byoyomi = document.getElementById(`${id}-byoyomi`);
    if (!clocks) {
      element.hidden = true;
      byoyomi.textContent = t(TIME_CONTROLS[""].name);
      continue;
    }
    const clock = clocks[side];
    const control = TIME_CONTROLS[gameTimeControl];
    const inByoyomi = clock.main <= 0;
    element.hidden = false;
    element.textContent = formatSeconds(inByoyomi ? clock.periodLeft : clock.main);
    element.classList.toggle("byoyomi", inByoyomi);
    element.classList.toggle("low", clockTurn === side && (inByoyomi ? clock.periodLeft : clock.main) <= 10);
    byoyomi.textContent = t("Byoyomi {periods}×{seconds}s", { periods: clock.periods, seconds: control.period });
  }
}

function renderPlayers() {
  const profile = currentUser ? currentProfile : null;
  document.getElementById("black-name").textContent = profile ? profile.display_name || profile.username : t("You");
  const avatar = document.getElementById("black-avatar");
  if (profile) showAvatar("black-avatar", profile);
  else avatar.textContent = "?";
  const myRank = profile && profile.rank;
  document.getElementById("black-badge").innerHTML = myRank ? rankBadge(myRank, 22) : "";
  document.getElementById("black-rank").textContent = myRank ? levelName(myRank) : "";
  document.getElementById("white-name").textContent = t("KataGo AI");
  document.getElementById("white-badge").innerHTML = gameLevel ? rankBadge(gameLevel, 22) : "";
  document.getElementById("white-rank").textContent = gameLevel ? levelName(gameLevel) : "";
  document.getElementById("black-player").classList.toggle("active", !gameOver && clockTurn !== "W");
  document.getElementById("white-player").classList.toggle("active", !gameOver && clockTurn === "W");
  renderClocks();
}

// ---------- Choosing a time control ----------

let setupLevel = null;
let setupTimeControl = "regular";
let setupSize = 19;

// Small boards are for quick practice, so the AI always plays at the same middle strength there.
const SMALL_BOARD_LEVEL = "3k";
const DEFAULT_AI_LEVEL = "5k";
const AI_LEVELS = [...Array(9)].map((_, i) => `${9 - i}k`).concat([...Array(9)].map((_, i) => `${i + 1}d`));

// A beginner's first game, at the end of the rules course, is against the gentlest AI instead.
const FIRST_GAME_LEVEL = "9k";

async function startFirstGame() {
  await startGame(FIRST_GAME_LEVEL, "", 9);
  document.getElementById("first-game-tips").hidden = false;
}

function aiLevelFor(level, size) {
  return size === 19 ? level : SMALL_BOARD_LEVEL;
}

function playAgainstAi(level) {
  showGameSetup(level);
  showUnfinishedGame();
  showPageTourOnce("ai");
}

// The AI tab starts at the level last chosen, or the player's own level.
function showAiHome() {
  playAgainstAi(setupLevel || currentLevel || (currentProfile && currentProfile.rank) || DEFAULT_AI_LEVEL);
}

// Offer to continue the latest unfinished game, whatever its level and board size.
async function showUnfinishedGame() {
  const box = document.getElementById("unfinished-game");
  box.hidden = true;
  let saved = null;
  try {
    saved = await findSavedGame();
  } catch (error) {
    return; // starting a new game still works
  }
  if (!saved || !saved.moves.length) return;
  document.getElementById("unfinished-game-text").textContent = t("You have an unfinished game: {level} · {size}×{size} · {count} moves.",
    { level: levelName(saved.level), size: saved.size || 19, count: saved.moves.length });
  document.getElementById("continue-game-button").onclick = () => continueGame(saved);
  box.hidden = false;
  const size = saved.size || 19;
  const picture = document.getElementById("unfinished-game-board");
  picture.replaceChildren();
  try {
    const moves = saved.moves.map((move) => (move ? { x: move[0], y: move[1] } : null));
    const { board } = await postJson("/api/game/position", { moves, size });
    picture.appendChild(boardThumbnail(wholeBoardPreview(board)));
  } catch (error) {
    // The box still works without its picture.
  }
}

// Ink icons from the page's shared drawings; "No clock" keeps the ∞ sign.
const TIME_CONTROL_ICONS = { blitz: "blitz", regular: "timer", slow: "slow" };

// The picture on a time-control card, used by Play the AI and Play a friend.
function timeControlIcon(key) {
  const icon = document.createElement("span");
  icon.className = "setup-card-icon";
  icon.setAttribute("aria-hidden", "true");
  if (TIME_CONTROL_ICONS[key]) {
    icon.innerHTML = `<svg class="ink-icon"><use href="#icon-${TIME_CONTROL_ICONS[key]}"/></svg>`;
  } else {
    icon.textContent = "∞";
  }
  return icon;
}
const BOARD_SIZE_NOTES = { 9: "Quick games, about 10 minutes", 13: "Medium games", 19: "The full board" };

// One choice in a setup step: a picture or icon, a name, and a short line under it.
function setupCard(picture, name, note, chosen, onChoose) {
  const button = document.createElement("button");
  button.className = "setup-card";
  button.setAttribute("aria-pressed", String(chosen));
  const title = document.createElement("strong");
  title.textContent = name;
  const line = document.createElement("span");
  line.textContent = note;
  button.append(picture, title, line);
  button.addEventListener("click", onChoose);
  return button;
}

function aiLevelCard(level, chosen, depth) {
  const button = document.createElement("button");
  button.className = "level-card ai-level-card";
  button.classList.toggle("deep", depth > 50);
  button.classList.toggle("selected", chosen);
  button.style.setProperty("--depth", `${Math.round(depth)}%`);
  button.setAttribute("aria-pressed", String(chosen));
  button.dataset.level = level;
  const name = document.createElement("span");
  name.className = "level-card-name";
  name.textContent = levelName(level);
  button.innerHTML = rankBadge(level, 24);
  button.appendChild(name);
  if (currentProfile && currentProfile.rank === level) {
    const tag = document.createElement("span");
    tag.className = "level-card-tag";
    tag.textContent = t("Your level");
    button.appendChild(tag);
  }
  button.addEventListener("click", () => showGameSetup(level));
  return button;
}

function showGameSetup(level) {
  setupLevel = level;
  showScreen("game-setup-screen");
  showTab("ai");
  const rerender = () => showGameSetup(level);
  document.getElementById("board-size-options").replaceChildren(...[9, 13, 19].map((size) => {
    const picture = boardThumbnail({ view: { x0: 0, y0: 0, x1: size - 1, y1: size - 1 }, black: [], white: [], size });
    return setupCard(picture, `${size}×${size}`, t(BOARD_SIZE_NOTES[size]), size === setupSize, () => {
      setupSize = size;
      rerender();
    });
  }));
  document.getElementById("time-control-options").replaceChildren(...["blitz", "regular", "slow", ""].map((key) => {
    return setupCard(timeControlIcon(key), t(TIME_CONTROLS[key].name), timeControlText(key), key === setupTimeControl, () => {
      setupTimeControl = key;
      rerender();
    });
  }));
  // Small boards always use the same level, so the level cards only show for 19×19.
  const bigBoard = setupSize === 19;
  document.getElementById("ai-level-note").textContent = bigBoard
    ? t("KataGo plays like a human of the level you choose. Weak levels play like beginners who have not studied joseki yet.")
    : t("On 9×9 and 13×13 the AI always plays at {level}.", { level: levelName(SMALL_BOARD_LEVEL) });
  const levels = document.getElementById("ai-level-options");
  levels.hidden = !bigBoard;
  const shade = (group, start, range) => group.map((choice, index) =>
    aiLevelCard(choice, choice === level, start + (range * index) / Math.max(1, group.length - 1)));
  levels.replaceChildren(
    levelGroup(t("Kyu"), t("Beginner to strong amateur"), shade(AI_LEVELS.filter((choice) => choice.endsWith("k")), 4, 22)),
    levelGroup(t("Dan"), t("Expert"), shade(AI_LEVELS.filter((choice) => choice.endsWith("d")), 66, 26)),
  );
  document.getElementById("setup-summary").textContent = t("{size}×{size} · {time} · KataGo {level}", {
    size: setupSize, time: t(TIME_CONTROLS[setupTimeControl].name), level: levelName(aiLevelFor(level, setupSize)),
  });
}

// ---------- Game against KataGo ----------

const GAME_STORAGE_KEY = "gomind.game";
let gameLevel = null;
let gameSize = 19;
let gameMoves = []; // [x, y] or null for a pass, Black first
let gameOver = false;
let waitingForAi = false;
let gameBoard = null;
let gameCaptures = null;
let lastAiMove = null;
let pendingGameAction = null; // "x,y", "pass", or "resign": waiting for a second click to confirm
let shownOwnership = null;

let gameId = null; // the saved game on the server, when logged in
let gameResult = "";

function saveGame() {
  const status = gameOver ? "ended" : "playing";
  if (currentUser && gameId) {
    const moves = gameMoves.map((m) => (m ? { x: m[0], y: m[1] } : null));
    fetch(`/api/games/${gameId}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ moves, status, result: gameResult, clock: clockForSaving() }),
    }).catch(() => showFeedback("game-feedback", t("Could not save the game to your account. It will try again after your next move."), false));
    return;
  }
  try {
    localStorage.setItem(GAME_STORAGE_KEY, JSON.stringify({
      level: gameLevel, size: gameSize, moves: gameMoves, over: gameOver, timeControl: gameTimeControl, clock: clockForSaving(),
    }));
  } catch (error) {
    // Private browsing can block storage; the game still works until the page closes.
  }
}

async function findSavedGame() {
  // The game to continue: the latest unfinished one.
  if (currentUser) {
    const games = await fetchJson("/api/games");
    const unfinished = games.find((game) => game.status === "playing" && game.move_count > 0);
    if (!unfinished) return null;
    const game = await fetchJson(`/api/games/${unfinished.id}`);
    return {
      id: game.id, level: game.level, size: game.size, moves: game.moves, timeControl: game.time_control, clock: game.clock,
    };
  }
  try {
    const saved = JSON.parse(localStorage.getItem(GAME_STORAGE_KEY));
    return saved && !saved.over ? saved : null;
  } catch (error) {
    return null;
  }
}

function emptyBoard(size) {
  return Array.from({ length: size }, () => Array(size).fill("."));
}

const MOVE_NUMBERS_KEY = "gomind.moveNumbers";

function showMoveNumbers() {
  try {
    return localStorage.getItem(MOVE_NUMBERS_KEY) === "true";
  } catch (error) {
    return false;
  }
}

// The number of the move that put each stone still on the board.
function moveNumberLabels() {
  const latest = new Map();
  gameMoves.forEach((move, index) => { if (move) latest.set(`${move[0]},${move[1]}`, index + 1); });
  return [...latest].map(([key, number]) => {
    const [x, y] = key.split(",").map(Number);
    return { x, y, number };
  }).filter(({ x, y }) => gameBoard[y][x] !== ".");
}

function updateMoveCounter() {
  let turn = t("Your turn (Black)");
  if (gameOver) turn = t("Game over");
  else if (waitingForAi) turn = t("White is thinking…");
  document.getElementById("move-counter").textContent = `${t("Move {count}", { count: gameMoves.length })} · ${turn}`;
  document.getElementById("white-player").classList.toggle("thinking", waitingForAi && !gameOver);
}

function drawGame() {
  const preview = pendingGameAction && pendingGameAction.includes(",")
    ? pendingGameAction.split(",").map(Number)
    : null;
  const lastMove = [...gameMoves].reverse().find((move) => move) || null;
  const labels = showMoveNumbers() ? moveNumberLabels() : [];
  drawBoard("game-board", gameBoard, clickGamePoint, labels, [], [],
    { preview, ownership: shownOwnership, lastMove: lastMove && gameBoard[lastMove[1]][lastMove[0]] !== "." ? lastMove : null });
  updateMoveCounter();
  for (const color of ["B", "W"]) {
    document.getElementById(color === "B" ? "black-captures" : "white-captures").textContent =
      gameCaptures ? t("Captured {count}", { count: gameCaptures[color] }) : "";
  }
}

function setGameButtons() {
  const busy = gameOver || waitingForAi;
  updateMoveCounter();
  document.getElementById("review-game-button").hidden = !(gameOver && currentUser && gameId);
  document.getElementById("pass-button").disabled = busy;
  document.getElementById("resign-button").disabled = busy;
  document.getElementById("judge-button").disabled = waitingForAi || gameMoves.length === 0;
  document.getElementById("undo-button").disabled = waitingForAi || gameMoves.length === 0;
  document.getElementById("pass-button").textContent = pendingGameAction === "pass" ? t("Click again to pass") : t("Pass");
  const countButton = document.getElementById("count-button");
  const countFrom = COUNT_AFTER_MOVES[gameSize];
  countButton.disabled = busy || gameMoves.length < countFrom;
  countButton.title = t("You can count the game after move {count}.", { count: countFrom });
  countButton.textContent = pendingGameAction === "count"
    ? t("Click again to count")
    : gameMoves.length < countFrom
      ? t("Count and finish (from move {count})", { count: countFrom })
      : t("Count and finish");
  document.getElementById("resign-button").textContent = pendingGameAction === "resign" ? t("Click again to resign") : t("Resign");
}

// Every action needs two clicks, so a slip of the mouse never plays a move.
function confirmGameAction(action, prompt, run) {
  if (gameOver || waitingForAi) return;
  if (pendingGameAction === action) {
    pendingGameAction = null;
    run();
    return;
  }
  pendingGameAction = action;
  drawGame();
  setGameButtons();
  showFeedback("game-feedback", prompt, true);
}

function clickGamePoint(x, y) {
  if (gameBoard[y][x] !== ".") {
    showFeedback("game-feedback", t("That point already has a stone on it."), false);
    return;
  }
  confirmGameAction(`${x},${y}`, t("Click {point} again to play there, or click another point.", { point: pointName(x, y, gameSize) }),
    () => sendGameMove([x, y]));
}

function resetGameState(level, size = 19) {
  showScreen("game-screen");
  document.getElementById("first-game-tips").hidden = true;
  gameLevel = level;
  gameSize = size;
  gameMoves = [];
  gameOver = false;
  gameResult = "";
  lastAiMove = null;
  pendingGameAction = null;
  shownOwnership = null;
  gameCaptures = null;
  gameBoard = emptyBoard(size);
  document.getElementById("game-title").textContent =
    `${t("Game against the AI ({level})", { level: levelName(level) })} · ${size}×${size}`;
  drawGame();
  setGameButtons();
}

async function aiAvailable() {
  try {
    const { available } = await fetchJson("/api/game/available");
    if (!available) showFeedback("game-feedback", t("The AI only runs on the computer where KataGo is installed."), false);
    return available;
  } catch (error) {
    showFeedback("game-feedback", t("Could not reach the server. Check that it is running and try again."), false);
    return false;
  }
}

async function continueGame(saved) {
  resetGameState(saved.level, saved.size || 19);
  gameId = saved.id || null;
  gameMoves = saved.moves;
  setUpClocks(saved.timeControl || "", saved.clock);
  renderPlayers();
  await rebuildBoard();
  if (!(await aiAvailable())) {
    gameOver = true;
    setGameButtons();
    return;
  }
  startClock("B");
  showFeedback("game-feedback", t("Continuing your game. Your move."), true);
}

async function startGame(level, timeControl = "", size = 19) {
  resetGameState(level, size);
  setUpClocks(timeControl);
  renderPlayers();
  if (!(await aiAvailable())) {
    gameOver = true;
    setGameButtons();
    return;
  }
  try {
    gameId = currentUser ? (await postJson("/api/games", { level, size, time_control: timeControl })).id : null;
    saveGame();
    startClock("B");
    showFeedback("game-feedback", t("Click an intersection, then click it again to play your first stone."), true);
  } catch (error) {
    showFeedback("game-feedback", t("Could not start the game. Try again in a moment."), false);
  }
}

async function openSavedGame(id) {
  try {
    const game = await fetchJson(`/api/games/${id}`);
    resetGameState(game.level, game.size);
    gameId = game.id;
    gameMoves = game.moves;
    gameOver = game.status === "ended";
    gameResult = game.result;
    setUpClocks(game.time_control || "", game.clock);
    await rebuildBoard();
    if (!gameOver) startClock("B");
    if (gameOver) {
      showFeedback("game-feedback", t("This game is finished. {result} You can take back moves to try a different ending.", { result: game.result }), true);
    } else {
      await aiAvailable();
      showFeedback("game-feedback", t("Continuing your game. Your move."), true);
    }
  } catch (error) {
    showFeedback("records-list", t("Could not open that game."), false);
  }
}

async function rebuildBoard() {
  // Rebuild the board and captures from the move list (without asking the AI).
  try {
    const moves = gameMoves.map((m) => (m ? { x: m[0], y: m[1] } : null));
    const result = await postJson("/api/game/position", { moves, size: gameSize });
    gameBoard = result.board;
    gameCaptures = result.captures;
    const last = gameMoves[gameMoves.length - 1];
    lastAiMove = gameMoves.length % 2 === 0 && last ? last : null;
    drawGame();
    setGameButtons();
  } catch (error) {
    showFeedback("game-feedback", t("Could not load the game. Click New game to start again."), false);
  }
}

async function sendGameMove(move) {
  if (gameOver || waitingForAi) return;
  waitingForAi = true;
  shownOwnership = null;
  setGameButtons();
  showFeedback("game-feedback", t("White is thinking…"), true);
  startClock("W"); // White's clock runs while it thinks
  try {
    const moves = [...gameMoves, move].map((m) => (m ? { x: m[0], y: m[1] } : null));
    const result = await postJson("/api/game/move", { level: gameLevel, size: gameSize, moves });
    if (result.status === "illegal") {
      startClock("B"); // an illegal move does not count, so Black's turn goes on
      drawGame();
      showFeedback("game-feedback", result.message, false);
      return;
    }
    if (gameOver) return; // the game ended on time while White was thinking
    finishTurn("B");
    finishTurn("W");
    gameMoves.push(move);
    if (result.ai_turn === "move" || result.ai_turn === "pass") gameMoves.push(result.ai_move);
    lastAiMove = result.ai_move;
    gameBoard = result.board;
    gameCaptures = result.captures;
    gameOver = result.status === "ended";
    if (gameOver) {
      gameResult = result.message;
      stopClock();
      if (currentUser && gameMoves.length >= 30) showToast(t("+{coins} coins! {name} is happy.", { coins: 20, name: petName() }));
    } else {
      startClock("B");
    }
    saveGame();
    drawGame();
    const good = !gameOver || result.message.includes("Black (you)") || result.message.includes("You win");
    showFeedback("game-feedback", result.message, good);
  } catch (error) {
    startClock("B");
    drawGame();
    showFeedback("game-feedback", t("The AI could not answer. Check that the server and KataGo are running, then try again."), false);
  } finally {
    waitingForAi = false;
    setGameButtons();
  }
}

async function undoMove() {
  // Take back your last move, and White's answer to it.
  if (waitingForAi || gameMoves.length === 0) return;
  gameMoves.splice(gameMoves.length % 2 === 0 ? -2 : -1);
  const wasOver = gameOver;
  gameOver = false;
  if (wasOver || !clockTimer) startClock("B");
  gameResult = "";
  pendingGameAction = null;
  shownOwnership = null;
  saveGame();
  await rebuildBoard();
  showFeedback("game-feedback", t("Your last move was taken back. Your move."), true);
}

async function judgeGame() {
  if (waitingForAi || gameMoves.length === 0) return;
  if (shownOwnership) {
    shownOwnership = null;
    drawGame();
    showFeedback("game-feedback", t("Your move."), true);
    return;
  }
  waitingForAi = true;
  setGameButtons();
  showFeedback("game-feedback", t("Judging the position…"), true);
  try {
    const moves = gameMoves.map((m) => (m ? { x: m[0], y: m[1] } : null));
    const result = await postJson("/api/game/judge", { level: gameLevel, size: gameSize, moves });
    shownOwnership = result.ownership;
    drawGame();
    showFeedback("game-feedback",
      `${result.summary} ${t("Black squares show areas that look like yours, white squares White's. A square on a stone means that stone is probably dead.")}`,
      result.black_lead >= 0);
  } catch (error) {
    showFeedback("game-feedback", t("Could not judge the position. Check that KataGo is running, then try again."), false);
  } finally {
    waitingForAi = false;
    setGameButtons();
  }
}

// The same move numbers as the server: counting earlier would end games before they are decided.
const COUNT_AFTER_MOVES = { 9: 30, 13: 60, 19: 150 };

// End the game by counting it now: KataGo decides which stones are dead and counts by Chinese rules.
async function countGame() {
  waitingForAi = true;
  stopClock();
  setGameButtons();
  showFeedback("game-feedback", t("Counting…"), true);
  try {
    const moves = gameMoves.map((m) => (m ? { x: m[0], y: m[1] } : null));
    const response = await fetch("/api/game/count", {
      method: "POST",
      headers: { "Content-Type": "application/json", ...languageHeader() },
      body: JSON.stringify({ level: gameLevel, size: gameSize, moves }),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.detail);
    gameOver = true;
    gameResult = result.message;
    shownOwnership = result.ownership;
    saveGame();
    drawGame();
    showFeedback("game-feedback", `${result.message} ${t("Black squares show your area, white squares White's.")}`,
      result.message.includes(t("Black (you)")));
    if (currentUser) showToast(t("+{coins} coins! {name} is happy.", { coins: 20, name: petName() }));
  } catch (error) {
    startClock("B");
    showFeedback("game-feedback", error.message || t("Could not count the game. Try again in a moment."), false);
  } finally {
    waitingForAi = false;
    setGameButtons();
  }
}

function resignGame() {
  stopClock();
  gameOver = true;
  gameResult = t("You resigned.");
  saveGame();
  setGameButtons();
  showFeedback("game-feedback", t("You resigned. White wins this time. Every game teaches something, so try again!"), false);
}

// ---------- Famous professional games ----------

let proGames = null; // the list from the server
let proProgress = {}; // game id → {step, furthest}: where the player stopped and the furthest move seen
let proProgressTimer = null;
const PRO_PROGRESS_KEY = "gomind.proProgress";

async function loadProProgress() {
  if (currentUser) {
    try {
      proProgress = await fetchJson("/api/pro-games/progress");
    } catch (error) {
      // The list still works; progress shows again next time.
    }
    return;
  }
  try {
    proProgress = JSON.parse(localStorage.getItem(PRO_PROGRESS_KEY)) || {};
  } catch (error) {
    proProgress = {};
  }
}

// Remember where the player is in a pro game, a moment after they stop moving through it.
function saveProProgress(gameId, step) {
  const known = proProgress[gameId] || { step: 0, furthest: 0 };
  proProgress[gameId] = { step, furthest: Math.max(known.furthest, step) };
  clearTimeout(proProgressTimer);
  proProgressTimer = setTimeout(() => {
    if (currentUser) {
      fetch(`/api/pro-games/${encodeURIComponent(gameId)}/progress`, {
        method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ step }),
      }).catch(() => {}); // progress is a convenience; the review works without it
      return;
    }
    try {
      localStorage.setItem(PRO_PROGRESS_KEY, JSON.stringify(proProgress));
    } catch (error) {
      // Without storage, progress is kept until the page closes.
    }
  }, 600);
}

function proStatus(game) {
  const progress = proProgress[game.id];
  if (!progress) return { text: t("Not watched yet"), state: "new" };
  if (progress.furthest >= game.move_count) return { text: t("Finished ({total} moves)", { total: game.move_count }), state: "done" };
  return { text: t("Watched up to move {step} of {total}", { step: progress.step, total: game.move_count }), state: "started" };
}

// A pro game's field in the page language: Chinese names and events on the Chinese page.
function proField(game, field) {
  return (LANGUAGE === "zh" && game[`${field}_zh`]) || game[field];
}

// SGF results like "B+R" or "W+2.5", in words.
function describeSgfResult(result) {
  const match = /^([BW])\+(.*)$/.exec(result || "");
  if (!match) return result === "0" || /^draw|jigo/i.test(result || "") ? t("The game is a tie.") : result;
  const color = t(match[1] === "B" ? "Black" : "White");
  const how = match[2].toUpperCase();
  if (how.startsWith("R")) return t("{color} won by resignation.", { color });
  if (how.startsWith("T")) return t("{color} won on time.", { color });
  if (how.startsWith("F")) return t("{color} won by forfeit.", { color });
  return t("{color} won by {points} points.", { color, points: match[2] });
}

async function showProGames() {
  showScreen("pro-games-screen");
  showTab("pros");
  const list = document.getElementById("pro-games-list");
  await loadProProgress();
  if (!proGames) {
    list.textContent = t("Loading…");
    try {
      proGames = await fetchJson("/api/pro-games");
    } catch (error) {
      showFeedback("pro-games-list", t("Could not load the pro games. Check that the server is running and try again."), false);
      return;
    }
  }
  renderProGames();
  showPageTourOnce("pros");
}

let proFilter = "all"; // which games to show: all, new, started, or done

function proPlayer(game, color) {
  const player = document.createElement("span");
  player.className = "pro-player";
  const stone = document.createElement("span");
  stone.className = `stone-icon ${color}`;
  stone.setAttribute("aria-hidden", "true");
  const rank = game[`${color}_rank`] ? ` ${proField(game, `${color}_rank`)}` : "";
  player.append(stone, `${proField(game, color)}${rank}`);
  return player;
}

function proGameCard(game, number) {
  const item = document.createElement("li");
  const status = proStatus(game);
  const button = document.createElement("button");
  button.className = `pro-card ${status.state}`;
  const players = document.createElement("span");
  players.className = "pro-card-players";
  const versus = document.createElement("span");
  versus.className = "pro-card-versus";
  versus.textContent = t("vs");
  players.append(proPlayer(game, "black"), versus, proPlayer(game, "white"));
  const event = document.createElement("span");
  event.className = "pro-card-event";
  event.textContent = `${number}. ${[proField(game, "event"), game.date].filter(Boolean).join(" · ")}`;
  const story = document.createElement("span");
  story.className = "pro-game-story";
  story.textContent = LANGUAGE === "zh" ? game.story_zh : game.story;
  const result = document.createElement("span");
  result.className = "pro-card-result";
  result.textContent = describeSgfResult(game.result);
  const pill = document.createElement("span");
  pill.className = "pro-card-status";
  pill.textContent = status.state === "done" ? `✓ ${status.text}` : status.text;
  const progress = proProgress[game.id];
  if (status.state === "started") {
    const bar = document.createElement("span");
    bar.className = "level-card-bar";
    const fill = document.createElement("span");
    fill.style.width = `${(progress.step / game.move_count) * 100}%`;
    bar.appendChild(fill);
    pill.appendChild(bar);
  }
  const text = document.createElement("span");
  text.className = "pro-card-text";
  text.append(players, event, story, result, pill);
  button.append(boardThumbnail(game.preview), text);
  button.addEventListener("click", () => openProGame(game.id));
  item.appendChild(button);
  return item;
}

function renderProGames() {
  if (!proGames) return;
  const query = document.getElementById("pro-games-search").value.trim().toLowerCase();
  const numbers = new Map(proGames.map((game, index) => [game.id, index + 1]));
  const shown = proGames.filter((game) =>
    (proFilter === "all" || proStatus(game).state === proFilter)
    && [game.black, game.white, game.event, game.black_zh, game.white_zh, game.event_zh]
      .some((text) => (text || "").toLowerCase().includes(query)));
  for (const chip of document.querySelectorAll("[data-pro-filter]")) {
    chip.setAttribute("aria-pressed", String(chip.dataset.proFilter === proFilter));
  }
  const list = document.getElementById("pro-games-list");
  if (!shown.length) {
    list.textContent = query ? t("No games match. Try another name.") : t("No games here yet.");
    return;
  }
  list.replaceChildren(...shown.map((game) => proGameCard(game, numbers.get(game.id))));
}

// ---------- Game review and research ----------

let reviewGame = null; // {kind: "mine" or "pro", id, size, moves, result, …}
let reviewOwnership = null; // squares from Judge, for the position shown
let reviewRing = null; // KataGo's suggested move shown as a blue ring
let reviewStep = 0; // how many moves of the real game are shown
let reviewBoard = null; // the board currently shown in the review
let researchMoves = null; // moves tried in Research, or null when not researching
let reviewToken = 0; // changes when the review closes, to stop background analysis
const analysisResults = new Map(); // JSON of moves → analysis

function percent(rate) {
  return `${Math.round(rate * 100)}%`;
}

function moveText(index, point) {
  const color = t(index % 2 === 0 ? "Black" : "White");
  return point ? `${color} ${pointName(point[0], point[1], reviewGame.size)}` : t("{color} passed", { color });
}

function currentPositionMoves() {
  const base = reviewGame.moves.slice(0, reviewStep);
  return researchMoves ? base.concat(researchMoves) : base;
}

async function analyze(moves) {
  const key = JSON.stringify(moves);
  if (!analysisResults.has(key)) {
    const body = { moves: moves.map((m) => (m ? { x: m[0], y: m[1] } : null)), size: reviewGame.size };
    analysisResults.set(key, await postJson("/api/analyze", body));
  }
  return analysisResults.get(key);
}

function knownAnalysis(moves) {
  return analysisResults.get(JSON.stringify(moves));
}

async function openReview(id) {
  try {
    const game = await fetchJson(`/api/games/${id}`);
    reviewGame = {
      kind: "mine", id: game.id, level: game.level, size: game.size, opponent: game.opponent, color: game.color,
      moves: game.moves, result: game.result,
    };
  } catch (error) {
    showFeedback("records-list", t("Could not open that game."), false);
    return;
  }
  startReview();
}

// atMove: open at this move (from the welcome page's famous move) instead of where the player stopped.
async function openProGame(id, atMove = null) {
  try {
    const game = await fetchJson(`/api/pro-games/${id}`);
    // Continue where the player stopped; a new game starts at the beginning so the result is not spoiled.
    const startStep = atMove ?? (proProgress[id] ? proProgress[id].step : 0);
    reviewGame = { ...game, kind: "pro", result: describeSgfResult(game.result), startStep };
  } catch (error) {
    showFeedback("pro-games-list", t("Could not open that game."), false);
    return;
  }
  startReview();
}

function reviewTitle() {
  const count = reviewGame.moves.length;
  if (reviewGame.kind === "pro") {
    return t("Review: {black} vs {white}, {count} moves", {
      black: proField(reviewGame, "black"), white: proField(reviewGame, "white"), count,
    });
  }
  return reviewGame.level === "human"
    ? t("Review: game against {name}, {count} moves", { name: reviewGame.opponent, count })
    : t("Review: game against the AI ({level}), {count} moves", { level: levelName(reviewGame.level), count });
}

async function startReview() {
  showScreen("review-screen");
  reviewOwnership = null;
  reviewToken += 1;
  researchMoves = null;
  reviewStep = reviewGame.startStep ?? reviewGame.moves.length;
  document.getElementById("review-title").textContent = reviewTitle();
  const result = reviewGame.result || t("This game is not finished.");
  const facts = reviewGame.kind === "pro"
    ? [proField(reviewGame, "event"), reviewGame.date, result, reviewGame.komi && t("komi {komi}", { komi: reviewGame.komi })]
    : [result];
  document.getElementById("review-result").replaceChildren(...facts.filter(Boolean).map((fact) => {
    const chip = document.createElement("span");
    chip.className = "chip";
    chip.textContent = fact;
    return chip;
  }));
  document.getElementById("graph-caption").textContent =
    t("The line shows Black's chance of winning after each move, counting 7.5 komi. Click it to jump to that move.");
  document.getElementById("review-back-button").textContent = `◀ ${t(reviewGame.kind === "pro" ? "Pro games" : "Game records")}`;
  const slider = document.getElementById("review-slider");
  slider.max = reviewGame.moves.length;
  try {
    const { available } = await fetchJson("/api/analyze/available");
    if (!available) {
      document.getElementById("graph-caption").textContent =
        t("Win rates and best moves need KataGo, which only runs on the computer where it is installed.");
    }
  } catch (error) {
    // Reviewing the moves still works without analysis.
  }
  await renderReview();
  analyzeWholeGame(reviewToken);
}

async function analyzeWholeGame(token) {
  // Fill in the win-rate graph one position at a time, in the background.
  for (let step = 0; step <= reviewGame.moves.length; step++) {
    if (token !== reviewToken) return;
    try {
      await analyze(reviewGame.moves.slice(0, step));
    } catch (error) {
      return; // KataGo is not available; the graph stays empty.
    }
    drawWinrateGraph();
    if (!researchMoves && (step === reviewStep || step === reviewStep - 1)) renderReviewInfo();
  }
}

function drawWinrateGraph() {
  const width = 600;
  const height = 130;
  const pad = 8;
  const total = Math.max(reviewGame.moves.length, 1);
  const svg = svgElement("svg", { viewBox: `0 0 ${width} ${height}`, role: "img", "aria-label": "Win rate graph" });
  const xOf = (step) => pad + (step / total) * (width - 2 * pad);
  const yOf = (rate) => pad + (1 - rate) * (height - 2 * pad);
  svg.appendChild(svgElement("line", { x1: pad, x2: width - pad, y1: yOf(0.5), y2: yOf(0.5), stroke: "#bbb", "stroke-dasharray": "4 4" }));
  const points = [];
  for (let step = 0; step <= reviewGame.moves.length; step++) {
    const result = knownAnalysis(reviewGame.moves.slice(0, step));
    if (result) points.push(`${xOf(step)},${yOf(result.black_win_rate)}`);
  }
  if (points.length > 1) {
    svg.appendChild(svgElement("polyline", { points: points.join(" "), fill: "none", stroke: "black", "stroke-width": 2 }));
  }
  svg.appendChild(svgElement("line", { x1: xOf(reviewStep), x2: xOf(reviewStep), y1: pad, y2: height - pad, stroke: "var(--accent)", "stroke-width": 2 }));
  svg.appendChild(svgText(t("Black 100%"), { x: pad + 2, y: pad + 10, "font-size": 11 }));
  svg.appendChild(svgText(t("White 100%"), { x: pad + 2, y: height - pad - 2, "font-size": 11 }));
  svg.addEventListener("click", (event) => {
    const box = svg.getBoundingClientRect();
    const fraction = (event.clientX - box.left) / box.width;
    goToStep(Math.round(Math.min(1, Math.max(0, fraction)) * total));
  });
  document.getElementById("winrate-graph").replaceChildren(svg);
}

async function renderReview() {
  reviewOwnership = null; // a judgement belongs to one position
  if (reviewGame.kind === "pro" && !researchMoves) saveProProgress(reviewGame.id, reviewStep);
  const moves = currentPositionMoves();
  let board;
  try {
    board = (await postJson("/api/game/position", { moves: moves.map((m) => (m ? { x: m[0], y: m[1] } : null)), size: reviewGame.size })).board;
  } catch (error) {
    showFeedback("review-info", t("Could not show this position."), false);
    return;
  }
  document.getElementById("review-slider").value = reviewStep;
  document.getElementById("research-button").hidden = Boolean(researchMoves);
  document.getElementById("research-undo-button").hidden = !researchMoves;
  document.getElementById("research-exit-button").hidden = !researchMoves;
  for (const id of ["review-first", "review-previous", "review-next", "review-last", "review-slider"]) {
    document.getElementById(id).disabled = Boolean(researchMoves);
  }
  reviewBoard = board;
  drawWinrateGraph();
  drawReviewBoard();
  renderReviewInfo();
}


function drawReviewBoard(best = reviewRing) {
  reviewRing = best;
  const labels = [];
  const marks = [];
  if (researchMoves) {
    // Number every research stone still on the board: 1, 2, 3…
    researchMoves.forEach((move, index) => {
      if (move && reviewBoard[move[1]][move[0]] !== ".") labels.push({ x: move[0], y: move[1], number: index + 1 });
    });
  } else if (reviewStep > 0) {
    const last = reviewGame.moves[reviewStep - 1];
    if (last) labels.push({ x: last[0], y: last[1], number: reviewStep });
  }
  drawBoard("review-board", reviewBoard, clickReviewPoint, labels, marks, [], { best, ownership: reviewOwnership });
}

async function renderReviewInfo() {
  const info = document.getElementById("review-info");
  const moves = currentPositionMoves();
  try {
    if (researchMoves) {
      const now = await analyze(moves);
      const last = researchMoves[researchMoves.length - 1];
      const intro = researchMoves.length
        ? t("Research move {number}: {move}.", { number: researchMoves.length, move: moveText(moves.length - 1, last) })
        : t("Research from move {step}: click the board to try moves. Stones alternate colors and show their numbers.", { step: reviewStep });
      const best = now.best_move
        ? t("Best next move for {color}: {point} (Black's win rate after it: {rate}).", {
          color: t(now.to_move === "B" ? "Black" : "White"),
          point: pointName(...now.best_move, reviewGame.size),
          rate: percent(now.best_move_black_win_rate),
        })
        : t("KataGo would pass here.");
      showFeedback("review-info", `${intro} ${t("Black's win rate: {rate}.", { rate: percent(now.black_win_rate) })} ${best}`, true);
      drawReviewBoard(now.best_move && reviewBoard[now.best_move[1]][now.best_move[0]] === "." ? now.best_move : null);
      return;
    }
    if (reviewStep === 0) {
      const start = await analyze([]);
      showFeedback("review-info", t("Start of the game. Black's win rate: {rate} (komi 7.5). KataGo's best first move: {point}.", {
        rate: percent(start.black_win_rate),
        point: pointName(...start.best_move, reviewGame.size),
      }), true);
      drawReviewBoard(start.best_move);
      return;
    }
    const before = await analyze(reviewGame.moves.slice(0, reviewStep - 1));
    const after = await analyze(moves);
    const played = reviewGame.moves[reviewStep - 1];
    const change = Math.round((after.black_win_rate - before.black_win_rate) * 100);
    const changeText = change === 0 ? t("no change") : `${change > 0 ? "+" : "−"}${Math.abs(change)}%`;
    // A big drop for the side that moved may be a mistake. In your own games only your moves are flagged.
    const mover = (reviewStep - 1) % 2 === 0 ? "B" : "W";
    const moverName = t(mover === "B" ? "Black" : "White");
    // About the move just played: text only, so it is never mistaken for a suggestion for the next move.
    let bestText;
    if (!before.best_move) {
      bestText = t("KataGo would have passed here.");
    } else if (played && before.best_move[0] === played[0] && before.best_move[1] === played[1]) {
      bestText = t("This was KataGo's best move!");
    } else {
      bestText = t("Instead of this move, KataGo preferred {color} {point} (Black's win rate after it: {rate}).", {
        color: moverName,
        point: pointName(...before.best_move, reviewGame.size),
        rate: percent(before.best_move_black_win_rate),
      });
    }
    // The blue ring always shows the next move for the player whose turn it is now.
    const nextName = t(mover === "B" ? "White" : "Black");
    const nextText = after.best_move
      ? t("Next for {color}: KataGo suggests {point} (blue ring).", { color: nextName, point: pointName(...after.best_move, reviewGame.size) })
      : t("KataGo would pass next.");
    const lostForMover = mover === "B" ? change <= -10 : change >= 10;
    const flagged = lostForMover && (reviewGame.kind === "pro" || mover === (reviewGame.color || "B"));
    const warning = flagged ? ` ${t("This move may be a mistake.")}` : "";
    const summary = t("Move {step}: {move}. Black's win rate: {rate} ({change}).", {
      step: reviewStep, move: moveText(reviewStep - 1, played), rate: percent(after.black_win_rate), change: changeText,
    });
    showFeedback("review-info",
      `${summary}${warning} ${bestText} ${nextText}`,
      !flagged);
    const ring = after.best_move && reviewBoard[after.best_move[1]][after.best_move[0]] === "." ? after.best_move : null;
    drawReviewBoard(ring);
  } catch (error) {
    info.textContent = t("Move {step} of {total}. (Win rates need KataGo on this computer.)", { step: reviewStep, total: reviewGame.moves.length });
    info.className = "";
  }
}

async function judgeReviewPosition() {
  const button = document.getElementById("review-judge-button");
  button.disabled = true;
  showFeedback("review-info", t("Judging the position…"), true);
  try {
    const moves = currentPositionMoves().map((m) => (m ? { x: m[0], y: m[1] } : null));
    const result = await postJson("/api/review/judge", { moves, size: reviewGame.size });
    reviewOwnership = result.ownership;
    drawReviewBoard();
    showFeedback("review-info",
      `${result.summary} ${t("Black squares show areas that look like Black's, white squares White's.")}`, true);
  } catch (error) {
    showFeedback("review-info", t("Could not judge the position. Check that KataGo is running, then try again."), false);
  } finally {
    button.disabled = false;
  }
}

function goToStep(step) {
  if (researchMoves) return;
  reviewStep = Math.max(0, Math.min(reviewGame.moves.length, step));
  renderReview();
}

function startResearch() {
  researchMoves = [];
  renderReview();
}

async function clickReviewPoint(x, y) {
  if (!researchMoves) researchMoves = []; // clicking the board starts Research from this move
  if (reviewBoard[y][x] !== ".") {
    showFeedback("review-info", t("That point already has a stone on it."), false);
    return;
  }
  const tried = [...researchMoves, [x, y]];
  const moves = reviewGame.moves.slice(0, reviewStep).concat(tried);
  try {
    await postJson("/api/game/position", { moves: moves.map((m) => (m ? { x: m[0], y: m[1] } : null)), size: reviewGame.size });
  } catch (error) {
    showFeedback("review-info", t("That move is not allowed (suicide or ko). Try another point."), false);
    return;
  }
  researchMoves = tried;
  renderReview();
}

function undoResearch() {
  if (!researchMoves || researchMoves.length === 0) return;
  researchMoves.pop();
  renderReview();
}

function exitResearch() {
  researchMoves = null;
  renderReview();
}

// ---------- Navigation ----------

document.getElementById("new-player-button").addEventListener("click", () => {
  setExperienced(false);
  startCourse("rules");
});
document.getElementById("demo-watch").addEventListener("click", watchLessonDemo);
document.getElementById("demo-try").addEventListener("click", tryLessonYourself);
// The intro is opened from the beginner course list, so its back button returns there.
document.getElementById("intro-home").addEventListener("click", () => startCourse("rules"));
// The quiet "Or jump straight to" line under the two choices on the home page.
document.getElementById("jump-problems").addEventListener("click", showLevelScreen);
document.getElementById("jump-joseki").addEventListener("click", showJosekiHome);
document.getElementById("jump-ai").addEventListener("click", showAiHome);
document.getElementById("jump-pro-games").addEventListener("click", showProGames);
document.getElementById("tutorial-home").addEventListener("click", () => {
  tutorialPlayer.stop();
  startCourse("rules");
});
document.getElementById("tutorial-next-lesson").addEventListener("click", () =>
  showTutorial(TUTORIAL_ORDER[TUTORIAL_ORDER.indexOf(tutorialName) + 1]));
document.getElementById("tutorial-continue").addEventListener("click", () => startCourse("rules"));
document.getElementById("tutorial-replay").addEventListener("click", resetTutorial);
document.getElementById("level-rules-button").addEventListener("click", showRules);
document.getElementById("im-new-button").addEventListener("click", () => {
  setExperienced(false);
  showWelcome();
});
document.getElementById("account-button").addEventListener("click", () => showScreen("account-screen"));
document.getElementById("exercise-records-button").addEventListener("click", () => showRecords("exercise"));
document.getElementById("game-records-button").addEventListener("click", () => showRecords("games"));
document.getElementById("calendar-previous").addEventListener("click", () => changeRecordsMonth(-1));
document.getElementById("calendar-next").addEventListener("click", () => changeRecordsMonth(1));
document.getElementById("logout-button").addEventListener("click", logOut);
document.getElementById("edit-profile-button").addEventListener("click", showProfileEditor);
document.getElementById("pet-button").addEventListener("click", showPetScreen);
document.getElementById("settings-button").addEventListener("click", toggleSettingsPanel);
document.getElementById("settings-panel").addEventListener("click", (event) => event.stopPropagation());
document.addEventListener("click", closeSettingsPanel);
document.getElementById("music-on").addEventListener("change", (event) => {
  saveMusicSettings({ ...musicSettings(), on: event.target.checked });
  startMusic();
  renderMusicPanel();
});
document.getElementById("stone-sounds-on").addEventListener("change", (event) => {
  setStoneSoundsOn(event.target.checked);
  if (event.target.checked) stoneSound("place"); // so the player hears what they turned on
});
document.getElementById("music-volume").addEventListener("input", (event) => {
  const volume = Number(event.target.value);
  saveMusicSettings({ ...musicSettings(), volume });
  setMusicVolume(volume);
});
document.getElementById("pet-body").addEventListener("click", () => playWithPet("pet"));
document.getElementById("pet-pat-button").addEventListener("click", () => playWithPet("pet"));
document.getElementById("pet-ball-button").addEventListener("click", () => playWithPet("ball"));
document.getElementById("pet-name").addEventListener("change", renamePet);
document.getElementById("profile-button").addEventListener("click", toggleProfilePanel);
document.getElementById("profile-panel").addEventListener("click", (event) => event.stopPropagation());
document.addEventListener("click", closeProfilePanel);
document.addEventListener("keydown", (event) => { if (event.key === "Escape") closeProfilePanel(); });
document.getElementById("change-rank-button").addEventListener("click", () => showRankScreen());
document.getElementById("edit-rank-button").addEventListener("click", () => showRankScreen(showProfileEditor));
document.getElementById("profile-form").addEventListener("submit", saveProfile);
document.getElementById("photo-input").addEventListener("change", uploadPhoto);
document.getElementById("remove-photo-button").addEventListener("click", removePhoto);
document.getElementById("login-form").addEventListener("submit", (event) => submitAccountForm(event, "/api/login"));
document.getElementById("register-form").addEventListener("submit", (event) => submitAccountForm(event, "/api/register"));
document.getElementById("start-exercises-button").addEventListener("click", () => startCourse("rules"));
document.getElementById("show-rules-button").addEventListener("click", showRules);
document.getElementById("next-lesson-button").addEventListener("click", nextLesson);
document.getElementById("previous-lesson-button").addEventListener("click", () => loadLesson(lessonIndex - 1));
document.getElementById("start-practice-button").addEventListener("click", async () => {
  await showLevelScreen();
  selectLevel(lessonCourse === "rules" ? "9k" : "7k");
});
document.getElementById("next-course-button").addEventListener("click", () => startCourse("techniques"));
document.getElementById("all-lessons-button").addEventListener("click", () => showCourseList());
for (const button of document.querySelectorAll("#lesson-mark button")) {
  button.addEventListener("click", () => markCurrentLesson(button.dataset.mark));
}
document.getElementById("first-game-button").addEventListener("click", startFirstGame);
document.getElementById("level-techniques-button").addEventListener("click", () => startCourse("techniques"));
function openFeature(name) {
  if (name === "menu") showMainMenu();
  else if (name === "joseki") showJosekiHome();
  else if (name === "friends") showFriendsHome();
  else if (name === "ai") showAiHome();
  else if (name === "pros") showProGames();
  else showLevelScreen();
}

for (const tab of document.querySelectorAll(".section-tabs .tab")) {
  tab.addEventListener("click", () => openFeature(tab.dataset.tab));
}

function showMainMenu() {
  showScreen("menu-screen");
  showFamousGamesOnMenu();
  // The tour waits for today's problem, so its board is there to point at.
  showDailyProblem().then(() => showPageTourOnce("menu"));
}

// Play the AI, Play a friend and Pro games each show a famous game's final position,
// three different games chosen at random every time the menu opens.
const FAMOUS_GAME_CARDS = ["ai", "friends", "pros"];
let menuProGames = null;

async function showFamousGamesOnMenu() {
  try {
    menuProGames = menuProGames || await fetchJson("/api/pro-games");
  } catch (error) {
    return; // the cards keep their own small pictures
  }
  shuffled(menuProGames).slice(0, FAMOUS_GAME_CARDS.length).forEach((game, index) => {
    const picture = document.getElementById(`menu-picture-${FAMOUS_GAME_CARDS[index]}`);
    picture.firstElementChild.replaceWith(boardThumbnail(game.preview)); // the badge on top stays
    picture.dataset.game = game.id;
    const name = document.getElementById(`menu-game-${FAMOUS_GAME_CARDS[index]}`);
    name.textContent = `${t("{black} vs {white}", { black: proField(game, "black"), white: proField(game, "white") })} · ${game.date.slice(0, 4)}`;
    name.hidden = false;
  });
}

// ---------- Today's 死活题 on the menu ----------
// One problem a day at the player's level, the same for everyone at that level, solved right on the menu.
// A wrong move can be tried again as often as the player likes; once solved, it waits until tomorrow.

const DAILY_SOLVED_KEY = "gomind.dailySolved"; // "day/level/problem id" of the last daily problem solved here
let dailyProblem = null; // the problem from /api/daily-problem
let dailyKey = "";
let dailyMoves = [];
let dailyBoardNow = null;
let dailyLastMove = null;
let dailyPending = null; // a point clicked once, waiting for the second click
let dailyFinished = false;
let dailyBusy = false;

function todayInThisBrowser() {
  const now = new Date();
  const twoDigits = (number) => String(number).padStart(2, "0");
  return `${now.getFullYear()}-${twoDigits(now.getMonth() + 1)}-${twoDigits(now.getDate())}`;
}

function dailyLevel() {
  return (currentProfile && currentProfile.rank) || "9k";
}

function readDailySolved() {
  try {
    return localStorage.getItem(DAILY_SOLVED_KEY);
  } catch (error) {
    return null;
  }
}

async function showDailyProblem() {
  const day = todayInThisBrowser();
  const level = dailyLevel();
  setDailyFeedback("", "");
  document.getElementById("daily-retry").hidden = true;
  document.getElementById("daily-level").textContent = levelName(level);
  document.getElementById("daily-goal").textContent = t("Loading…");
  try {
    dailyProblem = await fetchJson(`/api/daily-problem?level=${level}&day=${day}`);
  } catch (error) {
    dailyProblem = null;
    document.getElementById("daily-goal").textContent = "";
    setDailyFeedback("wrong", t("Could not load today's problem. Check your connection and open the menu again."));
    return;
  }
  dailyKey = `${day}/${level}/${dailyProblem.id}`;
  document.getElementById("daily-level").textContent = levelName(dailyProblem.level);
  document.getElementById("daily-goal").textContent = dailyProblem.goal;
  startDailyProblem();
  if (readDailySolved() === dailyKey) {
    dailyFinished = true;
    setDailyFeedback("correct", t("Solved. Come back tomorrow for a new one."));
  }
}

function startDailyProblem() {
  dailyMoves = [];
  dailyBoardNow = dailyProblem.board;
  dailyLastMove = null;
  dailyPending = null;
  dailyFinished = false;
  document.getElementById("daily-retry").hidden = true;
  setDailyFeedback("", t("Click a point, then click it again to play Black's move."));
  drawDailyProblem();
}

function drawDailyProblem() {
  const marks = dailyProblem.marks.filter(([x, y]) => dailyBoardNow[y][x] !== ".");
  drawBoard("daily-board", dailyBoardNow, clickDailyPoint, [], marks, [],
    { preview: dailyPending, view: dailyProblem.view, lastMove: dailyLastMove });
}

// kind is "correct", "wrong", or "" for a plain instruction.
function setDailyFeedback(kind, text, why = "") {
  const feedback = document.getElementById("daily-feedback");
  feedback.textContent = text;
  feedback.className = `daily-feedback ${kind}`;
  document.getElementById("daily-why").textContent = why;
}

// Like the 死活题 page: two clicks on the same point play a move, so a slip never counts as a wrong move.
function clickDailyPoint(x, y) {
  if (dailyFinished || dailyBusy || !document.getElementById("daily-retry").hidden) return;
  if (dailyBoardNow[y][x] !== ".") {
    setDailyFeedback("", t("That point already has a stone on it."));
    return;
  }
  if (dailyPending && dailyPending[0] === x && dailyPending[1] === y) {
    dailyPending = null;
    playDailyMove(x, y);
    return;
  }
  dailyPending = [x, y];
  drawDailyProblem();
  setDailyFeedback("", t("Click {point} again to play there, or click another point.", { point: pointName(x, y) }));
}

async function playDailyMove(x, y) {
  dailyBusy = true;
  setDailyFeedback("", t("White is thinking…"));
  try {
    const result = await postJson(`/api/problems/${dailyProblem.id}/moves`, { moves: [...dailyMoves, { x, y }] });
    if (result.status === "illegal") {
      drawDailyProblem();
      setDailyFeedback("", result.message);
      return;
    }
    dailyMoves.push({ x, y });
    dailyBoardNow = result.board;
    dailyLastMove = result.reply;
    drawDailyProblem();
    if (result.status === "continue") {
      setDailyFeedback("", t("White answered. Your move."));
    } else if (result.status === "solved") {
      dailyFinished = true;
      markProblemSolved(dailyProblem.id);
      try {
        localStorage.setItem(DAILY_SOLVED_KEY, dailyKey);
      } catch (error) {
        // Private browsing can block storage; the problem still counts as solved for this visit.
      }
      setDailyFeedback("correct", t("Solved. Come back tomorrow for a new one."));
    } else {
      setDailyFeedback("wrong", `✗ ${t("Not quite. Try again as many times as you like.")}`, result.why);
      document.getElementById("daily-retry").hidden = false;
    }
  } catch (error) {
    setDailyFeedback("wrong", t("Could not reach the server. Check that it is running and try again."));
  } finally {
    dailyBusy = false;
  }
}

document.getElementById("daily-retry").addEventListener("click", startDailyProblem);
document.getElementById("daily-more").addEventListener("click", () => {
  currentLevel = dailyLevel();
  openFeature("problems");
});

const WHOLE_NINE = { view: { x0: 0, y0: 0, x1: 8, y1: 8 }, size: 9 };
const MENU_PICTURES = {
  rules: { // Lesson 1: a white stone with one liberty left
    view: { x0: 0, y0: 0, x1: 6, y1: 6 },
    black: [[2, 3], [3, 2], [4, 3]],
    white: [[3, 3]],
  },
  problems: { // a black group in the corner, surrounded
    view: { x0: 0, y0: 0, x1: 6, y1: 6 },
    black: [[0, 2], [1, 2], [2, 2], [2, 1], [2, 0]],
    white: [[0, 3], [1, 3], [2, 3], [3, 3], [3, 2], [3, 1], [3, 0]],
  },
  joseki: { // the 3-3 invasion
    view: { x0: 10, y0: 0, x1: 18, y1: 8 },
    black: [[15, 3], [16, 3], [14, 2], [13, 1], [17, 4]],
    white: [[16, 2], [15, 2], [14, 1], [17, 3]],
  },
  ai: {
    ...WHOLE_NINE,
    black: [[2, 2], [6, 6], [2, 5], [3, 3], [5, 2], [4, 6]],
    white: [[6, 2], [2, 6], [6, 4], [3, 2], [5, 3], [3, 6]],
  },
  friends: {
    ...WHOLE_NINE,
    black: [[2, 6], [6, 2], [4, 4]],
    white: [[6, 6], [2, 2], [5, 4]],
  },
  pros: { // a whole board in the middle of a game
    view: { x0: 0, y0: 0, x1: 18, y1: 18 },
    black: [[3, 3], [15, 15], [15, 3], [2, 9], [9, 3], [13, 2], [16, 5], [5, 2], [3, 14], [6, 15], [10, 9], [9, 10], [12, 12], [16, 10], [8, 16], [5, 9]],
    white: [[3, 15], [15, 9], [16, 16], [2, 2], [12, 3], [16, 2], [15, 6], [4, 4], [5, 15], [3, 12], [9, 9], [10, 10], [11, 15], [14, 12], [6, 3], [10, 16]],
  },
};
for (const button of document.querySelectorAll("[data-menu-tab]")) {
  const name = button.dataset.menuTab;
  document.getElementById(`menu-picture-${name}`).prepend(boardThumbnail(MENU_PICTURES[name]));
  button.addEventListener("click", () => (name === "rules" ? startCourse("rules") : openFeature(name)));
}
document.getElementById("joseki-watch-button").addEventListener("click", () => setJosekiMode("watch"));
document.getElementById("joseki-practice-button").addEventListener("click", () => setJosekiMode("practice"));
document.getElementById("joseki-first").addEventListener("click", () => goToJosekiStep(0));
document.getElementById("joseki-previous").addEventListener("click", () => goToJosekiStep(josekiStep - 1));
document.getElementById("joseki-next").addEventListener("click", () => goToJosekiStep(josekiStep + 1));
document.getElementById("joseki-last").addEventListener("click", () => goToJosekiStep(josekiData.moves.length));
document.getElementById("joseki-restart-button").addEventListener("click", () => setJosekiMode(josekiMode));
document.getElementById("joseki-back-button").addEventListener("click", showJosekiHome);
document.getElementById("joseki-mistake-toggle").addEventListener("click", toggleJosekiMistake);
for (const button of document.querySelectorAll("[data-joseki-view]")) {
  button.addEventListener("click", () => {
    josekiView = button.dataset.josekiView;
    showJosekiView();
  });
}
document.getElementById("joseki-speed-start").addEventListener("click", startJosekiQuiz);
document.getElementById("joseki-quiz-again").addEventListener("click", startJosekiQuiz);
document.getElementById("joseki-quiz-back").addEventListener("click", stopJosekiQuiz);
document.getElementById("joseki-quiz-stop").addEventListener("click", stopJosekiQuiz);
document.getElementById("learn-technique-button").addEventListener("click", () => {
  const [course, lessonId] = TECHNIQUE_FOR_CATEGORY[currentProblem.category_id] || ["techniques", null];
  startCourse(course, lessonId);
});
document.getElementById("experienced-player-button").addEventListener("click", () => {
  setExperienced(true);
  if (currentUser && currentProfile && !currentProfile.rank) showRankScreen();
  else showMainMenu();
});
document.getElementById("new-game-button").addEventListener("click", () => playAgainstAi(currentLevel || gameLevel));
document.getElementById("start-game-button").addEventListener("click",
  () => startGame(aiLevelFor(setupLevel, setupSize), setupTimeControl, setupSize));
document.getElementById("pass-button").addEventListener("click", () =>
  confirmGameAction("pass", t("Click Pass again to confirm. If both players pass, the game ends and is counted."), () => sendGameMove(null)));
document.getElementById("resign-button").addEventListener("click", () =>
  confirmGameAction("resign", t("Click Resign again if you really want to give up this game."), resignGame));
document.getElementById("undo-button").addEventListener("click", undoMove);
const THEME_KEY = "gomind.theme";
const THEME_LABELS = { ink: "Ink", wood: "Wood", night: "Night", bamboo: "Bamboo" };
const THEME_NAMES = { ink: "Ink wash theme", wood: "Wood theme", night: "Night theme", bamboo: "Bamboo theme" };

function showThemeChoice() {
  for (const button of document.querySelectorAll("[data-theme-choice]")) {
    const theme = button.dataset.themeChoice;
    button.textContent = t(THEME_LABELS[theme]);
    button.lang = LANGUAGE;
    button.setAttribute("aria-pressed", String(document.documentElement.dataset.theme === theme));
    button.title = t(THEME_NAMES[theme]);
  }
}

for (const button of document.querySelectorAll("[data-theme-choice]")) {
  button.addEventListener("click", () => {
    document.documentElement.dataset.theme = button.dataset.themeChoice;
    try {
      localStorage.setItem(THEME_KEY, button.dataset.themeChoice);
    } catch (error) {
      // The theme still changes for this visit.
    }
    showThemeChoice();
  });
}
showThemeChoice();

const LAYOUT_KEY = "gomind.layout";
const LAYOUT_LABELS = { auto: "Auto", wide: "Wide", tall: "Tall" };
const LAYOUT_NAMES = {
  auto: "Choose the layout from the window width",
  wide: "Wide: the board beside the text",
  tall: "Tall: the board above the buttons",
};
const WIDE_WINDOW = 1000; // pixels; in "Auto", wider windows get the wide layout

function layoutChoice() {
  try {
    return localStorage.getItem(LAYOUT_KEY) || "auto";
  } catch (error) {
    return "auto";
  }
}

function applyLayout() {
  const choice = layoutChoice();
  document.documentElement.classList.toggle("wide-layout",
    choice === "wide" || (choice === "auto" && window.innerWidth >= WIDE_WINDOW));
  for (const button of document.querySelectorAll("[data-layout-choice]")) {
    const layout = button.dataset.layoutChoice;
    button.textContent = t(LAYOUT_LABELS[layout]);
    button.title = t(LAYOUT_NAMES[layout]);
    button.setAttribute("aria-pressed", String(choice === layout));
  }
}

for (const button of document.querySelectorAll("[data-layout-choice]")) {
  button.addEventListener("click", () => {
    try {
      localStorage.setItem(LAYOUT_KEY, button.dataset.layoutChoice);
    } catch (error) {
      // The layout still changes for this visit.
    }
    applyLayout();
  });
}
window.addEventListener("resize", applyLayout);
applyLayout();

const TEXT_SIZE_KEY = "gomind.textSize";
const TEXT_SIZE_NAMES = { small: "Small text", medium: "Medium text", large: "Large text" };

function showTextSizeChoice() {
  for (const button of document.querySelectorAll("[data-text-size-choice]")) {
    const size = button.dataset.textSizeChoice;
    button.title = t(TEXT_SIZE_NAMES[size]);
    button.setAttribute("aria-label", t(TEXT_SIZE_NAMES[size]));
    button.setAttribute("aria-pressed", String(document.documentElement.dataset.textSize === size));
  }
}

for (const button of document.querySelectorAll("[data-text-size-choice]")) {
  button.addEventListener("click", () => {
    document.documentElement.dataset.textSize = button.dataset.textSizeChoice;
    try {
      localStorage.setItem(TEXT_SIZE_KEY, button.dataset.textSizeChoice);
    } catch (error) {
      // The text size still changes for this visit.
    }
    showTextSizeChoice();
  });
}
showTextSizeChoice();

document.getElementById("move-numbers").checked = showMoveNumbers();
document.getElementById("move-numbers").addEventListener("change", (event) => {
  try {
    localStorage.setItem(MOVE_NUMBERS_KEY, String(event.target.checked));
  } catch (error) {
    // The switch still works for this visit.
  }
  drawGame();
});
document.getElementById("count-button").addEventListener("click", () =>
  confirmGameAction("count", t("Click again to end the game and count it now."), countGame));
document.getElementById("judge-button").addEventListener("click", judgeGame);
document.getElementById("review-game-button").addEventListener("click", () => openReview(gameId));
document.getElementById("review-first").addEventListener("click", () => goToStep(0));
document.getElementById("review-previous").addEventListener("click", () => goToStep(reviewStep - 1));
document.getElementById("review-next").addEventListener("click", () => goToStep(reviewStep + 1));
document.getElementById("review-last").addEventListener("click", () => goToStep(reviewGame.moves.length));
document.getElementById("review-slider").addEventListener("input", (event) => goToStep(Number(event.target.value)));
document.getElementById("research-button").addEventListener("click", startResearch);
document.getElementById("research-undo-button").addEventListener("click", undoResearch);
document.getElementById("research-exit-button").addEventListener("click", exitResearch);
document.getElementById("review-back-button").addEventListener("click", () => {
  reviewToken += 1;
  if (reviewGame && reviewGame.kind === "pro") showProGames();
  else showRecords("games");
});
document.getElementById("review-judge-button").addEventListener("click", judgeReviewPosition);
document.getElementById("mode-card-level").addEventListener("click", () => chooseProblemMode("level"));
document.getElementById("mode-card-type").addEventListener("click", () => chooseProblemMode("type"));
document.getElementById("change-choice-button").addEventListener("click", () => setProblemPickerOpen(true));
document.getElementById("mode-switch-level").addEventListener("click", () => chooseProblemMode("level"));
document.getElementById("mode-switch-type").addEventListener("click", () => chooseProblemMode("type"));
document.getElementById("pro-games-search").addEventListener("input", renderProGames);
for (const chip of document.querySelectorAll("[data-pro-filter]")) {
  chip.addEventListener("click", () => {
    proFilter = chip.dataset.proFilter;
    renderProGames();
  });
}
document.getElementById("back-from-game-button").addEventListener("click", goHome);
document.getElementById("reset-button").addEventListener("click", () => loadLesson(lessonIndex));
document.getElementById("retry-button").addEventListener("click", retryProblem);
document.getElementById("answer-button").addEventListener("click", showAnswer);
document.getElementById("solve-again-button").addEventListener("click", solveProblemAgain);
document.getElementById("next-problem-button").addEventListener("click", openNextProblem);
document.getElementById("previous-problem-arrow").addEventListener("click", () => openNeighbourProblem(-1));
document.getElementById("next-problem-arrow").addEventListener("click", () => openNeighbourProblem(1));
document.getElementById("back-to-list-button").addEventListener("click", showLevelScreen);
document.getElementById("speed-start-button").addEventListener("click", () => startSpeedRun(playerProblemLevel));
document.getElementById("mistake-list-toggle").addEventListener("click", toggleMistakeList);
for (const button of document.querySelectorAll("[data-practice-view]")) {
  button.addEventListener("click", () => choosePracticeView(button.dataset.practiceView));
}
document.getElementById("progress-fold-button").addEventListener("click", () =>
  setProgressFolded(!document.querySelector(".problems-layout").classList.contains("progress-folded")));
try {
  setProgressFolded(localStorage.getItem(PROGRESS_FOLDED_KEY) === "true");
} catch (error) {
  setProgressFolded(false);
}
document.getElementById("speed-stop-button").addEventListener("click", () => {
  stopSpeedRun();
  showLevelScreen();
});
document.getElementById("speed-result-back").addEventListener("click", showLevelScreen);
for (const button of document.querySelectorAll(".back-to-welcome")) {
  button.addEventListener("click", goHome);
}

checkLogin().then(goHome);
renderMusicPanel();
resumeMusicOnFirstClick();
