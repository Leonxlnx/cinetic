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
const panels = 15;
const bytes = panels * 180 * 320 * 3;
let rgb;
try {
  execFileSync(process.execPath, [cli, 'still', 'evals/turns.tsx', 'Turns', file, '--log=error', ...browser], { stdio: 'inherit' });
  rgb = execFileSync('ffmpeg', ['-v', 'error', '-i', file, '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-'], { maxBuffer: bytes });
} finally {
  rmSync(dir, { recursive: true });
}
assert.equal(rgb.length, bytes);
const pixel = (panel, x, y) => rgb.readUIntBE(((y * panels + panel) * 180 + x) * 3, 3);
const red = 0xff0000, blue = 0x0000ff;

// At halfway the two shots meet on the center line, in either direction.
for (const [i, first, last] of [[0, red, blue], [1, blue, red], [2, red, blue], [3, blue, red]]) {
  assert.equal(i < 2 ? pixel(i, 88, 160) : pixel(i, 90, 158), first, `Push ${i}, first half`);
  assert.equal(i < 2 ? pixel(i, 92, 160) : pixel(i, 90, 162), last, `Push ${i}, second half`);
}
for (const i of [4, 5]) {
  assert.equal(pixel(i, 90, 160), blue, 'The default iris opens in the middle');
  assert.equal(pixel(i, 12, 12), red, 'The old shot is still visible at halfway');
}
for (const i of [6, 7, 8]) {
  assert.equal(pixel(i, 1, 1), blue, 'The first few pixels open at the specified corner');
  assert.equal(pixel(i + 3, 178, 318), blue, 'The iris reaches the far corner before the cut');
}
// At halfway, the blue disc has a 37px radius and a translucent green rim.
for (const sign of [-1, 1]) {
  assert.equal(pixel(12, 45, 80 + sign * 35), blue, 'The opening stays centered at (45, 80)');
  assert.ok((pixel(12, 45, 80 + sign * 39) & 0x00ff00) > 0, 'The ring follows the opening');
}
// A 22.5px push must not expose the pink background between two opaque shots.
assert.equal(pixel(13, 157, 160), blue, 'Keep the 22.5px push rounded to 23px');
// In the first sheet cell the boundary is at 240 * (1 - 5/17) = 169.41px.
assert.equal(pixel(14, 168, 160), red, 'Outgoing picture reaches the sheet seam');
assert.equal(pixel(14, 169, 160), blue, 'Incoming picture meets it without a pink line');
