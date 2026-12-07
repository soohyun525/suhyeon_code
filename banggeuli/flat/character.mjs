// 뱅글이 2D — the fluffy 3D character reduced to flat shapes.
// What carries over: a round lobed body (the curls), a smooth face patch, two bead eyes,
// a short smile, stubby mitten arms and feet. Nothing else.
//
//   svg(pose, level, size, { hat })
//                      pose: default | coffee | phone | laptop | celebrate | coin | sleepy | detective | inspect
//                      level: 'full' (illustration) | 'simple' (no curl marks, for 48–96px)
//                      hat: true puts the detective cap on any pose
//   mark(mini, size, { hat })   head-only mark for icons; mini drops the face patch (16–24px)

export const C = {
  fur: '#FFD65A', furDeep: '#F6BE2C', furLight: '#FFE894',
  face: '#FFCB3A', limb: '#FFC935', limbShade: '#F0B323',
  ink: '#22160A', white: '#FFFFFF',
  cream: '#F5E6CC', coffee: '#6B4226', steel: '#D8DCE2', steelDeep: '#B4BAC4',
  gold: '#FFB800', goldDeep: '#E89A00', goldLight: '#FFE27A',
  sky: '#9BC8F5', pink: '#F7B59C', lavender: '#C9B6E4', mint: '#BFE3C8',
  tweed: '#C48A4E', tweedDeep: '#9C6630', tweedLight: '#DBA96F', glass: '#D6EBFB',
};

const f = (n) => +n.toFixed(1);

