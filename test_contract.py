"""Focused controlled-output tests; no native GenVM, network or model benchmark."""
import copy
import importlib.util
import itertools
import json
from pathlib import Path
import sys
import types
import unittest


class UserError(Exception): pass
class Return:
    def __init__(self, calldata): self.calldata = calldata


def load():
    runtime = types.SimpleNamespace(output=None, second=None, mutate=None, phase=0, prompts=[])
    gl = types.ModuleType("genlayer")
    gl.contract = types.SimpleNamespace(Contract=object)
    gl.storage = types.SimpleNamespace(TreeMap=dict)
    gl.public = types.SimpleNamespace(write=lambda f: f, view=lambda f: f)
    gl.message = types.SimpleNamespace(sender_address="0x" + "1" * 40)
    def prompt(value, response_format):
        assert response_format == "json"
        runtime.prompts.append(value)
        return copy.deepcopy(runtime.second if runtime.phase and runtime.second is not None else runtime.output)
    def run(leader, validator):
        runtime.phase = 0
        value = leader()
        if runtime.mutate: value = runtime.mutate(copy.deepcopy(value))
        runtime.phase = 1
        if not validator(Return(value)): raise AssertionError("Independent receipt disagreement")
        return value
    gl.nondet = types.SimpleNamespace(exec_prompt=prompt)
    gl.vm = types.SimpleNamespace(UserError=UserError, Return=Return, run_nondet_default=run)
    ty = types.ModuleType("genlayer.types"); ty.u64 = int; ty.__all__ = ["u64"]
    previous = {k: sys.modules.get(k) for k in ["genlayer", "genlayer.types"]}
    sys.modules.update({"genlayer": gl, "genlayer.types": ty})
    try:
        spec = importlib.util.spec_from_file_location("ProbeBasis", Path(__file__).with_name("ProbeBasis.py"))
        module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    finally:
        for k, v in previous.items():
            if v is None: sys.modules.pop(k, None)
            else: sys.modules[k] = v
    contract = module.ProbeBasis(); contract.cases = {}; contract.attempts = {}
    return module, contract, runtime, gl


