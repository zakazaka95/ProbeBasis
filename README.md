# ProbeBasis

Choose the cheapest non-adaptive diagnostic test suite that distinguishes all
supplied technical specifications. For example, three adapters can accept only
zero, only one, or either value. Two small acceptance probes identify each adapter;
an expensive duplicate probe should not inflate the selected suite.

## Semantic and deterministic work

An owner locks two to four named deterministic specs, a common technical context,
and one to six yes/no probes with positive integer effort costs. GenLayer validators
independently interpret the complete candidate-by-probe prediction matrix.
Missing information is UNCERTAIN, not an inferred NO. Only a complete matrix can
be certified.

The bounded deterministic optimizer enumerates every probe subset, projects each
candidate's observation signature, and retains **all** lowest-cost subsets with
distinct signatures. If two full rows are identical, no available subset can
separate them: UNSEPARABLE stores those candidate-index pairs as witnesses.
Adding a diagnostic probe or changing a spec requires a new locked case.

Validators independently rebuild the whole canonical receipt: ordered matrix,
locked input hash, complete prompt hash/byte count, indistinguishability witnesses,
minimum cost and every optimal mask. A format-only check or agreement on one
chosen plan is insufficient. Full prompts are checked against the byte budget
without truncation. No external calls or funds are involved.

## Durable selected basis

1. `open_case(purpose, context, candidates_json, probes_json)` locks the case.
2. Read `get_case(id).case_hash` and owner-call `assess(id, exact_case_hash)`.
3. For CERTIFIED, select any stored co-winner with
   `select_basis(id, exact_receipt_hash, probe_mask)`. The state becomes SELECTED.
4. `get_selected_basis(id)` returns its bound basis and hash. Later read-only
   `resolve(id, exact_basis_hash, observations_json)` maps a supplied observation
   vector to a unique candidate, or UNMATCHED. It makes no additional model call.

Positive integer costs avoid free irrelevant probes. Cost is an abstract declared
effort unit, not a payment, runtime measurement or evidence of feasibility.
Selection is permitted once and rejects a merely distinguishing but more
expensive suite. Cancellation prevents selection. At most two accepted unresolved
receipts are retained; network disagreement consumes no stored attempt.

## Scope and local tests

The basis is conditional on consensus interpretation of the supplied specs.
ProbeBasis does not execute tests, inspect deployed adapters or authenticate a
caller's observations. A MATCHED response is a prediction-table lookup, not proof
that a real system implements that candidate. It cannot invent a diagnostic
distinction when specs leave behavior open. This is technical planning, not a
legal, medical, credit or employment decision primitive.

Run `python test_contract.py -v`: eight focused standard-library tests with
controlled model/runtime outputs. Coverage includes an independent combination
reference, all optimal ties, an indistinguishable pair, unresolved scope, exact
receipt binding, one-time selection and full maximum-sized prompt inputs.
These are distinct from native GenVM execution and model-accuracy benchmarks.

## Studio Devnet example

[Contract](https://explorer-studio-dev.genlayer.com/address/0xa91E9E76a7527ce9ceA069f28cbDa400765b10f3) on chain 61997. Each transaction carried zero value and used test network fees.

All four transactions reached finality with accepted consensus.

- [deployment](https://explorer-studio-dev.genlayer.com/tx/0xd7e27db71ab2f9305ad16b6112f41cd0f48a928f7f74b2b64f12fcdf79fd5df6)
- [open](https://explorer-studio-dev.genlayer.com/tx/0x11149fe8ebd4cdcaf81fdbda0d6a62db915128499fb5a5a5c93751a92fcf54f0)
- [assess](https://explorer-studio-dev.genlayer.com/tx/0x191a5f6d29700aa4299e16596a6d4d273979026e0f393c92dfedaa4e83558d04)
- [select_basis](https://explorer-studio-dev.genlayer.com/tx/0x7bf204a856134172ae6725cd24843948cdd4e77fc7f52850dac028398bafb771)

The only cheapest suite used the two unit-cost probes. Mask 3 reached SELECTED with a cost of 2. The observations NO, YES identified One. NO, NO returned UNMATCHED.

[Recorded case and results](evidence/basic-demo.json) · [Reproduce the example](STUDIO-TEST.md)

Source SHA-256 · 8bd90885b186f3b9c5692ca22b4a6ee957d394cd153f59b086f0558f99b744ec

