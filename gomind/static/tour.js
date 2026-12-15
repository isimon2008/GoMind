// The robot's guided tour: on a feature page it points an arrow at each part and explains what it does.
// Parts that aren't showing right now (for example "My mistakes" before any mistake) are skipped.

const TOURS_SEEN_KEY = "gomind.toursSeen";
const TOUR_EDGE_MARGIN = 16;
const TOUR_ARROW_GAP = 56; // the space between the part and the robot's card, where the arrow is drawn

const TOUR_REPLAY_TEXT = t("That's everything! Click here any time and I'll show you around again.");

const PAGE_TOURS = {
  menu: {
    screen: "menu-screen",
    steps: [
      { target: ".daily-problem", text: t("Hi, I'm your Go robot! Here is today's problem at your level. Click a point twice to play. There's a new one every day.") },
      { target: "#daily-more", text: t("Want more? This opens all the problems at your level.") },
      { target: ".menu-grid", text: t("Everything GoMind offers is here, like the contents page of a book. Pick a line to start.") },
      { target: ".top-actions", text: t("Switch between Chinese and English here, and change the colours and text size with the gear button.") },
      { target: "#account-button", text: t("Log in to keep your progress on any computer.") },
      { target: "#profile-button", text: t("Your profile, level and records are here.") },
      { target: "#helper-button", text: t("Stuck? Ask me anything about Go or this site here.") },
      { target: "#menu-tour-button", text: TOUR_REPLAY_TEXT },
    ],
  },
  // Shown only after the "What is Go?" animation, so a complete beginner sees a stone before a tour.
  course: {
    screen: "course-list-screen",
    steps: [
      { target: "#course-list-title", text: t("This is the beginner course: 19 short lessons that teach every rule of Go, one at a time.") },
      { target: "#course-list-screen .problems-banner", text: t("This shows how many lessons you've finished. The button beside it starts the next one.") },
      { target: "#intro-section-toggle", text: t("New to Go? Start with these four short animations. Click here to fold them away.") },
      {
        target: "#course-list .lesson-row:not(.intro-row)",
        text: t("Each card is one lesson. A ✓ means done. You can also mark a lesson Got it or Confused, to come back to later."),
      },
      { target: "#course-list-home", text: t("Go back from here at any time.") },
      { target: "#course-tour-button", text: TOUR_REPLAY_TEXT },
    ],
  },
  problems: {
    screen: "level-screen",
    steps: [
      {
        target: "#level-screen .section-tabs",
        text: t("Hi, I'm your Go robot! These tabs are the main parts of GoMind. You are on Life-and-death problems, where you find the move that saves or kills a group of stones."),
      },
      {
        target: "#problems-banner",
        text: t("The ring shows how many problems you have solved in all."),
      },
      {
        target: "#progress-fold-button",
        text: t("Click here to fold your progress away and give the problems more room."),
      },
      {
        target: "#practice-view-switch",
        text: t("First choose how to practise: regular problems, your own mistake list, or Speed mode with 30 seconds for each problem."),
      },
      {
        target: "#problem-mode-cards, #problem-mode-switch",
        text: t("Choose how to practise: by level, with problems made for your strength, or by type, to work on one technique such as ladders or nets."),
      },
      {
        target: "#change-choice-button",
        text: t("These are the problems you chose. Continue opens the next one you haven't solved, and this button picks a different set."),
      },
      {
        target: ".learn-more",
        text: t("Want to learn first? Here you can study techniques, read all the rules, or start the beginner course."),
      },
      {
        target: "#problems-tour-button",
        text: TOUR_REPLAY_TEXT,
      },
    ],
  },
  joseki: {
    screen: "joseki-home-screen",
    steps: [
      {
        target: "#joseki-home-screen .section-tabs",
        text: t("This is Joseki. A joseki is a standard way to play in a corner, where both sides end up with a fair result."),
      },
      {
        target: "#joseki-view-switch",
        text: t("Choose how to practise: learn joseki here, review your own mistake list, or test yourself in Speed mode."),
      },
      {
        target: "#joseki-levels",
        text: t("Start by picking a level to see its joseki. Open one to watch it move by move, or practise it yourself. The bar shows how many you have learned."),
      },
      {
        target: "#joseki-families",
        text: t("Or browse by starting point, to see all the joseki that begin from the same corner stone."),
      },
      {
        target: "#joseki-tour-button",
        text: TOUR_REPLAY_TEXT,
      },
    ],
  },
  ai: {
    screen: "game-setup-screen",
    steps: [
      {
        target: "#game-setup-screen .section-tabs",
        text: t("This is Play the AI. You play a whole game against KataGo, a very strong Go program that can be set to your level. It takes three choices to start."),
      },
      {
        target: "#unfinished-game",
        text: t("You left a game unfinished. Click here to carry on from where you stopped."),
      },
      {
        target: "#board-size-options",
        text: t("First, pick a board size. A small board makes a shorter game, which is good when you are learning."),
      },
      {
        target: "#time-control-options",
        text: t("Next, choose how long each player may think."),
      },
      {
        target: "#ai-level-options",
        text: t("Then set how strong the AI is. Pick a level close to your own for a fair fight."),
      },
      {
        target: ".setup-start-bar",
        text: t("This line shows what you chose. Press Start game when you are ready."),
      },
      {
        target: "#ai-tour-button",
        text: TOUR_REPLAY_TEXT,
      },
    ],
  },
  friends: {
    screen: "friends-home-screen",
    steps: [
      {
        target: "#friends-home-screen .section-tabs",
        text: t("This is Play a friend. You play a real person, and the game is saved in both players' records."),
      },
      {
        target: ".how-it-works",
        text: t("It takes three steps: create a game, send your friend the code, and play together."),
      },
      {
        target: "#friends-login",
        text: t("You need an account for this, so log in or register here first. Then you can create or join a game on this page."),
      },
      {
        target: "#friends-open",
        text: t("Games you are still playing with friends are here, so you can go back to them."),
      },
      {
        target: ".friend-panel:first-child",
        text: t("To start a game, choose a board size and time control, then create it. You will get a code to send to your friend. You play Black."),
      },
      {
        target: "#join-form",
        text: t("If a friend sent you a code, type it here and press Join."),
      },
      {
        target: "#friends-tour-button",
        text: TOUR_REPLAY_TEXT,
      },
    ],
  },
  pros: {
    screen: "pro-games-screen",
    steps: [
      {
        target: "#pro-games-screen .section-tabs",
        text: t("This is Pro games: famous games by the world's best players. You can follow how they played, move by move."),
      },
      {
        target: "#pro-games-search",
        text: t("Looking for someone? Type a player's name or an event here."),
      },
      {
        target: ".pro-games-tools .filter-chips",
        text: t("These buttons show only the games you haven't watched, are in the middle of, or have finished."),
      },
      {
        target: "#pro-games-list li:first-child",
        text: t("Open a game to replay it with KataGo. You can see its recommended move, judge the position at any move, and try your own ideas in Research."),
      },
      {
        target: "#pros-tour-button",
        text: TOUR_REPLAY_TEXT,
      },
    ],
  },
};

