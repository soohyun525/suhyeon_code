// Renders 뱅글이 to SVG, PNG frames, then WebP (static + animated) and WebM (VP9 alpha).
// Usage: node banggeuli/scripts/render.mjs
import { createRequire } from 'node:module';
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
const { chromium } = require('playwright');
const here = path.dirname(fileURLToPath(import.meta.url));
const B = require(path.join(here, '../src/character.js'));

const out = path.join(here, '../export');
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'banggeuli-'));
const FPS = 30;
for (const d of ['svg', 'webp', 'webp-animated', 'webm']) fs.mkdirSync(path.join(out, d), { recursive: true });

const browser = await chromium.launch();
const shot = async (page, svg, file) => {
  await page.setContent(`<body style="margin:0;background:transparent">${svg}</body>`);
  await page.screenshot({ path: file, omitBackground: true });
};
const ff = (args) => execFileSync('ffmpeg', ['-y', '-loglevel', 'error', ...args]);

// static poses: SVG source + 1024px transparent WebP
{
  const page = await browser.newPage({ viewport: { width: 1024, height: 1024 } });
  for (const [name, pose] of Object.entries(B.POSES)) {
    fs.writeFileSync(path.join(out, 'svg', `banggeuli-${name}.svg`), B.svg(pose, { size: 512 }));
    const png = path.join(tmp, `${name}.png`);
    await shot(page, B.svg(pose, { size: 1024 }), png);
    ff(['-i', png, '-c:v', 'libwebp', '-lossless', '1', path.join(out, 'webp', `banggeuli-${name}.webp`)]);
  }
  await page.close();
}

// animations: 512px, 30fps, seamless loops
{
  const page = await browser.newPage({ viewport: { width: 512, height: 512 } });
  for (const [name, anim] of Object.entries(B.ANIMS)) {
    const n = Math.round(anim.seconds * FPS);
    const dir = path.join(tmp, name);
    fs.mkdirSync(dir);
    for (let i = 0; i < n; i++) {
      await shot(page, B.svg(anim.fn(i / n), { size: 512 }), path.join(dir, `${String(i).padStart(3, '0')}.png`));
    }
    const input = ['-framerate', String(FPS), '-i', path.join(dir, '%03d.png')];
    ff([...input, '-c:v', 'libwebp_anim', '-lossless', '0', '-q:v', '82', '-loop', '0',
      path.join(out, 'webp-animated', `banggeuli-${name}.webp`)]);
    ff([...input, '-c:v', 'libvpx-vp9', '-pix_fmt', 'yuva420p', '-b:v', '0', '-crf', '28', '-auto-alt-ref', '0', '-an',
      path.join(out, 'webm', `banggeuli-${name}.webm`)]);
    console.log(name, n, 'frames');
  }
  await page.close();
}

await browser.close();
fs.rmSync(tmp, { recursive: true, force: true });
