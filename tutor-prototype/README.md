# Juno — S&R Tutor Playbook, text prototype

A text-only proof of the teaching brain behind Juno, before any voice
infrastructure gets built. Same rules as the published Tutor Playbook
(correction tiers, A2–C1 level adaptation, session arc, end-of-call report,
student memory) — running in a terminal chat instead of on a call.

The report format is deliberately close to the class recaps S&R already
produces by hand for real students: a "You said / Better English" table,
IPA-annotated pronunciation cues, word traps, a "what went well" section, and
concrete homework — not the more generic report shape from the first draft
of the playbook.

## Setup

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-ant-...   # or `ant auth login`
```

## Run it

```bash
python tutor.py --mode free
python tutor.py --mode business
python tutor.py --mode business --pack general_business
python tutor.py --mode business --scenario start_from_scratch
python tutor.py --mode business --student alex --level B2
```

Also runnable through a browser instead of Terminal — see `web.py`.

Type replies at the `You:` prompt. Type `end` (or `/end`, `quit`, `exit`) to
close the call — Juno gives spoken feedback, then a full class recap prints
to the terminal and gets written back into that student's memory file.

## Files

- `tutor.py` — the whole prototype: system-prompt construction from the
  playbook rules, the conversation loop, and the forced-tool call that
  produces the structured recap at the end.
- `web.py` — the same logic served as a browser page (imports `tutor.py`
  directly). Runs locally with no setup beyond the API key, or deploys to a
  host like Render — see **Deploying it** below. The class screen is
  voice-first: tap the orange mic to speak and what you say is sent when you
  stop (most reliable in Chrome/Brave/Edge; Safari's speech support is
  patchy, and "Type instead" is always there). Juno's replies are read aloud
  by default. **Hands-free** (on by default, remembered per device) switches
  the mic on by itself when Juno finishes; where a browser won't allow that,
  it quietly falls back to tapping. **Pause** stops Juno and the class clock; **Help me** explains
  in Spanish what Juno asked and how to answer, without adding anything to
  the class transcript (capped at 15 per class, since each one is a paid
  request).
- `scenarios.json` — eleven Business English scenario packs, nine role-plays
  each (99 in total), each built on one target expression, each pack
  spanning A2 to C1:

  | Pack | Covers |
  |---|---|
  | **Abadía Retuerta — Hospitality** | The real weekly scripts (`Loora_Abadia_Week4_Business_Fluency.html` in the repo root), reformatted into the template from Playbook §04. Roles name that property directly. |
  | **General Business English** | Common workplace idioms — touch base, push back, circle back. |
  | **Hospitality & Guest Service** | The same trade as the Abadía pack but property-neutral: any hotel, restaurant or guest-facing role. |
  | **Sales & Client Relations** | Winning clients over, following up, negotiating price, closing. |
  | **Meetings & Presentations** | Speaking up, raising a point, getting to the point under time pressure. |
  | **HR & People** | Interviews, workload, disagreement, difficult news. |
  | **Projects & Operations** | Delays, bottlenecks, owning a mistake, refusing to cut corners. |
  | **Industry & Manufacturing** | Breakdowns, capacity, quality standards, streamlining. |
  | **Agriculture & Agrifood** | Seasons, harvests, traceability, weather risk. Several expressions work literally and figuratively at once here. |
  | **Logistics & Supply Chain** | Delays, lost shipments, stock levels, the last mile. |
  | **Motivation & Coaching** | Not a sector but a theme: encouragement, setbacks, overload, reframing failure. |

  Plus the three fluency-push techniques used during the wind-down.

  Adding a sector is data, not code: append a pack to `business_packs` and
  it appears in the CLI's `--pack` and in the web selector automatically.
  `tests/test_scenarios.py` enforces what the rest of the code assumes —
  globally unique scenario ids, no expression taught twice across packs,
  every field filled, CEFR levels the prompt builder actually knows.
- `data/students/*.json` — student memory records. `alex.json` is a
  synthetic demo profile — deliberately not modeled on a real S&R student,
  since real student data lives in your Drive, not in this repo.

## Deploying it (Render)

`web.py` runs locally with no changes. To put it on a real URL you can share:

1. Go to **render.com**, sign up, and connect your GitHub account.
2. **New → Web Service**, pick this repo (`Loora-Weekly-Challenge`).
3. **Root Directory**: `tutor-prototype`
4. **Build Command**: `pip install -r requirements.txt`
5. **Start Command**: `python3 web.py`
6. Under **Environment**, add these variables:
   - `ANTHROPIC_API_KEY` — your key
   - `JUNO_ACCESS_PASSPHRASE` — a code your students will type before they can use it. **Required** — `web.py` refuses to start deployed without one, since an unprotected public URL means anyone who finds it spends your API credit with no limit.
7. Deploy. Render gives you a URL like `https://juno-xxxx.onrender.com`.

Render's free tier spins the server down after inactivity — the first request
after a quiet period takes 30–60 seconds to wake up. The page now says so
while it happens, and tells that apart from being offline or a real error.

### Optional environment variables

All have working defaults; set them only to tighten something.

| Variable | Default | What it does |
|---|---:|---|
| `JUNO_MAX_TURNS_PER_CALL` | 40 | Messages in one class before it asks the student to wrap up. |
| `JUNO_MAX_CALLS_PER_DAY` | 6 | Classes per student per day. |
| `JUNO_MAX_TRANSCRIPT_CHARS` | 120000 | Length ceiling on one class. |
| `JUNO_MAX_MESSAGE_CHARS` | 4000 | Longest single message accepted. |
| `JUNO_DAILY_COST_CEILING_USD` | 5.00 | **Emergency brake.** Once the whole deployment has spent this in a day, no new classes start for anyone. |
| `JUNO_SESSION_COST_WARN_USD` | 1.00 | Logs a warning past this much in one session. |
| `JUNO_ADMIN_CODE` | unset | Switches on the private teacher page at `/admin`, behind this code: create a personal code for a new student, or give one to an existing student, and see who has one. A student types their code in the setup screen and keeps their history on any device. Unset, the page does not exist. |
| `JUNO_DATABASE_URL` | unset | A Postgres address (for example a free Neon project). When set, **everything lives there** - students, saved classes, limits, spend, each student's memory and feedback - and survives deploys, with no paid Render disk. Unset, Juno uses local files as before. |
| `JUNO_DATA_DIR` | `data` | Folder for everything Juno keeps: the database, each student's memory (`students/`), and feedback. Set it to a persistent disk's mount path when deployed. |
| `JUNO_DB_PATH` | `<JUNO_DATA_DIR>/juno.db` | Overrides just the database location. Normally leave unset. |

### Migration (automatic, and non-destructive)

On first boot after this change, each `data/students/<name>.json` is given a
real student id and its memory **copied** to `<new id>.json`. The original
files are left byte-for-byte where they are, so nothing is lost if something
about the migration turns out to be wrong, and re-running is a no-op. Each
migration prints a line naming the old and new ids.

Nothing to run by hand; nothing to undo.

### What survives a restart, and what doesn't

**Short version:** set `JUNO_DATABASE_URL` (a free Neon database works) and nothing is lost on deploys. The rest of this section describes running without it.

Server state — identities, limits, saved classes, spend — lives in SQLite at
`data/juno.db`, so it survives the process being restarted, which is what
normally happens when the free tier idles out and wakes back up.

Without a persistent disk it does **not** survive a redeploy: every deploy
starts from an empty `data` folder, which wipes saved classes, limits, spend,
student memory and feedback. Render's free tier can't have a disk.

To keep it, put the service on a paid instance type, add a disk under the
service's **Disks** page (mount path `/opt/render/project/src/storage`,
1 GB is plenty), and set `JUNO_DATA_DIR=/opt/render/project/src/storage`.
A service with a disk can't run more than one instance, and deploys have a
few seconds of downtime while the disk moves to the new instance.

## What a call costs

Every student message spends your Anthropic credit. A rough sizing, from
measured prompt lengths rather than real invoices — a 20-turn call is around
71k input tokens and 3.8k output, because each turn resends the system
prompt and the whole transcript so far:

| | Per call | 40 calls |
|---|---:|---:|
| Opus 5, uncached | $0.45 | ~$18 |
| **Opus 5, cached (current)** | **$0.13** | **~$5** |

Prompt caching (`tutor.cacheable_system`, plus top-level `cache_control` at
each call site) is what closes that gap: a cache read costs a tenth of a
fresh read, and the repeated prefix is most of a call's tokens. It changes
nothing about the teaching — same model, same prompt, same replies.

It is also **silent when it breaks**: no error, no behaviour change, just a
bill several times larger. `tests/test_caching.py` asserts the conditions it
depends on — the markers are actually sent, the system prompt stays
byte-identical across turns, the transcript only ever grows, and the prompt
clears the model's minimum cacheable length.

Two levers deliberately not pulled, both yours to decide:

- **A cheaper model.** `tutor.MODEL` is `claude-opus-5`. Sonnet 5 would cost
  roughly $0.18 a call uncached, Haiku 4.5 about $0.09 — but unlike caching,
  that trades away correction quality, which is the whole point of the tool.
- **A real spend limit.** `MAX_CALLS_PER_SESSION` is per browser cookie, so
  clearing cookies resets it, and one passphrase is shared by every student.
  Fine for a pilot with people you know; not a cap.

## Juno's voice

Juno speaks through the browser's own speech engine — no API key, no
account, nothing to configure or pay for. Its quality is whatever voices
the student's operating system ships, which is the honest trade: good on a
Mac, plainer on a stock Windows machine.

`pickVoice()` works down a list of voices known to sound natural, then any
labelled Enhanced/Premium/Natural, then any cloud voice, then the system
default. It skips macOS's novelty voices (Albert, Zarvox, Trinoids and
friends) explicitly — those sort near the top of what `getVoices()` returns
and, before they were excluded, were what "it sounds like Stephen Hawking"
meant on a Mac in both Safari and Brave, which share the system voice list.

A paid server-side voice (ElevenLabs, Google Cloud) was tried and removed:
it added an API key, a bill per character, and a quota small enough that a
single class exhausts it, in exchange for a nicer voice on a tool whose
value is in the corrections. If it's ever revisited, the thing to keep in
mind is that a server voice must degrade to this one rather than to
silence.

## Students, limits, and saved classes

`store.py` holds the server-side state the browser used to be trusted with.

**Identity is not the name.** A student is a random `stu_…` id; the name they
type is only a label. So two students called Maria never share a memory
record, and one student retyping her own name keeps hers. Identity is
resolved from, in order: an individual access code, a year-long cookie, or a
new record.

**Individual codes** are the way off a single shared passphrase. The schema
and lookup are in place (`students.access_code`, and a field on the setup
screen); handing them out is a decision, not a code change. Until then the
shared passphrase means anyone with the code can start a class as a new
student — fine among people you know, not a real access control.

**Limits are server-side**, so clearing cookies or switching browser resets
nothing. Both per-student and a deployment-wide daily spend ceiling.

**A class is saved every turn**, not at End call. Closing the tab, losing
connection, or the server restarting no longer loses the conversation: the
student is offered it back, and can either continue it or get its report.
End call still writes the report; it is no longer the only thing that saves.
A retried or double-tapped send carries an idempotency key, so it replays the
stored answer instead of duplicating the turn and paying for it twice.

**Metrics** go to stderr as one JSON line per turn — token counts split by
cache read and write, cost estimate, internal id. Deliberately no transcript,
no name, no key: a log carrying class content would be a second copy of the
student's data somewhere nobody is guarding. Visible in Render's log viewer,
and greppable for `"event": "turn"`.

### Fluency: fast replies, one correction at a time, a natural end

From a student's feedback after a week of use:

- **Spoken answers always go straight to Juno.** The typing box opens by
  itself after a microphone hiccup, and used to make every later answer wait
  for Send for the rest of the class. Now only a student who chose "Type
  instead" checks their words first.
- **One correction rule for every mode** (`CORRECTION_LIMIT` in `tutor.py`, in
  the shared cached prompt): out loud, only mistakes that change the meaning or
  tense/person mistakes, at most one per reply; everything else goes to the
  report. Business scenarios' "correct my English throughout" notes no longer
  override it.
- **The conversation runs on a faster model** (`JUNO_TURN_MODEL`, default
  `claude-sonnet-5-5`, at low effort); Help me and word lookups too. If it
  ever declines, the turn is retried once on the full model. The end-of-call
  report stays on the full model (`MODEL`).
- **No separate thinking step in the conversation** (the "Juno is thinking…"
  pause): turns ask the model to answer directly. `JUNO_TURN_THINKING=on`
  brings thinking back without a code change. The report keeps it.
- **Wait choices** (in class): **Quick** sends a sentence that sounds finished
  1.5 s after the last word (one that stops on "and", "because", "I think
  that"… still gets 4 s); **4 seconds** (the default) always waits 4 s;
  **8 seconds**; **Until I tap**. The default used to be the quick wait, and a
  student who said something complete and then stopped to think of more was
  answered mid-thought.
- **Free talk develops each answer** (`FREE_TALK_DEPTH` in `tutor.py`): when a
  student types a teacher's prompt like "ask me five questions about travel",
  Juno reacts, adds something of its own and asks a follow-up before the next
  question, instead of "Good, I agree" and moving on.
- **The Anthropic library is held to 2.x** (`requirements.txt`), so a new
  major version is never installed by surprise on deploy.
- **Timing in the server log**, one line per answer, e.g.
  `[juno] turn timing: database 0.21 s · AI 1.84 s · total 2.10 s (model
  claude-sonnet-5-5, thinking off)`. Times and model only, never text.
- **A length on the Practice screen** for Free talk and Business English (6
  minutes by default, 10, or no limit). Structured class has no limit: it runs
  its six parts to the end.
  The clock counts down; the first answer after time is up gets a short
  goodbye from Juno, and the notes open by themselves.

### Speaking as Juno writes, not after

The biggest remaining gap with a fluid, real-time voice app: Juno used to
write out its whole reply before saying any of it, so "Juno is thinking…"
really meant "thinking, then writing, then finally speaking." Now the server
sends the reply as it's written, one finished sentence at a time
(`/api/message`, a line of JSON per sentence instead of one object at the
end), and the browser speaks each sentence as it arrives and shows the
growing line live — so the first words are heard roughly as soon as the
model has written its first sentence, not once it's written all of them.
- `tutor.split_ready_sentences` decides what's safe to speak: a sentence
  isn't "ready" until something follows its closing punctuation, so "Mr." or
  "3.5" aren't cut short mid-stream.
- `JUNO_STREAM_REPLIES=off` reverts to one request and one reply with no code
  change, if streaming ever misbehaves on a host.
- Spoken sentences queue up and play back-to-back without cutting each other
  off; turning off "Juno speaks" or pausing mid-reply drops whatever hasn't
  played yet.
- This doesn't touch the opening line, Help me, or word lookups — only the
  back-and-forth of a class.

### Tap a word, hear the answer

Asked for by students in class. Every word Juno says (the big line and the
transcript) can be tapped: a card shows what it means in Spanish in that
sentence, with a short example and a button to hear it (`/api/define`; capped
at 80 lookups a day per browser, and a repeated word in the same sentence is
answered from memory). Help me now returns its suggested answers separately,
each with a button to hear it said slowly before the student says it
themselves. The access code ignores capitals and spaces, and the level list
names each level in Spanish.

### Whose turn is it

A student reported not understanding when to speak and when Juno is speaking
("no entiendo cuando tengo que hablar yo, y cuando habla la maquina"). The orb
now shows a different icon for each state instead of relying on the English
label alone: a microphone when it is the student's turn, a speaker while Juno
talks, and three dots while Juno is thinking. Every label also gets a short
Spanish line underneath (`ORB_ES` in the page script). Implementation note:
the icons are `<svg>` elements, and unlike `HTMLElement`, `SVGElement` does
not reflect the `.hidden` property to the real attribute - setting it there
silently does nothing, so the icons are toggled with `toggleAttribute`
instead.

### Pauses, speed and easier English

Three things a student can change for themselves, remembered on their device:
**Wait** (in class: 4 seconds, 8 seconds, or until they tap) controls how long
Juno waits after their last word before answering. Safari and iPhone end
listening at the first short pause, so Juno restarts listening and joins the
pieces into one answer; if the browser refuses to restart, what was heard is
sent, as before. **Speed** (in class) sets how fast Juno's voice speaks
(default is a little slower than the browser's normal). **Easier English** (on
the Practice screen) tells Juno to use short sentences, the commonest words and
no idioms for that class.

### Reminders (teacher page)

`/admin` lists every student with their last class, streak and level, and
suggests a short WhatsApp message for those who have gone quiet. Juno sends
nothing by itself: **Open WhatsApp** opens a chat from the teacher's own phone
with the message already typed, which they can edit before sending. Rules
(`reminders.py`): nothing for someone who practised today or was already
reminded today, at most one a day, messages spaced out at 1-2, 3, 7 and 14
days (the last one closes the door kindly and is not repeated), weekends
marked optional, and a per-student pause. Wording is sober and practical, with
no exclamation marks or emoji. Phone numbers are optional, stored only if the
teacher types them (with country code), and mentioned in the students'
privacy notice. `JUNO_PUBLIC_URL` sets the link used inside messages; by
default it is the address the teacher page was opened from.

### Installing Juno on a phone

Juno is an installable web app: a manifest (`/manifest.webmanifest`), icons
(`static/`, drawn from `static/icon.svg`) and a service worker (`/sw.js`) let a
phone offer "Add to Home Screen" (Share, then Add to Home Screen on iPhone;
an Install button on Android and desktop Chrome). The service worker caches
nothing, so a class is never served from a stale copy. It is also the first
step towards push notifications. Known risk: speech recognition may not work
inside the iPhone home-screen icon; the page says so and points the student
to Safari or typing.

### Email reminders (students turn them on themselves)

Off until `RESEND_API_KEY` and `JUNO_EMAIL_FROM` are set; students see nothing
about it before that. Then the Today screen offers "Practice reminders by
email": the student gives an email, an hour and a tick of consent, gets a
confirmation email (double opt-in), and from then on receives at most one email
a day at their own local hour, only on weekdays and only if they have not
practised, using the same rules as the teacher's reminder helper. Every email
has an unsubscribe link (and the one-click header mail programs use).

| Variable | What it is |
|---|---|
| `RESEND_API_KEY` | API key from resend.com |
| `JUNO_EMAIL_FROM` | e.g. `Juno <juno@yourdomain.com>`, on a domain verified in Resend |
| `JUNO_EMAIL_REPLY_TO` | optional: where replies go (the teacher) |
| `JUNO_CRON_SECRET` | a long random string the timer must send |
| `JUNO_PUBLIC_URL` | the site's address, used in links inside emails |

The sending is started by an outside timer (Render's free plan has none): a
job that calls `POST /api/cron/reminders` with the header
`X-Cron-Secret: <JUNO_CRON_SECRET>` about once an hour (for example on
cron-job.org). A student is emailed if the local hour is their chosen hour or
up to two hours after, so a late timer still catches them. The teacher page
has a button to run the same check immediately.

### The screens

Four tabs along the bottom: **Today** (greeting, the three ways to talk, the
"last time" card), **Practice** (choose the mode, level and scenario, then
begin), **Progress** (below) and **Notes** (every finished class's session
notes, reopenable). The class itself is dark and has no tab bar. A student's
name and personal code are asked once and remembered on that device.

### The Progress screen

The Progress tab shows a student their own numbers: classes, minutes in class,
a 7-day chart, a streak, what they said, the words and phrases they picked up,
what Juno says they are working on, and recent classes. Minutes are the time
between starting and ending a class (capped at 45), since speech itself is
not timed. Days follow the student's own time zone.

**Level and skills.** At the end of each class Juno rates four skills -
fluency, grammar, vocabulary and understanding - on the CEFR scale, from
what the transcript shows (not from the level the class was aimed at, and
leaning low when unsure). One class is a noisy sample, so nothing is shown
until two well-evidenced classes exist (a class with too little speech is
ignored), and the estimate is the average of the latest five. A rating of "B1"
counts as the middle of B1, which is what places a student part of the way to
B2. It is labelled an estimate on screen and is not an exam result.
Pronunciation is deliberately not rated: the browser only hands over text.
Classes finished before this release carry no ratings and are skipped.

## What this does and doesn't prove

Proves: whether the correction tiers, level adaptation, and report format
actually hold up turn-by-turn in a real conversation, against real scenario
content — cheaply, before over-investing in infrastructure. Now also
includes real (if basic) voice in the browser, and a real deployment path.

Still doesn't touch: student accounts/login (there's a shared passphrase,
not individual logins), a proper database for memory, or server-side speech
recognition (voice input relies on the browser's own, free, but
inconsistent across browsers — see the voice section above). Per the
playbook's own sequencing — see the next step of running a few sessions
yourself and each of the three trusted students the plan calls for, and
noting anywhere Juno over-corrects, under-corrects, or asks a question that
doesn't fit the level.

## A note on real student data

Your Drive has real class recaps and error-feedback docs for real S&R
students (Mila, Sandra, Ariadna, Pablo, María, Miriam and others) — genuinely
useful reference material for calibrating this further, since it's the proof
of what the report format should look like. None of that content is copied
into this repo. If you want to seed a real student's memory file for a more
realistic test, do that locally outside version control, or say the word and
we can add a `.gitignore` entry for a `data/students/private/` folder so real
student data never gets committed alongside the prototype code.

### Focused questions and an actionable recap (review)

Juno asks for one thing per turn, even when a pair of questions could fit in
one sentence. Free talk, the structured sequence and in-call correction
limits are preserved. The report asks for zero to two real corrections
rather than requiring three. The first screen shows those, one successful
phrase (if evidenced), and one line to say again. Full notes and older
reports remain available. On a manual End, the displayed duration is
captured before report generation. This does not change hosting, provider,
microphone settings, the database schema, or provider report response time.

Validate with `python3 -m unittest discover -s tests`. Before deploying,
compare the live Render source branch and commit, then repeat the same
short lesson in Safari on iPhone and Chrome. Pause mid-answer, confirm Juno
waits until the speaker finishes, and check the new recap after End.

### Structured Class continuity and feedback

Keep the six-part lesson and the assigned grammar target. Use one learner-relevant
situation from role-play through grammar and a final application. Review unrelated
assigned vocabulary briefly, then return to the situation.

Accept a valid answer before cueing a specific syllabus word. On a clipped or
ambiguous transcript, ask for clarification instead of correcting or moving on.
Pronunciation models are practice, not judgments based on a transcript. Do not
list valid alternatives or unconfirmed speech-to-text errors as recap corrections.
These are tutoring and report instructions; audio capture is unchanged.