const tourDialog = document.getElementById("tour");
const tourCard = document.getElementById("tour-card");
const tourPageWatcher = new ResizeObserver(() => placeTourStep());
const toursSeenThisVisit = new Set(); // for browsers that block saved data
let activeTour = null;
let activeTourStep = null;

function clampNumber(value, smallest, largest) {
  return Math.max(smallest, Math.min(value, largest));
}

function tourStepTarget(step) {
  return [...document.querySelectorAll(step.target)].find((element) => element.getClientRects().length > 0);
}

function visibleTourSteps() {
  return activeTour.steps.filter(tourStepTarget);
}

function startPageTour(name) {
  activeTour = PAGE_TOURS[name];
  const [firstStep] = visibleTourSteps();
  if (!firstStep) return;
  tourDialog.showModal();
  window.addEventListener("resize", placeTourStep);
  window.addEventListener("scroll", placeTourStep, { passive: true });
  tourPageWatcher.observe(document.body);
  showTourStep(firstStep);
}

// Signed in, the account remembers which tours it has seen; signed out, this browser does.
function tourSeen(name) {
  if (currentUser) return accountTours.has(name);
  try {
    return (JSON.parse(localStorage.getItem(TOURS_SEEN_KEY)) || []).includes(name);
  } catch (error) {
    return false; // private browsing can block storage; the tour then shows once per visit
  }
}

function markTourSeen(name) {
  if (currentUser) {
    accountTours.add(name);
    saveProgress({ tours: [name] });
    return;
  }
  try {
    const seen = JSON.parse(localStorage.getItem(TOURS_SEEN_KEY)) || [];
    localStorage.setItem(TOURS_SEEN_KEY, JSON.stringify([...new Set([...seen, name])]));
  } catch (error) {
    // The tour still shows only once in this visit.
  }
}

// Shows the tour the first time this player (or, signed out, this browser) opens the page.
function showPageTourOnce(name) {
  const key = `${currentUser || ""}:${name}`;
  if (document.getElementById(PAGE_TOURS[name].screen).hidden || tourDialog.open || toursSeenThisVisit.has(key)) return;
  toursSeenThisVisit.add(key);
  if (tourSeen(name)) return;
  markTourSeen(name);
  startPageTour(name);
}

