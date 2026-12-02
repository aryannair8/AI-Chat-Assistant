# Chat Completions Assistant (OpenAI SDK + Google Gemini)

An AI assistant in Python using the OpenAI Python SDK and Chat Completions format, powered by Google Gemini through its free OpenAI-compatible endpoint (the OpenAI API itself is paid), with single-turn and multi-turn chat, conversational memory, secure key handling and exception handling. Includes a Custom GPT configuration.

## Objectives
- Integrate an LLM into a Python application using the Chat Completions API format
- Keep API credentials out of source code (Colab Secrets / environment variables)
- Implement single-turn and multi-turn conversations
- Add conversational memory and basic error handling
- Test with varied queries and document the results
- Design a customised assistant (Custom GPT) using prompt engineering

## Repository structure
```
OpenAI-Chat-Assistant/
├── python-chat-completions/
│   ├── chat_assistant.py            # main source code (CLI + reusable class)
│   ├── test_chat_assistant.py       # offline unit tests (mocked API)
│   ├── openai_chat_assistant.ipynb  # Google Colab notebook
│   └── docs/test_results.md         # test table & observations
├── custom-gpt/
│   └── gpt_configuration.md         # GPT name, instructions, starters, tests
├── screenshots/                     # output screenshots
├── requirements.txt
├── .env.example                     # template only; real .env is git-ignored
└── .gitignore
```

## Implementation steps
1. **Secure credentials** – `load_api_key()` checks Colab Secrets, then the `GEMINI_API_KEY` environment variable / `.env`. The key is never hard-coded and `.env` is git-ignored.
2. **Single-turn** – `ask()` sends a system prompt plus one user message; nothing is remembered.
3. **Multi-turn + memory** – `ChatAssistant` stores user/assistant messages in `history` and re-sends them each turn. A sliding window (`max_history`) limits token growth. `reset()` clears memory.
4. **Exception handling** – handles empty input, `AuthenticationError`, `RateLimitError`, `APIConnectionError` and other API status errors. Transient errors retry with exponential backoff; a failed turn is removed from memory so history stays consistent.
5. **Testing** – 10 offline pytest tests with a fake client, plus live test queries recorded in `docs/test_results.md`.

## Execution procedure

### Google Colab
1. Upload `openai_chat_assistant.ipynb` to Colab.
2. Get a free key at https://aistudio.google.com/apikey. Click the 🔑 **Secrets** icon → add `GEMINI_API_KEY` → enable *Notebook access*.
3. Run all cells.

### Local (Windows PowerShell)
```powershell
pip install -r requirements.txt
$env:GEMINI_API_KEY = "your-key-here"     # or copy .env.example to .env
cd python-chat-completions
python chat_assistant.py            # interactive chat
python chat_assistant.py --demo     # scripted test queries
python -m pytest -q                 # offline tests, no key needed
```

## Switching provider
The endpoint and model are plain settings: `LLM_BASE_URL` and `GEMINI_MODEL` environment variables (defaults: Gemini endpoint, `gemini-3.5-flash-lite`). Pointing them at the OpenAI API (`https://api.openai.com/v1/`, `gpt-4o-mini`) with an `OPENAI_API_KEY` also works. If the default model name is retired, set `GEMINI_MODEL` to a current one.

## Custom GPT
See [`custom-gpt/gpt_configuration.md`](custom-gpt/gpt_configuration.md) for the name, instructions, conversation starters and test checklist.

## Learning outcomes
- How the Chat Completions message format (`system` / `user` / `assistant`) works
- LLMs are stateless: "memory" is the history you resend, which costs tokens, so it must be trimmed
- Good practice for secrets management and never committing keys
- Handling API failures gracefully with retries and clear messages
- Prompt engineering for a focused custom assistant

## Security note
No API keys are stored in this repository. If a key is ever committed by accident, revoke it immediately in Google AI Studio.
