// Writes SVGs, renders transparent PNGs and the overview sheet.  node flat/build.mjs
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright');   // globally installed, so resolve the CommonJS way
import fs from 'node:fs';
import path from 'node:path';
import { svg, mark, poses, C } from './character.mjs';

const out = path.resolve(path.dirname(new URL(import.meta.url).pathname), '../export/flat');
for (const d of ['svg', 'png']) fs.mkdirSync(path.join(out, d), { recursive: true });

const files = {};
for (const p of poses) { files[p] = svg(p); files[`${p}-simple`] = svg(p, 'simple'); }
files['default-hat'] = svg('default', 'full', 512, { hat: true });
files.mark = mark(); files['mark-mini'] = mark(true); files['mark-detective'] = mark(false, 512, { hat: true });
for (const [n, s] of Object.entries(files)) fs.writeFileSync(path.join(out, 'svg', `${n}.svg`), s);

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1024, height: 1024 } });
for (const [n, s] of Object.entries(files)) {
  if (n.endsWith('-simple')) continue;
  await page.setContent(`<body style="margin:0">${s.replace('width="512" height="512"', 'width="1024" height="1024"')}</body>`);
  await page.screenshot({ path: path.join(out, 'png', `${n}.png`), omitBackground: true });
}

const cell = (s, px, bg) => `<div style="width:${px}px;height:${px}px;background:${bg};border-radius:${px > 80 ? 28 : px / 4}px;display:grid;place-items:center">${s.replace('width="512" height="512"', `width="${px * 0.86}" height="${px * 0.86}"`)}</div>`;
const label = (t) => `<div style="font:600 13px/1 system-ui;color:#8a8170;letter-spacing:.04em;margin:34px 0 12px">${t}</div>`;
const sizes = [[svg('default'), 160], [svg('default', 'simple'), 96], [svg('default', 'simple'), 64], [mark(), 48], [mark(), 32], [mark(true), 24], [mark(true), 16]];
await page.setViewportSize({ width: 1240, height: 900 });
await page.setContent(`<body style="margin:0;background:#FBF8F1;padding:44px 48px;width:1144px">
<div style="display:flex;gap:28px;align-items:stretch">
  <div style="flex:1;background:#FFF6D6;border-radius:36px;display:grid;place-items:center;padding:16px">${svg('default').replace('width="512" height="512"', 'width="430" height="430"')}</div>
  <div style="flex:1;background:#171A2B;border-radius:36px;display:grid;place-items:center;padding:16px">${svg('coffee').replace('width="512" height="512"', 'width="430" height="430"')}</div>
</div>
${label('POSES')}
<div style="display:grid;grid-template-columns:repeat(5,1fr);gap:18px">${['phone', 'laptop', 'celebrate', 'coin', 'sleepy'].map((p) => cell(svg(p), 214, '#fff')).join('')}</div>
${label('DETECTIVE — cap and magnifying glass')}
<div style="display:grid;grid-template-columns:repeat(5,1fr);gap:18px">${[svg('detective'), svg('inspect'), svg('coin', 'full', 512, { hat: true }), svg('phone', 'full', 512, { hat: true }), mark(false, 512, { hat: true })].map((s) => cell(s, 214, '#fff')).join('')}</div>
${label('SIZES — 160 · 96 · 64 (no curl marks) · 48 · 32 (mark) · 24 · 16 (mini mark)')}
<div style="display:flex;gap:26px;align-items:flex-end">${sizes.map(([s, px]) => cell(s, px, '#fff')).join('')}
  <div style="width:40px"></div>${sizes.slice(3).map(([s, px]) => cell(s, px, '#171A2B')).join('')}
  <div style="width:40px"></div>${[64, 40].map((px) => cell(mark(false, 512, { hat: true }), px, '#fff')).join('')}</div>
${label('COLOUR')}
<div style="display:flex;gap:10px">${[['fur', C.fur], ['face', C.face], ['limb', C.limb], ['curl', C.furDeep], ['curl light', C.furLight], ['ink', C.ink]].map(([n, c]) =>
  `<div style="font:500 12px/1.5 ui-monospace,monospace;color:#6d6657"><div style="width:120px;height:56px;border-radius:14px;background:${c};margin-bottom:8px"></div>${n}<br>${c}</div>`).join('')}</div>
</body>`);
await page.screenshot({ path: path.join(out, 'sheet.png'), fullPage: true });
await browser.close();
console.log(Object.keys(files).length, 'svg →', out);
