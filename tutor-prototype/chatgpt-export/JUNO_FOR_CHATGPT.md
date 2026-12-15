# Juno: full project briefing

Prepared on 28 November 2026 to hand the Juno project to another AI assistant (ChatGPT) with everything known so far. Read all of it before changing anything. The code is in the attached `juno-code.zip`; `README.md` inside it is the detailed developer reference, one section per shipped feature.

## 1. What Juno is

Juno is S&R Spain's voice-first English tutor for adult Spanish speakers. A student opens a web page, talks to Juno for a 6- or 10-minute class, gets at most one spoken correction per reply, and receives session notes at the end. It follows the S&R Tutor Playbook: correction tiers, A2–C1 level adaptation, a session arc, an end-of-call report and per-student memory.

- **Owner:** Carlos Salazar, ESL coach and founder of S&R Spain (Castilla y León). Not a programmer: he deploys on Render by following step-by-step instructions, and tests in real classes. Explain changes in plain language and give him a short test list after each one.
- **Users:** a small group of real adult students (A2–B2), mostly on phones. Real student data lives in his Google Drive, never in the repository.
- **Competitor:** Loora (loora.com), an AI English tutor app with fluid, real-time voice. Carlos wants Juno to feel "up and running like Loora".

Three ways to practise:
- **Free talk:** open conversation with a time limit (6 or 10 minutes, or no limit).
- **Business English:** role-plays. There are 99 of them across 11 sector packs in `scenarios.json`, each built on one target expression.
- **Structured class:** a fixed six-part class (warm-up, basics, vocabulary review, grammar point, practice, wrap-up) with no time limit. Students say they like it best.

## 2. Where everything lives

| What | Where |
|---|---|
| Code | GitHub repository `srspain-english/Loora-Weekly-Challenge`, folder `tutor-prototype/` |
| Live branch | `claude/mila-platform-feasibility-ogq7xo` (Render deploys from it). Latest commit: `5481e12` |
| Other branches | `main` holds an unrelated website. `juno-v2-development` and `feature/juno-3-voice-prototype` appeared in November 2026 and were made outside this work. Check what they contain before merging anything |
| Hosting | Render free web service. Root directory `tutor-prototype`, build command `pip install -r requirements.txt`, start command `python3 web.py`. The free tier sleeps when unused, so the first visit after a quiet spell takes 30–60 s (the page says "Juno is waking up") |
| Database | Free Neon Postgres project, set with `JUNO_DATABASE_URL`. It holds students, saved classes, limits, spend, memory and feedback. Without it, data lives in local files that every deploy wipes |
| Model | Anthropic Claude API, key set with `ANTHROPIC_API_KEY`. Claude Sonnet 5.5 (`claude-sonnet-5-5`) runs conversation turns; Claude Opus 5 (`claude-opus-5`) writes the end-of-class report |
| Logs | Render log viewer: one JSON line per turn with token counts and cost (never transcript text or names), plus timing lines such as `[juno] turn timing: database 0.21 s · AI 1.84 s · total 2.10 s` |

### Environment variables (set on Render)

| Variable | Needed? | Purpose |
|---|---|---|
| `ANTHROPIC_API_KEY` | Yes | Model access |
| `JUNO_ACCESS_PASSPHRASE` | Yes | Shared code students type; the server refuses to start deployed without it |
| `JUNO_DATABASE_URL` | Strongly recommended | Neon Postgres address |
| `JUNO_ADMIN_CODE` | Optional | Turns on the teacher page at `/admin` |
| `JUNO_DAILY_COST_CEILING_USD` | Default 5.00 | Emergency brake: once the whole site has spent this much in a day, no new classes start for anyone |
| `JUNO_MAX_CALLS_PER_DAY`, `JUNO_MAX_TURNS_PER_CALL` | Defaults 6 and 40 | Limits per student |
| `RESEND_API_KEY`, `JUNO_EMAIL_FROM`, `JUNO_EMAIL_REPLY_TO`, `JUNO_CRON_SECRET`, `JUNO_PUBLIC_URL` | Optional | Email reminders, off until set. An outside hourly timer such as cron-job.org must call `POST /api/cron/reminders` with the header `X-Cron-Secret` |
| `JUNO_STREAM_REPLIES` | Default on | Kill switch. `off` makes Juno wait for the whole reply before speaking (the old behaviour) |
| `JUNO_TURN_THINKING` | Default off | `on` brings back the model's thinking step in conversation turns (slower) |
| `JUNO_TURN_MODEL` | Default `claude-sonnet-5-5` | Swaps the conversation model |

