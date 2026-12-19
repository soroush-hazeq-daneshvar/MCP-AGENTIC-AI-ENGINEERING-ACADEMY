# Answer Key — Quiz 01-11

> Instructor material. Cross-referenced to `assessments/season-01/quizzes/quiz-01-11.md` by question number.
> Lesson pointers use `seasons/season-01/lessons/01-11-tokens-tokenization-context-windows.md`; section numbers refer to that chapter's sections (topic in parentheses).

---

## Section A — Multiple choice

### Q1 — Correct: C

A tokenizer's vocabulary (typically 32k–128k entries for LLMs) is learned from a corpus: frequent whole words become single tokens, rarer words decompose into fragments, and every byte always has a fallback path so *any* text is encodable. A "token" is therefore a variable-length chunk — sometimes a word, sometimes a fragment like `ing` — and only the tokenizer's table decides the boundaries.

**Traps:** Option A fails the moment text contains rare words, numbers, or typos (`tokenization` may be several tokens). Option B describes byte-level fallbacks, not BPE tokens. Option D is the "4 chars/token" rule of thumb promoted to a law — it is an average over English prose, not a property of tokens.

**Lesson:** `seasons/season-01/lessons/01-11-tokens-tokenization-context-windows.md` §1 (Token vs word vs character).

### Q2 — Correct: B

BPE starts from individual bytes (or characters) and repeatedly merges the most frequent *adjacent pair* into a new symbol, re-counting after each merge. After thousands of merges the resulting ordered table of pair→token rules compresses frequent patterns: encode by applying merges in table order; decode by re-expanding. The greedy-most-frequent-pair loop is what makes the vocabulary compact and text compression effective.

**Traps:** Option A describes word-level pre-tokenization, which BPE runs *after* in many tokenizers, not the merge loop itself. Option C is character-level tokenization — a valid alternative design, but not BPE. Option D describes a hashing scheme, which would not be reversible (breaking the round-trip property).

**Lesson:** `seasons/season-01/lessons/01-11-tokens-tokenization-context-windows.md` §2 (BPE merge-table mechanics).

### Q3 — Correct: D

The model never sees "a list of message dicts". The chat template renders the structured conversation — system prompt, history, tool schemas, tool results — into one flat token string in the exact format the model was pretrained/finetuned on, including special tokens marking role boundaries. If you bypass or misuse the template, you present the model with an out-of-distribution format and quality collapses, even though the words are identical.

**Traps:** Option A — templates run at inference, no training happens. Option C — templates do not compress; they may even *add* tokens (special tokens, role markers).

**Lesson:** `seasons/season-01/lessons/01-11-tokens-tokenization-context-windows.md` §4 (Chat template rendering).

### Q4 — Correct: C

Everything the model "knows" about the session is whatever was rendered into the context window: system prompt, the message history (including its own replies), tool schemas, and tool results. A file that was never read into a message, or a database row never retrieved, is invisible to the model — this is precisely why tool calls exist, and why "the model is not reading your disk" is a security boundary, not a limitation to work around.

**Traps:** Options A, B, D are all wrong *in the other direction*: they are things the model *does* see, and students who miss this point later build "the model already has my file" assumptions into their designs.

**Lesson:** `seasons/season-01/lessons/01-11-tokens-tokenization-context-windows.md` §5 (What is inside the context window).

### Q5 — Correct: B

`num_ctx` sets the context window size — the number of tokens (prompt + generated) the runtime allocates working memory for, principally the KV cache. It is a request-time `options` field in Ollama (`options: {"num_ctx": 4096}`). Larger values cost memory (see the KV cache growth discussion); smaller values truncate or reject long conversations. It has nothing to do with concurrency (A), output length (C — that is `num_predict`), or vocabulary size (D).

**Lesson:** `seasons/season-01/lessons/01-11-tokens-tokenization-context-windows.md` §5 (Context windows and `num_ctx` in Ollama).

### Q6 — Correct: A

At ~4 characters per token, 100 tokens ≈ 400 characters of typical English. The lesson presents this strictly as an engineering rule of thumb for budgeting (e.g., "a 4096-token window is roughly 16k characters of English") — never as an exact conversion, which only the model's own tokenizer can compute.

**Traps:** Option C inverts the ratio (that would be a 1:1 char:token model of the world). Option B assumes tokens are words (average English word ≈ 5 chars + space ≈ 6 — and many words split into multiple tokens anyway).

**Lesson:** `seasons/season-01/lessons/01-11-tokens-tokenization-context-windows.md` §3 (The ~4 chars/token rule of thumb, labeled as approximation).

---

## Section B — Short answer

### Q7 — Toy BPE round-trips (15 pts)

Model answer (5 pts per part):

- (a) **Round-trip property:** for any input string *s* (any bytes, in general), `decode(encode(s)) == s` — encoding into token IDs and decoding back reproduces the input exactly, byte for byte.
- (b) **Why it holds:** encoding only *splits* the string into pieces drawn from the vocabulary and never rewrites the underlying bytes; every merge is a concatenation of two existing symbols, so decoding each token and concatenating in order reconstructs the original byte sequence. Byte-level BPE additionally guarantees every possible input byte sequence is representable (byte fallbacks), so nothing is ever dropped or normalized away silently.
- (c) **No.** Tokenization is context/pre-tokenization dependent: the same character sequence can split differently depending on the merges that apply around it. Example: `token` appearing in "tokens" may tokenize as `token` + `s`, but in "tokenizer" as `token` + `izer`; and "Token" at the start of a sentence may differ from lowercase "token" (case is part of the byte sequence). The count of tokens per word is not a stable constant — only the byte content round-trips.

