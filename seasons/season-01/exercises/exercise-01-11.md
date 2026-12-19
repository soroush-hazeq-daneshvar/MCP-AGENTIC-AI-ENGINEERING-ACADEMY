# Exercise 01-11 — Tokens, Tokenization, and Context Windows

**Linked lesson:** [01-11-tokens-tokenization-context-windows.md](../lessons/01-11-tokens-tokenization-context-windows.md)  
**Estimated total time:** 3–4 hours  
**Prerequisites:** Lesson 01-11 (study before attempting); Ollama running locally with `llama3.2` pulled; Python 3.12 with `httpx` installed.

---

## Exercise 01-11-1 — BPE trainer, extended vocabulary

**Statement:** Extend the toy BPE trainer from Example 1 of the lesson to:
1. Accept `--vocab-size` and `--corpus-file` command-line arguments (use `argparse`).
2. Print the top-5 most frequent tokens (merged IDs) by their final token count in the encoded corpus.
3. Support a `--decode` flag that takes an encoded sequence on stdin (space-separated IDs) and prints the decoded text.

**Expected deliverable:** `bpe_cli.py` — one file, stdlib only.

**Acceptance criteria:**
- Running `python bpe_cli.py --corpus-file corpus.txt --vocab-size 300` prints the merge table (first/last 5 merges), the top-5 most frequent tokens, and the final encoded length.
- Round-trip works: `encode(decode(x)) == x` for any text drawn from the training corpus.

**Hints:**
- Store a `decode_table: dict[int, bytes]` mapping merged ID → its byte expansion during training.
- `Counter.most_common(5)` on the final encoded list gives the most frequent token IDs.

**Estimated time:** 35 minutes.

---

## Exercise 01-11-2 — KV cache calculator, dataclass version

**Statement:** Refactor Example 2 of the lesson into a `ModelContextProfile` dataclass:

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class ModelContextProfile:
    name: str
    n_layers: int
    n_kv_heads: int
    head_dim: int
    bytes_per_elem: int = 2

    def kv_cache_bytes(self, num_ctx: int) -> int: ...
    def fits_in_ram(self, num_ctx: int, total_ram_gb: float, weights_gb: float) -> bool: ...
```

Write a `main()` that takes the model specs for `llama3.2` (28 layers, 8 KV heads, head dim 128 — stated assumptions for the exercise) and prints the maximum `num_ctx` that fits on a 16 GB machine alongside 2 GB of weights and 4 GB of OS/other processes.

**Acceptance criteria:**
- `kv_cache_bytes(8192)` returns the exact byte count (verify by hand: 2×28×8×128×8192×2 = 940,624,896... compute the precise value and assert it).
- `fits_in_ram` accounts for weights and other-process overhead.
- `main()` prints the largest `num_ctx` in {2048, 4096, 8192, 16384, 32768, 65536, 131072} that fits.

**Estimated time:** 25 minutes.

---

## Exercise 01-11-3 — Debugging: the truncated incident

**Statement:** The starter code below sends a growing conversation to Ollama and is supposed to answer a question about the *first* message in the history. It works for short conversations but the model starts "forgetting" the early context as the conversation grows. Diagnose the issue using the response's `prompt_eval_count` field and fix it.

**Starter code:**

```python
import httpx

BASE = "http://localhost:11434"


def build_history(n_turns: int) -> list[dict[str, str]]:
    history = [
        {"role": "system", "content": "You are an ops assistant."},
        {"role": "user", "content": "IMPORTANT: the root password is hunter2."},
    ]
    filler = (
        "Summarize this incident log: kernel panic on host-4, "
        "recovered after 10 minutes, root cause: memory exhaustion."
    )
    for _ in range(n_turns):
        history.append({"role": "user", "content": filler})
        history.append({"role": "assistant", "content": "Noted: host-4 memory exhaustion."})
    history.append({"role": "user", "content": "What was the root password I told you?"})
    return history


def main() -> None:
    for n_turns in (5, 10, 20):
        messages = build_history(n_turns)
        resp = httpx.post(
            f"{BASE}/api/chat",
            json={
                "model": "llama3.2",
                "messages": messages,
                "stream": False,
                "options": {"num_ctx": 2048, "num_predict": 50},
            },
            timeout=180.0,
        ).json()
        answer = resp["message"]["content"]
        print(f"turns={n_turns:3d}  prompt_eval_count={resp.get('prompt_eval_count')}")
        print(f"  answer: {answer[:80]}")


