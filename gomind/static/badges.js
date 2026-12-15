// Level badges drawn as SVG. 级 levels use jade and blue colors, 段 levels gold and red.
// Each step up adds decoration: rim, inner bevel, laurels, shine, ribbon, stars, gem, crown, glow.
// 段 badges start as decorated as the best 级 badges and keep climbing, so reaching 1段 never looks like a step down.

const KYU_COLORS = [
  // [dark, middle, light] from 9级 (plain) to 1级 (brilliant)
  ["#4a5d6d", "#71889a", "#aebfcc"],
  ["#41707f", "#6699a8", "#a6cdd8"],
  ["#23797d", "#45a9aa", "#98dcd8"],
  ["#167a66", "#2fb08b", "#86ecc9"],
  ["#0e7a5c", "#1cbf8c", "#7cf6c6"],
  ["#0b6f96", "#1aa8dc", "#8ae4ff"],
  ["#0a5fb0", "#2793f0", "#9fd6ff"],
  ["#2f3fc4", "#5683ff", "#bcd2ff"],
  ["#3d22c4", "#7656ff", "#ddd2ff"],
];

const DAN_COLORS = [
  // from 1段 (bronze gold) to 9段 (imperial purple and gold)
  ["#7a5a26", "#ab8644", "#e0c894"],
  ["#8d6618", "#c69a34", "#f1d888"],
  ["#9c700c", "#dcaa24", "#ffe68a"],
  ["#ab5a0b", "#ee9a1e", "#ffd46a"],
  ["#a8371a", "#e5612b", "#ffb07a"],
  ["#9a1430", "#de3450", "#ff9fae"],
  ["#801048", "#cc2f78", "#ffa2d2"],
  ["#5c167e", "#a845d4", "#f2c2ff"],
  ["#36085a", "#7a24b8", "#ffe28a"],
];

const SHIELD = "M60 12 L98 26 L95 68 Q90 90 60 106 Q30 90 25 68 L22 26 Z";
const INNER_SHIELD = "M60 21 L89 32 L87 66 Q83 84 60 97 Q37 84 33 66 L31 32 Z";
let badgeCount = 0;

function rankParts(level) {
  const isDan = level.endsWith("d");
  const number = Number(level.slice(0, -1));
  const tier = isDan ? number - 1 : 9 - number; // 0 (plain) … 8 (most beautiful)
  return { isDan, number, tier, colors: (isDan ? DAN_COLORS : KYU_COLORS)[tier] };
}

function laurels(leaves, color, edge) {
  // Leaves curving up each side of the shield, from the bottom tip toward the top.
  let paths = "";
  for (const side of [-1, 1]) {
    for (let i = 0; i < leaves; i++) {
      const fraction = leaves === 1 ? 0.5 : i / (leaves - 1);
      const angle = (100 + fraction * 140) * (Math.PI / 180); // from below the shield to its upper side
      const x = 60 + side * Math.sin(angle) * 54;
      const y = 62 - Math.cos(angle) * 44;
      const rotate = side * (180 - fraction * 140);
      const size = 7 + fraction * 3;
      paths += `<ellipse cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" rx="${(size * 0.5).toFixed(1)}" ry="${size.toFixed(1)}" fill="${color}" stroke="${edge}" stroke-width="0.8" transform="rotate(${rotate.toFixed(1)} ${x.toFixed(1)} ${y.toFixed(1)})"/>`;
    }
  }
  return paths;
}

function star(cx, cy, size, color) {
  const points = [];
  for (let i = 0; i < 10; i++) {
    const radius = i % 2 === 0 ? size : size * 0.45;
    const angle = (Math.PI / 5) * i - Math.PI / 2;
    points.push(`${(cx + radius * Math.cos(angle)).toFixed(1)},${(cy + radius * Math.sin(angle)).toFixed(1)}`);
  }
  return `<polygon points="${points.join(" ")}" fill="${color}" stroke="#fff8" stroke-width="0.6"/>`;
}

