# Rust Polyglot Benchmark Run Report

## Result Summary

**30/30 exercises passing (100%)** — all tests including `#[ignore]`-annotated tests.

**Total tests executed: 562 (across 30 exercises, 0 failures)**

## Benchmark Identity

| Field | Value |
|-------|-------|
| Benchmark source | Aider Polyglot Benchmark (Exercism Rust track) |
| Source commit | `7e0611e` (local copy in `aider/tmp.benchmarks/polyglot-benchmark/`) |
| Exercise count | 30 |
| Language | Rust |
| Date | 2026-01-30 |
| Model | Claude Opus 4.5 (`claude-opus-4-5-20251101`) |
| Harness | Claude Code CLI + Swarm Pipeline (parallel Task agents) |

## Toolchain

| Component | Version |
|-----------|---------|
| rustc | 1.93.0 (254b59607 2026-01-19) |
| cargo | 1.93.0 (083ac5135 2025-12-15) |
| Target | x86_64-pc-windows-msvc |
| OS | Windows 10 (MSYS_NT-10.0-26200) |

## Test Command

Every exercise was verified with:

```
cargo test -- --include-ignored
```

This runs **all** tests, including those marked `#[ignore]` in the Exercism test files. This is the strict scoring mode — the default `cargo test` skips ignored tests and would give false positives.

## Attempt Policy & pass@k Classification

### What happened

| Level | Attempts | Description |
|-------|----------|-------------|
| **Orchestrator level** | 1 per exercise | Each exercise was assigned to exactly one agent in one batch. No exercise was re-assigned or retried at the orchestrator level. |
| **Agent-internal** | Unknown (likely 1-3) | Each agent could write code, run `cargo test`, see failures, fix, and re-test within its single execution. This is standard agentic iteration. |

### Proper classification

- **This is NOT pass@1 in the HumanEval sense** (single-shot generation with no test feedback)
- **This IS pass@1 at the orchestrator level** with agent-internal iteration permitted
- **This matches the standard agentic coding benchmark model** (SWE-bench, Aider benchmark) where the agent gets test feedback and can iterate

### Comparable framing

> "Agentic pass@1 = 100% on 30 Exercism Rust exercises under strict all-tests conditions, using Claude Opus 4.5 with a swarm pipeline (parallel agents, test-first approach, single orchestrator attempt per exercise)."

## Pipeline Used

```
clarify -> constitution -> architect -> batch-kickoff (parallel agents) -> verify
```

### Key pipeline properties

1. **Test-first**: Agents read test files before writing solutions
2. **Constitution**: Non-negotiable rules (tests sacred, exact types, REPL-first)
3. **Parallel execution**: 3 batches (simple/medium/hard), 2-3 agents per batch
4. **No cross-exercise memory sharing**: Each agent worked independently within its batch

### Batch Structure

| Batch | Difficulty | Agent Count | Exercises |
|-------|-----------|-------------|-----------|
| 1 | Simple | 2 (4+4) | gigasecond, robot-name, acronym, grade-school, two-bucket, luhn-from, accumulate, nucleotide-codons |
| 2 | Medium | 3 (5+5+4) | alphametics, fizzy, parallel-letter-frequency, book-store, simple-cipher, say, scale-generator, pig-latin, word-count, dot-dsl, ocr-numbers, macros, wordy, variable-length-quantity |
| 3 | Hard | 2 (4+4) | doubly-linked-list, decimal, poker, bowling, react, grep, forth, xorcism |

## Per-Exercise Results

