"""
chat_assistant.py
=================
A small AI assistant built with the OpenAI Python SDK (Chat Completions format),
talking to Google Gemini through its free OpenAI-compatible endpoint.

Features
--------
1. Secure credential loading  (Colab Secrets -> environment variable -> .env file)
2. Single-turn conversation   (ask)
3. Multi-turn conversation    (ChatAssistant.chat, with conversational memory)
4. Conversational memory      (message history, trimmed to a maximum size)
5. Basic exception handling   (auth, rate limit, connection, API errors, empty input)

Run interactively:   python chat_assistant.py
Run the demo tests:  python chat_assistant.py --demo
"""

from __future__ import annotations

import argparse
import os
import sys
import time

from openai import (
    APIConnectionError,
    APIStatusError,
    AuthenticationError,
    OpenAI,
    RateLimitError,
)

# Gemini exposes an OpenAI-compatible endpoint, so the OpenAI Python SDK works
# unchanged: only the base URL, key and model name differ. Override any of them
# with the GEMINI_MODEL / LLM_BASE_URL environment variables.
DEFAULT_BASE_URL = os.environ.get(
    "LLM_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai/"
)
DEFAULT_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
KEY_NAMES = ("GEMINI_API_KEY", "OPENAI_API_KEY")  # checked in this order
DEFAULT_SYSTEM_PROMPT = (
    "You are a helpful, concise AI assistant. Answer clearly, "
    "admit when you are unsure, and keep answers short unless asked for detail."
)


# ---------------------------------------------------------------------------
# 1. Secure API key handling
# ---------------------------------------------------------------------------
def load_api_key() -> str:
    """Return the API key without ever hard-coding it.

    Lookup order (for each name in KEY_NAMES: GEMINI_API_KEY, OPENAI_API_KEY):
      1. Google Colab Secrets
      2. Environment variable
      3. A local .env file     (only if python-dotenv is installed)
    Raises RuntimeError with setup instructions if nothing is found.
    """
    # Colab Secrets (only importable inside Google Colab)
    try:
        from google.colab import userdata  # type: ignore

        for name in KEY_NAMES:
            try:
                key = userdata.get(name)
            except Exception:
                continue  # secret missing or notebook access not granted
            if key:
                return key
    except ImportError:
        pass  # not running in Colab

    # Environment variable / .env file
    try:
        from dotenv import load_dotenv  # type: ignore

        load_dotenv()
    except ImportError:
        pass

    for name in KEY_NAMES:
        key = os.environ.get(name)
        if key:
            return key

    raise RuntimeError(
        "GEMINI_API_KEY not found. In Colab add it under the key icon (Secrets) "
        "and enable notebook access; locally set the GEMINI_API_KEY environment "
        "variable or create a .env file (see .env.example). Get a free key at "
        "https://aistudio.google.com/apikey"
    )


def make_client(api_key: str | None = None) -> OpenAI:
    """Create an OpenAI-SDK client pointed at the Gemini endpoint."""
    # strip(): a pasted key with a trailing newline/space is an illegal HTTP header
    return OpenAI(api_key=(api_key or load_api_key()).strip(), base_url=DEFAULT_BASE_URL)


# ---------------------------------------------------------------------------
# 2. Single-turn conversation
# ---------------------------------------------------------------------------
def ask(client: OpenAI, question: str, model: str = DEFAULT_MODEL,
        system_prompt: str = DEFAULT_SYSTEM_PROMPT) -> str:
    """Single-turn call: one question in, one answer out, nothing remembered."""
    if not question or not question.strip():
        raise ValueError("Question must not be empty.")
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": question},
        ],
    )
    return response.choices[0].message.content.strip()


