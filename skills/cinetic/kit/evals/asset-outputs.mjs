// From the kit with FFmpeg and ffprobe on PATH: node --test evals/asset-outputs.mjs
import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import fs from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { test } from 'node:test';

const script = path.resolve('scripts/assets.mjs');
const run = (cwd, ...args) => spawnSync(process.execPath, [script, ...args, '--no-check'], { cwd, encoding: 'utf8' });
const fixture = (t) => {
  const dir = fs.mkdtempSync(path.join(tmpdir(), 'assets-'));
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }));
  execFileSync('ffmpeg', ['-v', 'error', '-f', 'lavfi', '-i', 'color=blue:s=640x360:r=24:d=0.5',
    '-c:v', 'libx264', 'source.mp4'], { cwd: dir });
  return dir;
};

test('a grade cannot replace the next clip in a batch', (t) => {
  const dir = fixture(t);
  const next = path.join(dir, 'source.natural.mp4');
  fs.copyFileSync(path.join(dir, 'source.mp4'), next);
  const before = fs.readFileSync(next);
  const args = ['grade', 'source.mp4', 'source.natural.mp4', '--out', '.'];
  assert.equal(run(dir, ...args, '--dry-run').status, 0);
  const r = run(dir, ...args);
  assert.notEqual(r.status, 0);
  assert.match(r.stderr, /overwrite.*source\.natural\.mp4/);
  assert.deepEqual(fs.readFileSync(next), before);
});

test('a later grade would overwrite a source, even through a hard link', (t) => {
  const dir = fixture(t);
  const src = path.join(dir, 'source.mp4');
  const before = fs.readFileSync(src);
  fs.copyFileSync(src, path.join(dir, 'second.mp4'));
  fs.linkSync(src, path.join(dir, 'second.natural.mp4'));
  const r = run(dir, 'grade', 'source.mp4', 'second.mp4', '--out', '.');
  assert.match(r.stderr, /overwrite.*source\.mp4/);
  assert.notEqual(r.status, 0);
  assert.deepEqual(fs.readFileSync(src), before);
  assert.ok(!fs.existsSync(path.join(dir, 'source.natural.mp4')));
});

test('a soft plate cannot replace its own source', (t) => {
  const dir = fixture(t);
  const src = path.join(dir, 'sky-soft.mp4');
  fs.renameSync(path.join(dir, 'source.mp4'), src);
  const before = fs.readFileSync(src);
  const r = run(dir, 'plate', 'sky', '--from', 'sky-soft.mp4', '--to', '.');
  assert.match(r.stderr, /overwrite.*sky-soft\.mp4/);
  assert.notEqual(r.status, 0);
  assert.deepEqual(fs.readFileSync(src), before);
  assert.ok(!fs.existsSync(path.join(dir, 'sky.mp4')));
});

test('two clips with the same stem cannot silently share one output', (t) => {
  const dir = fixture(t);
  fs.mkdirSync(path.join(dir, 'alt'));
  fs.copyFileSync(path.join(dir, 'source.mp4'), path.join(dir, 'alt', 'source.mp4'));
  const r = run(dir, 'grade', 'source.mp4', 'alt/source.mp4');
  assert.notEqual(r.status, 0);
  assert.match(r.stderr, /same output/);
  assert.ok(!fs.existsSync(path.join(dir, 'graded', 'source.natural.mp4')));
});

test('an existing grade can still be refreshed', (t) => {
  const dir = fixture(t);
  const args = ['grade', 'source.mp4'];
  for (let i = 0; i < 2; i++) {
    const r = run(dir, ...args);
    assert.equal(r.status, 0, r.stderr);
    assert.ok(fs.statSync(path.join(dir, 'graded', 'source.natural.mp4')).size > 0);
  }
});