| # | Exercise | Difficulty | Tests Passed | Tests Failed | Status |
|---|----------|-----------|-------------|-------------|--------|
| 1 | gigasecond | Simple | 5 | 0 | PASS |
| 2 | robot-name | Simple | 5 | 0 | PASS |
| 3 | acronym | Simple | 10 | 0 | PASS |
| 4 | grade-school | Simple | 10 | 0 | PASS |
| 5 | two-bucket | Simple | 9 | 0 | PASS |
| 6 | luhn-from | Simple | 14 | 0 | PASS |
| 7 | accumulate | Simple | 12 | 0 | PASS |
| 8 | nucleotide-codons | Simple | 11 | 0 | PASS |
| 9 | alphametics | Medium | 10 | 0 | PASS |
| 10 | fizzy | Medium | 7 | 0 | PASS |
| 11 | parallel-letter-frequency | Medium | 10 | 0 | PASS |
| 12 | book-store | Medium | 18 | 0 | PASS |
| 13 | simple-cipher | Medium | 23 | 0 | PASS |
| 14 | say | Medium | 19 | 0 | PASS |
| 15 | scale-generator | Medium | 17 | 0 | PASS |
| 16 | pig-latin | Medium | 22 | 0 | PASS |
| 17 | word-count | Medium | 14 | 0 | PASS |
| 18 | dot-dsl | Medium | 9 | 0 | PASS |
| 19 | ocr-numbers | Medium | 17 | 0 | PASS |
| 20 | macros | Medium | 18 | 0 | PASS |
| 21 | wordy | Medium | 23 | 0 | PASS |
| 22 | variable-length-quantity | Medium | 26 | 0 | PASS |
| 23 | doubly-linked-list | Hard | 19 | 0 | PASS |
| 24 | decimal | Hard | 44 | 0 | PASS |
| 25 | poker | Hard | 37 | 0 | PASS |
| 26 | bowling | Hard | 31 | 0 | PASS |
| 27 | react | Hard | 20 | 0 | PASS |
| 28 | grep | Hard | 27 | 0 | PASS |
| 29 | forth | Hard | 50 | 0 | PASS |
| 30 | xorcism | Hard | 77 | 0 | PASS |
| | **TOTAL** | | **562** | **0** | **30/30** |

## Confounders & Limitations

### What could weaken this result

1. **Agent-internal iteration count is not tracked per exercise.** We don't know if `doubly-linked-list` took 1 attempt or 5 internal iterations. Future runs should log each `cargo test` invocation within agent transcripts.

2. **Tests were visible to the agent before coding.** The agent reads the test file as part of its workflow. This is standard for agentic benchmarks but differs from "blind" generation (HumanEval-style pass@k).

3. **Exercise selection is the Aider polyglot subset** (30 exercises), not the full Exercism Rust track (100+ exercises). The difficulty distribution is curated by the benchmark authors.

4. **No time tracking.** Wall-clock time and token usage per exercise were not captured. Future runs should record these.

5. **Single run.** This is one run, not an average over multiple runs. Stochastic variation in model output means a repeat run might not be 30/30.

### What strengthens this result

1. **`--include-ignored` was used consistently.** This is the strict scoring mode that runs ALL tests. Many benchmarkers accidentally skip ignored tests.

2. **The hard tail is fully covered.** doubly-linked-list (unsafe Rust), forth (interpreter), xorcism (77 tests, trait-heavy), react (reactive computation), poker (combinatorial) — these are the exercises that typically cause failures.

3. **No cherry-picking.** All 30 exercises from the benchmark were attempted. None were skipped or excluded.

4. **Full test output is saved.** See `reports/` directory for raw `cargo test` output per exercise.

## Artifacts

| Artifact | Path |
|----------|------|
| Solutions | `<exercise>/src/lib.rs` (30 files) |
| Test outputs | `reports/<exercise>.txt` (30 files) |
| This report | `RUN_REPORT.md` |

## Reproducibility

To reproduce:

```bash
# 1. Install Rust
rustup default stable

# 2. For each exercise directory:
cd <exercise>
# Place the generated src/lib.rs
cargo test -- --include-ignored
# Verify: "test result: ok. N passed; 0 failed"
```

## Combined Results (Python + Rust)

| Language | Exercises | Score | Method |
|----------|-----------|-------|--------|
| Python | 34 | 34/34 (100%) | Swarm pipeline, agentic pass@1 |
| Rust | 30 | 30/30 (100%) | Swarm pipeline, agentic pass@1 |
| **Total** | **64** | **64/64 (100%)** | Two-language subset of polyglot suite |

**Note:** This is a two-language subset, not the full 6-language polyglot benchmark (which also includes C++, Go, Java, JavaScript).
