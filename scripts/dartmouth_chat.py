"""Client for Dartmouth's LLM service at chat.dartmouth.edu.

chat.dartmouth.edu runs Open WebUI. Bios are rewritten through it rather than
a paid third-party API, so onboarding costs the lab nothing and works for any
member with a Dartmouth account -- including Windows and Linux members, who
could not run the previous local mlx-lm path at all.

Endpoint choice is not arbitrary. Open WebUI publishes two surfaces, and on
this deployment only one of them is open to us:

    GET /api/models        -> 200
    GET /openai/v1/models  -> 403

So this uses Open WebUI's native /api/chat/completions rather than the
OpenAI-compatible /openai/v1 path, and takes no dependency on the `openai`
package. The request and response bodies are OpenAI-shaped regardless.

Get a key from chat.dartmouth.edu -> Settings -> Account -> API Keys, then put
it in the environment or a .env file as DARTMOUTH_CHAT_API_KEY.
"""
import copy
import json
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import requests

BASE_URL = os.environ.get("DARTMOUTH_CHAT_BASE_URL", "https://chat.dartmouth.edu")

# Selected for lab bio editing. The live CI check verifies availability.
DEFAULT_MODEL = "qwen.qwen3.8-27b"

# How to turn a model's reasoning on and off, as (on, off) request fields,
# keyed by model-name prefix. The switches are not interchangeable: Qwen's
# switch-off fields make GLM *start* writing its chain of thought into
# `content`, closed by a bare </think> and followed by the answer. Models
# matching no prefix get the Qwen fields, which reason by default.
Switches = Tuple[Dict[str, Any], Dict[str, Any]]
_QWEN_SWITCHES: Switches = ({}, {"reasoning_effort": "none",
                       "chat_template_kwargs": {"enable_thinking": False}})
_REASONING_SWITCHES: Dict[str, Switches] = {
    "qwen.": _QWEN_SWITCHES,
    "zai-org.glm": ({"thinking": {"type": "enabled"}},
                    {"thinking": {"type": "disabled"}}),
}

DEFAULT_TIMEOUT = 180

# The local stand-in for when the Dartmouth service is down: any
# OpenAI-compatible server on this machine. The defaults are Ollama's
# address and its name for the model DEFAULT_MODEL names above.
LOCAL_BASE_URL = os.environ.get("CDL_LOCAL_LLM_URL", "http://localhost:11434/v1")
LOCAL_MODEL = os.environ.get("CDL_LOCAL_LLM_MODEL", "qwen3.8:27b")
# Loading 17GB of weights into memory can take most of a minute on first use.
LOCAL_TIMEOUT = 600

API_KEY_VAR = "DARTMOUTH_CHAT_API_KEY"


class DartmouthChatError(RuntimeError):
    """The service could not be reached, or refused the request."""


def _load_dotenv_value(name: str) -> Optional[str]:
    """Read `name` from a .env file next to the repo, without a dependency.

    python-dotenv is not part of this repo's build requirements, and pulling
    one in for a handful of KEY=value lines is not worth it. Searched in order:
    the repo root, then the user's ~/.cdl/.env.
    """
    candidates = [
        Path(__file__).resolve().parent.parent / ".env",
        Path.home() / ".cdl" / ".env",
    ]
    for path in candidates:
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            if key.strip() != name:
                continue
            value = value.strip()
            # Tolerate KEY="value" and KEY='value'.
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            if value:
                return value
    return None


def get_api_key() -> Optional[str]:
    """The API key from the environment, falling back to a .env file."""
    return os.environ.get(API_KEY_VAR) or _load_dotenv_value(API_KEY_VAR)


def is_configured() -> bool:
    return bool(get_api_key())


def _headers(api_key: str) -> dict:
    return {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }


def list_models(api_key: Optional[str] = None, timeout: int = 60) -> List[str]:
    """Every model id this account can reach, sorted."""
    api_key = api_key or get_api_key()
    if not api_key:
        raise DartmouthChatError(
            f"{API_KEY_VAR} is not set. Create a key at "
            f"{BASE_URL} -> Settings -> Account -> API Keys."
        )

    try:
        response = requests.get(
            f"{BASE_URL}/api/models", headers=_headers(api_key),
            timeout=timeout, allow_redirects=False,
        )
    except requests.RequestException as exc:
        raise DartmouthChatError(f"Could not reach {BASE_URL}: {exc}") from exc
    if response.is_redirect:
        raise DartmouthChatError(
            f"{BASE_URL} redirected the request to "
            f"{response.headers.get('Location', 'an unnamed page')} "
            f"({response.status_code}) -- the service is probably down"
        )
    if response.status_code != 200:
        raise DartmouthChatError(
            f"GET /api/models returned {response.status_code}: {response.text[:200]}"
        )
    try:
        return sorted(m.get("id", "") for m in response.json().get("data", []))
    except ValueError as exc:
        raise DartmouthChatError(
            f"Unexpected response shape: {response.text[:300]}"
        ) from exc


