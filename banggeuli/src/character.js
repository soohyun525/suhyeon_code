// 뱅글이 (Banggeuli) — parametric vector character.
// One function draws every pose; animations are pure functions of t in [0,1).
// Works in the browser (window.Banggeuli) and in Node (module.exports).
(function (root) {
  const C = {
    body: '#6E7DFF',
    shade: '#5463EE',
    light: '#98A4FF',
    ink: '#12173D',
    blush: '#FF9DB5',
    lime: '#C9F24B',
    white: '#FFFFFF',
  };

  const TAU = Math.PI * 2;
  const f = (n) => Math.round(n * 100) / 100;
  const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
  const lerp = (a, b, t) => a + (b - a) * t;
  // progress of t through [a,b], clamped
  const seg = (t, a, b) => clamp((t - a) / (b - a));
  const easeOut = (x) => 1 - Math.pow(1 - x, 3);
  const easeInOut = (x) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);
  const backOut = (x) => 1 + 2.7 * Math.pow(x - 1, 3) + 1.7 * Math.pow(x - 1, 2);
  // 0 → 1 → 0 bump across [a,b]
  const bump = (t, a, b) => Math.sin(Math.PI * seg(t, a, b));

  const DEFAULTS = {
    y: 0, sx: 1, sy: 1, tilt: 0,          // body transform (pivot = feet)
    eyes: 'open', eyeL: null, eyeR: null, // open | happy | soft | wide
    blink: 0, lx: 0, ly: 0,               // blink 0..1, gaze offset
    mouth: 'smile',                       // smile | open | o | flat | wavy | tongue
    blush: 0.75,
    curlSway: 0, curlTurns: 1.2, curlSpin: 1, curlLift: 0,
    armL: null, armR: null,               // angle in degrees (0 = sideways, 90 = up), null = tucked
    shadow: 1,
    fx: [],                               // overlay effects
    size: 512,
  };

  function curlPath(p) {
    // stalk from the crown, winding into a spiral — the "뱅글" curl
    const bx = 256, by = 204;
    const cx = 266, cy = 140 - p.curlLift;
    const R = 33, rEnd = 16;
    const pts = [];
    const n = 44;
    for (let i = 0; i <= n; i++) {
      const s = i / n;
      const th = Math.PI / 2 + 0.35 - s * TAU * p.curlTurns;
      const r = lerp(R, rEnd, s);
      pts.push([cx + Math.cos(th) * r * p.curlSpin, cy + Math.sin(th) * r]);
    }
    let d = `M${bx},${by} Q${bx - 2},${f(lerp(by, pts[0][1], 0.55))} ${f(pts[0][0])},${f(pts[0][1])}`;
    for (let i = 1; i < pts.length; i++) d += ` L${f(pts[i][0])},${f(pts[i][1])}`;
    return `<g transform="rotate(${f(p.curlSway)} ${bx} ${by})"><path d="${d}" fill="none" stroke="${C.body}" stroke-width="15" stroke-linecap="round" stroke-linejoin="round"/></g>`;
  }

  function eye(kind, x, y, blink) {
    const g = (inner) => `<g transform="translate(${f(x)} ${f(y)})">${inner}</g>`;
    if (kind === 'happy') return g(`<path d="M-15,5 Q0,-15 15,5" fill="none" stroke="${C.ink}" stroke-width="7.5" stroke-linecap="round"/>`);
    if (kind === 'soft') return g(`<path d="M-14,-3 Q0,10 14,-3" fill="none" stroke="${C.ink}" stroke-width="7.5" stroke-linecap="round"/>`);
    const wide = kind === 'wide';
    const rx = wide ? 15 : 13, ry = (wide ? 20 : 17) * (1 - 0.9 * blink);
    let s = `<ellipse rx="${rx}" ry="${f(ry)}" fill="${C.ink}"/>`;
    if (blink < 0.4) {
      s += `<circle cx="-4.5" cy="-6.5" r="${wide ? 5.5 : 4.8}" fill="${C.white}"/>`;
      if (wide) s += `<circle cx="5" cy="6" r="2.4" fill="${C.white}" opacity=".85"/>`;
    }
    return g(s);
  }

  function mouth(kind, x, y) {
    const g = (inner) => `<g transform="translate(${f(x)} ${f(y)})">${inner}</g>`;
    const stroke = `fill="none" stroke="${C.ink}" stroke-width="6.5" stroke-linecap="round" stroke-linejoin="round"`;
    switch (kind) {
      case 'open': return g(`<path d="M-15,-2 Q0,26 15,-2 Z" fill="${C.ink}" stroke="${C.ink}" stroke-width="5" stroke-linejoin="round"/><ellipse cx="0" cy="9" rx="6.5" ry="4" fill="${C.blush}"/>`);
      case 'o': return g(`<ellipse rx="6.5" ry="8" fill="${C.ink}"/>`);
      case 'flat': return g(`<path d="M-8,2 L8,2" ${stroke}/>`);
      case 'wavy': return g(`<path d="M-13,3 Q-6.5,-5 0,2 T13,1" ${stroke}/>`);
      case 'tongue': return g(`<path d="M-12,0 Q0,12 12,0" ${stroke}/><path d="M-1,6 Q-1,17 6,16 Q12,14 9,4 Z" fill="${C.blush}"/>`);
      default: return g(`<path d="M-12,0 Q0,13 12,0" ${stroke}/>`);
    }
  }

  function arm(side, deg) {
    if (deg == null) return '';
    const dir = side === 'R' ? 1 : -1;
    const sx = 256 + dir * 136, sy = 338;
    const a = (deg * Math.PI) / 180;
    const ex = sx + dir * Math.cos(a) * 40, ey = sy - Math.sin(a) * 40;
    return `<path d="M${sx - dir * 14},${sy} L${f(ex)},${f(ey)}" stroke="${C.shade}" stroke-width="27" stroke-linecap="round"/>`;
  }

  const star = (x, y, r, o = 1, fill = C.lime) =>
    `<path transform="translate(${f(x)} ${f(y)}) scale(${f(r)})" opacity="${f(o)}" fill="${fill}" d="M0,-1 C.12,-.3 .3,-.12 1,0 C.3,.12 .12,.3 0,1 C-.12,.3 -.3,.12 -1,0 C-.3,-.12 -.12,-.3 0,-1Z"/>`;

  function effect(e) {
    const o = e.o == null ? 1 : e.o, s = e.s == null ? 1 : e.s;
    if (o <= 0.01 || s <= 0.01) return '';
    const g = (inner) => `<g transform="translate(${f(e.x)} ${f(e.y)}) scale(${f(s)}) rotate(${f(e.r || 0)})" opacity="${f(o)}">${inner}</g>`;
    switch (e.type) {
      case 'star': return star(e.x, e.y, 16 * s, o, e.fill || C.lime);
      case 'check': return g(`<circle r="36" fill="${C.lime}"/><path d="M-15,1 L-4,12 L16,-11" fill="none" stroke="${C.ink}" stroke-width="8.5" stroke-linecap="round" stroke-linejoin="round"/>`);
      case 'heart': return g(`<path d="M0,13 C-26,-5 -15,-24 0,-10 C15,-24 26,-5 0,13Z" fill="${C.blush}" transform="scale(1.35)"/>`);
      case 'bang': return g(`<rect x="-6" y="-30" width="12" height="36" rx="6" fill="${C.lime}"/><circle cy="22" r="7" fill="${C.lime}"/>`);
      case 'drop': return g(`<path d="M0,-14 C9,-2 10,10 0,12 C-10,10 -9,-2 0,-14Z" fill="#BFE6FF"/>`);
      case 'tick': return g(`<path d="M0,0 L16,0" stroke="${C.light}" stroke-width="6" stroke-linecap="round"/>`);
      default: return '';
    }
  }

  function inner(params) {
    const p = Object.assign({}, DEFAULTS, params);
    const px = 256, py = 424; // pivot at the feet
    const eL = p.eyeL || p.eyes, eR = p.eyeR || p.eyes;
    const fx0 = p.lx * 0.9, fy0 = p.ly * 0.7; // whole face drifts with the gaze
    const shadowS = p.shadow * clamp(1 + p.y / 220, 0.55, 1.1);
    return `
  <ellipse cx="256" cy="436" rx="${f(138 * shadowS * p.sx)}" ry="${f(11 * shadowS)}" fill="${C.ink}" opacity="${f(0.13 * shadowS)}"/>
  <g transform="translate(0 ${f(p.y)}) translate(${px} ${py}) rotate(${f(p.tilt)}) scale(${f(p.sx)} ${f(p.sy)}) translate(${-px} ${-py})">
    <ellipse cx="212" cy="420" rx="27" ry="13" fill="${C.shade}"/>
    <ellipse cx="300" cy="420" rx="27" ry="13" fill="${C.shade}"/>
    ${arm('L', p.armL)}${arm('R', p.armR)}
    ${curlPath(p)}
    <path d="M104,342 C104,236 168,196 256,196 C344,196 408,236 408,342 C408,402 352,420 256,420 C160,420 104,402 104,342Z" fill="${C.body}"/>
    <path d="M150,262 C172,226 214,214 244,214" fill="none" stroke="${C.light}" stroke-width="13" stroke-linecap="round" opacity=".75"/>
    <g transform="translate(${f(fx0)} ${f(fy0)})">
      <ellipse cx="170" cy="352" rx="21" ry="12" fill="${C.blush}" opacity="${f(p.blush)}"/>
      <ellipse cx="342" cy="352" rx="21" ry="12" fill="${C.blush}" opacity="${f(p.blush)}"/>
      ${eye(eL, 210 + p.lx * 0.5, 322 + p.ly * 0.5, p.blink)}
      ${eye(eR, 302 + p.lx * 0.5, 322 + p.ly * 0.5, p.blink)}
      ${mouth(p.mouth, 256, 347)}
    </g>
  </g>
  ${p.fx.map(effect).join('')}`;
  }

  function svg(params, opts) {
    const size = (opts && opts.size) || (params && params.size) || 512;
    const bg = opts && opts.bg ? `<rect width="512" height="512" fill="${opts.bg}"/>` : '';
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="${size}" height="${size}">${bg}${inner(params || {})}</svg>`;
  }

  // ---------- static poses ----------
  const POSES = {
    default: {},
    hello: { eyes: 'happy', mouth: 'open', armR: 62, curlSway: 8, tilt: 2 },
    think: { lx: 7, ly: -8, mouth: 'flat', tilt: 3, curlTurns: 1.45, curlSway: -6,
      fx: [{ type: 'tick', x: 322, y: 118, r: -35 }, { type: 'tick', x: 334, y: 146, r: 0 }, { type: 'tick', x: 322, y: 174, r: 35 }] },
    done: { eyes: 'happy', mouth: 'open', armL: 55, armR: 55, y: -8, curlSway: 4,
      fx: [{ type: 'check', x: 404, y: 150 }, { type: 'star', x: 108, y: 168, s: 1.2 }, { type: 'star', x: 452, y: 232, s: 0.7 }, { type: 'star', x: 150, y: 110, s: 0.6 }] },
    cheer: { eyes: 'soft', mouth: 'smile', blush: 1, tilt: -3, armL: 30, armR: 30,
      fx: [{ type: 'heart', x: 398, y: 176, r: 10 }, { type: 'heart', x: 438, y: 124, s: 0.55, r: -8, o: 0.8 }] },
    surprise: { eyes: 'wide', mouth: 'o', sy: 1.04, sx: 0.98, curlTurns: 0.7, curlLift: 10, armL: 20, armR: 20,
      fx: [{ type: 'bang', x: 384, y: 136, r: 14 }] },
    empathy: { ly: 3, mouth: 'wavy', tilt: -4, blush: 0.9, sy: 0.97, sx: 1.015, curlSway: -14, curlTurns: 1.3,
      fx: [{ type: 'drop', x: 392, y: 262, s: 1.1 }] },
    wink: { eyeR: 'happy', mouth: 'tongue', tilt: 4, curlSway: 10, armR: 40,
      fx: [{ type: 'star', x: 404, y: 196, s: 0.9 }] },
    ahead: { lx: 9, ly: -2, mouth: 'smile', tilt: 5, curlSway: 16, curlTurns: 1.0, armR: 12,
      fx: [{ type: 'star', x: 430, y: 284, s: 1 }, { type: 'star', x: 468, y: 240, s: 0.55, o: 0.8 }] },
  };

  // ---------- animations: t in [0,1) -> params ----------
  const blinkAt = (t, at, w = 0.035) => bump(t, at - w, at + w);

  const ANIMS = {
    idle: { seconds: 3, fn(t) {
      const b = Math.sin(TAU * t);
      return { sy: 1 + 0.022 * b, sx: 1 - 0.013 * b, curlSway: 5 * Math.sin(TAU * t - 0.9),
        blink: Math.max(blinkAt(t, 0.42), blinkAt(t, 0.5)), lx: 2 * Math.sin(TAU * t) };
    } },
    hello: { seconds: 2, fn(t) {
      const hop = Math.abs(Math.sin(TAU * t));           // two hops
      const land = Math.pow(1 - hop, 6);                  // squash right at contact
      const wave = Math.sin(TAU * 4 * t);
      const k = Math.sin(Math.PI * t);                    // ease the arm in/out for a clean loop
      return { y: -30 * hop, sy: 1 + 0.05 * hop - 0.07 * land, sx: 1 - 0.03 * hop + 0.05 * land,
        eyes: 'happy', mouth: 'open', tilt: 2.5 * Math.sin(TAU * t),
        armR: lerp(20, 62 + 20 * wave, clamp(k * 3)), curlSway: 11 * Math.sin(TAU * 2 * t - 1.1) };
    } },
    think: { seconds: 2.4, fn(t) {
      const spin = Math.cos(TAU * 2 * easeInOut(t));      // curl goes 뱅글뱅글 twice
      const k = clamp(Math.sin(Math.PI * t) * 4);
      const ticks = [-35, 0, 35].map((r, i) => ({ type: 'tick', x: 322 + (i === 1 ? 12 : 0), y: 118 + i * 28, r,
        o: k * (0.35 + 0.65 * Math.max(0, Math.sin(TAU * (t * 3 - i / 3)))) }));
      return { tilt: 3 * k, lx: 7 * k, ly: -8 * k, mouth: 'flat', curlSpin: spin, curlTurns: lerp(1.2, 1.45, k),
        sy: 1 + 0.012 * Math.sin(TAU * 2 * t), blink: blinkAt(t, 0.62), fx: ticks };
    } },
    done: { seconds: 2.4, fn(t) {
      const crouch = bump(t, 0.02, 0.16);
      const air = seg(t, 0.14, 0.44);
      const jump = Math.sin(Math.PI * air);
      const land = bump(t, 0.44, 0.58);
      const up = t > 0.1 && t < 0.86;
      const pop = backOut(seg(t, 0.26, 0.42)) * (1 - easeInOut(seg(t, 0.84, 0.96)));
      const burst = seg(t, 0.28, 0.62);
      const stars = [[-150, -150, 1.2], [176, -92, 0.75], [-112, -214, 0.6], [100, -236, 0.5]].map(([dx, dy, s]) => ({
        type: 'star', x: 256 + dx * easeOut(burst), y: 330 + dy * easeOut(burst), s: s * Math.sin(Math.PI * burst) * 1.25 }));
      const k = clamp(pop);
      return { y: -66 * jump, sy: 1 - 0.1 * crouch + 0.08 * jump - 0.08 * land, sx: 1 + 0.07 * crouch - 0.05 * jump + 0.06 * land,
        eyes: up ? 'happy' : 'open', mouth: up ? 'open' : 'smile',
        armL: up ? lerp(15, 58, k) : null, armR: up ? lerp(15, 58, k) : null,
        curlSway: 14 * Math.sin(TAU * 2 * t) * Math.sin(Math.PI * t), curlLift: 6 * jump,
        fx: [{ type: 'check', x: 404, y: 150 - 6 * Math.sin(TAU * 2 * t), s: pop, r: (1 - k) * -40 }, ...stars] };
    } },
    cheer: { seconds: 2.4, fn(t) {
      const rock = Math.sin(TAU * t);
      const hearts = [0, 0.5].map((off, i) => {
        const u = (t + off) % 1;
        return { type: 'heart', x: 396 + 26 * i + 8 * Math.sin(TAU * u), y: 214 - 92 * u, r: 10 * Math.sin(TAU * u),
          s: (i ? 0.6 : 0.95) * backOut(seg(u, 0, 0.25)), o: 1 - seg(u, 0.6, 1) };
      });
      return { eyes: 'soft', blush: 1, tilt: -3 + 2.2 * rock, sy: 1 + 0.02 * Math.sin(TAU * 2 * t), sx: 1 - 0.012 * Math.sin(TAU * 2 * t),
        armL: 30 + 12 * Math.sin(TAU * 2 * t), armR: 30 + 12 * Math.sin(TAU * 2 * t), curlSway: 7 * Math.sin(TAU * t - 1), fx: hearts };
    } },
  };

  const api = { C, svg, inner, POSES, ANIMS, DEFAULTS };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.Banggeuli = api;
})(typeof window !== 'undefined' ? window : globalThis);
