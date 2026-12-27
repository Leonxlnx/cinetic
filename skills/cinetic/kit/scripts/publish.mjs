#!/usr/bin/env node
// publish.mjs: post the finished master to social networks through Upload-Post (optional; only when the user asks).
//
//   node scripts/publish.mjs [out/main.mp4] --to x,linkedin,youtube --title "..." [--text "..."] [--dry-run] [--yes]
//        [--at 2026-12-03T09:00 [--tz Europe/Madrid]] [--youtube-privacy private|unlisted|public]
//        [--tiktok-privacy SELF_ONLY|...] [--first-comment "..."] [--ai-label] [--user <profile>]
//        Without --yes it prints what would be posted (networks, title, text, YouTube privacy, date) and sends nothing:
//        show that to the user and run again with --yes only when they say so. --dry-run also prints every form field
//        and never sends, even with --yes. YouTube is private unless --youtube-privacy says otherwise.
//        A music credit the licence requires (public/music/music.json, the tracks CREDITS.md lists) is added to the text.
//   node scripts/publish.mjs --status <request_id | job_id>
//        where a post is now, by the id an earlier run printed.
//
// Needs UPLOAD_POST_API_KEY (an Upload-Post API key) and UPLOAD_POST_USER (the profile whose accounts post) in the
// environment; without them nothing is sent. Every run of the same file, text and networks has the same request id,
// and the API treats a repeat as the same post, so running it twice never posts twice. No packages: fetch and
// FormData from Node 22. See references/publish.md.
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

export const API = 'https://api.upload-post.com';
// networks a launch film can go to, and the ones whose post text is the title (the rest read description)
export const NETWORKS = ['x', 'linkedin', 'youtube', 'threads', 'tiktok', 'instagram', 'facebook', 'bluesky'];
const CAPTION = new Set(['x', 'threads', 'tiktok', 'instagram', 'bluesky']);
// only these answers are a refusal; anything else (5xx, a cut connection, a reply that is not JSON) may have posted
const REJECTED = new Set([400, 401, 403, 422]);
const FINAL = new Set(['completed', 'failed']);
const KNOWN = new Set(['pending', 'queued', 'processing', 'in_progress', 'completed', 'failed']);

export function parseArgs(argv) {
  const o = { to: [], positional: [] };
  const valued = ['to', 'title', 'text', 'at', 'tz', 'youtube-privacy', 'tiktok-privacy', 'first-comment', 'user', 'status'];
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (!a.startsWith('--')) { o.positional.push(a); continue; }
    const k = a.slice(2);
    if (valued.includes(k)) {
      const v = argv[++i];
      if (v === undefined) throw new Error(`--${k} needs a value`);
      if (k === 'to') o.to = v.split(',').map((s) => s.trim().toLowerCase()).filter(Boolean);
      else o[k.replace(/-(\w)/g, (_, c) => c.toUpperCase())] = v;
    } else if (['yes', 'dry-run', 'ai-label'].includes(k)) {
      o[k.replace(/-(\w)/g, (_, c) => c.toUpperCase())] = true;
    } else {
      throw new Error(`unknown option ${a}`);
    }
  }
  o.file = o.positional[0] ?? 'out/main.mp4';
  return o;
}

// the credit a track's licence asks for (CC BY): from public/music/music.json, kept to the tracks CREDITS.md lists
export function readCredits(dir) {
  let music = {};
  try { music = JSON.parse(fs.readFileSync(path.join(dir, 'public', 'music', 'music.json'), 'utf8')); } catch { return []; }
  let credits = null;
  try { credits = fs.readFileSync(path.join(dir, 'CREDITS.md'), 'utf8'); } catch { /* no CREDITS.md yet: credit every track */ }
  const out = Object.values(music).map((t) => (t?.credit ?? '').trim()).filter((c) => c && (credits === null || credits.includes(c)));
  return [...new Set(out)];
}

