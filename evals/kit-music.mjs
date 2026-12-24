// Run from the repo root with Node 22+, FFmpeg and ffprobe: node --test evals/kit-music.mjs
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';

const command = fileURLToPath(new URL('../skills/cinetic/kit/scripts/frames.mjs', import.meta.url));

test('check compares the available music with its intended window in the rendered film', (t) => {
  const cwd = fs.mkdtempSync(path.join(os.tmpdir(), 'cinetic music '));
  t.after(() => fs.rmSync(cwd, { recursive: true, force: true }));
  const source = path.join(cwd, 'src', 'films', 'main');
  fs.mkdirSync(source, { recursive: true });
  fs.mkdirSync(path.join(cwd, 'public'));
  const make = (input, ...args) => execFileSync('ffmpeg', ['-v', 'error', '-f', 'lavfi', '-i', input, ...args], { cwd });
  make('sine=frequency=440:duration=2', '-c:a', 'pcm_s16le', 'public/bed.wav');

  const check = (fps, timing) => {
    const video = `test-${fps}.mp4`;
    if (!fs.existsSync(path.join(cwd, video))) {
      make(`testsrc2=size=160x90:rate=${fps}:duration=4`, '-an', '-c:v', 'libx264', '-threads', '2', video);
    }
    fs.writeFileSync(path.join(source, 'Film.tsx'), `export const Film = () => <Music src="bed.wav" ${timing} />;`);
    const output = execFileSync(process.execPath, [command, 'check', video, '--format', 'sting', '--silent'], {
      cwd, encoding: 'utf8',
    });
    assert.match(output, /stillness/);
    return output.split(/\r?\n/).find((line) => line.includes('music: bed.wav')) ?? '';
  };

  // A two-second bed starting at frame 60 covers the cut at 30 fps but not at 60 fps.
  assert.equal(check(30, 'startFrom={0} enterAt={60}'), '');
  assert.match(check(60, 'startFrom={0} enterAt={60}'), /runs out at 3\.0 s/);
  assert.equal(check(24, 'startFrom={0.5} enterAt={60}'), '');
  assert.match(check(60, ''), /runs out at 2\.0 s/);
  assert.equal(check(60, 'startFrom={0} endAt={120}'), '');
  assert.equal(check(60, 'endAt={144}'), ''); // the existing 400 ms tolerance
  assert.match(check(60, 'endAt={145}'), /needed until 2\.4 s/);
  // The same window three frames later: the tolerance does not move with the entry.
  assert.equal(check(60, 'enterAt={3} endAt={147}'), '');
  assert.match(check(60, 'enterAt={3} endAt={148}'), /runs out/);
  assert.match(check(60, 'endAt={180}'), /runs out at 2\.0 s/);
  assert.equal(check(60, 'startFrom={0} enterAt={T.intro}'), '');
  assert.equal(check(60, 'startFrom={offset}'), '');
  assert.equal(check(60, 'startFrom={0} endAt={T.fade}'), '');
  assert.equal(check(60, 'startFrom = {.5} enterAt = {150}'), '');
  assert.equal(check(60, '{...timing}'), '');
});
