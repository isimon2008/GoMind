// The pet, drawn as SVG: a round dumpling (团子) whose face shows how it feels.
// States: "happy", "normal", "sad" (hungry or bored), "eat" (chewing), "sleep".

function petEyes(state) {
  if (state === "sleep") {
    return `<path d="M62 92 Q72 98 82 92" stroke="#3b2a20" stroke-width="4" fill="none" stroke-linecap="round"/>
            <path d="M118 92 Q128 98 138 92" stroke="#3b2a20" stroke-width="4" fill="none" stroke-linecap="round"/>`;
  }
  if (state === "happy" || state === "eat") {
    return `<path d="M62 94 Q72 82 82 94" stroke="#3b2a20" stroke-width="5" fill="none" stroke-linecap="round"/>
            <path d="M118 94 Q128 82 138 94" stroke="#3b2a20" stroke-width="5" fill="none" stroke-linecap="round"/>`;
  }
  const droop = state === "sad"
    ? `<path d="M60 84 L82 77" stroke="#3b2a20" stroke-width="3" stroke-linecap="round"/>
       <path d="M140 84 L118 77" stroke="#3b2a20" stroke-width="3" stroke-linecap="round"/>`
    : "";
  // Open eyes blink every few seconds (the eye height shrinks for a moment).
  const blink = `<animate attributeName="ry" values="9;9;1;9" keyTimes="0;0.92;0.96;1" dur="4s" repeatCount="indefinite"/>`;
  const sparkle = `<animate attributeName="opacity" values="1;1;0;1" keyTimes="0;0.92;0.96;1" dur="4s" repeatCount="indefinite"/>`;
  return `${droop}
    <ellipse cx="72" cy="94" rx="7" ry="9" fill="#3b2a20">${blink}</ellipse>
    <ellipse cx="128" cy="94" rx="7" ry="9" fill="#3b2a20">${blink}</ellipse>
    <circle cx="74" cy="90" r="2.5" fill="#fff">${sparkle}</circle>
    <circle cx="130" cy="90" r="2.5" fill="#fff">${sparkle}</circle>`;
}

function petMouth(state) {
  switch (state) {
    case "happy":
      return `<path d="M88 112 Q100 128 112 112 Z" fill="#c2453f" stroke="#3b2a20" stroke-width="3" stroke-linejoin="round"/>`;
    case "sad":
      return `<path d="M90 120 Q100 110 110 120" stroke="#3b2a20" stroke-width="4" fill="none" stroke-linecap="round"/>`;
    case "eat":
      return `<ellipse cx="100" cy="116" rx="9" ry="7" fill="#c2453f" stroke="#3b2a20" stroke-width="3">
        <animate attributeName="ry" values="7;2;7" dur="0.35s" repeatCount="indefinite"/></ellipse>`;
    case "sleep":
      return `<ellipse cx="100" cy="116" rx="5" ry="4" fill="#c2453f" stroke="#3b2a20" stroke-width="2.5">
        <animate attributeName="ry" values="4;6;4" dur="2.4s" repeatCount="indefinite"/></ellipse>`;
    default:
      return `<path d="M90 112 Q100 120 110 112" stroke="#3b2a20" stroke-width="4" fill="none" stroke-linecap="round"/>`;
  }
}

function petSvg(state = "normal", size = 200) {
  const blush = state === "sad" ? 0.25 : 0.6;
  const bounce = state === "happy" ? "1.2s" : "2.6s";
  const snore = state === "sleep"
    ? `<text x="150" y="40" font-size="22" font-weight="bold" fill="#7a6e66" font-family="system-ui">z
         <animate attributeName="y" values="50;20" dur="2.4s" repeatCount="indefinite"/>
         <animate attributeName="opacity" values="0;1;0" dur="2.4s" repeatCount="indefinite"/></text>
       <text x="166" y="30" font-size="16" font-weight="bold" fill="#7a6e66" font-family="system-ui">z
         <animate attributeName="y" values="40;8" dur="2.4s" begin="0.8s" repeatCount="indefinite"/>
         <animate attributeName="opacity" values="0;1;0" dur="2.4s" begin="0.8s" repeatCount="indefinite"/></text>`
    : "";
  const tear = state === "sad" ? `<path d="M144 100 Q148 110 144 114 Q140 110 144 100 Z" fill="#7cc4f0"/>` : "";
  return `<svg class="pet-svg" viewBox="0 0 200 200" width="${size}" height="${size}" aria-hidden="true">
    <ellipse cx="100" cy="182" rx="62" ry="9" fill="#000" opacity="0.08"/>
    <g>
      <animateTransform attributeName="transform" type="translate" values="0 0;0 -5;0 0" dur="${bounce}" repeatCount="indefinite"/>
      <ellipse cx="52" cy="56" rx="18" ry="16" fill="#fff3df" stroke="#d9b98f" stroke-width="3"/>
      <ellipse cx="148" cy="56" rx="18" ry="16" fill="#fff3df" stroke="#d9b98f" stroke-width="3"/>
      <ellipse cx="52" cy="58" rx="8" ry="7" fill="#f6b8c0"/>
      <ellipse cx="148" cy="58" rx="8" ry="7" fill="#f6b8c0"/>
      <path d="M100 38 C160 38 186 90 182 128 C178 162 146 176 100 176 C54 176 22 162 18 128 C14 90 40 38 100 38 Z"
        fill="#fff6e8" stroke="#d9b98f" stroke-width="3"/>
      <ellipse cx="78" cy="62" rx="22" ry="10" fill="#fff" opacity="0.7"/>
      ${petEyes(state)}
      <ellipse cx="56" cy="114" rx="13" ry="8" fill="#f59aa6" opacity="${blush}"/>
      <ellipse cx="144" cy="114" rx="13" ry="8" fill="#f59aa6" opacity="${blush}"/>
      ${petMouth(state)}
      ${tear}
    </g>
    ${snore}
  </svg>`;
}