# ---------------------------------------------------------------------------
# 3 & 4. Multi-turn conversation with memory
# ---------------------------------------------------------------------------
class ChatAssistant:
    """Multi-turn assistant that remembers the conversation.

    Memory is simply the list of messages sent with every request. To stop it
    growing without limit, only the system prompt plus the most recent
    `max_history` messages are kept (a sliding window).
    """

    def __init__(self, client: OpenAI, model: str = DEFAULT_MODEL,
                 system_prompt: str = DEFAULT_SYSTEM_PROMPT,
                 max_history: int = 20, max_retries: int = 3):
        self.client = client
        self.model = model
        self.system_prompt = system_prompt
        self.max_history = max_history
        self.max_retries = max_retries
        self.history: list[dict] = []  # user/assistant messages only

    # -- memory helpers -----------------------------------------------------
    def _messages(self) -> list[dict]:
        return [{"role": "system", "content": self.system_prompt}] + self.history

    def _trim(self) -> None:
        if len(self.history) > self.max_history:
            self.history = self.history[-self.max_history:]

    def reset(self) -> None:
        """Forget the conversation (keeps the system prompt)."""
        self.history.clear()

    # -- main entry point ---------------------------------------------------
    def chat(self, user_input: str) -> str:
        """Send a message, store both sides in memory, return the reply.

        Errors are caught and returned as a readable message; a failed turn is
        NOT stored in memory so the history stays consistent.
        """
        if not user_input or not user_input.strip():
            return "[Error] Please type something."

        self.history.append({"role": "user", "content": user_input})
        self._trim()

        try:
            reply = self._call_with_retry()
        except AuthenticationError:
            self.history.pop()
            return "[Error] Invalid or missing API key. Check your GEMINI_API_KEY."
        except RateLimitError:
            self.history.pop()
            return "[Error] Rate limit or quota exceeded. Wait a moment or check billing."
        except APIConnectionError:
            self.history.pop()
            return "[Error] Could not reach the API. Check your internet connection."
        except APIStatusError as e:
            self.history.pop()
            return f"[Error] API returned status {e.status_code}: {e.message}"
        except Exception as e:  # last-resort safety net
            self.history.pop()
            return f"[Error] Unexpected problem: {e}"

        self.history.append({"role": "assistant", "content": reply})
        self._trim()
        return reply

    def _call_with_retry(self) -> str:
        """Call the API, retrying transient errors with exponential backoff."""
        for attempt in range(1, self.max_retries + 1):
            try:
                response = self.client.chat.completions.create(
                    model=self.model, messages=self._messages()
                )
                return response.choices[0].message.content.strip()
            except (RateLimitError, APIConnectionError):
                if attempt == self.max_retries:
                    raise
                time.sleep(2 ** attempt)  # 2s, 4s, ...
        raise RuntimeError("unreachable")


# ---------------------------------------------------------------------------
# Interactive CLI and demo
# ---------------------------------------------------------------------------
def interactive(assistant: ChatAssistant) -> None:
    print("AI Assistant ready. Commands: 'reset' clears memory, 'quit' exits.\n")
    while True:
        try:
            text = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye!")
            break
        if text.lower() in {"quit", "exit"}:
            print("Bye!")
            break
        if text.lower() == "reset":
            assistant.reset()
            print("Assistant: Memory cleared.\n")
            continue
        print(f"Assistant: {assistant.chat(text)}\n")


def demo(client: OpenAI, model: str) -> None:
    """Run a fixed set of test queries (single-turn, multi-turn, memory, errors)."""
    print("=== Single-turn ===")
    print(ask(client, "What is a large language model? Answer in one sentence.", model))

    print("\n=== Multi-turn with memory ===")
    bot = ChatAssistant(client, model)
    for q in ["My name is Aryan and I study AI.",
              "What is my name?",
              "Suggest one project idea related to what I study."]:
        print(f"You: {q}\nAssistant: {bot.chat(q)}\n")

    print("=== Memory reset ===")
    bot.reset()
    print("You: What is my name?\nAssistant:", bot.chat("What is my name?"))

    print("\n=== Error handling (empty input) ===")
    print(bot.chat("   "))


def main() -> int:
    parser = argparse.ArgumentParser(description="OpenAI chat assistant")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--demo", action="store_true", help="run scripted test queries")
    args = parser.parse_args()

    try:
        client = make_client()
    except RuntimeError as e:
        print(e)
        return 1

    if args.demo:
        demo(client, args.model)
    else:
        interactive(ChatAssistant(client, args.model))
    return 0


if __name__ == "__main__":
    sys.exit(main())
