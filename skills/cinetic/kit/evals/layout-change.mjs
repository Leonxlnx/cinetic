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
  import { useTextLayout, useTextWidth } from '../../src/kit/type';
  import inter from '@fontsource-variable/inter/files/inter-latin-wght-normal.woff2';

  const face = new FontFace('LayoutCheck', 'url(' + inter + ')', { weight: '100 900' });
  document.fonts.add(face);
  // First reuse one component, then mount a fresh copy for each reference frame.
  const lines = ['AI', 'AI 字幕', 'AI 字幕', 'WW', 'ii'];
  const styles = [{}, { wordSpacing: 40 }, { wordSpacing: 40, direction: 'rtl' },
    { wordSpacing: 40, direction: 'rtl', textTransform: 'uppercase' },
    { font: '24px sans-serif' }, { font: '64px sans-serif' },
    { font: '64px sans-serif', fontVariantCaps: 'small-caps' },
    { font: '600 52px monospace', fontFamily: 'LayoutCheck, monospace' },
    { font: '600 52px monospace', fontFamily: 'LayoutCheck, monospace', whiteSpace: 'nowrap' }];
  const Boxes = ({ style }) => {
    const type = style.font ? style : { fontSize: 48, fontFamily: 'sans-serif', ...style };
    const text = style.fontFamily ? 'ai  字幕' : style.font ? 'ai 字幕' : 'ai אב';
    const layout = useTextLayout(text, type);
    const width = useTextWidth(text, type);
    if (style.fontFamily && layout.ready && face.status !== 'loaded') {
      throw new Error('Measured the fallback before the selected font loaded');
    }
    return <>
      {layout.words.map((word, i) => <div key={i} style={{
        position: 'absolute', left: word.x, width: word.width, height: 40, background: i ? 'red' : 'white',
      }} />)}
      <div style={{ position: 'absolute', top: 44, width, height: 4, background: 'cyan' }} />
    </>;
  };
  const count = lines.length + styles.length;
  const Change = () => {
    const frame = useCurrentFrame();
    const i = frame % count;
    const key = frame < count ? 'reuse' : frame;
    if (i >= lines.length) return <Boxes key={key} style={styles[i - lines.length]} />;
    const text = lines[i];
    return <TypeHead key={key}
      text={text} typed={text.length} size={i === 2 ? 84 : 52} color="#fff" font="sans-serif" />;
  };
  registerRoot(() => <Composition id="Change" component={Change} width={480} height={270}
    fps={30} durationInFrames={2 * count} />);
`);

// One renderer must see the changes in order. A still won't exercise a reused line.
const browser = process.env.CINETIC_BROWSER;
execFileSync(process.execPath, ['node_modules/@remotion/cli/remotion-cli.js', 'render', entry, 'Change', frames,
  '--sequence', '--image-format=png', '--concurrency=1', '--log=error',
  ...(browser ? ['--browser-executable=' + browser] : [])], { stdio: 'inherit' });
const files = fs.readdirSync(frames).filter((f) => f.endsWith('.png')).sort();
assert.equal(files.length, 28);
const count = files.length / 2;
const png = (i) => fs.readFileSync(path.join(frames, files[i]));
for (let i = 0; i < count; i++) {
  assert.ok(png(i).equals(png(i + count)), `Layout changed on frame ${i} in ${frames}`);
  if (i) assert.ok(!png(i).equals(png(i - 1)), `Missing change on frame ${i} in ${frames}`);
}
