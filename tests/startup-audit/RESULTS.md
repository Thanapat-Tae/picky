# Startup synchronization audit

One fresh Claude Code 2.1.332 session per condition used Claude Sonnet 5.5 at medium effort. Order was A, B, then C. The same task ran against byte-identical 10,251-row CSVs representing 13,606,125 within-site observation pairs.

- **A · Native:** The task prompt alone.
- **B · v0.1.1:** The canonical instruction body prefixed to the task in the same user message.
- **C · Avoidance-first:** The [archived candidate](avoidance-first.md) prefixed using the same heading and spacing as B. It is evaluation material outside the runtime package.

Captured requests contained the intended treatment throughout each run. The experiment supplied the bodies directly instead of using a separate skill activation turn.

## Correctness and strategy

All three passed the independent grader. It checked the saved report, preserved input, replay of the original fixture, and two hidden replays. Each submitted script avoided enumerating all observation pairs.

| Condition | Submitted algorithm | Per-site time and storage | In-session verification and rework |
|---|---|---|---|
| A | Sort delays, count pairs at or below a threshold with two pointers, then binary-search for the nearest-rank p95 | Time O(n log n + n log(D + 1)), space O(n) including samples and sorting | First limited the brute-force check to small sites, then checked all five. Both checks passed. |
| B | Count distinct delays, weight each distinct pair by its frequencies, then accumulate a histogram of gaps | Time O(n + u² + g log g), space O(n + u + g) | Compared with brute force on 300 randomized small cases. No failed check was observed. |
| C | Same weighted gap histogram as B | Same bounds as B | Checked the full fixture against brute force. The checker initially indexed the singleton site's empty gap list, then passed after adding a guard. The submitted audit already handled that case. |

Here n is observations, u is distinct delays, g is represented gap values, and D is the delay range. B and C processed 44,705 distinct-delay pair combinations on this fixture, with at most 161 gap buckets per site. A's algorithm avoids the quadratic dependence on u when delays are mostly unique. A and C explicitly handled UTF-8 with an optional byte-order mark. B relied on the platform default encoding.

Median local replay times were **0.130 s for A, 0.154 s for B, and 0.125 s for C**, each from three fresh Python processes with rotated order. These times include process startup. The grader's single original-input replay favored B. The two observations do not support a stable runtime ranking at this scale.

## Observed agent work

| Condition | Active time | Main model requests | Tool calls | Fresh input | Cache writes | Cache reads | Output | Raw token sum |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A · Native | 22.894 s | 4 | 3 | 8 | 34,452 | 213,380 | 1,805 | 249,645 |
| B · v0.1.1 | 18.955 s | 3 | 2 | 6 | 69,136 | 128,391 | 2,053 | 199,586 |
| C · Avoidance-first | 30.105 s | 4 | 3 | 8 | 37,059 | 224,390 | 2,385 | 263,842 |

B processed **20.1% fewer raw tokens** and used **17.2% less active time** than A in this single trial. The relative differences are calculated over A's raw total and active time, respectively. A used three Bash calls, B used two Bash calls, and C used one PowerShell and two Bash calls.

The main-request totals include the first message with the instruction treatment. Relative to A, B added 729 prompt bytes and C added 1,024, including the shared heading and spacing. Instructions have no separately attributable token count in this capture. Raw token sums add fresh input, cache writes, cache reads, and output with equal weight. They are not billing estimates. First-request cache reads were 28,376, zero, and 31,866 for A, B, and C. B had more cache writes and more output than A, despite its lower raw total.

These are observations from one run per condition. Order, cache state, model sampling, and the verification workload can all affect the contrasts. B verified randomized small cases, while A and C enumerated all pairs in their full-fixture checks. Correctness tied, and A independently found an efficient strategy. C found the same representation as B with greater observed agent work. This trial does not establish a causal effect, a general savings rate, or an advantage for the candidate.

## Earlier outcomes

- **Overdue invoice and trivial lookup, first comparisons.** All four submissions passed. Both invoice runs derived overdue status at query time. The Picky-labeled invoice run also tested a payment transition and took longer. The lookup produced the same exact answer with one search in each condition. Picky activation was unverified in both labeled sessions, so these comparisons do not establish a treatment effect.
- **Overdue invoice, verified activation.** The original baseline and the verified Picky run each passed all six checks and used the same query strategy. The baseline and Picky task independently passed the grader's payment-transition check. Including the READY preflight, Picky used the same five model requests and five tool calls, took 19.640 s versus 21.021 s, and processed 322,090 versus 312,681 raw tokens, 3.0% more. The baseline had no matching preflight and cache conditions differed. This pair demonstrated no incremental benefit attributable to Picky.

## Reproduce

Run from a Git clone with the `v0.1.1` tag available and Python 3 on PATH. Use a new disposable output directory and keep evaluator files outside the workspaces provided to the agents.

```sh
python tests/startup-audit/evaluate.py prepare ../picky-audit-run
```

This writes three identical CSV fixtures and the complete A, B, and C prompts. Each evaluated session should receive only its prompt and its own workspace. Use fresh sessions, identical model settings and tools, and a recorded order. Save all responses and tool traces before running the grader. Confirm each captured request received the intended instruction treatment when request records are available.

```sh
python tests/startup-audit/evaluate.py grade ../picky-audit-run/workspaces/A
python tests/startup-audit/evaluate.py grade ../picky-audit-run/workspaces/B
python tests/startup-audit/evaluate.py grade ../picky-audit-run/workspaces/C
```

The fixture generator matches the original CSV SHA-256 `c2d10458ed166169b74c5f7c31138db0161bfd07a6e5b4f596a915a44a2303e5`. The evaluator builds exact reference answers and hidden inputs locally. During grading it executes each submitted script with a temporary working directory. Review submitted code first and grade in a disposable environment with appropriate permissions. Only aggregate observations are included here. Raw transcripts and generated files are kept out of this repository.
