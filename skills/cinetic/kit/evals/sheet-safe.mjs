// Run from the kit after npm ci: node evals/sheet-safe.mjs
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

fs.mkdirSync('out', { recursive: true });
const dir = fs.mkdtempSync(path.resolve('out', 'sheet-safe-'));
fs.mkdirSync(path.join(dir, 'src'));
for (const file of ['package.json', 'tsconfig.json', 'src/index.ts', 'src/Root.tsx', 'src/Sheet.tsx']) {
  fs.copyFileSync(file, path.join(dir, file));
}
// Each run has a new project root, so its webpack cache cannot be reused by the next run.
fs.writeFileSync(path.join(dir, 'remotion.config.ts'), `
  import { Config } from '@remotion/cli/config';
  Config.setCachingEnabled(false);
`);
// Dimensions come from the film at runtime, not numeric literals in the registry.
fs.writeFileSync(path.join(dir, 'src/films.ts'), `
  import React from 'react';
  const size = { width: 540, height: 960 };
  const component = () => React.createElement('div', { style: { background: 'black', height: '100%' } });
  export const FILMS = { tall: { component, duration: 90, fps: 30, ...size } };
`);
console.log(`Sheet fixtures: ${dir}`);
const sibling = path.join(dir, 'proof.safe.png');
fs.writeFileSync(sibling, 'keep me');
for (const half of [false, true]) {
  execFileSync(process.execPath, [path.resolve('scripts/frames.mjs'), 'sheet', '--film', 'tall',
    '--frames', '0,30,60', '--safe', '--out', 'proof.png', ...(half ? ['--half'] : [])],
    { cwd: dir, stdio: 'inherit' });
  const rgb = execFileSync('ffmpeg', ['-v', 'error', '-i', 'proof.png', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
    { cwd: dir, maxBuffer: 8 * 1024 * 1024 });
  const scale = half ? 0.5 : 1;
  const width = 1920 * scale;
  const height = 1080 * scale;
  // Three portrait cells in one row. Only their six guide edges are cyan halfway down.
  const edges = [];
  for (let x = 0; x < width; x++) {
    const i = (height / 2 * width + x) * 3;
    if (rgb[i + 2] - rgb[i] > 90) edges.push(x);
  }
  const cell = height * 540 / 960;
  const expected = [0, 1, 2].flatMap((i) => [(i + .08) * cell, (i + .92) * cell - 1]);
  assert.deepEqual({ sibling: fs.existsSync(sibling) && fs.readFileSync(sibling, 'utf8'), edges: edges.length },
    { sibling: 'keep me', edges: 6 });
  edges.forEach((x, i) => assert.ok(Math.abs(x - expected[i]) <= 1, `edge ${i}: ${x} vs ${expected[i]}`));
}
