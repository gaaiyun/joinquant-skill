"""factor_lab/ 测试 — IC / grouping。"""
from __future__ import annotations

import os
from datetime import date

import numpy as np
import pandas as pd
import pytest

from factor_lab import compute_ic, grouping_backtest, ic_decay


def _make_synthetic_data(n_dates: int = 100, n_stocks: int = 80,
                        signal_strength: float = 0.3, seed: int = 0):
    """生成 factor + return panel，其中 return 与 factor 有指定强度的真实相关。"""
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2024-01-01", periods=n_dates, freq="B")
    stocks = [f"S{i:04d}.XSHG" for i in range(n_stocks)]

    factor = pd.DataFrame(
        rng.normal(0, 1, (n_dates, n_stocks)), index=dates, columns=stocks
    )
    noise = pd.DataFrame(
        rng.normal(0, 1, (n_dates, n_stocks)), index=dates, columns=stocks
    )
    # forward returns = signal × factor + noise
    forward_returns = signal_strength * factor + noise
    return factor, forward_returns


@pytest.fixture(scope="module")
def daily_rows():
    """只读本地 A 股日线（trade_date 为日期类型），不下载或生成行情。"""
    path = os.environ.get("JQSKILL_DAILY_PARQUET")
    if not path:
        pytest.skip("需用 JQSKILL_DAILY_PARQUET 指定 2024 年 1 月 A 股日线文件并安装 pyarrow")
    return pd.read_parquet(
        path, engine="pyarrow", columns=["trade_date", "code", "volume", "close"],
        filters=[
            ("trade_date", ">=", date(2024, 1, 2)), ("trade_date", "<=", date(2024, 1, 16)),
            ("paused", "=", 0), ("volume", ">", 0), ("close", ">", 0),
        ],
    )


@pytest.fixture(scope="module")
def daily_panels(daily_rows):
    """仅用窗口内连续成交的股票核对公式，不填补缺价或估计策略业绩。"""
    panels = daily_rows.pivot(index="trade_date", columns="code", values=["volume", "close"])
    close = panels["close"].sort_index().sort_index(axis=1).dropna(axis=1)
    assert len(close) == 11 and close.shape[1] >= 25
    return panels["volume"].reindex_like(close), close


@pytest.fixture(scope="module")
def daily_sample(daily_panels):
    volume, close = daily_panels
    close = close.iloc[:, :25]
    return volume.iloc[:-1, :25], (close.shift(-1) / close - 1).iloc[:-1]


# ---------------------------------------------------------------------------
# IC
# ---------------------------------------------------------------------------

def test_ic_positive_when_signal_exists():
    factor, ret = _make_synthetic_data(signal_strength=0.5)
    r = compute_ic(factor, ret, method="spearman")
    assert r.ic_mean > 0.2, f"应当检测出正信号，实际 IC={r.ic_mean:.3f}"
    assert r.ic_ir > 0.5
    assert r.ic_t_stat > 2


def test_ic_near_zero_when_no_signal():
    factor, ret = _make_synthetic_data(signal_strength=0.0)
    r = compute_ic(factor, ret, method="spearman")
    assert abs(r.ic_mean) < 0.05


def test_ic_supports_pearson_and_spearman():
    factor, ret = _make_synthetic_data()
    r_p = compute_ic(factor, ret, method="pearson")
    r_s = compute_ic(factor, ret, method="spearman")
    # 两种方法都应当正信号
    assert r_p.ic_mean > 0
    assert r_s.ic_mean > 0
    assert r_p.method == "pearson"
    assert r_s.method == "spearman"


def test_ic_win_rate_makes_sense():
    factor, ret = _make_synthetic_data(signal_strength=1.0)  # 极强信号
    r = compute_ic(factor, ret)
    assert r.ic_win_rate > 0.7  # 大部分日期 IC > 0


def test_ic_invalid_method_raises():
    factor, ret = _make_synthetic_data()
    with pytest.raises(ValueError):
        compute_ic(factor, ret, method="foo")  # type: ignore[arg-type]


def test_ic_handles_misaligned_panels():
    """factor 和 returns 列不完全重合时应 work（取交集）。"""
    factor, ret = _make_synthetic_data(n_stocks=50)
    # 给 ret 加上 factor 没有的列
    ret = ret.copy()
    ret["NEW_STOCK.XSHG"] = np.random.randn(len(ret))
    r = compute_ic(factor, ret)
    assert r.ic_total_n > 0


