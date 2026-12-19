# Answer Key — Quiz 01-08

> Instructor material. Cross-referenced to `assessments/season-01/quizzes/quiz-01-08.md` by question number.
> Lesson pointers use `seasons/season-01/lessons/01-08-rust-foundations-and-async-tokio.md`; section numbers refer to that chapter's sections (topic in parentheses).

---

## Section A — Multiple choice

### Q1 — Correct: C

The assignment `let s2 = s1;` **moves** ownership of the `String`'s heap buffer into `s2`. A `String` is not implicitly copied or reference-counted: after the move, `s1` is no longer a valid value, and the compiler rejects the later use of `s1` with "borrow of moved value". This is exactly the mechanism that makes double-free impossible — there is always exactly one owner responsible for freeing.

**Traps:** Option D reflects the misconception that Rust checks borrows at *runtime*; the check is at compile time, so the program never gets to run. Option A assumes value semantics (deep copy) like Python or Java references, which Rust deliberately does not do for heap-owning types.

**Lesson:** `seasons/season-01/lessons/01-08-rust-foundations-and-async-tokio.md` §2 (Ownership and moves).

### Q2 — Correct: B

The aliasing rule is "one mutable borrow XOR many shared borrows": while any `&mut T` is alive, no other borrow may exist; while only `&T` borrows are alive, there may be arbitrarily many of them. This is what makes data races (concurrent unsynchronized read/write of the same data) unrepresentable in safe Rust.

**Traps:** Option D is the classic "I'll just be careful" answer — the compiler does not inspect whether you *actually* write; it forbids the coexistence of conflicting borrows outright. Options A and C each violate exclusivity of mutation.

**Lesson:** `seasons/season-01/lessons/01-08-rust-foundations-and-async-tokio.md` §3 (Borrowing: `&` and `&mut`).

### Q3 — Correct: D

`String` owns a growable, heap-allocated UTF-8 buffer and is responsible for freeing it. `&str` is a "string slice": a borrowed, fixed view consisting of a pointer and a length into bytes owned by someone else (a `String`, a string literal, etc.). Function signatures take `&str` to accept any string source without taking ownership or allocating.

**Traps:** Option B inverts the two roles. Option C is false — both are always valid UTF-8, which is why Rust has separate `String`/`&str` and byte (`Vec<u8>`/`&[u8]`) types.

**Lesson:** `seasons/season-01/lessons/01-08-rust-foundations-and-async-tokio.md` §3 (String vs `&str`).

### Q4 — Correct: A

`?` on a `Result` is explicit, typed early-return: on `Ok(v)` it yields `v` and execution continues; on `Err(e)` it converts `e` via the `From` trait when the error types differ, and returns `Err(e)` from the enclosing function immediately. There is no invisible stack unwinding — the propagation path is visible in the function's signature.

**Traps:** Option B treats `?` like Python's `raise` or Java's unchecked exception — the single most common import from prior languages. Option C describes `unwrap_or_default`-style behavior, which `?` never does.

**Lesson:** `seasons/season-01/lessons/01-08-rust-foundations-and-async-tokio.md` §4 (`Result`, `Option`, and the `?` operator).

### Q5 — Correct: B

`std::fs::read_to_string` is a blocking syscall: the calling thread sits idle until the kernel answers. On Tokio, that thread is a worker running many tasks; blocking it stalls the entire scheduler lane — every other task on that thread stops making progress, timers fire late, and the runtime can deadlock. `tokio::fs` offloads the operation to the blocking thread pool so async workers keep polling.

**Traps:** Option A is wrong — `std::fs` is perfectly safe, just blocking. Option C is wrong — async file I/O is not about speed; it is about not monopolizing the executor.

**Lesson:** `seasons/season-01/lessons/01-08-rust-foundations-and-async-tokio.md` §6 (Blocking in async: `std::fs` vs `tokio::fs`).

### Q6 — Correct: A

The derived `Serialize`/`Deserialize` implementations are inverses for types like `Point`: `to_string` produces JSON text, and `from_str` on that text reconstructs an equal value of the same type. That symmetry is what lets Rust structs cross a process boundary (for example, a JSON-RPC payload) and be consumed back into typed data safely.

**Traps:** Option C is false and is a real production trap: `serde_json` serializes `f64::NAN` to `null`, so NaN does **not** survive a round-trip. Option D confuses serde with schema validation — serde checks structure at deserialization time, not against a JSON Schema document.

**Lesson:** `seasons/season-01/lessons/01-08-rust-foundations-and-async-tokio.md` §5 (serde derives and round-trips).

---

## Section B — Short answer

### Q7 — Panics vs recoverable errors (15 pts)

Model answer (award roughly 5 pts per part):

- (a) **Panic** when a *program invariant* is broken — the bug is in your code and no caller could meaningfully recover: an index arithmetic error you proved impossible, an empty-`Vec` pop that violates a precondition. **Return `Result`/`Option`** for *expected, recoverable* conditions a caller must handle: file not found, malformed JSON, a value absent from a map. Concretely: `Vec::pop` returns `Option<T>` (empty is normal); `std::fs::read` returns `Result` (I/O failure is expected); `unreachable!()`/index overflow panics (should be impossible).
- (b) The type system encodes outcomes in the *return type*: `Option<T>` says "absent or present" (`None`/`Some(v)`); `Result<T, E>` says "success or a typed failure" (`Ok(v)`/`Err(e)`). The compiler forces the caller to branch (typically via `match` or `?`) before the value can be used — absence and failure cannot be silently ignored.
- (c) Any one of: no invisible control flow — every propagation is visible in signatures and `?` calls, so you can see what can fail by reading the types; there is no base `Exception` catching everything; panics do not cross `.await` points like exceptions across threads — a panicking task is isolated rather than unwinding the whole process.

