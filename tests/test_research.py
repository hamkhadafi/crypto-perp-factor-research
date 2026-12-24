import pandas as pd
import pytest

from perpfactors import cli
from perpfactors.config import DEV_END
from perpfactors.research import development_data


def test_holdout_is_removed():
    frame = pd.DataFrame({"date": [DEV_END, DEV_END + pd.Timedelta("1D")]})
    panel, universe = development_data(frame, frame)
    assert panel["date"].max() == universe["date"].max() == DEV_END


def test_holdout_command_refuses_a_second_run(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "reports").mkdir()
    (tmp_path / "reports" / "holdout.md").write_text("done")
    with pytest.raises(SystemExit, match="has been used"):
        cli.holdout()
