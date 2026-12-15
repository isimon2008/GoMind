// The question robot: a robot button in the corner opens a small chat about Go.
// It is hidden while two people play each other, so nobody can ask it for help mid-game.

const HUMAN_GAME_SCREENS = ["friends-home-screen", "match-screen"];
const helperButton = document.getElementById("helper-button");
const helperPanel = document.getElementById("helper-panel");
const helperMessages = document.getElementById("helper-messages");
const helperForm = document.getElementById("helper-form");
const helperInput = document.getElementById("helper-input");
const helperSend = document.getElementById("helper-send");
const helperConversation = []; // {role, content} turns sent to the server, so follow-up questions make sense

helperInput.placeholder = t("Type your question about Go…");
helperSend.setAttribute("aria-label", t("Ask"));
helperButton.title = t("Ask a question");

function openHelper(open) {
  helperPanel.hidden = !open;
  helperButton.hidden = open;
  helperButton.setAttribute("aria-expanded", String(open));
  if (open) helperInput.focus();
}

// Each message is a row; the robot's rows start with its stone face, the player's are black stones on the right.
function addHelperMessage(role, text) {
  const row = document.createElement("div");
  row.className = `helper-row ${role}`;
  if (role !== "user") {
    const avatar = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    avatar.classList.add("helper-avatar");
    avatar.setAttribute("aria-hidden", "true");
    const use = document.createElementNS("http://www.w3.org/2000/svg", "use");
    use.setAttribute("href", "#robot-stone");
    avatar.append(use);
    row.append(avatar);
  }
  const message = document.createElement("p");
  message.className = `helper-message ${role}`;
  message.textContent = text;
  row.append(message);
  helperMessages.append(row);
  helperMessages.scrollTop = helperMessages.scrollHeight;
  return message;
}

function addTypingDots() {
  const message = addHelperMessage("assistant", "");
  message.classList.add("typing");
  message.setAttribute("aria-label", t("Thinking…"));
  for (let dot = 0; dot < 3; dot++) message.append(document.createElement("span"));
  return message;
}

function updateHelperVisibility() {
  const inHumanGame = HUMAN_GAME_SCREENS.some((id) => !document.getElementById(id).hidden);
  document.body.classList.toggle("no-helper", inHumanGame);
  if (inHumanGame && !helperPanel.hidden) openHelper(false);
}

async function askHelper(question) {
  question = question.trim();
  if (!question || helperSend.disabled) return;
  document.getElementById("helper-suggestions").hidden = true;
  addHelperMessage("user", question);
  helperInput.value = "";
  helperSend.disabled = true;
  const thinking = addTypingDots();
  const conversation = [...helperConversation, { role: "user", content: question }];
  try {
    const response = await fetch("/api/helper", {
      method: "POST",
      headers: { "Content-Type": "application/json", ...languageHeader() },
      body: JSON.stringify({ conversation }),
    });
    const result = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(result.detail || t("Something went wrong. Please try again."));
    thinking.className = "helper-message assistant";
    thinking.removeAttribute("aria-label");
    thinking.textContent = result.answer;
    helperConversation.push({ role: "user", content: question }, { role: "assistant", content: result.answer });
  } catch (error) {
    thinking.className = "helper-message error";
    thinking.removeAttribute("aria-label");
    thinking.textContent = typeof error.message === "string" && error.message !== "Failed to fetch"
      ? error.message
      : t("Something went wrong. Please try again.");
    helperInput.value = question; // let them send it again without retyping
  } finally {
    helperSend.disabled = false;
    helperInput.focus();
    helperMessages.scrollTop = helperMessages.scrollHeight;
  }
}

helperButton.addEventListener("click", () => openHelper(true));
document.getElementById("helper-close").addEventListener("click", () => openHelper(false));
helperForm.addEventListener("submit", (event) => {
  event.preventDefault();
  askHelper(helperInput.value);
});
for (const chip of document.querySelectorAll(".helper-chip")) {
  chip.addEventListener("click", () => askHelper(chip.textContent));
}
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && !helperPanel.hidden) openHelper(false);
});
// Watch only the pages themselves: the robot's own panel changes "hidden" too, and watching it would loop forever.
const screenObserver = new MutationObserver(updateHelperVisibility);
for (const screen of document.querySelectorAll("main > section")) {
  screenObserver.observe(screen, { attributes: true, attributeFilter: ["hidden"] });
}
updateHelperVisibility();