def strip_reasoning(text: str) -> str:
    """Remove an inline chain of thought, if a model emits one.

    qwen3.5-122b and glm-5.3 keep their scratchpad out of `content` -- see the
    note on `reasoning` in chat() -- but other models on this deployment wrap
    it in <think>...</think> inline. Left in, that monologue would be written
    into people.xlsx as somebody's bio.
    """
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL | re.IGNORECASE)
    # An unterminated block means the model was cut off mid-thought; keep
    # whatever preceded the opening tag rather than returning the monologue.
    if "<think>" in text.lower():
        text = re.split(r"<think>", text, flags=re.IGNORECASE)[0]
    # A closing tag with no opening one: the template opened the block for
    # the model (GLM does this when sent the wrong switch), so everything up
    # to the tag is monologue and the answer follows it.
    if "</think>" in text.lower():
        text = re.split(r"</think>", text, flags=re.IGNORECASE)[-1]
    return text.strip()


def reasoning_switches(model: str, reasoning: bool) -> Dict[str, Any]:
    """The request fields that turn `model`'s reasoning on or off."""
    on, off = next(
        (switches for prefix, switches in _REASONING_SWITCHES.items()
         if model.startswith(prefix)),
        _QWEN_SWITCHES,
    )
    return copy.deepcopy(on if reasoning else off)


def chat(
    prompt: str,
    model: str = DEFAULT_MODEL,
    system: Optional[str] = None,
    max_tokens: int = 300,
    temperature: float = 0.7,
    timeout: int = DEFAULT_TIMEOUT,
    api_key: Optional[str] = None,
    reasoning: bool = False,
) -> str:
    """Send one prompt and return the assistant's reply as text.

    `reasoning=False` matters more than it looks. qwen3.5-122b is a reasoning
    model: it writes its chain of thought into a separate `reasoning_content`
    field and leaves `content` null until it is finished thinking. Asked for a
    one-sentence bio it will happily spend the entire token budget deliberating
    -- measured here at 2000 tokens and 6883 characters of reasoning, still
    returning `finish_reason: "length"` and a null `content`. Turning thinking
    off answers the same prompt in about 20 tokens and 2 seconds.

    The switch depends on the model (see _REASONING_SWITCHES). For Qwen,
    `reasoning_effort: "none"` and `chat_template_kwargs: {"enable_thinking":
    false}` each work and `reasoning_effort: "low"` and `think: false` are
    ignored. GLM takes `thinking: {"type": "disabled"}`, and Qwen's fields make
    it write its reasoning into `content` instead; strip_reasoning() removes
    that if it ever happens, but the right switch avoids it.

    Raises DartmouthChatError rather than returning a sentinel, so a caller
    that wants to fall back has to say so explicitly.
    """
    api_key = api_key or get_api_key()
    if not api_key:
        raise DartmouthChatError(
            f"{API_KEY_VAR} is not set. Create a key at "
            f"{BASE_URL} -> Settings -> Account -> API Keys, then export it or "
            f"add it to a .env file in the repo root."
        )

    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    payload: Dict[str, Any] = {
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "stream": False,
    }
    payload.update(reasoning_switches(model, reasoning))

    return _complete(
        f"{BASE_URL}/api/chat/completions", _headers(api_key), payload,
        timeout, BASE_URL, model,
    )


