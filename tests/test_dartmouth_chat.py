"""Tests for the Dartmouth Chat client.

Real calls to the real service, per the no-mocks rule. They skip when
DARTMOUTH_CHAT_API_KEY is absent, which is the case for anyone who has not set
one up; CI supplies it from the repository secret, so the calling method and
the response shape are verified on every change.

While DARTMOUTH_CHAT_SKIPPED below is set, the live tests (TestRealService and
TestOnboardingBios) skip even with a key, because the service is down. They
are not deleted and not changed. CDL_RUN_DARTMOUTH_TESTS=1 runs them anyway,
which is how to find out that the service is back; to end the skip, set
DARTMOUTH_CHAT_SKIPPED to "". The outage and local-model tests need no live
Dartmouth Chat and still run.
"""
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import dartmouth_chat as dc  # noqa: E402


# Empty ends the skip. The text is the reason pytest prints for each skipped test.
DARTMOUTH_CHAT_SKIPPED = (
    "Dartmouth Chat is down until further notice (Jeremy, 2026-12-08); "
    "set CDL_RUN_DARTMOUTH_TESTS=1 to run this test"
)
RUN_DARTMOUTH_ENV = "CDL_RUN_DARTMOUTH_TESTS"


def _live_test_skip_reason() -> str:
    """Why the live tests cannot run here, or "" when they can."""
    if DARTMOUTH_CHAT_SKIPPED and not os.environ.get(RUN_DARTMOUTH_ENV, "").strip():
        return DARTMOUTH_CHAT_SKIPPED
    if not dc.is_configured():
        return (
            "DARTMOUTH_CHAT_API_KEY not set -- create a key at "
            "chat.dartmouth.edu -> Settings -> Account -> API Keys"
        )
    return ""


requires_key = pytest.mark.skipif(
    bool(_live_test_skip_reason()), reason=_live_test_skip_reason()
)


class TestStripReasoning:
    """Pure text handling; no network, so these always run."""

    def test_removes_a_think_block(self):
        assert dc.strip_reasoning(
            "<think>hmm, what to say</think>Alex studies memory."
        ) == "Alex studies memory."

    def test_removes_a_multiline_think_block(self):
        text = "<think>\nline one\nline two\n</think>\nThe bio."
        assert dc.strip_reasoning(text) == "The bio."

    def test_unterminated_block_does_not_leak_the_monologue(self):
        """A truncated response must not put the scratchpad in someone's bio."""
        assert dc.strip_reasoning("The bio.<think>still thinking") == "The bio."

    def test_leaves_ordinary_text_alone(self):
        assert dc.strip_reasoning("  Alex studies memory.  ") == "Alex studies memory."

    def test_is_case_insensitive(self):
        assert dc.strip_reasoning("<THINK>x</THINK>done") == "done"

    def test_drops_a_monologue_whose_opening_tag_the_template_sent(self):
        """What glm-5.3 returned when sent Qwen's switch-off fields."""
        text = ('The user has asked me to reply with the single word "ok". '
                'I should comply.</think>ok')
        assert dc.strip_reasoning(text) == "ok"


class TestReasoningSwitches:
    """Each model family has its own switch; the wrong one backfires."""

    def test_glm_uses_its_own_thinking_field(self):
        assert dc.reasoning_switches("zai-org.glm-5.3", False) == {
            "thinking": {"type": "disabled"}}
        assert dc.reasoning_switches("zai-org.glm-5.3", True) == {
            "thinking": {"type": "enabled"}}

    def test_qwen_gets_both_of_its_switches(self):
        off = dc.reasoning_switches("qwen.qwen3.5-122b", False)
        assert off == {"reasoning_effort": "none",
                       "chat_template_kwargs": {"enable_thinking": False}}
        assert dc.reasoning_switches("qwen.qwen3.5-122b", True) == {}

    def test_unknown_models_get_the_qwen_switches(self):
        assert dc.reasoning_switches("meta.llama-3-2-3b-instruct", False) == \
            dc.reasoning_switches("qwen.qwen3.8-27b", False)

    def test_callers_cannot_mutate_the_table(self):
        dc.reasoning_switches("zai-org.glm-5.3", False)["thinking"]["type"] = "x"
        assert dc.reasoning_switches("zai-org.glm-5.3", False) == {
            "thinking": {"type": "disabled"}}


class TestConfiguration:
    def test_default_model_is_named(self):
        assert dc.DEFAULT_MODEL == "qwen.qwen3.8-27b"

    def test_missing_key_raises_with_instructions(self, monkeypatch):
        monkeypatch.setattr(dc, "get_api_key", lambda: None)
        with pytest.raises(dc.DartmouthChatError, match="Settings"):
            dc.chat("hello")