Never paste real key values into a chat. Placeholders are fine.

## 3. How the code is built

Deliberately small. It has no framework and no build step.

- `web.py` (about 3,700 lines) holds the HTTP server (Python standard library `http.server`, `ThreadingHTTPServer`) and the whole web page. The HTML, CSS and JavaScript are one Python string, `INDEX_HTML`.
- `tutor.py` builds the system prompt and makes the model calls. It holds the end-of-class report (a forced tool call returning structured JSON) and student memory. It also runs as a terminal chat: `python3 tutor.py --mode free`.
- `store.py` covers the database: SQLite locally, Postgres in production, with the same code for both. Identities are random `stu_…` ids, never names. It also holds limits, spend, saved transcripts and idempotency keys.
- The reminder code is split three ways. `reminders.py` holds the reminder rules and the suggested WhatsApp messages for the teacher. `autoreminders.py` holds the hourly email run. `emailer.py` sends the email (Resend).
- `scenarios.json` holds the Business English packs. A new sector is added as data, with no code change.
- `static/` holds the app icons. The page is an installable web app with a manifest and a service worker.
- `tests/` holds 249 automated tests that need no API key, because the model is faked.

The important behaviour, in order of a class:
1. The student signs in with the passphrase and a personal code (for example `SANDRA-1234`). The code works on any device and carries their memory.
2. `/api/start` builds the system prompt in two halves. The first is a cached half, identical for every student at a level, which saves about 70% of the cost. The second is a per-student half: memory, mode, scenario, grammar point. Juno then opens by saying what was worked on last time.
3. Voice is the browser's own Web Speech API: recognition for the student, speech synthesis for Juno. It is free but varies by device. Chrome, Brave and Edge work best; Safari and iPhone are patchier, and "Type instead" is always there.
4. Each answer goes to `/api/message`. The reply streams back as one JSON line per finished sentence (NDJSON). The browser speaks each sentence as it arrives.
5. Every turn is saved. A closed tab or a server restart loses nothing, and a retried send never duplicates a turn.
6. When the class ends, Opus writes the session notes: "You said / Better English", pronunciation cues with IPA, word traps, what went well, homework, and CEFR estimates for four skills. Memory is updated, and the Progress screen shows a level once two well-evidenced classes exist.

Screens: Today, Practice, Progress and Notes tabs. The class screen is dark, with an orb that shows a microphone (your turn), a speaker (Juno talking) or three dots (thinking), plus a Spanish line under each label.

## 4. What students and the teacher have told us, and what was done

Most of the work came from real classroom feedback. Keep these lessons; several were learned the hard way.

| Feedback | What was done |
|---|---|
| "Te corrige todo, no acabas siendo fluido". Business English corrected far more than Free talk | One correction rule for every mode: out loud, only meaning-breaking or tense/person mistakes, at most one per reply. Everything else goes to the report (`CORRECTION_LIMIT` in `tutor.py`) |
| Replies felt slow. A student measured about 7 s, 4 of them Juno waiting on purpose | Faster conversation model, no thinking step, prompt caching, and replies spoken sentence by sentence as they stream |
| "No entiendo cuándo tengo que hablar yo y cuándo habla la máquina" (JADomingo) | Distinct orb icons per state, Spanish sub-labels, and Juno always ends a reply with a clear question |
| Marta: "I don't have enough time to answer if I am thinking" | The default wait is now a flat 4 seconds. The 1.5 s shortcut for complete-sounding sentences is a separate "Quick" option. Students who pause a lot should pick "8 seconds" or "Until I tap" |
| Marta: a teacher's prompt ("ask me 5 questions about…") turned Free talk into question, answer, next question | Free talk now reacts and asks follow-ups before moving on (`FREE_TALK_DEPTH` in `tutor.py`). Not yet confirmed that she typed the prompt into Juno rather than another app |
| The mic cut students off at short pauses (worse on iPhone/Safari) | Juno restarts listening and stitches the pieces into one answer. Several earlier attempts were reverted; the history is in the git log |
| The Mac voice sounded "like Stephen Hawking" | Voice picker skips macOS novelty voices and prefers natural/enhanced ones |
| Paid server voice (ElevenLabs, Google Cloud) | Tried and removed: an extra key, a bill per character and quotas a single class could exhaust. If revisited, a server voice must fall back to the browser voice, never to silence |
| Students wanted word meanings | Tap any word Juno says for its Spanish meaning, an example and audio |
| Juno read asterisks aloud | Markdown is stripped before speaking |