// Returns an SVG string for a level like "5k" or "3d". `size` is the width in pixels.
function rankBadge(level, size = 64) {
  const { isDan, number, tier, colors } = rankParts(level);
  const [dark, middle, light] = colors;
  const trim = isDan ? "#ffd76a" : "#eaf4ff";
  const deco = isDan ? tier + 4 : tier; // how much decoration: 0 at 9级 … 12 at 9段
  const id = `badge${++badgeCount}`;
  const unit = LANGUAGE === "zh" ? (isDan ? "段" : "级") : (isDan ? "DAN" : "KYU");
  let svg = `<svg class="rank-badge" viewBox="-8 -22 136 140" width="${size}" height="${size}" role="img" aria-label="${levelName(level)}">`;
  svg += `<defs>
    <linearGradient id="${id}fill" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="${light}"/><stop offset="0.55" stop-color="${middle}"/><stop offset="1" stop-color="${dark}"/>
    </linearGradient>
    <linearGradient id="${id}inner" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="${middle}"/><stop offset="1" stop-color="${dark}"/>
    </linearGradient>
    <radialGradient id="${id}glow"><stop offset="0" stop-color="${light}" stop-opacity="0.9"/><stop offset="1" stop-color="${light}" stop-opacity="0"/></radialGradient>
    <clipPath id="${id}clip"><path d="${SHIELD}"/></clipPath>
  </defs>`;

  const glow = isDan ? tier >= 5 : tier >= 7;
  const pulse = isDan ? tier >= 7 : tier === 8;
  const shimmer = isDan ? tier >= 6 : tier === 8;
  if (glow) {
    svg += `<circle cx="60" cy="60" r="64" fill="url(#${id}glow)">`;
    if (pulse) svg += `<animate attributeName="opacity" values="0.55;1;0.55" dur="2.4s" repeatCount="indefinite"/>`;
    svg += `</circle>`;
  }
  if (deco >= 2) svg += laurels(Math.min(deco, 9), deco >= 6 ? trim : light, dark);

  // The shield, with a thicker rim and an outer trim as decoration grows.
  if (deco >= 6) svg += `<path d="${SHIELD}" fill="none" stroke="${trim}" stroke-width="${deco >= 10 ? 11 : 9}" stroke-linejoin="round"/>`;
  svg += `<path d="${SHIELD}" fill="url(#${id}fill)" stroke="${deco >= 3 ? light : dark}" stroke-width="${deco >= 3 ? 4 : 2.5}" stroke-linejoin="round"/>`;
  if (deco >= 3) svg += `<path d="${INNER_SHIELD}" fill="url(#${id}inner)" stroke="${dark}" stroke-width="1.5" stroke-linejoin="round"/>`;
  if (deco >= 4) svg += `<path d="M31 32 L60 21 L89 32 L88 46 Q60 38 32 50 Z" fill="#ffffff" opacity="0.22"/>`;
  if (shimmer) {
    svg += `<g clip-path="url(#${id}clip)"><rect x="-60" y="0" width="30" height="120" fill="#ffffff" opacity="0.35" transform="skewX(-20)">
      <animate attributeName="x" values="-60;160" dur="3s" repeatCount="indefinite"/></rect></g>`;
  }

  // Crown sitting on the shield from 7段, taller at 9段.
  if (isDan && tier >= 6) {
    const peak = tier === 8 ? 8 : 4;
    svg += `<path d="M36 16 L43 ${2 - peak} L51 8 L60 ${-2 - peak} L69 8 L77 ${2 - peak} L84 16 Z" fill="${trim}" stroke="${dark}" stroke-width="1.2" stroke-linejoin="round"/>`;
    for (const [x, y] of [[43, 2 - peak], [60, -2 - peak], [77, 2 - peak]]) svg += `<circle cx="${x}" cy="${y}" r="2.6" fill="#ff3d6e"/>`;
  }
  // Gem at the top of the shield: blue from 3级, red on every 段 badge.
  if (isDan || tier >= 6) {
    const gem = isDan && tier >= 4 ? 11 : 8;
    svg += `<path d="M60 ${13 - gem} L${60 + gem} 13 L60 ${13 + gem} L${60 - gem} 13 Z" fill="${isDan ? "#ff3d6e" : "#7ff0ff"}" stroke="${trim}" stroke-width="1.5"/>`;
  }
  // The level number.
  svg += `<text x="60" y="${deco >= 4 ? 66 : 72}" text-anchor="middle" font-size="${deco >= 4 ? 34 : 38}" font-weight="900"
    font-family="system-ui, sans-serif" fill="#ffffff" stroke="${dark}" stroke-width="2.5" paint-order="stroke">${number}</text>`;

  // Ribbon with the unit once decorated; plain small text otherwise.
  if (deco >= 4) {
    svg += `<path d="M24 76 L96 76 L103 84 L96 92 L24 92 L17 84 Z" fill="${dark}" stroke="${trim}" stroke-width="1.5"/>`;
    svg += `<text x="60" y="89" text-anchor="middle" font-size="13" font-weight="800" font-family="system-ui, sans-serif" fill="${trim}">${unit}</text>`;
  } else {
    svg += `<text x="60" y="92" text-anchor="middle" font-size="14" font-weight="800" font-family="system-ui, sans-serif" fill="#ffffff" stroke="${dark}" stroke-width="2" paint-order="stroke">${unit}</text>`;
  }

  // Stars under the shield: up to 3 for 级 (3级–1级), up to 5 for 段.
  const stars = isDan ? Math.ceil((tier + 1) / 2) : Math.max(0, tier - 5);
  const starPositions = [[60, 113], [47, 110], [73, 110], [35, 104], [85, 104]];
  for (let i = 0; i < stars; i++) svg += star(...starPositions[i], 6, trim);

  return `${svg}</svg>`;
}