function rng(seed) {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// Round body whose edge is a ring of soft, slightly uneven lobes.
export function lobes(cx, cy, rx, ry, n = 15, bulge = 0.78, seed = 5) {
  const r = rng(seed);
  const w = Array.from({ length: n }, () => 1 + (r() - 0.5) * 0.45);
  const sum = w.reduce((a, b) => a + b, 0);
  let a = -Math.PI / 2 - (w[0] / sum) * Math.PI;
  const pts = [];
  for (let i = 0; i < n; i++) {
    pts.push([cx + rx * Math.cos(a), cy + ry * Math.sin(a)]);
    a += (w[i] / sum) * 2 * Math.PI;
  }
  let d = `M${f(pts[0][0])} ${f(pts[0][1])}`;
  for (let i = 1; i <= n; i++) {
    const [x0, y0] = pts[i - 1], [x1, y1] = pts[i % n];
    const rad = Math.hypot(x1 - x0, y1 - y0) * bulge;
    d += `A${f(rad)} ${f(rad)} 0 0 1 ${f(x1)} ${f(y1)}`;
  }
  return d + 'Z';
}

const ell = (x, y, rx, ry, rot, fill) =>
  `<ellipse cx="${x}" cy="${y}" rx="${rx}" ry="${ry}" fill="${fill}"${rot ? ` transform="rotate(${rot} ${x} ${y})"` : ''}/>`;

// A limb is one rounded mitten: a soft shade underneath, the limb on top. No fingers.
const limb = ([x, y, rx, ry, rot = 0]) =>
  ell(x + 2, y + 5, rx, ry, rot, C.limbShade) + ell(x, y, rx, ry, rot, C.limb);

function curl(x, y, r, rot, color) {
  const a0 = (rot * Math.PI) / 180, a1 = a0 + 4.3;
  const p = (a, k = 1) => `${f(x + r * k * Math.cos(a))} ${f(y + r * k * Math.sin(a))}`;
  return `<path d="M${p(a0)}A${r} ${r} 0 1 1 ${p(a1)}" fill="none" stroke="${color}" stroke-width="5" stroke-linecap="round"/>`;
}

const CURLS = [[-112, -86, 13, 20, 1], [-44, -126, 11, 200, 0], [52, -124, 13, 80, 1], [116, -72, 11, 250, 0],
  [-132, 12, 11, 140, 0], [134, 22, 13, 320, 1], [-84, 96, 12, 60, 1], [-6, 124, 11, 170, 0], [86, 100, 12, 280, 0]];

const eye = (x, y, k = 1) => ell(x, y, f(10.5 * k), f(14.5 * k), 0, C.ink) +
  `<circle cx="${f(x - 3.2 * k)}" cy="${f(y - 6 * k)}" r="${f(3.6 * k)}" fill="${C.white}"/>`;

function face(cx, cy, mood, big) {
  const ex = 46, ey = -4;
  let eyes;
  if (mood === 'sleepy') {
    eyes = [-1, 1].map((s) => `<path d="M${cx + s * ex - 13} ${cy + ey + 2}q13 7 26 0" fill="none" stroke="${C.ink}" stroke-width="5.5" stroke-linecap="round"/>`).join('');
  } else {
    eyes = [-1, 1].map((s) => (big === s ? '' : eye(cx + s * ex, cy + ey))).join('');   // the magnified eye is drawn over the lens
  }
  const w = mood === 'happy' ? 20 : 15, dip = mood === 'happy' ? 15 : mood === 'sleepy' ? 7 : 10;
  const mouth = `<path d="M${cx - w} ${cy + 17}q${w} ${dip} ${w * 2} 0" fill="none" stroke="${C.ink}" stroke-width="5.5" stroke-linecap="round"/>`;
  return ell(cx, cy, 98, 66, 0, C.face) + eyes + mouth;
}

// ---- props
const mug = (x, y) => `<g transform="translate(${x} ${y})">
  <path d="M30 -12a22 22 0 1 1 0 34" fill="none" stroke="${C.cream}" stroke-width="11" stroke-linecap="round"/>
  <rect x="-34" y="-32" width="68" height="66" rx="15" fill="${C.cream}"/>
  <ellipse cx="0" cy="-24" rx="25" ry="6.5" fill="${C.coffee}"/>
  <path d="M-4 -46c-12 -10 10 -16 0 -28" fill="none" stroke="${C.cream}" stroke-width="5" stroke-linecap="round"/></g>`;

const phone = (x, y, rot) => `<g transform="translate(${x} ${y}) rotate(${rot})">
  <rect x="-40" y="-76" width="80" height="152" rx="17" fill="${C.ink}"/>
  <rect x="-34" y="-70" width="68" height="140" rx="12" fill="url(#screen)"/>
  <rect x="-11" y="-63" width="22" height="7.5" rx="3.75" fill="${C.ink}"/></g>`;

const laptop = (x, y) => `<g transform="translate(${x} ${y}) rotate(-5)">
  <rect x="42" y="50" width="150" height="18" rx="9" fill="${C.steelDeep}"/>
  <rect x="-104" y="-70" width="204" height="138" rx="16" fill="${C.steel}"/>
  <circle cx="-2" cy="-2" r="11" fill="${C.steelDeep}"/></g>`;

// Detective cap (deerstalker): crown, ear flaps tied up with a bow, front peak.
export const hat = (x, y, k = 1, rot = -7) => `<g transform="translate(${x} ${y}) rotate(${rot}) scale(${k})">
  <path d="M-92 6a92 80 0 0 1 184 0z" fill="${C.tweed}"/>
  <path d="M-92 6a92 80 0 0 1 60 -75c-14 26 -20 50 -20 75zM92 6a92 80 0 0 0 -60 -75c14 26 20 50 20 75z" fill="${C.tweedLight}"/>
  <path d="M0 -74c-26 -22 -40 2 -8 8zM0 -74c26 -22 40 2 8 8z" fill="${C.tweedDeep}"/><circle cx="0" cy="-70" r="8" fill="${C.tweedDeep}"/>
  <path d="M-112 8q112 -34 224 0q-112 34 -224 0z" fill="${C.tweedDeep}"/></g>`;

// Magnifying glass: (x, y) is the lens centre, the handle leaves at `angle` degrees.
const glass = (x, y, r, angle = 50) => {
  const a = (angle * Math.PI) / 180, c = Math.cos(a), s = Math.sin(a);
  return `<line x1="${f(x + c * (r + 6))}" y1="${f(y + s * (r + 6))}" x2="${f(x + c * (r + 58))}" y2="${f(y + s * (r + 58))}" stroke="${C.tweedDeep}" stroke-width="17" stroke-linecap="round"/>
  <circle cx="${x}" cy="${y}" r="${r}" fill="${C.glass}" fill-opacity=".5" stroke="${C.ink}" stroke-width="11"/>
  <path d="M${f(x - r * 0.55)} ${f(y - r * 0.2)}a${f(r * 0.6)} ${f(r * 0.6)} 0 0 1 ${f(r * 0.4)} ${f(-r * 0.42)}" fill="none" stroke="${C.white}" stroke-width="5" stroke-linecap="round" opacity=".9"/>`;
};

const star = (x, y, r, fill, rot = 0) => {
  let d = '';
  for (let i = 0; i < 10; i++) {
    const a = ((rot - 90 + i * 36) * Math.PI) / 180, k = i % 2 ? r * 0.48 : r;
    d += `${i ? 'L' : 'M'}${f(x + k * Math.cos(a))} ${f(y + k * Math.sin(a))}`;
  }
  return `<path d="${d}Z" fill="${fill}" stroke="${fill}" stroke-width="${f(r * 0.28)}" stroke-linejoin="round"/>`;
};

const coin = (x, y) => `<circle cx="${x}" cy="${y}" r="56" fill="${C.goldDeep}"/><circle cx="${x}" cy="${y - 3}" r="52" fill="${C.gold}"/>
  <circle cx="${x}" cy="${y - 3}" r="39" fill="none" stroke="${C.goldDeep}" stroke-width="4"/>${star(x, y - 3, 22, C.goldLight)}`;

const bit = (x, y, rot, fill) => `<rect x="${x - 10}" y="${y - 8}" width="20" height="16" rx="4" fill="${fill}" transform="rotate(${rot} ${x} ${y})"/>`;
const confetti = () => bit(52, 150, 20, C.lavender) + bit(96, 62, -15, C.mint) + bit(30, 262, -30, C.pink) + bit(60, 372, 25, C.mint) +
  bit(426, 60, 30, C.pink) + bit(470, 166, -20, C.mint) + bit(484, 286, 15, C.cream) + bit(452, 384, -25, C.lavender) +
  star(160, 34, 13, C.gold, 10) + star(372, 30, 17, C.gold, -12) + star(36, 330, 11, C.gold) + star(480, 228, 13, C.gold, 20);

// ---- poses: [x, y, rx, ry, rotation] per limb
const POSES = {
  default:   { armL: [112, 318, 36, 48, 18], armR: [400, 318, 36, 48, -18] },
  coffee:    { armL: [100, 214, 36, 52, -30], armR: [394, 322, 40, 36, -8], prop: 'mug' },
  phone:     { armL: [152, 352, 36, 38, 10], armR: [338, 318, 84, 35, -8], prop: 'phone', look: [-5, 3] },
  laptop:    { armR: [366, 372, 52, 32, 8], prop: 'laptop', sit: true, look: [-4, 3] },
  celebrate: { armL: [104, 190, 36, 54, -36], armR: [408, 190, 36, 54, 36], prop: 'confetti', mood: 'happy', lift: -8 },
  coin:      { armL: [176, 372, 46, 36, -12], armR: [336, 372, 46, 36, 12], prop: 'coin' },
  sleepy:    { armL: [190, 372, 44, 31, -10], armR: [322, 372, 44, 31, 10], mood: 'sleepy', sit: true, tilt: 4, squash: 0.96 },
  detective: { armL: [112, 318, 36, 48, 18], armR: [398, 330, 40, 36, -10], prop: 'glass', hat: true },
  inspect:   { armL: [112, 318, 36, 48, 18], armR: [378, 318, 40, 36, -10], prop: 'lens', big: 1, tilt: -3 },
};
export const poses = Object.keys(POSES);

export function svg(pose = 'default', level = 'full', size = 512, opt = {}) {
  const p = POSES[pose], cx = 256, cy = 266 + (p.lift || 0), [lx, ly] = p.look || [0, 0];
  const feet = p.sit ? [[190, 440, 52, 34], [326, 442, 52, 34]] : [[196, 432, 46, 27], [316, 432, 46, 27]];
  const body = `<path d="${lobes(cx, cy, 166, 164)}" fill="${C.fur}" stroke="${C.fur}" stroke-width="7" stroke-linejoin="round"/>`;
  const curls = level === 'full' ? CURLS.map(([x, y, r, rot, light]) => curl(cx + x, cy + y, r, rot, light ? C.furLight : C.furDeep)).join('') : '';
  const head = face(cx + lx, cy - 36 + ly, p.mood, p.big);
  const L = p.armL ? limb(p.armL) : '', R = p.armR ? limb(p.armR) : '';
  let front = L + R;
  if (p.prop === 'mug') front = L + mug(330, 316) + R;
  if (p.prop === 'phone') front = phone(196, 304, -13) + L + R;
  if (p.prop === 'coin') front = coin(256, 366) + L + R;
  if (p.prop === 'laptop') front = limb(feet[1]) + laptop(196, 366) + R;
  if (p.prop === 'glass') front = L + glass(420, 222, 42, 100) + R;
  if (p.prop === 'lens') front = L + glass(cx + 46, cy - 40, 46, 52) + eye(cx + 46, cy - 40, 1.8) + R;
  if (p.hat || opt.hat) front += hat(cx, cy - 150);
  if (p.sit && p.prop !== 'laptop') front = feet.map(limb).join('') + front;
  const back = p.sit ? '' : feet.map(limb).join('');
  const t = [p.tilt ? `rotate(${p.tilt} 256 430)` : '', p.squash ? `translate(0 ${f(430 * (1 - p.squash))}) scale(1 ${p.squash})` : ''].join(' ').trim();
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="${size}" height="${size}">
<defs><linearGradient id="screen" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#F4A8C4"/><stop offset="1" stop-color="#7C9CF5"/></linearGradient></defs>
${p.prop === 'confetti' ? confetti() : ''}<g${t ? ` transform="${t}"` : ''}>${back}${body}${curls}${head}${front}</g>
</svg>`;
}

export function mark(mini = false, size = 512, opt = {}) {
  const eye = mini ? [62, 34, 46] : [46, 21, 29], cy = mini ? 250 : 262;
  const eyes = [-1, 1].map((s) => ell(256 + s * eye[0], cy - 8, eye[1], eye[2], 0, C.ink) +
    (mini ? '' : `<circle cx="${256 + s * eye[0] - 6}" cy="${cy - 20}" r="7" fill="${C.white}"/>`)).join('');
  const w = mini ? 40 : 30, sw = mini ? 22 : 11;
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="${size}" height="${size}">
<g${opt.hat ? ' transform="translate(31 82) scale(.88)"' : ''}><path d="${lobes(256, 256, 214, 212, mini ? 10 : 13, mini ? 0.7 : 0.76, 3)}" fill="${C.fur}" stroke="${C.fur}" stroke-width="12" stroke-linejoin="round"/>
${mini ? '' : ell(256, 262, 168, 116, 0, C.face)}${eyes}
<path d="M${256 - w} ${cy + (mini ? 70 : 36)}q${w} ${mini ? 30 : 20} ${w * 2} 0" fill="none" stroke="${C.ink}" stroke-width="${sw}" stroke-linecap="round"/>
${opt.hat ? hat(256, 70, 1.5) : ''}</g>
</svg>`;
}