**Traps:** "BPE lowercases everything" — no, that would break the round-trip; modern LLM tokenizers are byte-faithful and case-sensitive. "A word always tokenizes the same way" — false, as (c) shows.

**Lesson:** `seasons/season-01/lessons/01-11-tokens-tokenization-context-windows.md` §2 (BPE merge-table mechanics; toy tokenizer round-trip property).

### Q8 — Truncation strategies (15 pts)

Model answer (5 pts per part, any two reasonable strategies for (a)):

- (a) Strategies: (1) **drop-oldest** — remove the oldest user/assistant turns (possibly in pairs) and keep the system prompt and the most recent turns; (2) **summarize-and-replace** — compress older history into a short summary message before dropping the raw turns; (3) **sliding window with re-injection of critical facts** — keep the last N turns plus a digest of durable facts; (4) reject the request and ask the user to start a new session.
- (b) Trade-offs: drop-oldest silently loses earlier instructions and decisions — the agent may repeat work or contradict decisions it made earlier ("forgetting" constraints); summarize-and-replace depends on the quality of the summarizer and can bake in hallucinated details — errors in the summary become the session's false memory.
- (c) The **system prompt** (role, rules, safety constraints) — and, in a tool-using session, the **tool schemas** — should be re-injected/kept after truncation, because the model cannot obey instructions it can no longer see.

**Traps:** "Truncate the middle of the newest message" — destroys the current request. "Truncation is lossless" — by definition it is not; the question asks for the failure mode, not a denial.

**Lesson:** `seasons/season-01/lessons/01-11-tokens-tokenization-context-windows.md` §6 (Truncation strategies; KV cache memory growth).

### Q9 — Tokenization risks and schema budgets (15 pts)

Model answer (roughly 8 pts (a), 7 pts (b)):

- (a) The model consumes *tokens*, not the characters you typed. Unusual inputs change the token sequence: unexpected whitespace or zero-width characters split merges differently; Unicode homoglyphs (e.g., Cyrillic 'а' replacing Latin 'a') produce entirely different token IDs that *look* identical to a human reviewer; adversarial suffixes deliberately construct token sequences that flip model behavior while reading as garbage text. Consequences: keyword filters built on characters can miss what the model actually attends to; prompts "containing the same text" can behave differently; log files full of high-entropy strings tokenize far less efficiently than prose.
- (b) In a tool-using session, the runtime injects every registered tool's schema (name, description, JSON Schema of parameters) into the prompt so the model knows what it can call. Each schema costs tokens from the fixed window, so registering dozens of tools can consume thousands of tokens before the conversation even starts — leaving less room for history and output, and raising both latency and cost. Practical consequence: register only the tools relevant to the task, keep descriptions tight, and treat tool count as a first-class design budget.

**Traps:** "The model sees my file as I see it" — it sees whatever survived tokenization, and homoglyphs are invisible at the character level to human review. "Tool schemas are metadata, not prompt content" — on the wire they are rendered into the prompt and charged against the context budget.

**Lesson:** `seasons/season-01/lessons/01-11-tokens-tokenization-context-windows.md` §5 (tool schemas consume context) and §7 (tokenization oddities as an input risk).

---

## Section C — Code comprehension

### Q10 — (25 pts)

Reference answers and point split:

- **(a) 8 pts** — Exact output:
  ```
  prompt_tokens=10
  used=1390
  free=2706
  ```
  Trace: `est_tokens(43) = max(1, 43 // 4) = max(1, 10) = 10`; `used = 1200 + 180 + 10 = 1390`; `free = 4096 − 1390 = 2706`.
- **(b) 9 pts** — The log excerpt is `est_tokens(12000) = 12000 // 4 = 3000` tokens. It does **not** fit: 3000 > 2706 free (and even if it were ≤ 2706, some of the window must remain for the model's *output*). For the request to proceed with `num_ctx=4096`, something must change: truncate/trim the log excerpt (head/tail/filtered subset), summarize it, or increase `num_ctx` (which increases KV-cache memory). Otherwise the runtime either rejects the oversized prompt or effectively truncates it — and the model only ever sees the tokens that actually fit.
- **(c) 8 pts** — It is acceptable as a *sanity check* because it converts character counts, which engineers naturally have, into an order-of-magnitude token budget, and typical English prose averages roughly 4 characters per token. It becomes unreliable when: (1) the text is **not typical English prose** — code, JSON, log lines, URLs, and non-English languages tokenize very differently (often more tokens per character); (2) exactness matters — token counts vary by tokenizer/model and by content (rare words, numbers, whitespace oddities), so precise billing or strict window fitting requires running the model's actual tokenizer. (Any two well-argued situations earn the points.)

**Common traps:** Integer division: `43 // 4` is 10, not 10.75 (and `max(1, ...)` only matters for empty strings). Forgetting that `free` must also cover the model's *generated* tokens, not just input. In (b), answering "yes, 3000 fits since it's under 4096" — the budget already has 1390 tokens committed.

**Lesson:** `seasons/season-01/lessons/01-11-tokens-tokenization-context-windows.md` §3 (the ~4 chars/token rule of thumb) and §5 (context window contents; `num_ctx`).
