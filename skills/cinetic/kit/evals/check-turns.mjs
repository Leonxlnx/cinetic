// From the kit after npm ci, run node evals/check-turns.mjs with FFmpeg on PATH.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, rmSync } from 'node:fs';
import { createRequire } from 'node:module';
import { tmpdir } from 'node:os';
import path from 'node:path';

const cli = path.join(path.dirname(createRequire(import.meta.url).resolve('@remotion/cli/package.json')), 'remotion-cli.js');
const browser = process.env.CINETIC_BROWSER ? [`--browser-executable=${process.env.CINETIC_BROWSER}`] : [];
const dir = mkdtempSync(path.join(tmpdir(), 'turns-'));
const file = path.join(dir, 'sheet.png');
let rgb;
try {
  execFileSync(process.execPath, [cli, 'still', 'evals/turns.tsx', 'Turns', file, '--log=error', ...browser], { stdio: 'inherit' });
  rgb = execFileSync('ffmpeg', ['-v', 'error', '-i', file, '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-'], { maxBuffer: 2_000_000 });
} finally {
  rmSync(dir, { recursive: true });
}
assert.equal(rgb.length, 10 * 180 * 320 * 3);
const pixel = (panel, x, y) => rgb.readUIntBE(((y * 10 + panel) * 180 + x) * 3, 3);
const red = 0xff0000, blue = 0x0000ff;

// At halfway the two shots meet on the center line, in either direction.
for (const [i, first, last] of [[0, red, blue], [1, blue, red], [2, red, blue], [3, blue, red]]) {
  assert.equal(i < 2 ? pixel(i, 88, 160) : pixel(i, 90, 158), first, `Push ${i}, first half`);
  assert.equal(i < 2 ? pixel(i, 92, 160) : pixel(i, 90, 162), last, `Push ${i}, second half`);
}
for (const i of [4, 5]) {
  assert.equal(pixel(i, 90, 160), blue, 'The default iris opens in the middle');
  assert.equal(pixel(i, 12, 12), red, 'The old shot is still visible at halfway');
  assert.equal(pixel(i + 2, 4, 4), blue, 'An explicit zero origin opens at the top left');
  assert.equal(pixel(i + 4, 178, 318), blue, 'The iris reaches the far corner before the cut');
}