@requires_key
class TestRealService:
    """These make live calls."""

    def test_lists_models(self):
        models = dc.list_models()
        assert len(models) > 1
        assert all(isinstance(m, str) for m in models)

    def test_the_default_model_actually_exists(self):
        """Guards against the deployment retiring the model we name."""
        models = dc.list_models()
        assert dc.DEFAULT_MODEL in models, (
            f"Missing {dc.DEFAULT_MODEL}; available Qwen models: "
            f"{[m for m in models if 'qwen' in m.lower()]}"
        )

    def test_returns_text(self):
        out = dc.chat("Reply with exactly: ok", max_tokens=50, temperature=0)
        assert isinstance(out, str)
        assert out.strip()

    def test_reasoning_is_off_by_default(self):
        """The whole reason bios work.

        qwen3.5-122b spends its entire budget deliberating when thinking is
        on: 2000 tokens produced 6883 characters of reasoning and a null
        `content`. With it off the same prompt answers in about 20 tokens.
        """
        out = dc.chat(
            "Write a one sentence bio for Alex, an undergraduate who joined a "
            "memory lab in 2026. Output ONLY the bio.",
            max_tokens=200,
        )
        assert 15 < len(out) < 500
        assert "think>" not in out.lower()
        assert not out.lower().startswith(("the user", "okay, the user"))

    def test_a_one_word_reply_is_just_that_word(self):
        """With the wrong switch glm-5.3 prefixed this with its reasoning."""
        out = dc.chat("Reply with the single word: ok", max_tokens=100, temperature=0)
        assert out.strip(" .!").lower() == "ok"

    def test_empty_content_raises_rather_than_returning_blank(self):
        """A blank must never reach people.xlsx as somebody's bio.

        Forcing reasoning on with a tiny budget reproduces the null `content`
        the service returns when it runs out mid-thought.
        """
        with pytest.raises(dc.DartmouthChatError, match="no content"):
            dc.chat(
                "Explain memory consolidation thoroughly.",
                max_tokens=30,
                reasoning=True,
            )

    def test_a_bad_model_name_raises(self):
        with pytest.raises(dc.DartmouthChatError):
            dc.chat("hi", model="definitely-not-a-real-model", max_tokens=20)


@requires_key
class TestOnboardingBios:
    """The two functions onboarding actually calls."""

    @staticmethod
    def _bios():
        from onboard_member import edit_bio_with_llm, generate_bio_with_llm

        return generate_bio_with_llm, edit_bio_with_llm

    def test_generates_a_usable_bio(self):
        generate, _ = self._bios()
        bio = generate("Alex", "2026")
        assert len(bio) > 15
        # The generic fallback means the service call failed.
        assert "interested in how people learn and remember" not in bio

    def test_edit_removes_first_person(self):
        _, edit = self._bios()
        out = edit("hi im jamie and i love memory research", "Jamie")
        assert not out.lower().startswith(("hi", "i am", "i'm"))

    def test_edit_strips_a_phone_number(self):
        _, edit = self._bios()
        out = edit(
            "Hi I'm Alex, I study memory. Call me at 555-123-4567.", "Alex"
        )
        assert "555-123-4567" not in out

    def test_edit_does_not_invent_gendered_pronouns(self):
        """These are real people on a public page.

        The model was guessing pronouns from the first name until the prompt
        told it not to, so this pins the behaviour.
        """
        from onboard_member import stated_pronouns

        _, edit = self._bios()
        out = edit("im jamie, a sophomore who likes fMRI and coding", "Jamie")
        assert stated_pronouns(out) == frozenset(), (
            f"invented pronouns for a name: {out}"
        )

    def test_edit_keeps_pronouns_the_person_wrote(self):
        """The other half of the rule above, and the one that broke.

        Sreshth Tiwari submitted a bio saying "His research interests lie in
        causal inference"; onboarding published "Their research interests",
        which is exactly the erasure the rule was supposed to prevent.

        Compared by group, not by exact word -- "He is passionate about
        causal inference" keeps his pronouns and is a fine edit.
        """
        from onboard_member import stated_pronouns

        _, edit = self._bios()
        out = edit(
            "Sreshth is a Mathematics and Computer Science double major at "
            "Dartmouth College. His research interests lie in causal "
            "inference and machine learning.",
            "Sreshth",
        )
        assert stated_pronouns(out) == {"he"}, f"changed his pronouns: {out}"

    def test_edit_keeps_her_pronouns_too(self):
        """The same rule, so it is not pinned for one pronoun only."""
        from onboard_member import stated_pronouns

        _, edit = self._bios()
        out = edit(
            "Sadie is a '27 from Nashville, Tennessee. She enjoys running "
            "and baking.",
            "Sadie",
        )
        assert stated_pronouns(out) == {"she"}, f"changed her pronouns: {out}"


# ---------------------------------------------------------------------------
# The local model, and falling back to it
# ---------------------------------------------------------------------------

