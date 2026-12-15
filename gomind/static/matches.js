// Games between two people, joined with an invite code. The server keeps the game and the
// clocks; this page asks it about once a second what has changed.

const MATCH_POLL_MS = 1000;
let match = null; // the game as the server last described it
let matchReceivedAt = 0; // performance.now() when it arrived, so the clock can keep running
let matchPollTimer = null;
let matchClockTimer = null;
let pendingMatchAction = null; // "x,y", "pass", "count", or "resign": waiting for a second click
let matchOwnership = null; // squares from Judge, shown only to this player
let matchBusy = false;
let matchSetupTimeControl = "regular";
let matchSetupSize = 19;

// fetch that passes on the server's explanation when something is refused.
async function matchRequest(url, method = "GET", body = undefined) {
  const response = await fetch(url, {
    method,
    headers: { "Content-Type": "application/json", ...languageHeader() },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(typeof data.detail === "string" ? data.detail : t("Something went wrong. Try again in a moment."));
  return data;
}

function colorName(color) {
  return t(color === "B" ? "Black" : "White");
}

// ---------- The Play a friend page ----------

async function showFriendsHome() {
  stopMatchUpdates();
  showScreen("friends-home-screen");
  showTab("friends");
  document.getElementById("friends-login").hidden = Boolean(currentUser);
  document.getElementById("friends-area").hidden = !currentUser;
  if (currentUser) {
    renderMatchSetup();
    showFeedback("join-feedback", "", true);
    showFeedback("create-feedback", "", true);
    await showOpenMatches();
  }
  showPageTourOnce("friends");
}

// The same picture cards as Play the AI.
function renderMatchSetup() {
  document.getElementById("match-size-options").replaceChildren(...[9, 13, 19].map((size) => {
    const picture = boardThumbnail({ view: { x0: 0, y0: 0, x1: size - 1, y1: size - 1 }, black: [], white: [], size });
    return setupCard(picture, `${size}×${size}`, t(BOARD_SIZE_NOTES[size]), size === matchSetupSize, () => {
      matchSetupSize = size;
      renderMatchSetup();
    });
  }));
  document.getElementById("match-time-options").replaceChildren(...["blitz", "regular", "slow", ""].map((key) => {
    return setupCard(timeControlIcon(key), t(TIME_CONTROLS[key].name), timeControlText(key), key === matchSetupTimeControl, () => {
      matchSetupTimeControl = key;
      renderMatchSetup();
    });
  }));
}

async function copyInviteCode(code) {
  try {
    await navigator.clipboard.writeText(code);
    showToast(t("Code copied. Paste it in a message to your friend."));
  } catch (error) {
    showToast(t("Could not copy. Select the code and copy it by hand."));
  }
}

// A game in progress: its board, who it is against, and whose turn it is. A game still waiting
// for a friend shows its invite code instead, ready to copy.
function friendGameCard(game) {
  const item = document.createElement("li");
  const card = document.createElement("div");
  card.className = "friend-game-card";
  const text = document.createElement("div");
  text.className = "friend-game-text";
  const title = document.createElement("strong");
  const details = document.createElement("span");
  details.className = "note";
  const actions = document.createElement("div");
  actions.className = "friend-game-actions";
  const openButton = document.createElement("button");
  openButton.className = "small";
  openButton.textContent = t("Open");
  openButton.addEventListener("click", () => openMatch(game));
  if (game.status === "waiting") {
    title.textContent = t("Waiting for a friend to join");
    details.textContent = `${game.size}×${game.size} · ${t(TIME_CONTROLS[game.time_control].name)}`;
    const code = document.createElement("span");
    code.className = "invite-code-big";
    code.textContent = game.code;
    const copyButton = document.createElement("button");
    copyButton.className = "secondary small";
    copyButton.textContent = t("Copy code");
    copyButton.addEventListener("click", () => copyInviteCode(game.code));
    text.append(title, details, code);
    actions.append(copyButton, openButton);
  } else {
    const opponent = game.my_color === "B" ? game.white : game.black;
    title.textContent = t("vs {name}", { name: opponent.name });
    details.textContent = `${game.size}×${game.size} · ${t("Move {count}", { count: game.moves.length })}`;
    const myTurn = game.turn === game.my_color;
    const pill = document.createElement("span");
    pill.className = `turn-pill ${myTurn ? "mine" : ""}`;
    pill.textContent = myTurn ? t("Your turn") : t("Their turn");
    text.append(title, details, pill);
    actions.append(openButton);
  }
  card.append(boardThumbnail(wholeBoardPreview(game.board)), text, actions);
  item.appendChild(card);
  return item;
}

async function showOpenMatches() {
  const area = document.getElementById("friends-open");
  let open;
  try {
    open = await matchRequest("/api/matches");
  } catch (error) {
    area.hidden = true;
    return;
  }
  area.hidden = open.length === 0;
  document.getElementById("friends-open-list").replaceChildren(...open.map(friendGameCard));
}

async function createMatch() {
  const button = document.getElementById("create-match-button");
  button.disabled = true;
  showFeedback("create-feedback", t("Creating the game…"), true);
  try {
    openMatch(await matchRequest("/api/matches", "POST", { size: matchSetupSize, time_control: matchSetupTimeControl }));
  } catch (error) {
    showFeedback("create-feedback", error.message, false);
  } finally {
    button.disabled = false;
  }
}

async function joinMatch(event) {
  event.preventDefault();
  const code = document.getElementById("join-code").value.trim();
  if (!code) {
    showFeedback("join-feedback", t("Type the invite code your friend sent you."), false);
    return;
  }
  showFeedback("join-feedback", t("Joining…"), true);
  try {
    openMatch(await matchRequest("/api/matches/join", "POST", { code }));
    document.getElementById("join-code").value = "";
  } catch (error) {
    showFeedback("join-feedback", error.message, false);
  }
}

// ---------- Playing ----------

function openMatch(view) {
  showScreen("match-screen");
  match = null;
  pendingMatchAction = null;
  matchOwnership = null;
  receiveMatch(view);
  if (match.status === "playing") {
    showFeedback("match-feedback", match.turn === match.my_color ? t("Your move.") : t("Waiting for your opponent's move…"), true);
  } else if (match.status === "waiting") {
    document.getElementById("match-feedback").textContent = ""; // the invite box says we are waiting
  }
  stopMatchUpdates();
  matchPollTimer = setInterval(pollMatch, MATCH_POLL_MS);
  matchClockTimer = setInterval(renderMatchClocks, 250);
}

function stopMatchUpdates() {
  clearInterval(matchPollTimer);
  clearInterval(matchClockTimer);
  matchPollTimer = null;
  matchClockTimer = null;
}

// Take in the server's description of the game, and tell the player what changed.
function receiveMatch(view) {
  const before = match;
  match = view;
  matchReceivedAt = performance.now();
  if (before && before.moves.length !== view.moves.length) {
    matchOwnership = null; // the judged position is out of date
    if (pendingMatchAction !== "count" && pendingMatchAction !== "resign") pendingMatchAction = null;
  }
  if (before && before.status === "waiting" && view.status === "playing") {
    showFeedback("match-feedback", t("{name} joined. You play first.", { name: view.white.name }), true);
  } else if (before && view.status === "playing" && view.moves.length > before.moves.length && view.turn === view.my_color) {
    const last = view.moves[view.moves.length - 1];
    showFeedback("match-feedback", last ? t("Your move.") : t("Your opponent passed. If you pass too, the game is counted."), true);
  }
  if (view.status === "ended" && (!before || before.status !== "ended")) {
    stopMatchUpdates();
    if (view.ownership) matchOwnership = view.ownership;
    showMatchResult();
  }
  renderMatch();
}

function showMatchResult() {
  if (!match.result) return;
  let words = "";
  if (match.winner === match.my_color) words = t("You win!");
  else if (match.winner) words = t("You lost this one. Every game teaches something.");
  const squares = match.reason === "count" && match.ownership
    ? ` ${t("Black squares show Black's area, white squares White's.")}` : "";
  showFeedback("match-feedback", `${match.result} ${words}${squares}`, !match.winner || match.winner === match.my_color);
}

async function pollMatch() {
  if (document.getElementById("match-screen").hidden) {
    stopMatchUpdates(); // the player went to another page; the game waits on the server
    return;
  }
  if (matchBusy) return;
  try {
    const view = await matchRequest(`/api/matches/${match.id}`);
    if (view.moves.length !== match.moves.length || view.status !== match.status) receiveMatch(view);
    else {
      match.turn_elapsed = view.turn_elapsed; // keep the clock in step with the server
      match.clock = view.clock;
      matchReceivedAt = performance.now();
    }
  } catch (error) {
    showFeedback("match-feedback", t("Lost the connection to the server. Trying again…"), false);
  }
}

function matchMoveLabels() {
  const latest = new Map();
  match.moves.forEach((move, index) => { if (move) latest.set(`${move[0]},${move[1]}`, index + 1); });
  return [...latest].map(([key, number]) => {
    const [x, y] = key.split(",").map(Number);
    return { x, y, number };
  }).filter(({ x, y }) => match.board[y][x] !== ".");
}

function renderMatch() {
  const playing = match.status === "playing";
  const myTurn = playing && match.turn === match.my_color;
  document.getElementById("match-title").textContent =
    `${t("Game against a friend")} · ${match.size}×${match.size} · ${t("You are {color}", { color: colorName(match.my_color) })}`;
  document.getElementById("match-invite").hidden = match.status !== "waiting";
  document.getElementById("match-code").textContent = match.code;

  const preview = pendingMatchAction && pendingMatchAction.includes(",") ? pendingMatchAction.split(",").map(Number) : null;
  const lastMove = [...match.moves].reverse().find((move) => move) || null;
  const labels = document.getElementById("match-move-numbers").checked ? matchMoveLabels() : [];
  drawBoard("match-board", match.board, clickMatchPoint, labels, [], [], {
    preview,
    ownership: matchOwnership,
    lastMove: lastMove && match.board[lastMove[1]][lastMove[0]] !== "." ? lastMove : null,
  });

  let turn = t("Waiting for your friend to join…");
  if (match.status === "ended") turn = t("Game over");
  else if (playing) turn = myTurn ? t("Your turn ({color})", { color: colorName(match.my_color) }) : t("Their turn ({color})", { color: colorName(match.turn) });
  document.getElementById("match-move-counter").textContent = `${t("Move {count}", { count: match.moves.length })} · ${turn}`;
  for (const [color, side] of [["B", "black"], ["W", "white"]]) {
    document.getElementById(`match-${side}-captures`).textContent = t("Captured {count}", { count: match.captures[color] });
  }

  renderMatchPlayers();
  const canAct = myTurn && !matchBusy;
  document.getElementById("match-pass-button").disabled = !canAct;
  document.getElementById("match-pass-button").textContent = pendingMatchAction === "pass" ? t("Click again to pass") : t("Pass");
  document.getElementById("match-resign-button").disabled = !playing || matchBusy;
  document.getElementById("match-resign-button").textContent =
    pendingMatchAction === "resign" ? t("Click again to resign") : t("Resign");
  document.getElementById("match-judge-button").disabled = match.status === "waiting" || matchBusy || match.moves.length === 0;
  const count = document.getElementById("match-count-button");
  count.disabled = !playing || matchBusy || match.moves.length < match.count_after;
  count.title = t("You can count the game after move {count}.", { count: match.count_after });
  count.textContent = pendingMatchAction === "count"
    ? t("Click again to count")
    : match.moves.length < match.count_after
      ? t("Count and finish (from move {count})", { count: match.count_after })
      : t("Count and finish");
  document.getElementById("match-review-button").hidden = match.status !== "ended" || match.reason === "cancelled";
}

function renderMatchPlayers() {
  for (const [color, side] of [["B", "black"], ["W", "white"]]) {
    const player = match[side];
    const isMe = match.my_color === color;
    const name = player ? player.name : t("Waiting…");
    document.getElementById(`match-${side}-name`).textContent = isMe ? `${name} (${t("you")})` : name;
    document.getElementById(`match-${side}-avatar`).textContent = player ? player.name.charAt(0).toUpperCase() : "?";
    document.getElementById(`match-${side}-badge`).innerHTML = player && player.rank ? rankBadge(player.rank, 22) : "";
    document.getElementById(`match-${side}-rank`).textContent = player && player.rank ? levelName(player.rank) : "";
    document.getElementById(`match-${side}-player`).classList.toggle("active", match.status === "playing" && match.turn === color);
  }
  renderMatchClocks();
}

// What a clock shows now: its time when the turn began, less the time used since.
function shownClock(color) {
  const stored = match.clock[color === "B" ? "black" : "white"];
  const period = match.byoyomi_seconds;
  const running = match.status === "playing" && match.turn === color;
  const elapsed = running ? match.turn_elapsed + (performance.now() - matchReceivedAt) / 1000 : 0;
  const main = stored.main - elapsed;
  if (main > 0) return { seconds: main, periods: stored.periods, byoyomi: false };
  const over = -main;
  const used = Math.floor(over / period);
  const periods = Math.max(0, stored.periods - used);
  return { seconds: periods ? period - (over - used * period) : 0, periods, byoyomi: true };
}

function renderMatchClocks() {
  if (!match) return;
  for (const [color, side] of [["B", "black"], ["W", "white"]]) {
    const element = document.getElementById(`match-${side}-clock`);
    const byoyomi = document.getElementById(`match-${side}-byoyomi`);
    if (!match.clock) {
      element.hidden = true;
      byoyomi.textContent = t(TIME_CONTROLS[""].name);
      continue;
    }
    const clock = shownClock(color);
    element.hidden = false;
    element.textContent = formatSeconds(clock.seconds);
    element.classList.toggle("byoyomi", clock.byoyomi);
    element.classList.toggle("low", match.status === "playing" && match.turn === color && clock.seconds <= 10);
    byoyomi.textContent = t("Byoyomi {periods}×{seconds}s", { periods: clock.periods, seconds: match.byoyomi_seconds });
  }
}

// Every action needs two clicks, as in games against the AI.
function confirmMatchAction(action, prompt, run) {
  if (pendingMatchAction === action) {
    pendingMatchAction = null;
    run();
    return;
  }
  pendingMatchAction = action;
  renderMatch();
  showFeedback("match-feedback", prompt, true);
}

async function sendMatchAction(url, body) {
  matchBusy = true;
  matchOwnership = null;
  renderMatch();
  try {
    receiveMatch(await matchRequest(url, "POST", body));
    return true;
  } catch (error) {
    showFeedback("match-feedback", error.message, false);
    return false;
  } finally {
    matchBusy = false;
    renderMatch();
  }
}

function clickMatchPoint(x, y) {
  if (match.status === "waiting") {
    showFeedback("match-feedback", t("Your friend hasn't joined yet. You can play once they join."), false);
    return;
  }
  if (match.status !== "playing") return;
  if (match.turn !== match.my_color) {
    showFeedback("match-feedback", t("It is your opponent's turn."), false);
    return;
  }
  if (match.board[y][x] !== ".") {
    showFeedback("match-feedback", t("That point already has a stone on it."), false);
    return;
  }
  confirmMatchAction(`${x},${y}`, t("Click {point} again to play there, or click another point.", { point: pointName(x, y, match.size) }),
    async () => {
      if (await sendMatchAction(`/api/matches/${match.id}/move`, { move: { x, y } }) && match.status === "playing") {
        showFeedback("match-feedback", t("Waiting for your opponent's move…"), true);
      }
    });
}

function passMatch() {
  confirmMatchAction("pass", t("Click Pass again to pass. If both players pass in a row, the game is counted."), async () => {
    if (await sendMatchAction(`/api/matches/${match.id}/move`, { move: null }) && match.status === "playing") {
      showFeedback("match-feedback", t("You passed. Waiting for your opponent…"), true);
    }
  });
}

function countMatch() {
  confirmMatchAction("count", t("Click again to count the game now and finish it."), () => {
    showFeedback("match-feedback", t("Counting…"), true);
    sendMatchAction(`/api/matches/${match.id}/count`);
  });
}

function resignMatch() {
  confirmMatchAction("resign", t("Click Resign again if you really want to give up this game."),
    () => sendMatchAction(`/api/matches/${match.id}/resign`));
}

async function judgeMatch() {
  matchBusy = true;
  renderMatch();
  showFeedback("match-feedback", t("Judging the position…"), true);
  try {
    const result = await matchRequest(`/api/matches/${match.id}/judge`, "POST");
    matchOwnership = result.ownership;
    showFeedback("match-feedback",
      `${result.summary} ${t("Black squares show areas that look like Black's, white squares White's. Only you can see this.")}`, true);
  } catch (error) {
    showFeedback("match-feedback", error.message, false);
  } finally {
    matchBusy = false;
    renderMatch();
  }
}

async function cancelMatch() {
  try {
    await matchRequest(`/api/matches/${match.id}/cancel`, "POST");
    showFriendsHome();
  } catch (error) {
    showFeedback("match-feedback", error.message, false);
  }
}

async function copyMatchCode() {
  try {
    await navigator.clipboard.writeText(match.code);
    showFeedback("match-feedback", t("Code copied. Paste it in a message to your friend."), true);
  } catch (error) {
    showFeedback("match-feedback", t("Could not copy. Select the code and copy it by hand."), false);
  }
}

async function reviewMatch() {
  // Both players' records get a copy of the finished game; open this player's copy.
  try {
    const games = await fetchJson("/api/games");
    const saved = games.find((game) => game.level === "human");
    if (saved) openReview(saved.id);
  } catch (error) {
    showFeedback("match-feedback", t("Could not open that game."), false);
  }
}

document.getElementById("friends-login-button").addEventListener("click", () => showScreen("account-screen"));
document.getElementById("create-match-button").addEventListener("click", createMatch);
document.getElementById("join-form").addEventListener("submit", joinMatch);
document.getElementById("match-pass-button").addEventListener("click", passMatch);
document.getElementById("match-count-button").addEventListener("click", countMatch);
document.getElementById("match-resign-button").addEventListener("click", resignMatch);
document.getElementById("match-judge-button").addEventListener("click", judgeMatch);
document.getElementById("match-review-button").addEventListener("click", reviewMatch);
document.getElementById("match-back-button").addEventListener("click", showFriendsHome);
document.getElementById("cancel-match-button").addEventListener("click", cancelMatch);
document.getElementById("copy-code-button").addEventListener("click", copyMatchCode);
document.getElementById("match-move-numbers").checked = showMoveNumbers();
document.getElementById("match-move-numbers").addEventListener("change", (event) => {
  try {
    localStorage.setItem(MOVE_NUMBERS_KEY, String(event.target.checked));
  } catch (error) {
    // The switch still works for this visit.
  }
  renderMatch();
});