export function planPost(o, env = process.env, credits = []) {
  const errors = [];
  const warnings = [];
  const to = [...new Set(o.to)];
  if (!to.length) errors.push(`--to names no network (one or more of ${NETWORKS.join(', ')})`);
  for (const p of to) if (!NETWORKS.includes(p)) errors.push(`unknown network "${p}" (use ${NETWORKS.join(', ')})`);
  const title = (o.title ?? '').trim();
  if (!title) errors.push('--title is required (YouTube needs one, and it is the post text where no --text is given)');
  const text = (o.text ?? '').trim();
  const youtubePrivacy = o.youtubePrivacy ?? 'private';
  if (!['private', 'unlisted', 'public'].includes(youtubePrivacy)) errors.push('--youtube-privacy is private, unlisted or public');
  if (o.tz && !o.at) errors.push('--tz needs --at');
  if (o.at && !/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:\d{2})?$/.test(o.at)) errors.push('--at is an ISO date and time, e.g. 2026-12-03T09:00');
  const hasZone = o.at && /(Z|[+-]\d{2}:\d{2})$/.test(o.at);
  if (hasZone && Date.parse(o.at) <= Date.now()) errors.push(`--at ${o.at} is in the past`);
  const tz = o.at && !hasZone ? o.tz ?? Intl.DateTimeFormat().resolvedOptions().timeZone : undefined;
  const user = o.user ?? env.UPLOAD_POST_USER ?? '';
  if (!user) errors.push('no profile: set UPLOAD_POST_USER (or --user) to the Upload-Post profile whose accounts post');
  const credit = credits.join('\n');
  const body = [text, credit].filter(Boolean).join('\n\n');
  const caption = [text || title, credit].filter(Boolean).join('\n\n');
  if (to.includes('youtube') && title.length > 100) warnings.push(`the title is ${title.length} characters; YouTube keeps 100`);
  if (to.includes('x') && caption.length > 280) warnings.push(`the X post is ${caption.length} characters; over 280 it becomes a thread`);
  if (to.includes('x') && /https?:\/\/|www\./.test(caption)) warnings.push('X posts lose their links (Upload-Post strips URLs on X)');
  return { errors, warnings, file: o.file, to, title, text, body, caption, credit, user, at: o.at, tz, youtubePrivacy, tiktokPrivacy: o.tiktokPrivacy, firstComment: o.firstComment, aiLabel: !!o.aiLabel };
}

// the same file, words, networks and date give the same id, so a repeated run is the same post to the API
export async function requestIdFor(plan) {
  const h = crypto.createHash('sha256');
  for await (const chunk of fs.createReadStream(plan.file)) h.update(chunk);
  const { to, title, body, caption, user, at, tz, youtubePrivacy, tiktokPrivacy, firstComment, aiLabel } = plan;
  h.update(JSON.stringify({ to, title, body, caption, user, at, tz, youtubePrivacy, tiktokPrivacy, firstComment, aiLabel }));
  return `cinetic-${h.digest('hex').slice(0, 32)}`;
}

export function formFields(plan, requestId) {
  const f = [['user', plan.user], ...plan.to.map((p) => ['platform[]', p]), ['title', plan.title]];
  if (plan.body) f.push(['description', plan.body]);
  // the caption networks post the title; give them the text (and the credit) when there is one
  if (plan.caption !== plan.title) for (const p of plan.to) if (CAPTION.has(p)) f.push([`${p}_title`, plan.caption]);
  if (plan.to.includes('youtube')) f.push(['privacyStatus', plan.youtubePrivacy]);
  if (plan.to.includes('tiktok') && plan.tiktokPrivacy) f.push(['privacy_level', plan.tiktokPrivacy]);
  if (plan.firstComment) f.push(['first_comment', plan.firstComment]);
  if (plan.aiLabel) f.push(['is_ai_generated', 'true']);
  if (plan.at) f.push(['scheduled_date', plan.at]);
  if (plan.tz) f.push(['timezone', plan.tz]);
  f.push(['async_upload', 'true'], ['request_id', requestId]);
  return f;
}

