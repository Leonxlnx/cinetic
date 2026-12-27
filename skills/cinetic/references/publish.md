# Publishing: posting the master (optional)

A step after the final, and only when the user asks for it ("post it", "put it on X and LinkedIn", "schedule it for
Tuesday"). Rendering never posts, and a film is never posted to make a point or to test the script. The film is done
when `out/main.mp4`, `CREDITS.md` and the sheet are delivered; publishing is the user's call.

`scripts/publish.mjs` posts the master through [Upload-Post](https://www.upload-post.com), one API for X, LinkedIn,
YouTube, Threads, TikTok, Instagram, Facebook and Bluesky. It uses Node's own `fetch` and `FormData`: no packages.

## What it needs

- `UPLOAD_POST_API_KEY`: an Upload-Post API key (the dashboard has a free tier; TikTok needs a paid plan).
- `UPLOAD_POST_USER`: the Upload-Post profile whose accounts post (or `--user <profile>`). The user connects their
  accounts to that profile in the dashboard; a network with no account connected is skipped, not failed.

Without the key nothing is sent and the rest of the skill works as before. Never write the key into a file of the film.

## The words

The post says what the film says. Take it from what the film already has; never invent a claim, a number or a customer:

- `--title`: the film's claim (the line before the lockup in `BEATS.md`) or the product in one sentence from
  `BRIEF.md`. YouTube shows it as the title (100 characters at most); it is the post text where no `--text` is given.
- `--text`: one to three sentences from `BRIEF.md`: the product, the one promise, the URL. It is the post on X, Threads,
  TikTok, Instagram and Bluesky, and the description on YouTube, LinkedIn and Facebook. X keeps 280 characters (longer
  becomes a thread) and drops every link; put the link in `--first-comment` or leave it to the other networks.
- A music credit the licence requires (CC BY: [assets](assets.md#6-music)) is added to the text on its own, read from
  `public/music/music.json` for the tracks `CREDITS.md` lists. A track whose licence does not cover a public video is
  never posted ([assets](assets.md#6-music)).

A 16:9 film reads small in the TikTok and Instagram feeds; for them, offer the vertical cut
([formats](formats.md#vertical-teaser), "Vertical (9:16)" in SKILL.md) instead of posting the landscape master.

## The flow

1. Write the title and text, then run it without `--yes`. It prints what would be posted and sends nothing:

   ```bash
   node scripts/publish.mjs out/main.mp4 --to x,linkedin,youtube \
     --title "Your books close themselves" --text "Ledger reconciles every account overnight. ledger.example"
   ```

2. Show that plan to the user: the networks, the title, the text, YouTube's privacy and the date. YouTube is `private`
   unless the user asks for `--youtube-privacy unlisted` or `public`; TikTok keeps the account's default unless
   `--tiktok-privacy` names one. `--dry-run` also prints every form field.
3. Only when the user says yes, run the same command with `--yes`. To schedule, add `--at 2026-12-03T09:00` (the
   machine's time zone, or `--tz Europe/Madrid`); the run prints a job id.
4. Report what it prints: a link a network, or why one failed.

`--ai-label` asks each network to label the post as AI-generated; add it when the user wants that disclosure.

## When something goes wrong

- **Refused** (HTTP 400, 401, 403, 422): nothing was posted; the message says why (a wrong key, no profile, TikTok on the
  free plan, a date in the past). Fix it, show the plan again, then run again.
- **429**: the plan's monthly limit; say so, never retry it.
- **unknown** (a 5xx, a cut connection, an answer that is not JSON, and the post cannot be seen afterwards): the post may
  exist. Never run it again to find out: `node scripts/publish.mjs --status <id>` with the id it printed, or the
  Upload-Post dashboard. A run of the same file, words and networks sends the same request id, which the API treats as
  the same post, so a repeat cannot post twice; still, do not repeat on purpose.
- **still posting**: large files and TikTok take minutes; check later with `--status`.
