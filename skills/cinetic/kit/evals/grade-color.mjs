// From the kit with FFmpeg and ffprobe on PATH: node evals/grade-color.mjs
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { frameGrid } from '../scripts/assets.mjs';

const dir = mkdtempSync(path.join(tmpdir(), 'grade-'));
const assets = (...args) => execFileSync(process.execPath, ['scripts/assets.mjs', ...args, '--strength', '0', '--no-check']);
const rgb = (file) => {
  const pixels = frameGrid(file);
  assert.equal(pixels.length, 96 * 54 * 3);
  const center = (27 * 96 + 48) * 3;
  return [...pixels.subarray(center, center + 3)];
};
try {
  // Saturated green makes a 601/709 matrix mismatch visible even when all tags look right.
  const src = path.join(dir, 'green.mp4');
  execFileSync('ffmpeg', ['-v', 'error', '-f', 'lavfi', '-i', 'color=c=0x14c537:s=640x360:r=24:d=0.5',
    '-vf', 'setparams=colorspace=unknown:color_primaries=unknown:color_trc=unknown',
    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', src]);
  assets('grade', src, '--look', 'natural', '--out', dir);
  assets('plate', 'sky', '--from', src, '--to', dir);
  const before = rgb(src);
  for (const name of ['green.natural.mp4', 'sky.mp4', 'sky-soft.mp4']) {
    const file = path.join(dir, name);
    const [stream] = JSON.parse(execFileSync('ffprobe', ['-v', 'error', '-show_entries',
      'stream=color_space,color_transfer,color_primaries,color_range', '-of', 'json', file])).streams;
    assert.deepEqual(stream, { color_space: 'bt709', color_transfer: 'bt709', color_primaries: 'bt709', color_range: 'tv' }, name);
    const after = rgb(file);
    assert.ok(after.every((v, i) => Math.abs(v - before[i]) <= 6), `${name}: ${before} -> ${after}`);
  }
} finally {
  rmSync(dir, { recursive: true, force: true });
}