@pytest.mark.parametrize("stop", [3, 4])
def test_daily_ic_handles_misaligned_panels(daily_sample, stop):
    """等尺寸面板也要按日期和股票标签取交集。"""
    factor, ret = daily_sample
    report = compute_ic(factor.iloc[:stop, :-1], ret.iloc[1:5, :0:-1], method="pearson")
    expected = factor.iloc[1:stop, 1:-1].corrwith(ret.iloc[1:stop, 1:-1], axis=1)
    assert report.ic_total_n == stop - 1
    pd.testing.assert_series_equal(report.ic_series, expected.rename("ic"))


@pytest.mark.parametrize("analyze", [compute_ic, grouping_backtest])
def test_daily_reject_duplicate_panel_labels(daily_rows, daily_sample, analyze):
    # 长表直接用日期或代码作单一索引时，同日多股、同股多日会产生重复标签。
    factor, ret = daily_sample
    rows = daily_rows[daily_rows.code.isin(factor.columns[:2])]
    assert not rows.duplicated(["trade_date", "code"]).any()
    with pytest.raises(ValueError, match="日期"):
        analyze(rows.set_index("trade_date")[["volume"]], ret)
    with pytest.raises(ValueError, match="股票"):
        analyze(factor, rows.set_index("code")[["close"]].T)


@pytest.mark.parametrize("method", ["pearson", "spearman"])
def test_daily_ic_statistics_match_cross_section_formula(daily_panels, method):
    volume, close = daily_panels
    close = close.iloc[:, :10]
    factor = volume.iloc[:5, :10]
    ret = (close.shift(-5) / close - 1).iloc[:5]
    report = compute_ic(factor, ret, method=method, forward_periods=5)
    assert report.ic_total_n == 5
    if method == "spearman":
        factor, ret = factor.rank(axis=1), ret.rank(axis=1)
    x = factor.sub(factor.mean(axis=1), axis=0).to_numpy()
    y = ret.sub(ret.mean(axis=1), axis=0).to_numpy()
    expected = (x * y).sum(axis=1) / np.sqrt((x * x).sum(axis=1) * (y * y).sum(axis=1))
    ir = expected.mean() / expected.std(ddof=1)
    np.testing.assert_allclose(report.ic_series, expected)
    assert report.ic_mean == pytest.approx(expected.mean())
    assert report.ic_std == pytest.approx(expected.std(ddof=1))
    assert report.ic_ir == pytest.approx(ir)
    assert report.ic_t_stat == pytest.approx(ir * np.sqrt(len(expected)))
    assert report.ic_win_rate == pytest.approx((expected > 0).mean())
    assert report.annualized_ir(250) == pytest.approx(ir * np.sqrt(250 / 5))


def test_daily_ic_insufficient_observations(daily_sample):
    factor, ret = daily_sample
    factor, ret = factor.iloc[:1, :10], ret.iloc[:1, :10]
    one = compute_ic(factor, ret)
    assert one.ic_total_n == 1
    assert np.isnan(one.ic_std) and np.isnan(one.ic_ir) and np.isnan(one.ic_t_stat)
    for panel in (factor.iloc[:, :9], factor.iloc[:0]):
        report = compute_ic(panel, ret)
        assert report.ic_series.empty
        assert report.ic_total_n == report.ic_positive_n == 0
        assert np.isnan(report.ic_mean) and np.isnan(report.ic_win_rate)


# ---------------------------------------------------------------------------
# IC decay
# ---------------------------------------------------------------------------

def test_ic_decay():
    factor, _ = _make_synthetic_data()
    # 给不同 horizon 生成不同强度的 return
    rng = np.random.default_rng(1)
    returns_by_horizon = {}
    for h, strength in [(1, 0.5), (5, 0.3), (20, 0.1)]:
        noise = pd.DataFrame(
            rng.normal(0, 1, factor.shape), index=factor.index, columns=factor.columns
        )
        returns_by_horizon[h] = strength * factor + noise

    decay = ic_decay(factor, returns_by_horizon)
    assert "ic_mean" in decay.columns
    # 信号衰减：horizon 1 的 IC 应当大于 horizon 20 的
    assert decay.loc[1, "ic_mean"] > decay.loc[20, "ic_mean"]


def test_ic_decay_empty_horizons_preserves_schema():
    decay = ic_decay(pd.DataFrame(), {})
    assert decay.empty and decay.index.name == "horizon"
    assert list(decay.columns) == ["ic_mean", "ic_ir", "ic_t_stat", "n"]


# ---------------------------------------------------------------------------
# Grouping
# ---------------------------------------------------------------------------

def test_grouping_monotonicity_with_strong_signal():
    factor, ret = _make_synthetic_data(signal_strength=0.5, n_dates=200)
    r = grouping_backtest(factor, ret, n_groups=5)
    # 单调性：应当 > 0.5（理想 = 1.0）
    assert r.monotonicity_score > 0.5
    # 多空 Sharpe 应当显著
    assert r.long_short_sharpe > 0.5


