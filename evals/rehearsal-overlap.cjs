// Optional browser check. With playwright-core on NODE_PATH and Chrome installed:
// node --test evals/rehearsal-overlap.cjs
const assert = require('node:assert/strict');
const { execFileSync } = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const test = require('node:test');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright-core');

test('the rehearsal keeps the first and last overlapping lines on screen', async t => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'rehearsal '));
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }));
  const plan = path.join(dir, 'edit.json');
  const beats = Array.from({ length: 12 }, (_, i) => ({
    frame: i * 10, kind: 'product', label: 'Feature', line: '功能 ' + (i + 1),
    readable: i * 10, read_until: 180,
  }));
  fs.writeFileSync(plan, JSON.stringify(beats));
  const review = path.resolve(__dirname, '../skills/cinetic-studio/scripts/review.py');
  execFileSync(process.env.PYTHON || 'python', [review, '--plan', plan, '--fps', '60',
    '--seconds', '4', '--html', '--out', dir]);

  const browser = await chromium.launch({ channel: process.env.BROWSER_CHANNEL || 'chrome' });
  t.after(() => browser.close());
  const page = await browser.newPage();
  await page.goto(pathToFileURL(path.join(dir, 'index.html')).href);
  for (const width of [390, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    for (const count of [2, 12, 1]) {
      await page.locator('#lines button').nth(count - 1).click();
      const visible = await page.locator('#face').evaluate(face => {
        const box = face.getBoundingClientRect();
        return Array.from(face.children).filter(line => {
          const range = document.createRange();
          range.selectNodeContents(line);
          const rect = range.getBoundingClientRect();
          return rect.top >= box.top - 1 && rect.bottom <= box.bottom + 1;
        }).map(line => line.textContent);
      });
      assert.deepEqual(visible, beats.slice(0, count).map(b => b.line), width + 'px');
    }
  }
});