# A port nothing listens on: a real connection, really refused.
CLOSED_PORT = "http://127.0.0.1:9"


def _local_server_has_the_model() -> bool:
    import requests

    try:
        response = requests.get(f"{dc.LOCAL_BASE_URL}/models", timeout=5)
        ids = [m.get("id") for m in response.json().get("data", [])]
    except (requests.RequestException, ValueError):
        return False
    return dc.LOCAL_MODEL in ids


requires_local_model = pytest.mark.skipif(
    not _local_server_has_the_model(),
    reason=(
        f"no local server at {dc.LOCAL_BASE_URL} serving {dc.LOCAL_MODEL} -- "
        "start Ollama and run `ollama pull qwen3.8:27b`"
    ),
)


class TestServiceDown:
    """What a caller is told when a service cannot answer. No model needed."""

    def test_a_redirect_is_reported_as_an_outage(self, monkeypatch):
        """chat.dartmouth.edu answers an outage with a 302 to a status page.
        Followed, that is a 200 of HTML and an error about its 'shape'."""
        import threading
        from http.server import BaseHTTPRequestHandler, HTTPServer

        class Redirect(BaseHTTPRequestHandler):
            def do_POST(self):
                self.send_response(302)
                self.send_header("Location", "http://outage.example/")
                self.end_headers()

            def log_message(self, *args):
                pass

        server = HTTPServer(("127.0.0.1", 0), Redirect)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            monkeypatch.setattr(
                dc, "BASE_URL", f"http://127.0.0.1:{server.server_port}"
            )
            with pytest.raises(dc.DartmouthChatError) as raised:
                dc.chat("hello", api_key="not-a-real-key")
        finally:
            server.shutdown()
            server.server_close()

        assert "redirected" in str(raised.value)
        assert "http://outage.example/" in str(raised.value)

    def test_listing_models_reports_an_unreachable_service(self, monkeypatch):
        monkeypatch.setattr(dc, "BASE_URL", CLOSED_PORT)
        with pytest.raises(dc.DartmouthChatError, match="Could not reach"):
            dc.list_models(api_key="not-a-real-key", timeout=5)

    def test_local_chat_says_which_server_it_could_not_reach(self, monkeypatch):
        monkeypatch.setattr(dc, "LOCAL_BASE_URL", CLOSED_PORT + "/v1")
        with pytest.raises(dc.DartmouthChatError, match="local model server"):
            dc.local_chat("hello", timeout=5)

    def test_fallback_names_both_failures(self, monkeypatch):
        monkeypatch.setattr(dc, "BASE_URL", CLOSED_PORT)
        monkeypatch.setattr(dc, "LOCAL_BASE_URL", CLOSED_PORT + "/v1")
        with pytest.raises(dc.DartmouthChatError) as raised:
            dc.chat_with_local_fallback("hello", api_key="not-a-real-key")
        assert "Dartmouth Chat:" in str(raised.value)
        assert "local model:" in str(raised.value)


@requires_local_model
class TestLocalModel:
    """Real calls to the model on this machine. Skipped where none runs."""

    def test_a_one_word_reply_is_just_that_word(self):
        out = dc.local_chat("Reply with exactly one word: OK", max_tokens=50)
        assert out.strip().strip(".").upper() == "OK"

    def test_reasoning_does_not_leak_into_the_reply(self):
        out = dc.local_chat("What is 17 + 25? Answer with the number only.",
                            max_tokens=50)
        assert "<think>" not in out.lower()
        assert "42" in out

    def test_fallback_answers_when_dartmouth_is_unreachable(self, monkeypatch):
        monkeypatch.setattr(dc, "BASE_URL", CLOSED_PORT)
        out = dc.chat_with_local_fallback(
            "Reply with exactly one word: OK", max_tokens=50,
            api_key="not-a-real-key",
        )
        assert out.strip().strip(".").upper() == "OK"

    def test_fallback_answers_when_no_key_is_configured(self, monkeypatch):
        monkeypatch.setattr(dc, "get_api_key", lambda: None)
        out = dc.chat_with_local_fallback(
            "Reply with exactly one word: OK", max_tokens=50
        )
        assert out.strip().strip(".").upper() == "OK"

    def test_onboarding_edits_a_bio_without_dartmouth(self, monkeypatch):
        from onboard_member import edit_bio_with_llm, stated_pronouns

        monkeypatch.setattr(dc, "BASE_URL", CLOSED_PORT)
        submitted = (
            "Jamie is a '29 from Austin, Texas. He studys memory and enjoys "
            "hiking. Call him at 555-123-4567."
        )
        out = edit_bio_with_llm(submitted, "Jamie")
        assert out != submitted, "the bio came back unedited"
        assert out.startswith("Jamie")
        assert "555-123-4567" not in out
        assert stated_pronouns(out) == {"he"}