def test_grouping_long_short_smaller_without_signal():
    """无信号时多空 Sharpe 不应显著为正（与有信号场景对比）。"""
    factor_signal, ret_signal = _make_synthetic_data(signal_strength=0.5, n_dates=200)
    factor_noise, ret_noise = _make_synthetic_data(signal_strength=0.0, n_dates=200, seed=7)
    r_signal = grouping_backtest(factor_signal, ret_signal, n_groups=5)
    r_noise = grouping_backtest(factor_noise, ret_noise, n_groups=5)
    # 信号场景的 Sharpe 应显著高于无信号场景
    assert r_signal.long_short_sharpe > abs(r_noise.long_short_sharpe), (
        f"signal Sharpe={r_signal.long_short_sharpe:.2f} should beat "
        f"|noise Sharpe|={abs(r_noise.long_short_sharpe):.2f}"
    )
    # 无信号场景的 |Sharpe| 应当较小（理论上 ~0，给宽松阈值）
    assert abs(r_noise.long_short_sharpe) < 2.0


def test_grouping_returns_correct_shape():
    factor, ret = _make_synthetic_data()
    r = grouping_backtest(factor, ret, n_groups=5)
    assert r.group_returns.shape[1] == 5
    assert r.group_cumulative.shape == r.group_returns.shape


def test_daily_grouping_equal_weights_compounding_and_annualization(daily_sample):
    factor, ret = daily_sample
    report = grouping_backtest(factor, ret.iloc[:, ::-1], periods_per_year=250)
    order = np.argsort(factor.to_numpy(), axis=1, kind="stable")
    ordered = np.take_along_axis(ret.to_numpy(), order, axis=1)
    groups = ordered.reshape(len(factor), 5, 5).mean(axis=2)
    spread = groups[:, -1] - groups[:, 0]
    np.testing.assert_allclose(report.group_returns, groups)
    np.testing.assert_allclose(report.group_cumulative, np.cumprod(1 + groups, axis=0) - 1)
    np.testing.assert_allclose(report.long_short_returns, spread)
    np.testing.assert_allclose(report.long_short_cumulative, np.cumprod(1 + spread) - 1)
    ann = spread.mean() * 250
    vol = spread.std(ddof=1) * np.sqrt(250)
    assert report.annualized_long_short == pytest.approx(ann)
    assert report.annualized_long_short_vol == pytest.approx(vol)
    assert report.long_short_sharpe == pytest.approx(ann / vol)


def test_daily_grouping_skips_insufficient_observations(daily_sample):
    factor, ret = daily_sample
    report = grouping_backtest(factor.iloc[:, :24], ret)
    assert report.group_returns.shape == (len(factor), 5)
    assert report.group_returns.isna().all().all()
    assert report.long_short_returns.isna().all()
    assert np.isnan(report.monotonicity_score)
    assert np.isnan(report.long_short_sharpe)


@pytest.mark.filterwarnings("error")
def test_daily_constant_cross_sections(daily_panels):
    volume, close = daily_panels
    forward = close.shift(-1) / close - 1
    # 两段实际收盘价持平的样本。期初按成交量分组，期末用当日涨幅作因子。
    start = [date(2024, 1, 3), date(2024, 1, 9)]
    end = [date(2024, 1, 4), date(2024, 1, 10)]
    flat = forward.loc[start].eq(0).all()
    codes = flat.index[flat][:25]
    assert len(codes) == 25
    factor, ret = volume.loc[start, codes], forward.loc[start, codes]
    assert compute_ic(factor, ret).ic_series.empty
    report = grouping_backtest(factor, ret)
    assert (report.group_returns == 0).all().all()
    assert report.annualized_long_short_vol == 0
    assert np.isnan(report.monotonicity_score) and np.isnan(report.long_short_sharpe)

    factor, ret = close.pct_change(fill_method=None).loc[end, codes], forward.loc[end, codes]
    assert (factor == 0).all().all() and (ret.nunique(axis=1) > 1).all()
    assert compute_ic(factor, ret).ic_series.empty
    report = grouping_backtest(factor, ret)
    assert report.group_returns.shape == (2, 5)
    assert report.group_returns.isna().all().all()
    assert report.long_short_returns.isna().all()
    assert np.isnan(report.monotonicity_score) and np.isnan(report.long_short_sharpe)


@pytest.mark.parametrize("kwargs", [
    {"n_groups": 0}, {"n_groups": 1}, {"periods_per_year": 0}, {"periods_per_year": -1},
])
def test_grouping_invalid_parameters(kwargs):
    with pytest.raises(ValueError, match=next(iter(kwargs))):
        grouping_backtest(pd.DataFrame(), pd.DataFrame(), **kwargs)
