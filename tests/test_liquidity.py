import pytest

from conftest import make_zip, ms
from perpfactors.liquidity import depth_within_1pct, half_spread_bps, inflate_prefix


def test_truncated_zip_yields_only_complete_lines():
    text = "a,b\n" + "".join(f"{i},{i * 7919 % 10007}\n" for i in range(5000))
    whole = make_zip(text)
    part = inflate_prefix(whole[: len(whole) // 2])
    assert part.endswith(b"\n")
    assert text.encode().startswith(part)
    assert len(part) > 1000


def test_half_spread_is_weighted_by_time_and_limited_to_the_first_hour():
    header = "best_bid_price,best_ask_price,transaction_time\n"
    start = ms("2024-01-01")
    rows = [(99.9, 100.1, start), (99.8, 100.2, start + 1000), (99.8, 100.2, start + 4000)]
    late = (50.0, 150.0, start + 3_700_000)
    csv = header + "".join(f"{b},{a},{t}\n" for b, a, t in [*rows, late])
    # 10 bps for one second, then 20 bps for three seconds.
    assert half_spread_bps(csv.encode()) == pytest.approx(17.5)


def test_depth_uses_the_thinner_side():
    csv = "timestamp,percentage,depth,notional\n" + "".join(
        f"2024-01-01 00:00:{second:02d},{pct},1,{notional}\n"
        for second in (10, 40)
        for pct, notional in ((-2, 900), (-1, 500), (1, 300), (2, 800))
    )
    assert depth_within_1pct(csv.encode()) == 300