export function describePlan(plan) {
  const lines = [`publish ${plan.file} (${(fs.statSync(plan.file).size / 1e6).toFixed(1)} MB) as profile "${plan.user}" to ${plan.to.join(', ')}`];
  lines.push(`  title: ${plan.title}`);
  if (plan.to.some((p) => CAPTION.has(p))) lines.push(`  post text (${plan.to.filter((p) => CAPTION.has(p)).join(', ')}): ${plan.caption.replace(/\n/g, ' / ')}`);
  if (plan.body && plan.to.some((p) => !CAPTION.has(p))) lines.push(`  description (${plan.to.filter((p) => !CAPTION.has(p)).join(', ')}): ${plan.body.replace(/\n/g, ' / ')}`);
  if (plan.credit) lines.push(`  music credit added (the licence requires it): ${plan.credit.replace(/\n/g, ' / ')}`);
  if (plan.to.includes('youtube')) lines.push(`  YouTube: ${plan.youtubePrivacy}`);
  if (plan.to.includes('tiktok')) lines.push(`  TikTok: ${plan.tiktokPrivacy ?? "the account's default privacy"}`);
  if (plan.firstComment) lines.push(`  first comment: ${plan.firstComment}`);
  if (plan.aiLabel) lines.push('  labelled as AI-generated where the network supports it');
  lines.push(`  when: ${plan.at ? `${plan.at}${plan.tz ? ` (${plan.tz})` : ''}` : 'now'}`);
  for (const w of plan.warnings) lines.push(`  WARN ${w}`);
  return lines.join('\n');
}

const sleepMs = (ms) => new Promise((r) => setTimeout(r, ms));
const readJson = async (res) => { try { return JSON.parse(await res.text()); } catch { return null; } };

// one look at the status endpoint: { status, data } or { status: 'unreachable' } when it cannot be read
export async function lookup(id, { key, fetch = globalThis.fetch, byJob = false }) {
  try {
    const res = await fetch(`${API}/api/uploadposts/status?${byJob ? 'job_id' : 'request_id'}=${encodeURIComponent(id)}`, {
      headers: { Authorization: `Apikey ${key}` },
      signal: AbortSignal.timeout(30_000),
    });
    const data = await readJson(res);
    if (res.status === 404 || data?.status === 'not_found') return { status: 'not_found', data };
    if (!res.ok || !data || !KNOWN.has(data.status)) return { status: 'unreachable', data };
    return { status: data.status, data };
  } catch (e) {
    return { status: 'unreachable', error: e };
  }
}

// polls until the post finishes or waitMs runs out; a post that cannot be seen within `confirm` looks is `unknown`
async function follow(id, { key, fetch, sleep, pollMs, waitMs, byJob = false, confirm = Infinity, at }) {
  const end = Date.now() + waitMs;
  let seen = false;
  let misses = 0;
  for (;;) {
    const r = await lookup(id, { key, fetch, byJob });
    if (KNOWN.has(r.status)) {
      seen = true;
      if (FINAL.has(r.status)) return { state: r.status, id, data: r.data };
      // a scheduled post that the API has: it runs at its date, nothing to wait for
      if (at) return { state: 'scheduled', id, jobId: r.data?.job_id ?? id, at, data: r.data };
    } else if (!seen && ++misses >= confirm) {
      return { state: 'unknown', id, data: r.data };
    }
    if (Date.now() + pollMs > end) return { state: seen ? 'in_progress' : 'unknown', id, data: r.data };
    await sleep(pollMs);
  }
}

// sends the post once; never resends. Returns { state: completed | failed | scheduled | in_progress | rejected | unknown }
export async function publish(plan, { key, fetch = globalThis.fetch, sleep = sleepMs, pollMs = 10_000, waitMs = 15 * 60_000 } = {}) {
  if (!key) throw new Error('UPLOAD_POST_API_KEY is not set: nothing was sent');
  const id = await requestIdFor(plan);
  const form = new FormData();
  for (const [k, v] of formFields(plan, id)) form.append(k, v);
  form.append('video', await fs.openAsBlob(plan.file, { type: 'video/mp4' }), path.basename(plan.file));
  let res = null;
  let data = null;
  try {
    res = await fetch(`${API}/api/upload`, {
      method: 'POST',
      headers: { Authorization: `Apikey ${key}`, 'Idempotency-Key': id, 'User-Agent': 'cinetic-film/2 (publish)' },
      body: form,
    });
    data = await readJson(res);
  } catch { /* the connection broke: the post may exist, so look it up below */ }
  if (res && REJECTED.has(res.status)) return { state: 'rejected', id, http: res.status, message: data?.message ?? data?.error ?? `HTTP ${res.status}`, data };
  if (res && res.status === 429) return { state: 'rejected', id, http: 429, message: data?.message ?? 'the plan limit is reached', data };
  // an upload now also answers with a job id; only a post given a date is left to run on its own
  if (res?.ok && data?.job_id && plan.at) return { state: 'scheduled', id, jobId: data.job_id, at: data.scheduled_date ?? plan.at, data };
  // a clean answer: follow it; anything else: look it up by our own id a few times before calling it unknown
  const clean = res?.ok && data && data.success !== false;
  return follow(data?.request_id ?? id, { key, fetch, sleep, pollMs, waitMs, confirm: clean ? Infinity : 3, at: plan.at });
}

