// Run from the kit after npm ci: node evals/layout-change.mjs
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

fs.mkdirSync('out', { recursive: true });
const dir = fs.mkdtempSync(path.join('out', 'layout-'));
const entry = path.join(dir, 'entry.tsx');
const frames = path.join(dir, 'frames');
fs.writeFileSync(entry, `
  import React from 'react';
  import { Composition, registerRoot, useCurrentFrame } from 'remotion';
  import { TypeHead } from '../../src/kit/library/type/TypeHead';

  // First reuse one component, then mount a fresh copy for each reference frame.
  const lines = ['AI', 'AI 字幕', 'AI 字幕', 'WW', 'ii'];
  const Change = () => {
    const frame = useCurrentFrame();
    const i = frame % lines.length;
    const text = lines[i];
    return <TypeHead key={frame < lines.length ? 'reuse' : frame}
      text={text} typed={text.length} size={i === 2 ? 84 : 52} color="#fff" font="sans-serif" />;
  };
  registerRoot(() => <Composition id="Change" component={Change} width={480} height={270}
    fps={30} durationInFrames={2 * lines.length} />);
`);

// One renderer must see the changes in order. A still won't exercise a reused line.
const browser = process.env.CINETIC_BROWSER;
execFileSync(process.execPath, ['node_modules/@remotion/cli/remotion-cli.js', 'render', entry, 'Change', frames,
  '--sequence', '--image-format=png', '--concurrency=1', '--log=error',
  ...(browser ? ['--browser-executable=' + browser] : [])], { stdio: 'inherit' });
const files = fs.readdirSync(frames).filter((f) => f.endsWith('.png')).sort();
assert.equal(files.length, 10);
const png = (i) => fs.readFileSync(path.join(frames, files[i]));
for (let i = 0; i < 5; i++) {
  assert.ok(png(i).equals(png(i + 5)), `Layout changed on frame ${i} in ${frames}`);
  if (i) assert.ok(!png(i).equals(png(i - 1)), `Missing change on frame ${i} in ${frames}`);
}