def _complete(
    url: str,
    headers: Dict[str, str],
    payload: Dict[str, Any],
    timeout: int,
    where: str,
    model: str,
) -> str:
    """POST one chat-completions request and return the reply text.

    Shared by the Dartmouth service and the local model: both speak the
    OpenAI chat-completions shape, and both can fail the same ways.
    """
    try:
        # A service that is down may answer with a redirect to an outage
        # page. Followed, that is a 200 full of HTML; refused, it is a 302
        # that says where it points, which is the more useful error.
        response = requests.post(
            url, headers=headers, data=json.dumps(payload), timeout=timeout,
            allow_redirects=False,
        )
    except requests.RequestException as exc:
        raise DartmouthChatError(f"Could not reach {where}: {exc}") from exc

    if response.is_redirect:
        raise DartmouthChatError(
            f"{where} redirected the request to "
            f"{response.headers.get('Location', 'an unnamed page')} "
            f"({response.status_code}) -- the service is probably down"
        )

    if response.status_code != 200:
        raise DartmouthChatError(
            f"chat/completions returned {response.status_code}: "
            f"{response.text[:300]}"
        )

    try:
        body = response.json()
        choice = body["choices"][0]
        content = choice["message"].get("content")
    except (ValueError, KeyError, IndexError) as exc:
        raise DartmouthChatError(
            f"Unexpected response shape: {response.text[:300]}"
        ) from exc

    finish_reason = choice.get("finish_reason")
    text = strip_reasoning(content or "")

    if not text:
        # `content` comes back null when a reasoning model runs out of budget
        # mid-thought. Returning "" here would quietly write an empty bio into
        # people.xlsx, so this is an error rather than a silent blank.
        message = choice["message"]
        reasoning_chars = len(
            message.get("reasoning_content") or message.get("reasoning") or ""
        )
        detail = f"finish_reason={finish_reason!r}"
        if reasoning_chars:
            detail += (
                f", {reasoning_chars} characters of reasoning and no answer"
                " -- raise max_tokens or keep reasoning off"
            )
        raise DartmouthChatError(f"{model} returned no content ({detail})")

    return text


def local_chat(
    prompt: str,
    model: Optional[str] = None,
    system: Optional[str] = None,
    max_tokens: int = 300,
    temperature: float = 0.7,
    timeout: int = LOCAL_TIMEOUT,
) -> str:
    """Send one prompt to a model running on this machine.

    The stand-in for chat() while chat.dartmouth.edu is down. It talks to an
    OpenAI-compatible server on localhost -- Ollama by default, serving the
    same Qwen 3.8 27B the Dartmouth service runs -- and needs no API key.
    Point it elsewhere with CDL_LOCAL_LLM_URL and CDL_LOCAL_LLM_MODEL (LM
    Studio: http://localhost:1234/v1 and qwen/qwen3.8-27b).

    Reasoning is switched off with `reasoning_effort: "none"`, which Ollama
    honours for Qwen. Left on, the model spends the token budget thinking.
    """
    model = model or LOCAL_MODEL
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    payload: Dict[str, Any] = {
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "stream": False,
        "reasoning_effort": "none",
    }
    return _complete(
        f"{LOCAL_BASE_URL}/chat/completions",
        {"Content-Type": "application/json"},
        payload, timeout, f"the local model server at {LOCAL_BASE_URL}", model,
    )


def chat_with_local_fallback(prompt: str, **kwargs: Any) -> str:
    """chat(), then local_chat() if the Dartmouth service cannot answer.

    Onboarding calls this, so a bio is still edited by the same model when
    chat.dartmouth.edu is down or no key is configured. `model`, `api_key`
    and `reasoning` apply to the Dartmouth call only. Raises
    DartmouthChatError naming both failures if neither can answer.
    """
    try:
        return chat(prompt, **kwargs)
    except DartmouthChatError as remote_error:
        print(f"  Dartmouth Chat is unavailable ({remote_error});")
        print(f"  trying the local model {LOCAL_MODEL}...")
        local_kwargs = {
            key: value for key, value in kwargs.items()
            if key in ("system", "max_tokens", "temperature")
        }
        try:
            return local_chat(prompt, **local_kwargs)
        except DartmouthChatError as local_error:
            raise DartmouthChatError(
                f"Dartmouth Chat: {remote_error}; local model: {local_error}"
            ) from local_error


def main():
    """`python dartmouth_chat.py [--local] [prompt]` -- a quick manual check."""
    import sys

    local = len(sys.argv) > 1 and sys.argv[1] == "--local"
    if not local and not is_configured():
        print(f"{API_KEY_VAR} is not set.")
        raise SystemExit(1)

    if len(sys.argv) > 1 and sys.argv[1] == "--models":
        for model in list_models():
            print(model)
        return

    if len(sys.argv) > 1 and sys.argv[1] == "--local":
        prompt = " ".join(sys.argv[2:]) or "Say hello in exactly four words."
        print(local_chat(prompt, max_tokens=100))
        return

    prompt = " ".join(sys.argv[1:]) or "Say hello in exactly four words."
    print(chat(prompt, max_tokens=100))


if __name__ == "__main__":
    main()
