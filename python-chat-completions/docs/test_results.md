# Test Results

Run `python chat_assistant.py --demo` (or the notebook), then paste the **real** outputs below and save screenshots in `../../screenshots/`. The "Expected" column describes what a correct run looks like; replace "Actual" with what you observed.

## A. Automated offline tests (no API key needed)
`python -m pytest -q` → **10 passed** (verified when this project was created).

## B. Live tests with the Gemini API (OpenAI-compatible endpoint)

| # | Test type | Input | Expected | Actual | Screenshot |
|---|-----------|-------|----------|--------|------------|
| 1 | Single-turn | "What is a large language model?" | One-sentence definition | _fill in_ | `screenshots/01_single_turn.png` |
| 2 | Single-turn (no memory) | "What did I just ask you?" | Model cannot recall previous call | _fill in_ | `screenshots/02_no_memory.png` |
| 3 | Multi-turn | "My name is Aryan…" then "What is my name?" | Answers "Aryan" | _fill in_ | `screenshots/03_multi_turn.png` |
| 4 | Memory follow-up | "Suggest a project for what I study" | Uses earlier context (AI) | _fill in_ | `screenshots/04_memory_context.png` |
| 5 | Memory reset | `reset`, then "What is my name?" | Does not know the name | _fill in_ | `screenshots/05_reset.png` |
| 6 | Empty input | `"   "` | `[Error] Please type something.` and no API call | _fill in_ | `screenshots/06_empty.png` |
| 7 | Invalid key | key = `sk-invalid` | `[Error] Invalid or missing API key.` | _fill in_ | `screenshots/07_bad_key.png` |
| 8 | No internet | disconnect and send a message | `[Error] Could not reach the API…` after retries | _fill in_ | `screenshots/08_offline.png` |

## Observations
_Write 3–4 lines: what worked, what surprised you, how memory affected answers, how token usage grows with history._