## 5. Rules for working on this code

- **Run the tests before every push:** `python3 -m unittest discover -s tests` from `tutor-prototype/`. Every change adds tests and a `###` section to `README.md`.
- **Two traps in `web.py`.** The page script is inside a normal Python string, so a JavaScript `\n` must be written `\\n` or Python turns it into a real line break and breaks the page. A test runs `node --check` on the script to catch this.
- **SVG icons:** setting `.hidden` on an `<svg>` element does nothing. Use `toggleAttribute('hidden', …)`.
- **Never put student data in logs**, the repository or the cached half of the prompt.
- **Keep the cached half byte-identical per level.** Anything per-student or per-call put into `stable_prefix()` silently multiplies the bill. `tests/test_caching.py` guards this.
- **Prefer kill switches** (an environment variable) for risky behaviour changes, so Carlos can undo them on Render without code.
- **Don't delete or rewrite** another person's branches.

## 6. Known issues

- Browser voices vary by device. This is the main reason Juno feels less polished than Loora.
- On the Render free tier, the first visit after a quiet spell takes 30–60 s.
- The shared passphrase still lets anyone who has it start as a new student. Personal codes exist; retiring the passphrase is Carlos's call.
- Running the test suite against a local Postgres can hit a `DuplicateColumn` race in the schema migration. This is not seen in production; SQLite, the default for tests, is fine.
- Pronunciation is not rated, because the browser only hands over text.
- The streaming reply has not yet been confirmed in a real class on Render. If something in front of Render buffers responses, the speed-up silently disappears.

## 7. The "like Loora" decision (open)

**Option 1 is shipped and free:** Juno speaks each sentence as it is written. Judge it in real classes first.

**Option 2 is not started:** replace the browser voice with paid real-time services. Prices come from third-party write-ups dated August–November 2026, not the vendors' own pages, so confirm them on the official pricing pages before budgeting. The costs below are for a 10-minute class, excluding the Claude model.

| Route | Per class | Per month (20 students × 3 classes a week) | Effort |
|---|---|---|---|
| A. Build it: LiveKit + Deepgram speech-to-text + Cartesia or Deepgram Aura-2 voice | $0.30–0.40 | $20–25 | 3–5 weeks |
| A with ElevenLabs voices | about $1.00 | about $60 | Same |
| B. Deepgram Voice Agent API, keeping Claude as the brain (recommended start) | about $0.65 | about $40 | 1–2 weeks |
| C. ElevenLabs Agents / Retell / Vapi | $0.80–3.60 | $50–220 | About 1 week each; Retell and Vapi are built for phone calls |

Unit prices: Deepgram Nova-3 streaming $0.0077/min, AssemblyAI streaming $0.0025/min, Cartesia about $0.03–0.04/min of audio, Deepgram Aura-2 $0.03 per 1,000 characters, ElevenLabs about $0.17/min, LiveKit or Pipecat hosting $0.01/min, Deepgram Voice Agent $0.075/min ($0.050 when bringing your own model and voice). Loora charges about $10–15 a month per student.

Route B needs a persistent WebSocket connection, which means a different server from today's `http.server`. That is the real work. Everything else (prompts, memory, reports, teacher page, progress) stays as it is.

## 8. Next steps

1. Confirm in real classes that the streaming reply and the new 4-second wait help, especially Marta's.
2. Ask Marta where she typed the teacher's prompt.
3. Decide on option 2. If yes, prototype route B behind a feature flag that falls back to the browser voice.
4. Fix the Postgres test race.
5. Consider a paid Render instance (no wake-up delay) and retiring the shared passphrase.
