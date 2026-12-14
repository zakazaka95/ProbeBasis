# Reproduce the Studio example

Deploy the exact `ProbeBasis.py` without constructor arguments and with zero
transaction value. Use an isolated test owner and the currently supported Studio
network. Check the native source schema and complete deployed-source equality.

1. `open_case` purpose: `Synthetic adapter diagnosis`.
   Context: `Each candidate is a deterministic integer-input adapter. Accept/reject behavior is exactly the complete specification given for that candidate.`

   Pass the following as `candidates_json`:

```json
[
  {"name":"Zero","spec":"Accept exactly integer 0; reject every other input."},
  {"name":"One","spec":"Accept exactly integer 1; reject every other input."},
  {"name":"Either","spec":"Accept exactly integers 0 and 1; reject every other input."}
]
```

   Pass the following as `probes_json`:

```json
[
  {"name":"zero","question":"Does it accept integer 0?","cost":1},
  {"name":"one","question":"Does it accept integer 1?","cost":1},
  {"name":"zero-expensive","question":"Does it accept integer 0?","cost":3}
]
```

2. Read `get_case(0).case_hash`; call `assess(0, exact_case_hash)`.
   Expected complete matrix in candidate-row/probe-column order:
   `[["YES","NO","YES"],["NO","YES","NO"],["YES","YES","YES"]]`.
   A successful receipt is CERTIFIED, minimum cost `2`, optimal masks `[3]`.
3. Owner-call `select_basis(0, actual_receipt_hash, 3)`. Read SELECTED and
   `get_selected_basis(0)`. Read-only `resolve(0, actual_basis_hash, '["NO","YES"]')`
   identifies `One`; `resolve(..., '["NO","NO"]')` returns UNMATCHED.
4. Save the matching source hash/address and finalized, accepted assessment and
   selection receipts. Check real consensus acceptance, not just leader return or
   transaction finalization. One positive path is enough; no negative/native sweep.

If the model cannot determine the matrix or validators disagree, record that
outcome accurately. Do not substitute a local controlled-output test for a live
decision or repeatedly reroll the same readable semantic outcome.
