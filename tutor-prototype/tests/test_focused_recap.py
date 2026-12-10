"""Regression coverage for single-question coaching and the playable recap."""
import json
import shutil
import subprocess
import unittest
from unittest import mock

import tutor
import web
from helpers import ServerTestCase, fake_reply, fake_report_response


class CoachingPromptTest(unittest.TestCase):
    def test_one_request_even_when_combined_in_one_sentence(self):
        for level in tutor.LEVEL_RULES:
            prompt = tutor.stable_prefix(level)
            self.assertIn("Ask for exactly one thing", prompt)
            self.assertIn("even with 'and'", prompt)
        self.assertIn("one focused follow-up question", tutor.FREE_TALK_DEPTH)
        self.assertNotIn("one or two follow-up questions", tutor.FREE_TALK_DEPTH)

    def test_feedback_distinguishes_valid_answers_and_unclear_transcripts(self):
        for level in tutor.LEVEL_RULES:
            with self.subTest(level=level):
                prompt = " ".join(tutor.stable_prefix(level).split())
                self.assertIn("acknowledge it as correct", prompt)
                self.assertIn("sentence gap with the intended part of speech", prompt)
                self.assertIn("ask one neutral clarification", prompt)
                self.assertIn("not evidence that you heard its sounds", prompt)

    def test_continuity_preserves_structure_and_assigned_grammar(self):
        student = {"vocab_acquired_log": ["seeder", "backfire"]}
        with mock.patch.object(tutor, "next_grammar_point", return_value="third conditional"):
            prompt = tutor.dynamic_context("B1", "structured", None, student)
        self.assertIn("today's target is: third conditional", prompt)
        self.assertIn("ONE SITUATION THROUGH THE CLASS", prompt)
        self.assertIn("signpost it as a brief recall item and return", prompt)
        self.assertIn("one short application back in the situation", prompt)
        self.assertIn('["seeder", "backfire"]', prompt)
        self.assertEqual(list(range(1, 7)), [int(line.strip()[0]) for line in prompt.splitlines()
                         if line.startswith(tuple(f"  {i}. " for i in range(1, 7)))])
        self.assertNotIn("ONE SITUATION THROUGH THE CLASS", tutor.dynamic_context("B1", "free", None, student))


class RecapFlowTest(ServerTestCase, unittest.TestCase):
    def setUp(self):
        self.opener = self.new_browser()
        web.ACCESS_PASSPHRASE = ""
        web.SESSIONS.clear()
        self.auth()

    def test_report_allows_no_errors_and_saves_praise_separately(self):
        result = fake_report_response().content[0].input
        result["phrase_to_keep"] = "follow up with the supplier"
        with mock.patch.object(web.client.messages, "create", side_effect=[
            fake_reply("How was your day?"), fake_reply("When will you contact them?"),
            fake_report_response(result),
        ]) as create:
            status, lesson = self.post("/api/start", {"mode": "structured"})
            self.assertEqual(status, 200)
            status, _ = self.post("/api/message", {"text": "I'll follow up with the supplier."})
            self.assertEqual(status, 200)
            status, notes = self.post("/api/end", {"call_id": lesson["call_id"]})
            self.assertEqual(status, 200)
        schema = create.call_args.kwargs["tools"][0]["input_schema"]["properties"]
        self.assertEqual(schema["corrections"]["minItems"], 0)
        self.assertEqual(schema["corrections"]["maxItems"], 2)
        self.assertEqual(notes["report"]["corrections"], [])
        self.assertEqual(notes["report"]["phrase_to_keep"], result["phrase_to_keep"])
        status, saved = self.post("/api/notes", {})
        self.assertEqual(status, 200)
        self.assertEqual(saved["notes"][0]["report"]["phrase_to_keep"], result["phrase_to_keep"])

    def test_live_routes_send_continuity_and_evidence_rules_to_the_model(self):
        with mock.patch.object(tutor, "next_grammar_point", return_value="zero conditional"), \
             mock.patch.object(web.client.messages, "create", side_effect=[
                 fake_reply("What do you do if a supplier is late?"),
                 fake_reply("Could you repeat that last bit?"),
                 fake_report_response(),
             ]) as create:
            status, lesson = self.post("/api/start", {"mode": "structured"})
            self.assertEqual(status, 200)
            status, _ = self.post("/api/message", {"text": "If the supplier, we uh"})
            self.assertEqual(status, 200)
            status, _ = self.post("/api/end", {"call_id": lesson["call_id"]})
            self.assertEqual(status, 200)

        for turn in create.call_args_list[:2]:
            shared, structured = (b["text"] for b in turn.kwargs["system"])
            self.assertIn("Do not guess missing words", shared)
            self.assertIn("today's target is: zero conditional", structured)
            self.assertIn("ONE SITUATION THROUGH THE CLASS", structured)
        recap = create.call_args_list[2].kwargs
        self.assertIn("Exclude valid alternatives", recap["messages"][-1]["content"])
        correction_rule = recap["tools"][0]["input_schema"]["properties"]["corrections"]
        self.assertIn("unclear transcription or unverified pronunciation", correction_rule["description"])


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class RenderedRecapTest(unittest.TestCase):
    def test_visible_recap_does_not_count_legacy_praise_as_a_correction(self):
        page = web.INDEX_HTML
        start = page.index("function make(tag")
        functions = page[start:page.index("$('end-btn').onclick", start)]
        fixture = {
            "corrections": [
                {"said": "Yesterday I go", "better": "Yesterday I went."},
                {"said": "I explained my colleague the problem", "better": "I explained the problem to my colleague."},
                {"said": "follow up with the supplier", "better": "Correct as said — keep it."},
                {"said": "they was ready", "better": "they were ready"},
            ],
            "word_traps": [], "vocabulary_learned": [], "pronunciation": [],
            "what_went_well": ["Useful deadline phrase."],
        }
        js = """
const assert = require('node:assert/strict');
class Element {
  constructor(tag) { this.tag = tag; this.children = []; this.textContent = ''; }
  append(...nodes) { this.children.push(...nodes); }
}
const elements = new Map();
const $ = (k) => { if (!elements.has(k)) elements.set(k, new Element(k)); return elements.get(k); };
const document = { createElement: (tag) => new Element(tag) };
const window = { scrollTo: () => {} };
""" + functions + "const fixture = " + json.dumps(fixture) + ";" + """
renderRecap(fixture, 25);
const top = $('recap').children;
assert.deepEqual(top.filter(x => x.className === 'notes-label').map(x => x.textContent),
  ['Two things to fix', 'Keep this phrase', 'Say it again']);
assert.equal(top.filter(x => x.className === 'note-card')[2].textContent, 'follow up with the supplier');
assert.equal(top.filter(x => x.className === 'note-card')[3].textContent, 'Yesterday I went.');
assert.ok(top.find(x => x.tag === 'details').children.some(x => x.className === 'note-card'));
$('recap').children = [];
renderRecap({...fixture, corrections: [], phrase_to_keep: ''}, 0);
assert.ok(!$('recap').children.some(x => x.textContent === 'Say it again'));
"""
        run = subprocess.run(["node", "-"], input=js, capture_output=True, text=True, timeout=10)
        self.assertEqual(run.returncode, 0, run.stderr)
