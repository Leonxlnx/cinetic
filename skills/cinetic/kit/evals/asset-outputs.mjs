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

test('a sheet cannot replace a clip after extracting its frames', (t) => {
  const dir = fixture(t);
  const src = path.join(dir, 'source.mp4');
  const before = fs.readFileSync(src);
  fs.linkSync(src, path.join(dir, 'sheet.png'));
  for (const args of [[], ['--out', 'source.mp4'], ['--out', 'file:source.mp4'], ['--out', 'file:sheet.png']]) {
    const r = run(dir, 'sheet', 'source.mp4', ...args);
    assert.deepEqual(fs.readFileSync(src), before);
    assert.notEqual(r.status, 0);
    assert.match(r.stderr, /overwrite.*source\.mp4/);
  }
});

test('a file: sheet creates the local folder and keeps percent signs literal', (t) => {
  const dir = fixture(t);
  const out = '校对/take%02d.png';
  const r = run(dir, 'sheet', 'source.mp4', '--out', `file:${out}`);
  assert.equal(r.status, 0, r.stderr);
  assert.ok(fs.statSync(path.join(dir, out)).size > 0);
  assert.ok(!fs.existsSync(path.join(dir, 'file:校对')));
});

test('a sheet refresh writes the literal filename without touching a numbered input', (t) => {
  const dir = fixture(t);
  const src = path.join(dir, 'source.mp4');
  const before = fs.readFileSync(src);
  fs.linkSync(src, path.join(dir, 'take01.png'));
  for (let i = 0; i < 2; i++) {
    const r = run(dir, 'sheet', 'source.mp4', '--out', 'take%02d.png');
    assert.equal(r.status, 0, r.stderr);
    assert.deepEqual(fs.readFileSync(src), before);
    assert.ok(fs.statSync(path.join(dir, 'take%02d.png')).size > 0);
  }
});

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

test('pending grades respect the destination volume’s filename rules', (t) => {
  const dir = fixture(t);
  fs.mkdirSync(path.join(dir, 'alt'));
  for (const [first, second] of [['Shot', 'shot'], ['Café', 'Cafe\u0301'], ['K', 'K']]) {
    const left = first + '.mp4', right = 'alt/' + second + '.mp4';
    fs.copyFileSync(path.join(dir, 'source.mp4'), path.join(dir, left));
    fs.copyFileSync(path.join(dir, 'source.mp4'), path.join(dir, right));
    const alias = fs.existsSync(path.join(dir, second + '.mp4'));
    const out = path.join(dir, first + '-grades');
    const r = run(dir, 'grade', left, right, '--out', out);
    if (alias) {
      assert.notEqual(r.status, 0);
      assert.match(r.stderr, /same output/);
    } else {
      assert.equal(r.status, 0, r.stderr);
    }
    assert.equal(fs.readdirSync(out).length, alias ? 0 : 2);
  }
});

test('two names for one directory cannot hide a shared destination', (t) => {
  const dir = fixture(t);
  fs.copyFileSync(path.join(dir, 'source.mp4'), path.join(dir, 'second.mp4'));
  const target = path.join(dir, 'grades');
  fs.mkdirSync(target);
  for (const stem of ['source', 'second']) {
    fs.symlinkSync(target, path.join(dir, stem + '.take'), 'junction');
  }
  const r = run(dir, 'grade', 'source.mp4', 'second.mp4', '--out', '.', '--suffix', 'take/grade');
  assert.notEqual(r.status, 0);
  assert.match(r.stderr, /same output/);
  assert.deepEqual(fs.readdirSync(target), []);
});

test('an offline clip in a folder does not claim a new output', (t) => {
  const dir = fixture(t);
  const target = path.join(dir, 'unmounted', 'clip.mp4');
  fs.symlinkSync(target, path.join(dir, 'offline.mp4'), process.platform === 'win32' ? 'junction' : 'file');
  const sheet = run(dir, 'sheet', '.', '--out', 'proof/sheet.png');
  assert.equal(sheet.status, 0, sheet.stderr);
  assert.match(sheet.stdout, /2 cells \(1 missing\)/);
  fs.copyFileSync(path.join(dir, 'source.mp4'), path.join(dir, 'second.mp4'));
  const grade = run(dir, 'grade', '.', '--out', 'graded');
  assert.equal(grade.status, 0, grade.stderr);
  assert.deepEqual(fs.readdirSync(path.join(dir, 'graded')).sort(), ['second.natural.mp4', 'source.natural.mp4']);
  assert.ok(!fs.existsSync(path.dirname(target)));
});

test('a link to a pending grade cannot replace it', (t) => {
  const dir = fixture(t);
  fs.copyFileSync(path.join(dir, 'source.mp4'), path.join(dir, 'second.mp4'));
  try {
    fs.symlinkSync('source.natural.mp4', path.join(dir, 'second.natural.mp4'));
  } catch (error) {
    if (process.platform === 'win32' && error.code === 'EPERM') return t.skip('file symlinks unavailable');
    throw error;
  }
  const r = run(dir, 'grade', 'source.mp4', 'second.mp4', '--out', '.');
  assert.notEqual(r.status, 0);
  assert.match(r.stderr, /same output/);
  assert.ok(!fs.existsSync(path.join(dir, 'source.natural.mp4')));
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

test('a numbered sibling cannot replace a literal still in a sheet or receive its grade', (t) => {
  const dir = fixture(t);
  const photo = (name, color) => execFileSync('ffmpeg', ['-v', 'error', '-f', 'lavfi', '-i',
    `color=${color}:s=640x360`, '-frames:v', '1', '-update', '1', name], { cwd: dir });
  photo('shot%02d.jpg', 'blue');
  photo('shot01.jpg', 'red');
  const sheet = run(dir, 'sheet', 'shot%02d.jpg');
  assert.equal(sheet.status, 0, sheet.stderr);
  const [sheetRed, , sheetBlue] = execFileSync('ffmpeg', ['-v', 'error', '-i', 'sheet.png',
    '-vf', 'crop=2:2:100:100', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], { cwd: dir });
  assert.ok(sheetBlue > sheetRed);
  photo('shot01.natural.jpg', 'green');
  const original = fs.readFileSync(path.join(dir, 'shot01.natural.jpg'));
  const r = run(dir, 'grade', 'shot%02d.jpg', 'shot01.natural.jpg', '--out', '.', '--strength', '0');
  assert.equal(r.status, 0, r.stderr);
  assert.deepEqual(fs.readFileSync(path.join(dir, 'shot01.natural.jpg')), original);
  const [red, , blue] = execFileSync('ffmpeg', ['-v', 'error', '-f', 'image2', '-pattern_type', 'none',
    '-i', 'shot%02d.natural.jpg', '-vf', 'scale=1:1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], { cwd: dir });
  assert.ok(blue > red);
});

test('the plate and its soft copy stay inside the requested folder', (t) => {
  const dir = fixture(t);
  fs.mkdirSync(path.join(dir, 'take01'));
  const src = path.join(dir, 'take01', 'sky-soft.jpg');
  execFileSync('ffmpeg', ['-v', 'error', '-i', 'source.mp4', '-frames:v', '1', src], { cwd: dir });
  const before = fs.readFileSync(src);
  const r = run(dir, 'plate', 'sky', '--from', src, '--to', 'take%02d');
  assert.equal(r.status, 0, r.stderr);
  assert.deepEqual(fs.readFileSync(src), before);
  assert.deepEqual(fs.readdirSync(path.join(dir, 'take%02d')).sort(), ['sky-soft.jpg', 'sky.jpg']);
});
