// Optional browser checks. Use Chrome, playwright-core on NODE_PATH and FFmpeg for the movie.
// node --test evals/rehearsal-overlap.cjs
const assert = require('node:assert/strict');
const { execFileSync } = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const test = require('node:test');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright-core');

const review = path.resolve(__dirname, '../skills/cinetic-studio/scripts/review.py');
const beats = Array.from({ length: 12 }, (_, i) => ({
  frame: i * 10, kind: 'product', label: 'Feature', line: '功能 ' + (i + 1),
  readable: i * 10, read_until: 180,
}));

async function openRehearsal(t, movie = false) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'rehearsal '));
  let browser;
  t.after(async () => {
    await browser?.close();
    fs.rmSync(dir, { recursive: true, force: true });
  });
  fs.writeFileSync(path.join(dir, 'edit.json'), JSON.stringify(beats));
  if (movie) {
    execFileSync('ffmpeg', ['-v', 'error', '-f', 'lavfi', '-i', 'testsrc2=s=180x320:r=60:d=4',
      '-c:v', 'libx264', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', 'film.mp4'], { cwd: dir });
  }
  const args = movie ? ['film.mp4', '--silent', '--edit', 'edit.json', '--launch']
    : ['--plan', 'edit.json', '--fps', '60', '--seconds', '4'];
  execFileSync(process.env.PYTHON || 'python', [review, ...args, '--html', '--out', 'proof'], { cwd: dir });
  browser = await chromium.launch({ channel: process.env.BROWSER_CHANNEL || 'chrome' });
  const page = await browser.newPage();
  await page.goto(pathToFileURL(path.join(dir, 'proof', 'index.html')).href);
  return page;
}

test('the rehearsal keeps the first and last overlapping lines on screen', async t => {
  const page = await openRehearsal(t);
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

test('Words only refits on resize and restores the original size after an overlap', async t => {
  const page = await openRehearsal(t, true);
  await page.setViewportSize({ width: 390, height: 844 });
  await page.locator('#script').click();
  await page.locator('#solo').click();
  const stage = page.locator('#rehearsal');
  const size = () => stage.evaluate(el => getComputedStyle(el).fontSize);
  const original = await size();
  await page.locator('#list button').last().click();
  for (const [width, height] of [[390, 844], [1440, 844], [2880, 500], [390, 844]]) {
    await page.setViewportSize({ width, height });
    const margins = await stage.evaluate(async el => {
      await new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)));
      const range = document.createRange();
      range.selectNodeContents(el);
      const box = el.parentElement.getBoundingClientRect(), text = range.getBoundingClientRect();
      return [text.top - box.top, box.bottom - text.bottom];
    });
    assert.equal(await stage.textContent(), beats.map(b => b.line).join('\n'));
    assert.ok(margins.every(pad => pad >= 0), width + 'px, margins ' + margins);
  }
  await page.locator('#list button').first().click();
  assert.equal(await stage.textContent(), beats[0].line);
  assert.equal(await size(), original);
});