export function report(r) {
  const lines = [];
  const results = Array.isArray(r.data?.results) ? r.data.results : [];
  if (r.state === 'rejected') lines.push(`refused (HTTP ${r.http}): ${r.message}. Nothing was posted.`);
  else if (r.state === 'scheduled') lines.push(`scheduled for ${r.at}: job ${r.jobId} (check it: node scripts/publish.mjs --status ${r.jobId})`);
  else if (r.state === 'unknown') lines.push(`unknown: the post may or may not exist. Do not publish again; check it with node scripts/publish.mjs --status ${r.id} (or the Upload-Post dashboard).`);
  else if (r.state === 'in_progress') lines.push(`still posting: check it later with node scripts/publish.mjs --status ${r.id}`);
  else lines.push(`${r.state}: ${r.id}`);
  for (const x of results) {
    // TikTok gives the link a few minutes after the post; until then its post id
    const where = x.post_url ?? x.url ?? (x.platform_post_id ? `(post id ${x.platform_post_id})` : '');
    const why = x.success ? '' : (x.error_message ?? x.error ?? x.message ?? '');
    const state = x.skipped ? 'skipped (no account connected)' : x.success ? `ok ${where}` : ['queued', 'processing', 'retryable'].includes(x.status) ? x.status : `failed ${why}`;
    lines.push(`  ${String(x.platform).padEnd(10)} ${state}`.trimEnd());
  }
  return lines.join('\n');
}

async function main() {
  let o;
  try { o = parseArgs(process.argv.slice(2)); } catch (e) { console.error(e.message); process.exit(64); }
  const key = process.env.UPLOAD_POST_API_KEY;
  if (o.status) {
    if (!key) { console.error('UPLOAD_POST_API_KEY is not set'); process.exit(2); }
    // an id from an upload is a request id, one from a scheduled post a job id: try the first, then the second
    let r = await lookup(o.status, { key });
    if (r.status === 'not_found') r = await lookup(o.status, { key, byJob: true });
    console.log(report({ state: r.status === 'unreachable' ? 'unknown' : r.status, id: o.status, data: r.data }));
    return;
  }
  if (!fs.existsSync(o.file)) { console.error(`${o.file} not found: render the master first (node scripts/frames.mjs final)`); process.exit(1); }
  const plan = planPost(o, process.env, readCredits(process.cwd()));
  if (plan.errors.length) { for (const e of plan.errors) console.error(`error: ${e}`); process.exit(64); }
  console.log(describePlan(plan));
  if (o.dryRun) {
    const id = await requestIdFor(plan);
    console.log('\ndry run, nothing sent. The request:');
    console.log(`  POST ${API}/api/upload  Authorization: Apikey ***  Idempotency-Key: ${id}`);
    for (const [k, v] of formFields(plan, id)) console.log(`  ${k}: ${String(v).replace(/\n/g, ' / ')}`);
    console.log(`  video: ${plan.file}`);
    return;
  }
  if (!o.yes) {
    console.log('\nnothing sent. Show this to the user; run again with --yes only when they confirm.');
    if (!key) console.log('(UPLOAD_POST_API_KEY is not set: get a key at https://app.upload-post.com and connect the accounts there)');
    return;
  }
  if (!key) { console.error('UPLOAD_POST_API_KEY is not set: nothing was sent'); process.exit(2); }
  const r = await publish(plan, { key });
  console.log(report(r));
  process.exitCode = { rejected: 1, failed: 1, unknown: 3 }[r.state] ?? 0;
}

if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) await main();
