// Tests for scripts/publish.mjs. No network: every request goes to a fake fetch.
//   node --test skills/cinetic/kit/test/publish.test.mjs
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { after, test } from 'node:test';
import { formFields, parseArgs, planPost, publish, readCredits, report, requestIdFor } from '../scripts/publish.mjs';

const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'cinetic-publish-'));
const file = path.join(dir, 'main.mp4');
fs.writeFileSync(file, Buffer.from('not really a video'));
after(() => fs.rmSync(dir, { recursive: true, force: true }));
const env = { UPLOAD_POST_USER: 'launch' };
const plan = (args, credits = []) => planPost(parseArgs([file, ...args]), env, credits);
const base = ['--to', 'x,linkedin,youtube', '--title', 'Ledger, in one sentence'];

// a fetch that answers each call from a list ({ status, body } or an Error to throw) and records the calls
function fakeFetch(answers) {
  const calls = [];
  const fn = async (url, init = {}) => {
    calls.push({ url: String(url), init });
    const a = answers[Math.min(calls.length - 1, answers.length - 1)];
    if (a instanceof Error) throw a;
    return new Response(typeof a.body === 'string' ? a.body : JSON.stringify(a.body), { status: a.status });
  };
  fn.calls = calls;
  return fn;
}
const opts = (fetch) => ({ key: 'test-key', fetch, sleep: async () => {}, pollMs: 0, waitMs: 60_000 });
const posts = (fetch) => fetch.calls.filter((c) => c.init.method === 'POST').length;

test('the post: Apikey header, idempotency key, every network, title, private YouTube, async', async () => {
  const p = plan([...base, '--text', 'Books close themselves.']);
  assert.deepEqual(p.errors, []);
  const fetch = fakeFetch([
    { status: 200, body: { success: true, request_id: 'srv-1' } },
    { status: 200, body: { status: 'completed', results: [{ platform: 'x', success: true, post_url: 'https://x.com/i/1' }] } },
  ]);
  const r = await publish(p, opts(fetch));
  assert.equal(r.state, 'completed');
  const [post, poll] = fetch.calls;
  assert.equal(post.url, 'https://api.upload-post.com/api/upload');
  assert.equal(post.init.method, 'POST');
  assert.equal(post.init.headers.Authorization, 'Apikey test-key');
  const form = post.init.body;
  const id = form.get('request_id');
  assert.match(id, /^cinetic-[0-9a-f]{32}$/);
  assert.equal(post.init.headers['Idempotency-Key'], id);
  assert.equal(form.get('user'), 'launch');
  assert.deepEqual(form.getAll('platform[]'), ['x', 'linkedin', 'youtube']);
  assert.equal(form.get('title'), 'Ledger, in one sentence');
  assert.equal(form.get('description'), 'Books close themselves.');
  assert.equal(form.get('x_title'), 'Books close themselves.');
  assert.equal(form.get('privacyStatus'), 'private');
  assert.equal(form.get('async_upload'), 'true');
  assert.equal(form.get('video').name, 'main.mp4');
  assert.equal(form.get('scheduled_date'), null);
  assert.equal(poll.url, 'https://api.upload-post.com/api/uploadposts/status?request_id=srv-1');
  assert.equal(poll.init.headers.Authorization, 'Apikey test-key');
  assert.match(report(r), /x +ok https:\/\/x\.com\/i\/1/);
});

test('a schedule sends date and zone and returns the job without polling', async () => {
  const p = plan([...base, '--at', '2030-01-02T09:00', '--tz', 'Europe/Madrid', '--youtube-privacy', 'unlisted']);
  const fetch = fakeFetch([{ status: 202, body: { success: true, job_id: 'job-9', scheduled_date: '2030-01-02T09:00' } }]);
  const r = await publish(p, opts(fetch));
  assert.equal(r.state, 'scheduled');
  assert.equal(r.jobId, 'job-9');
  assert.equal(fetch.calls.length, 1);
  const form = fetch.calls[0].init.body;
  assert.equal(form.get('scheduled_date'), '2030-01-02T09:00');
  assert.equal(form.get('timezone'), 'Europe/Madrid');
  assert.equal(form.get('privacyStatus'), 'unlisted');
});

test('an upload answered with a job id but no date is followed to the end, not called scheduled', async () => {
  const fetch = fakeFetch([
    { status: 200, body: { success: true, request_id: 'srv-3', job_id: 'job-3' } },
    { status: 200, body: { status: 'processing', results: [{ platform: 'tiktok', status: 'processing', success: false }] } },
    { status: 200, body: { status: 'completed', results: [{ platform: 'tiktok', success: true, post_url: 'https://tiktok.com/@a/video/1' }] } },
  ]);
  const r = await publish(plan(['--to', 'tiktok', '--title', 't']), opts(fetch));
  assert.equal(r.state, 'completed');
  assert.equal(fetch.calls[1].url, 'https://api.upload-post.com/api/uploadposts/status?request_id=srv-3');
  assert.match(report({ state: 'in_progress', id: 'srv-3', data: { results: [{ platform: 'tiktok', status: 'processing', success: false }] } }), /tiktok +processing/);
});

