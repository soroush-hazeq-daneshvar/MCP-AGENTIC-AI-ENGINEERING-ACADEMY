# Season 01 — Further Reading (Optional)

> **Status:** optional · **Never normative:** nothing in Season 01's lessons, labs, or assessments requires these. They are here because they genuinely deepen the season's material.
> **Honesty rules:** only resources that verifiably exist are listed; books link to their official/library pages, not storefronts; no affiliations. If a resource might not exist, it was omitted rather than guessed.

---

## Protocols and data

- **Designing Data-Intensive Applications** — Martin Kleppmann (O'Reilly, 2017) — https://dataintensive.net — the standard engineering mental model for serialization, schema evolution, and distributed data flow; chapters 1–4 overlap this season most directly.
- **MDN HTTP documentation** — https://developer.mozilla.org/en-US/docs/Web/HTTP — practical, example-rich reference for methods, headers, and status codes; the working-day companion to RFC 9110.
- **High Performance Browser Networking** — Ilya Grigorik (O'Reilly; free web edition) — https://hpbn.co — TCP, TLS, and HTTP mechanics written for engineers; the "why is the network like this" background under lesson 01-04.
- **Beej's Guide to Network Programming** — https://beej.us/guide/bgnet/ — the classic sockets guide; C-flavored, but the file-descriptor and connection-lifecycle concepts transfer directly to STDIO transport thinking.

## Async Python

- **Python `asyncio` documentation** (official) — https://docs.python.org/3/library/asyncio.html — already the normative source in `official-sources.md`; listed here because the "Developing with asyncio" section is the best practical companion to lesson 01-06.
- **Python Concurrency with asyncio** — Matthew Fowler (Manning, 2022) — a full book-length treatment of the patterns lesson 01-06 compresses: queues, synchronization, graceful shutdown, testing async code.

## TypeScript and Node.js

- **TypeScript Handbook** (official) — https://www.typescriptlang.org/docs/handbook/ — the fastest honest path from "I know Python typing" to reading real TS; read before lab 01-07 if the syntax is new.
- **Node.js Design Patterns** — Mario Casciaro & Luciano Mammino (Packt, 3rd edition) — the event loop, promises, streams, and module patterns in depth; the book-length version of lesson 01-07.

## Rust

- **The Rust Programming Language** (official, free) — https://doc.rust-lang.org/book/ — the canonical first Rust book; chapters 1–10 plus the async chapter cover lesson 01-08's needs.
- **Asynchronous Programming in Rust** (official, free) — https://rust-lang.github.io/async-book/ — the async runtime model (`Future`, executors, `Pin`) that Tokio implements; short and dense.
- **Tokio tutorial** (official, free) — https://tokio.rs/tokio/tutorial — builds a working async Redis client step by step; the best single exercise companion for the Rust lab.
- **Rust for Rustaceans** — Jon Gjengset (No Starch Press, 2021) — intermediate Rust internals; strictly optional, best after Season 01.
- **Jon Gjengset's YouTube channel** — https://www.youtube.com/@jonhoo — deep-dive streams on Rust internals and async; optional, excellent for long-form learning.

## ML foundations

- **3Blue1Brown — Neural networks series** — https://www.3blue1brown.com/topics/neural-networks — the visual intuition for what lesson 01-10 formalizes; watch before the math, not instead of it.
- **Neural Networks: Zero to Hero** — Andrej Karpathy — https://karpathy.ai/zero-to-hero.html — builds backpropagation and a GPT from scratch, line by line; the single best supplement to lessons 01-09 and 01-10.
- **Deep Learning** — Ian Goodfellow, Yoshua Bengio, Aaron Courville (free web edition) — https://www.deeplearningbook.org — the graduate-level reference; use it as a dictionary, not a cover-to-cover read.

## LLM internals

- **The Illustrated Transformer** — Jay Alammar — https://jalammar.github.io/illustrated-transformer/ — the canonical visual walkthrough of the architecture in lesson 01-10; pairs directly with the "Attention Is All You Need" paper.
- **nanoGPT** — Andrej Karpathy — https://github.com/karpathy/nanoGPT — a minimal, readable GPT training implementation; read it after lesson 01-10 and the whole stack stops being abstract.
- **Build a Large Language Model (From Scratch)** — Sebastian Raschka (Manning, 2024) — one book that goes from tokenization to a working GPT implementation; the book-length version of lessons 01-10 through 01-13 for readers who want a single spine.
- **Hands-On Large Language Models** — Jay Alammar & Maarten Grootendorst (O'Reilly, 2024) — visual, practical tour of how LLMs represent and transform language; good between lessons 01-10 and 01-12.
- **Hugging Face learning portal** — https://huggingface.co/learn — free official courses (LLM course, etc.); framework-flavored, so treat it as consolidation after the fundamentals, not a substitute for them.

## RAG and retrieval

- **Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks** — Lewis et al., 2020 — https://arxiv.org/abs/2005.11401 — the paper that named RAG; read after lesson 01-12 to see the idea in its original form.
- **Lost in the Middle: How Language Models Use Long Contexts** — Liu et al., 2023 — https://arxiv.org/abs/2307.03172 — why position in the context window changes what the model reliably uses; directly sharpens lessons 01-11 and 01-12.
- **Sentence Transformers documentation** — https://sbert.net — the library lineage `all-minilm` comes from; useful when you go beyond the primer in lesson 01-12.

---

## How to use this list

- **Do not read it in order, and do not read all of it.** Pick by the chapter you are currently wrestling with; one item per topic is plenty on a first pass.
- **Primary sources come first.** When a further-reading item and `official-sources.md` disagree, the official source wins and the register is corrected.
- **Books are optional and paid** (except where a free official edition is linked). The academy's core path never requires purchasing anything.

*Primary, verified sources: `references/official-sources.md`. Season front door: `../README.md`.*