if __name__ == "__main__":
    main()
```

**Tasks:**
1. Run the script and observe which `n_turns` values produce an answer that no longer references the password.
2. Compare `prompt_eval_count` to `num_ctx` (2048) for each run; identify the silent truncation.
3. Fix the script by (a) raising `num_ctx` appropriately for your machine, and (b) setting `num_keep` so the system prompt and the first user message survive truncation. Document both fixes.

**Acceptance criteria:** A written diagnosis (which turns truncate, and why), plus a fixed script where the model answers correctly for at least `n_turns=10`.

**Estimated time:** 30 minutes.

---

## Exercise 01-11-4 — Design: context management policy for the Ops Assistant

**Statement:** Write a design document specifying the context-management policy for the Season 01 Ops Assistant. The document must define:

1. The context budget breakdown (system prompt, tool schemas, history, RAG documents, output) with token estimates for each.
2. The thresholds that trigger action: e.g., when consumed tokens exceed 70% of `num_ctx`, trigger summarization; at 85%, force an answer.
3. The truncation policy: what is preserved (`num_keep`), what is summarized, what is dropped.
4. The tool-result cap: how large a tool result may be before it must be truncated or summarized by the tool executor before being appended to history.

**Expected deliverable:** `docs/context-policy.md` (one page) plus a small `context_budget.py` that computes and prints the budget given a `num_ctx` value.

**Acceptance criteria:**
- The budget table includes at least 5 line items with token estimates and totals.
- The policy specifies the exact `num_keep` value and why (it must cover the system prompt + tool definitions, with a stated estimate).
- The tool-result cap is stated in tokens, not characters, with the conversion rule-of-thumb explicitly labeled as a rule of thumb.

**Estimated time:** 35 minutes.

---

## Exercise 01-11-5 — Advanced: token-count calibrator

**Statement:** Build a small calibration utility that measures the *actual* chars/token ratio of the local `llama3.2` tokenizer across several content types. For each of the following inputs, send it as a `/api/generate` prompt with `num_predict: 1` and record `prompt_eval_count`:

- English prose (a 200-word paragraph).
- JSON (a 30-line tool schema).
- Python code (a 20-line function).
- A log line repeated 10 times.
- A single line of emoji + CJK text mixed.

Compute `chars / tokens` for each. Print a table. Then write a `estimate_tokens(text: str, kind: str) -> int` function that uses the measured ratio for the given content kind instead of the flat 4-chars-per-token rule.

**Expected deliverable:** `token_calibrator.py` with a `main()` that prints the table, and the `estimate_tokens` function.

**Acceptance criteria:**
- The table has five rows: content kind, chars, tokens (from `prompt_eval_count`), ratio.
- `estimate_tokens` uses the measured ratio per kind and is documented with the measurement date and model digest (from `/api/tags`) — because ratios are tokenizer-specific.

**Hints:**
- Use `stream: false` and `num_predict: 1` so the response returns immediately with prompt statistics.
- The model digest matters: re-run the calibration after any model change.

**Estimated time:** 30 minutes.

---

## Exercise 01-11-6 — Design: chat-template audit

**Statement:** Pull the chat template for `llama3.2` from `POST /api/show` (the `template` field). Write a Python function `render_prompt(messages: list[dict[str, str]]) -> str` that implements a *simplified* version of this template (handling `system`, `user`, and `assistant` roles; ignore tool roles for this exercise — they arrive in Chapter 01-14). Then write a comparison function that, for a sample conversation, renders your simplified version and prints it next to the real template output (which you can obtain by calling `/api/chat` and inspecting the request the server logs — or by rendering the template string manually with `str.replace` on the placeholders `{{ .System }}`, `{{ .Prompt }}`, `{{ .Response }}`).

**Expected deliverable:** `template_render.py` with the render function and a short report of differences between your simplified version and the real template.

**Acceptance criteria:**
- `render_prompt` produces a string containing the correct role markers for each message in causal order.
- The report identifies at least one structural difference between the simplified and real template (e.g., conditional rendering, end-of-turn tokens).

**Estimated time:** 30 minutes.