test('a scheduled post whose answer is lost is found by its request id and left to run', async () => {
  const fetch = fakeFetch([{ status: 504, body: 'gateway timeout' }, { status: 200, body: { status: 'pending', job_id: 'job-4' } }]);
  const r = await publish(plan([...base, '--at', '2030-01-02T09:00:00Z']), opts(fetch));
  assert.equal(r.state, 'scheduled');
  assert.equal(r.jobId, 'job-4');
  assert.equal(posts(fetch), 1);
});

test('the same post gives the same request id; other words give another', async () => {
  assert.equal(await requestIdFor(plan(base)), await requestIdFor(plan(base)));
  assert.notEqual(await requestIdFor(plan(base)), await requestIdFor(plan([...base, '--text', 'other'])));
});

test('without a key nothing is sent', async () => {
  const fetch = fakeFetch([{ status: 200, body: {} }]);
  await assert.rejects(publish(plan(base), { fetch }), /UPLOAD_POST_API_KEY is not set/);
  assert.equal(fetch.calls.length, 0);
});

test('a plan without networks, title or profile is refused before anything is sent', () => {
  const p = planPost(parseArgs([file]), {}, []);
  assert.equal(p.errors.length, 3);
  assert.match(plan(['--to', 'myspace', '--title', 't']).errors[0], /unknown network/);
  assert.match(plan([...base, '--youtube-privacy', 'secret']).errors[0], /private, unlisted or public/);
});

for (const status of [400, 401, 403, 422]) {
  test(`HTTP ${status} is a refusal: no status lookup, no second post`, async () => {
    const fetch = fakeFetch([{ status, body: { success: false, message: 'TikTok uploads are not available on the Free plan.' } }]);
    const r = await publish(plan(base), opts(fetch));
    assert.equal(r.state, 'rejected');
    assert.equal(r.http, status);
    assert.equal(fetch.calls.length, 1);
    assert.match(report(r), /Free plan.*Nothing was posted/);
  });
}

test('HTTP 429 shows the plan limit and does not retry', async () => {
  const fetch = fakeFetch([{ status: 429, body: { success: false, message: 'This upload would exceed your monthly limit.' } }]);
  const r = await publish(plan(base), opts(fetch));
  assert.equal(r.state, 'rejected');
  assert.equal(fetch.calls.length, 1);
  assert.match(report(r), /monthly limit/);
});

test('a 5xx is not a failure: the post is looked up by our request id and followed', async () => {
  const fetch = fakeFetch([
    { status: 502, body: '<html>bad gateway</html>' },
    { status: 200, body: { status: 'processing' } },
    { status: 200, body: { status: 'completed', results: [] } },
  ]);
  const r = await publish(plan(base), opts(fetch));
  assert.equal(r.state, 'completed');
  assert.equal(posts(fetch), 1);
  const id = fetch.calls[0].init.body.get('request_id');
  assert.equal(fetch.calls[1].url, `https://api.upload-post.com/api/uploadposts/status?request_id=${id}`);
});

test('a cut connection with no trace of the post is unknown, never resent', async () => {
  const fetch = fakeFetch([new TypeError('fetch failed'), { status: 404, body: { status: 'not_found' } }]);
  const r = await publish(plan(base), opts(fetch));
  assert.equal(r.state, 'unknown');
  assert.equal(posts(fetch), 1);
  assert.equal(fetch.calls.length, 4); // the post, then three looks
  assert.match(report(r), /Do not publish again/);
});

test('a 2xx that is not JSON is looked up, not taken as done', async () => {
  const fetch = fakeFetch([{ status: 200, body: 'ok' }, new TypeError('fetch failed')]);
  const r = await publish(plan(base), opts(fetch));
  assert.equal(r.state, 'unknown');
  assert.equal(posts(fetch), 1);
});

test('a failed post reports each network and why', async () => {
  const fetch = fakeFetch([
    { status: 200, body: { success: true, request_id: 'srv-2' } },
    { status: 200, body: { status: 'failed', results: [{ platform: 'linkedin', success: false, error_message: 'Expired access token' }] } },
  ]);
  const r = await publish(plan(base), opts(fetch));
  assert.equal(r.state, 'failed');
  assert.match(report(r), /linkedin +failed Expired access token/);
});

test('a required music credit goes into the description and every caption', () => {
  fs.mkdirSync(path.join(dir, 'public', 'music'), { recursive: true });
  const credit = '"Track" Kevin MacLeod (incompetech.com) Licensed under Creative Commons: By Attribution 4.0';
  fs.writeFileSync(path.join(dir, 'public', 'music', 'music.json'), JSON.stringify({ bed: { credit }, spare: { credit: '' } }));
  const credits = readCredits(dir);
  assert.deepEqual(credits, [credit]);
  const p = plan([...base, '--to', 'x,youtube', '--text', 'Books close themselves.'], credits);
  const f = Object.fromEntries(formFields(p, 'cinetic-test'));
  assert.equal(f.description, `Books close themselves.\n\n${credit}`);
  assert.equal(f.x_title, `Books close themselves.\n\n${credit}`);
  assert.equal(f.title, 'Ledger, in one sentence');
  // a track CREDITS.md does not list (fetched, then not used) adds nothing
  fs.writeFileSync(path.join(dir, 'CREDITS.md'), '## Sound\n\n- Music: another track\n');
  assert.deepEqual(readCredits(dir), []);
});
