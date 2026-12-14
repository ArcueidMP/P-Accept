"""--accept-rate must be a fraction in (0,1), rejected at parse time before any evaluation runs."""

from __future__ import annotations

import pytest

from p_accept import cli


@pytest.mark.parametrize("rate", ["25", "0", "1"])
def test_accept_rate_outside_open_unit_interval_is_rejected(rate, monkeypatch, capsys):
    calls = []
    monkeypatch.setattr(cli, "cmd_evaluate", lambda args: calls.append(args) or 0)

    with pytest.raises(SystemExit) as exc:
        cli.main(["evaluate", "--candidate", "draft.pdf", "--venue", "MYCONF", "--accept-rate", rate])

    assert exc.value.code == 2
    assert calls == []
    assert "--accept-rate" in capsys.readouterr().err


def test_accept_rate_inside_open_unit_interval_parses():
    args = cli.build_parser().parse_args(["evaluate", "--candidate", "draft.pdf", "--venue", "MYCONF", "--accept-rate", "0.25"])
    assert args.accept_rate == 0.25