class ProbeBasisTests(unittest.TestCase):
    def setUp(self):
        self.m, self.c, self.r, self.gl = load()
        self.candidates = [{"name": "Zero", "spec": "Accept exactly integer 0; reject every other input."},
                           {"name": "One", "spec": "Accept exactly integer 1; reject every other input."},
                           {"name": "Either", "spec": "Accept exactly integers 0 and 1; reject every other input."}]
        self.probes = [{"name": "zero", "question": "Does it accept integer 0?", "cost": 1},
                       {"name": "one", "question": "Does it accept integer 1?", "cost": 1},
                       {"name": "zero-expensive", "question": "Does it accept integer 0?", "cost": 3}]
        self.r.output = {"scope": "COMPLETE", "matrix": [["YES", "NO", "YES"], ["NO", "YES", "NO"], ["YES", "YES", "YES"]]}

    def open(self, candidates=None, probes=None, context="Each candidate is a deterministic integer-input adapter."):
        return self.c.open_case("Synthetic adapter diagnosis", context,
                                json.dumps(candidates or self.candidates, ensure_ascii=False), json.dumps(probes or self.probes, ensure_ascii=False))

    def assess(self, case_id=0):
        return self.c.assess(case_id, self.c.get_case(case_id)["case_hash"])

    def test_selection_and_deterministic_observation_resolution(self):
        self.open(); result = self.assess()
        self.assertEqual(result["analysis"]["minimum_cost"], 2)
        self.assertEqual(result["analysis"]["optimal_masks"], [3])
        basis_hash = self.c.select_basis(0, self.c.get_case(0)["receipt_hash"], 3)
        for values, candidate in [(["YES", "NO"], "Zero"), (["NO", "YES"], "One"), (["YES", "YES"], "Either")]:
            self.assertEqual(self.c.resolve(0, basis_hash, json.dumps(values))["candidate"], candidate)
        self.assertEqual(self.c.resolve(0, basis_hash, '["NO","NO"]')["status"], "UNMATCHED")
        self.assertEqual(self.c.get_case(0)["status"], "SELECTED")
        self.assertEqual(len(self.r.prompts), 2)

    def test_all_optimal_bases_match_independent_combination_reference(self):
        matrix = [["NO", "NO", "NO"], ["NO", "YES", "NO"], ["YES", "NO", "YES"], ["YES", "YES", "YES"]]
        probes = [{"cost": 1}] * 3
        reference = []
        for size in range(1, 4):
            for columns in itertools.combinations(range(3), size):
                if len({tuple(row[c] for c in columns) for row in matrix}) == 4:
                    reference.append((sum(probes[c]["cost"] for c in columns), sum(1 << c for c in columns)))
        minimum = min(cost for cost, _ in reference)
        winners = sorted(mask for cost, mask in reference if cost == minimum)
        actual = self.m.analyze(matrix, probes)
        self.assertEqual(actual["minimum_cost"], minimum)
        self.assertEqual(actual["optimal_masks"], winners)
        self.assertEqual(winners, [3, 6])

    def test_indistinguishable_candidates_return_witness_and_no_basis(self):
        self.open(); self.r.output["matrix"][1] = list(self.r.output["matrix"][0])
        result = self.assess()
        self.assertEqual(result["decision"], "UNSEPARABLE")
        self.assertEqual(result["analysis"]["indistinguishable_pairs"], [[0, 1]])
        with self.assertRaises(UserError): self.c.select_basis(0, self.c.get_case(0)["receipt_hash"], 3)

    def test_unknown_and_wrong_shape_are_bounded_fail_closed(self):
        self.open(); self.r.output["scope"] = "UNCERTAIN"
        self.assertEqual(self.assess()["decision"], "UNRESOLVED")
        self.r.output = {"scope": "COMPLETE", "matrix": ["YES", "NO", "YES"]}
        self.assess(); item = self.c.get_case(0)
        self.assertEqual(item["status"], "UNRESOLVED_FINAL")
        self.assertIsNone(self.c.get_attempt(0, 1)["matrix"])
        with self.assertRaises(UserError): self.assess()
        with self.assertRaises(UserError): self.c.select_basis(0, item["receipt_hash"], 3)

    def test_authorization_receipt_and_nonoptimal_mask_guards(self):
        self.open(); self.gl.message.sender_address = "0x" + "2" * 40
        with self.assertRaises(UserError): self.assess()
        with self.assertRaises(UserError): self.c.cancel(0)
        self.gl.message.sender_address = "0x" + "1" * 40
        with self.assertRaises(UserError): self.c.assess(0, "0" * 64)
        self.assess(); item = self.c.get_case(0)
        with self.assertRaises(UserError): self.c.select_basis(0, "0" * 64, 3)
        with self.assertRaises(UserError): self.c.select_basis(0, item["receipt_hash"], 7)
        with self.assertRaises(UserError): self.c.select_basis(0, item["receipt_hash"], True)
        bad = copy.deepcopy(self.probes); bad[0]["cost"] = True
        with self.assertRaises(UserError): self.open(probes=bad)

    def test_independent_matrix_and_full_receipt_disagreement(self):
        self.open(); self.r.mutate = lambda value: {**value, "analysis": {**value["analysis"], "minimum_cost": 0}}
        with self.assertRaises(AssertionError): self.assess()
        self.r.mutate = None
        different = copy.deepcopy(self.r.output); different["matrix"][0][0] = "NO"; self.r.second = different
        with self.assertRaises(AssertionError): self.assess()
        self.assertEqual(self.c.get_case(0)["attempts"], 0)

    def test_one_selection_hash_binding_and_cancellation(self):
        self.open(); self.assess(); item = self.c.get_case(0)
        basis_hash = self.c.select_basis(0, item["receipt_hash"], 3)
        with self.assertRaises(UserError): self.c.select_basis(0, item["receipt_hash"], 3)
        with self.assertRaises(UserError): self.c.resolve(0, "f" * 64, '["YES","NO"]')
        with self.assertRaises(UserError): self.c.resolve(0, basis_hash, '[true,false]')
        self.open()
        with self.assertRaises(UserError): self.c.assess(1, item["case_hash"])
        self.c.cancel(1)
        with self.assertRaises(UserError): self.assess(1)

    def test_maximum_inputs_reach_the_whole_classifier_prompt(self):
        candidates = [{"name": str(i) + "n" * 59, "spec": "🌐" * 689 + "CANDIDATE-" + str(i)} for i in range(4)]
        probes = [{"name": str(i) + "p" * 59, "question": "🌐" * 490 + "PROBE-END" + str(i), "cost": 1} for i in range(6)]
        self.open(candidates, probes, "🌐" * 1000)
        self.r.output = {"scope": "COMPLETE", "matrix": [["YES" if i & (1 << j) else "NO" for j in range(6)] for i in range(4)]}
        result = self.assess(); prompt = self.r.prompts[0]
        for i in range(4): self.assertIn("CANDIDATE-" + str(i), prompt)
        for i in range(6): self.assertIn("PROBE-END" + str(i), prompt)
        self.assertEqual(result["inspected_bytes"], len(prompt.encode("utf-8")))
        self.assertEqual(result["prompt_hash"], self.m.digest(prompt))
        self.assertLessEqual(result["inspected_bytes"], self.m.MAX_PROMPT_BYTES)
        self.assertFalse(result["truncated"])


if __name__ == "__main__": unittest.main()
