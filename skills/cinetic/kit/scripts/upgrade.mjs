// Run from the installed kit. Never load code or choose an update source from a film's stamp.
import fs from 'node:fs';
import path from 'node:path';
import { kitFiles, kitVersion, STAMP } from './kit-version.mjs';

function snapshot(root, stamped = true) {
  const files = kitFiles(root, true);
  for (const file of ['src/Sheet.tsx', 'src/kit/index.ts', 'scripts/frames.mjs']) {
    if (!files.includes(path.normalize(file))) throw new Error(`Incomplete kit: missing ${file}`);
  }
  const version = kitVersion(root);
  if (stamped) {
    const file = path.join(root, STAMP);
    if (!fs.lstatSync(file).isFile()) throw new Error(`Expected a regular file: ${file}`);
    if (JSON.parse(fs.readFileSync(file, 'utf8')).version !== version.version) {
      throw new Error(`Kit files differ from ${STAMP} in ${root}. Keep your edits and compare with a fresh scaffold.`);
    }
  }
  const data = new Map(files.map((rel) => [rel, fs.readFileSync(path.join(root, rel))]));
  data.set(STAMP, stamped ? fs.readFileSync(path.join(root, STAMP)) :
    Buffer.from(JSON.stringify({ ...version, kit: root }, null, 2) + '\n'));
  return { version: version.version, data };
}

function put(root, rel, bytes) {
  const file = path.join(root, rel);
  fs.mkdirSync(path.dirname(file), { recursive: true });
  const fd = fs.openSync(file, 'wx');
  try {
    fs.writeFileSync(fd, bytes);
  } catch (error) {
    fs.closeSync(fd);
    fs.unlinkSync(file);
    throw error;
  }
  fs.closeSync(fd);
}

export function upgrade(folder, kit, restore, apply) {
  const project = fs.realpathSync(folder);
  if (project === fs.realpathSync(kit)) throw new Error('Choose a film project, not the installed kit.');
  const before = snapshot(project);
  const source = restore ? fs.realpathSync(restore) : kit;
  if (restore) {
    const info = JSON.parse(fs.readFileSync(path.join(source, 'restore.json'), 'utf8'));
    if (info.project !== project || info.after !== before.version) {
      throw new Error('This backup does not match the project and its current kit.');
    }
  }
  if (!restore) {
    const packages = (dir) => {
      const text = fs.readFileSync(path.join(dir, 'package.json'), 'utf8');
      return JSON.parse(text.replace(/^\uFEFF/, ''));
    };
    const current = packages(project), next = packages(kit);
    for (const group of ['dependencies', 'devDependencies']) {
      for (const [name, spec] of Object.entries(next[group] ?? {})) {
        if (current[group]?.[name] !== spec) throw new Error(`Different dependency: ${name}. Compare with a fresh scaffold.`);
      }
    }
  }
  const after = snapshot(source, Boolean(restore));
  if (before.version === after.version) return console.log('Kit is up to date.');

  const changes = [];
  for (const rel of new Set([...before.data.keys(), ...after.data.keys()])) {
    if (rel === STAMP) continue;
    const old = before.data.get(rel), next = after.data.get(rel);
    if (old && next && old.equals(next)) continue;
    changes.push(rel);
    console.log(`${!old ? '+' : !next ? '-' : 'M'} ${rel}`);
  }
  console.log(`${before.version} -> ${after.version}`);
  if (!apply) return console.log('Preview only. Repeat with --apply to write these changes.');

  const backup = fs.mkdtempSync(path.join(path.dirname(project), '.cinetic-backup-'));
  for (const [rel, bytes] of before.data) put(backup, rel, bytes);
  put(backup, 'restore.json', JSON.stringify({ project, after: after.version }));
  console.log(`Backup: ${backup}`);
  const touched = [];
  try {
    for (const rel of [...changes, STAMP]) {
      const file = path.join(project, rel);
      if (before.data.has(rel)) {
        if (!fs.readFileSync(file).equals(before.data.get(rel))) throw new Error(`Changed during upgrade: ${rel}`);
        fs.unlinkSync(file);
        touched.push(rel);
      }
      if (after.data.has(rel)) {
        put(project, rel, after.data.get(rel));
        if (!before.data.has(rel)) touched.push(rel);
      }
    }
    snapshot(project);
  } catch (error) {
    for (const rel of touched.reverse()) {
      fs.rmSync(path.join(project, rel), { force: true });
      if (before.data.has(rel)) put(project, rel, before.data.get(rel));
    }
    throw error;
  }
  console.log('To undo, use new-film.mjs <project> --restore <backup> --apply with the backup above.');
}
