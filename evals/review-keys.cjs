// Optional browser regression. Use the Studio test environment with Chrome installed.
// ui=$(mktemp -d)
// npm install --prefix "$ui" --no-save playwright-core@1.56.1
// NODE_PATH="$ui/node_modules" node --test evals/review-keys.cjs
// Set BROWSER_CHANNEL=msedge for Edge, or PYTHON to select a Python executable.
const assert = require('node:assert/strict');
const { execFileSync } = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const test = require('node:test');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright-core');

test('the review timeline acts as a slider without taking keys from other controls', async (t) => {
  const cwd = fs.mkdtempSync(path.join(os.tmpdir(), 'cinetic review '));
  let browser;
  t.after(async () => {
    await browser?.close();
    fs.rmSync(cwd, { recursive: true, force: true });
  });
  execFileSync('ffmpeg', ['-v', 'error', '-f', 'lavfi', '-i', 'testsrc2=size=160x90:rate=24:duration=2',
    '-c:v', 'libx264', '-threads', '2', 'test.mp4'], { cwd });
  const review = path.resolve(__dirname, '../skills/cinetic-studio/scripts/review.py');
  execFileSync(process.env.PYTHON || 'python', [review, 'test.mp4', '--silent', '--fps', '24',
    '--seconds', '2', '--html', '--out', 'proof'], { cwd });

  browser = await chromium.launch({ channel: process.env.BROWSER_CHANNEL || 'chrome' });
  const page = await browser.newPage();
  await page.goto(pathToFileURL(path.join(cwd, 'proof', 'index.html')).href);
  const slider = page.getByRole('slider', { name: 'Review timeline' });
  assert.equal(await slider.getAttribute('aria-valuemin'), '0');
  assert.equal(await slider.getAttribute('aria-valuemax'), '47');
  await page.waitForFunction(() => document.querySelector('video').readyState >= 2);
  await slider.focus();
  const check = async (key, frame) => {
    await page.keyboard.press(key);
    assert.equal(await slider.getAttribute('aria-valuenow'), String(frame), key);
    assert.equal(await slider.getAttribute('aria-valuetext'),
      `Frame ${frame} at ${(frame / 24).toFixed(3)} seconds`, key);
  };
  await check('ArrowUp', 1);
  await check('Shift+ArrowUp', 11);
  await check('ArrowDown', 10);
  await check('End', 47);
  const videoFrame = await page.locator('video').evaluate((video) => Math.floor(video.currentTime * 24));
  assert.equal(videoFrame, 47);
  await check('ArrowUp', 47);
  await check('Shift+ArrowDown', 37);
  await check('Control+Home', 37);
  await check('Home', 0);
  await check('ArrowDown', 0);
  await check('Shift+ArrowRight', 10);
  await page.getByRole('button', { name: 'Next frame' }).focus();
  await check('End', 10);
  await check('ArrowUp', 10);
  await check('ArrowLeft', 9);
  await page.getByRole('combobox', { name: 'Playback speed' }).focus();
  await check('Home', 9);
});