**Traps:** "Panic for any error and catch it up top" — Rust has no catch-all; panics are for bugs, not for I/O. "Option is just a nullable pointer" — it is an enum the compiler forces you to unpack.

**Lesson:** `seasons/season-01/lessons/01-08-rust-foundations-and-async-tokio.md` §4 (Panics vs errors; `Result`, `Option`, `?`).

### Q8 — Shared async state: `Arc` + `tokio::sync::Mutex` (15 pts)

Model answer (roughly 5 pts per part):

- (a) `Rc` uses a **non-atomic** reference count and is explicitly `!Send`: it is not safe to move between threads, and Tokio tasks may run on different worker threads, so the compiler rejects `Rc` shared into `spawn`. `Arc` ("atomically reference counted") uses atomic counters, making shared ownership across tasks sound.
- (b) A `std::sync::Mutex` guard is held until it drops. If you `.await` while holding it, the task may be suspended for an unbounded time with the lock still taken: other workers spin/block on it, and in single-threaded runtimes this deadlocks outright. Worse, a guard alive across `.await` can make the future `!Send`, which `spawn` rejects.
- (c) `Arc` provides shared ownership across tasks (clone the `Arc`, move it into each task); `tokio::sync::Mutex` is an async-aware mutex whose `lock()` returns a future — the task *yields* to the runtime while waiting instead of blocking a worker thread, and the guard is only held between `.await` points under your control.

**Traps:** "Use `std::sync::Mutex` everywhere — it's faster" — fine for short, lock-held-without-await critical sections, dangerous in async code. "Wrap in `Arc<Mutex<...>>` with `RefCell`" — `RefCell` is also `!Send`.

**Lesson:** `seasons/season-01/lessons/01-08-rust-foundations-and-async-tokio.md` §7 (Shared async state: `Arc` and `tokio::sync::Mutex`).

### Q9 — Why Rust eliminates memory-safety bug classes (15 pts)

Model answer — any three of the following, each with its rule (5 pts each; rule + bug class must be paired correctly):

- **Use-after-free / dangling references** — the borrow checker proves every reference's lifetime ends before the owner is dropped or moved; you cannot keep a borrow of something that no longer exists.
- **Double-free** — exactly one owner at a time; moves transfer ownership; dropping happens once, automatically, when the owner leaves scope. There is no second handle that could free it.
- **Memory leaks from forgotten cleanup** — deterministic drop at end of scope (RAII); no reliance on a runtime GC or on manual `free` discipline.
- **Data races** — the "one mutable XOR many shared" rule plus `Send`/`Sync` marker traits make concurrent unsynchronized read/write a compile-time error; safe code cannot race.
- **Null dereferences** — there is no null; absence is `Option<T>`, and the compiler forces a check before use.

The key sentence: these guarantees are **compile-time and static** — no runtime GC, no runtime borrow locks, no sanitizers required; the bug classes are unrepresentable in safe Rust, and `unsafe` (the explicit escape hatch) is the only place they can reappear.

**Traps:** "Rust prevents them with a garbage collector" — the opposite: no GC, ownership instead. "Rust prevents all bugs" — only memory-safety/aliasing classes; logic bugs remain.

**Lesson:** `seasons/season-01/lessons/01-08-rust-foundations-and-async-tokio.md` §1 (Why Rust: the memory-safety bug classes) and §3 (Borrowing).

---

## Section C — Code comprehension

### Q10 — (25 pts)

Reference answers and point split:

- **(a) 8 pts** — The program prints exactly:
  ```
  value=255
  ```
- **(b) 6 pts** — The `Err(_deadline_elapsed)` arm runs. `tokio::time::timeout(d, fut)` wraps `fut` in a future that resolves to `Ok(fut's output)` if it finishes within `d`, or `Err(Elapsed)` when the deadline passes first. Here the spawned task sleeps 500 ms before sending, while the deadline is 50 ms, so the deadline wins and `timeout` yields `Err`. The inner `rx.recv()` future resolves to `Option<u32>` (`Some(v)` per message, `None` once all senders drop), which is why the `Ok` arms are `Ok(Some(v))` and `Ok(None)`.
- **(c) 6 pts** — It prints `value=42` via the `Ok(Some(v))` arm. With a 5 ms sleep, the sender completes and the receiver's `recv()` resolves to `Some(42)` well before the 50 ms deadline, so `timeout` yields `Ok(Some(42))` and `v = 42`.
- **(d) 5 pts** — (i) `tokio::select!` — races multiple futures and takes the first that completes, cancelling the rest. (ii) The `JoinHandle` returned by `tokio::spawn` — awaiting it yields the task's result (as `Result<T, JoinError>`, since the task may panic).

**Common traps:** Thinking `timeout` panics or returns `Option`. Thinking the program hangs — it does not: after `main` prints and returns, the still-sleeping spawned task is simply dropped with the runtime. Confusing the two `Ok` arms: `Ok(None)` means "channel closed, all senders dropped", not "timeout".

**Lesson:** `seasons/season-01/lessons/01-08-rust-foundations-and-async-tokio.md` §6 (`#[tokio::main]`, `spawn`/`JoinHandle`, `select!`, `time::timeout`, mpsc channels).
