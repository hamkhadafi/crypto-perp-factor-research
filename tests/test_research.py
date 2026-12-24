import pandas as pd

from perpfactors.config import DEV_END
from perpfactors.research import development_data


def test_holdout_is_removed():
    frame = pd.DataFrame({"date": [DEV_END, DEV_END + pd.Timedelta("1D")]})
    panel, universe = development_data(frame, frame)
    assert panel["date"].max() == universe["date"].max() == DEV_END