function showTourStep(step) {
  activeTourStep = step;
  const steps = visibleTourSteps();
  const position = steps.indexOf(step);
  document.getElementById("tour-text").textContent = step.text;
  document.getElementById("tour-count").textContent =
    t("Step {number} of {total}", { number: position + 1, total: steps.length });
  document.getElementById("tour-back").hidden = position === 0;
  document.getElementById("tour-next").textContent = position === steps.length - 1 ? t("Finish") : t("Next ▶");
  tourCard.classList.remove("talking");
  void tourCard.offsetWidth; // restarts the robot's little hop
  tourCard.classList.add("talking");
  bringTourTargetIntoView(tourStepTarget(step));
  placeTourStep();
  document.getElementById("tour-next").focus();
}

function moveTour(direction) {
  const steps = visibleTourSteps();
  const next = steps[steps.indexOf(activeTourStep) + direction];
  if (next) showTourStep(next);
  else tourDialog.close();
}

// Scrolls so the part and the robot's card fit on the screen together.
function bringTourTargetIntoView(target) {
  const box = target.getBoundingClientRect();
  const needed = box.height + TOUR_ARROW_GAP + tourCard.offsetHeight;
  const topSpace = Math.max(TOUR_EDGE_MARGIN, (window.innerHeight - needed) / 2);
  window.scrollBy({ top: box.top - topSpace, behavior: "instant" });
}

function placeTourStep() {
  const target = activeTour && tourStepTarget(activeTourStep);
  if (!target) return;
  const box = target.getBoundingClientRect();
  const spotlight = document.getElementById("tour-spotlight");
  spotlight.style.left = `${box.left - 6}px`;
  spotlight.style.top = `${box.top - 6}px`;
  spotlight.style.width = `${box.width + 12}px`;
  spotlight.style.height = `${box.height + 12}px`;

  const cardWidth = tourCard.offsetWidth;
  const cardHeight = tourCard.offsetHeight;
  const left = clampNumber(box.left + box.width / 2 - cardWidth / 2,
    TOUR_EDGE_MARGIN, window.innerWidth - cardWidth - TOUR_EDGE_MARGIN);
  const fitsBelow = box.bottom + TOUR_ARROW_GAP + cardHeight + TOUR_EDGE_MARGIN <= window.innerHeight;
  const fitsAbove = box.top - TOUR_ARROW_GAP - cardHeight - TOUR_EDGE_MARGIN >= 0;
  const cardBelow = fitsBelow || !fitsAbove;
  let top = window.innerHeight - cardHeight - TOUR_EDGE_MARGIN; // a very tall part: the card sits over its lower end
  if (fitsBelow) top = box.bottom + TOUR_ARROW_GAP;
  else if (fitsAbove) top = box.top - TOUR_ARROW_GAP - cardHeight;
  tourCard.style.left = `${left}px`;
  tourCard.style.top = `${top}px`;

  const visibleLeft = Math.max(box.left, TOUR_EDGE_MARGIN) + 16;
  const visibleRight = Math.max(visibleLeft, Math.min(box.right, window.innerWidth - TOUR_EDGE_MARGIN) - 16);
  const tipX = clampNumber(left + cardWidth / 2, visibleLeft, visibleRight);
  const tipY = cardBelow ? Math.min(box.bottom + 10, top - 40) : box.top - 10;
  const startX = clampNumber(tipX + 44, left + 80, left + cardWidth - 40);
  const startY = cardBelow ? top : top + cardHeight;
  const bendX = (startX + tipX) / 2 + 26;
  const bendY = (startY + tipY) / 2;
  document.getElementById("tour-arrow").setAttribute("d", `M ${startX} ${startY} Q ${bendX} ${bendY} ${tipX} ${tipY}`);
}

tourDialog.addEventListener("close", () => {
  activeTour = null;
  activeTourStep = null;
  window.removeEventListener("resize", placeTourStep);
  window.removeEventListener("scroll", placeTourStep);
  tourPageWatcher.disconnect();
  window.scrollTo({ top: 0, behavior: "instant" });
});
document.getElementById("tour-next").addEventListener("click", () => moveTour(1));
document.getElementById("tour-back").addEventListener("click", () => moveTour(-1));
document.getElementById("tour-skip").addEventListener("click", () => tourDialog.close());
for (const button of document.querySelectorAll("[data-tour]")) {
  button.addEventListener("click", () => startPageTour(button.dataset.tour));
}
