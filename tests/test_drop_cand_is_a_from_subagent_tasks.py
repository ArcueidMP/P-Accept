"""Host-subagent Stage C bundles do not say which side of a duel is the candidate."""

from __future__ import annotations

import json

import pytest

from p_accept.evaluators import (
    HostSubagentOfflineEvaluator,
    SubagentTasksPending,
    export_subagent_tasks,
    submit_subagent_results,
)
from p_accept.evaluators.base import CheckpointStore
from p_accept.ranking import run_direct_pairwise_verification


def test_stage_c_bundle_hides_candidate_side_and_resume_keeps_orientation(tmp_path):
    ev = HostSubagentOfflineEvaluator()
    ckpt_path = tmp_path / "ckpt.jsonl"
    cand_text = "# [Paper_03]\n\n" + "CAND_BODY " * 200
    refs = [("REF1", "# [Paper_07]\n\n" + "REF_BODY " * 200)]

    def run():
        return run_direct_pairwise_verification(
            "CAND", cand_text, refs, ev, checkpoint=CheckpointStore(ckpt_path), bidirectional=True, strict=True
        )

    with pytest.raises(SubagentTasksPending) as exc:
        run()
    tasks_path = export_subagent_tasks(
        exc.value.tasks,
        subagent_dir=tmp_path / "sub",
        stage=exc.value.stage,
        checkpoint_path=ckpt_path,
        model_spec="host:subagent",
    )
    bundle = json.loads(tasks_path.read_text(encoding="utf-8"))
    assert len(bundle["tasks"]) == 2
    for task in bundle["tasks"]:
        assert not any("cand" in key for key in task["record_template"])

    # The resumed run still orients each duel from its own job, so the candidate wins both.
    responses = {}
    for task in bundle["tasks"]:
        cand_in_a = task["user_prompt"].index("CAND_BODY") < task["user_prompt"].index("REF_BODY")
        responses[task["cache_key"]] = {
            "winner": "A" if cand_in_a else "B",
            "margin_A_minus_B": 2 if cand_in_a else -2,
            "verdict_reason": "x",
        }
    responses_path = tmp_path / "responses.json"
    responses_path.write_text(json.dumps(responses), encoding="utf-8")
    assert submit_subagent_results(tasks_path, responses_path) == 2

    result = run()
    assert result.pw_win_rate == 1.0
    assert result.anchor_details[0]["outcome"] == "WIN"
    assert result.anchor_details[0]["cand_margin"] == 2.0
