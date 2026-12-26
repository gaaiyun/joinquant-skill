"""factor_lab/ 测试 — IC / grouping。"""
from __future__ import annotations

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


@pytest.mark.parametrize("stop", [3, 4])
def test_ic_handles_misaligned_panels(stop):
    """等尺寸面板也要按日期和股票标签取交集。"""
    factor, ret = _make_synthetic_data(n_stocks=50)
    report = compute_ic(factor.iloc[:stop, :-1], ret.iloc[1:5, :0:-1], method="pearson")
    expected = factor.iloc[1:stop, 1:-1].corrwith(ret.iloc[1:stop, 1:-1], axis=1)
    pd.testing.assert_series_equal(report.ic_series, expected.rename("ic"))


@pytest.mark.parametrize("analyze", [compute_ic, grouping_backtest])
def test_reject_duplicate_panel_labels(analyze):
    factor, ret = _make_synthetic_data()
    with pytest.raises(ValueError, match="日期"):
        analyze(factor.iloc[[0, 0]], ret.iloc[:2])
    # 24 个不同的股票代码不能靠重复列达到五分组的 25 个样本门槛。
    with pytest.raises(ValueError, match="股票"):
        analyze(factor.iloc[:2], ret.iloc[:2, [0, *range(24)]])


@pytest.mark.parametrize("method", ["pearson", "spearman"])
def test_ic_statistics_match_cross_section_formula(method):
    factor, ret = _make_synthetic_data()
    factor, ret = factor.iloc[:5, :10], ret.iloc[:5, :10]
    report = compute_ic(factor, ret, method=method, forward_periods=5)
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


def test_ic_insufficient_observations():
    factor, ret = _make_synthetic_data()
    factor, ret = factor.iloc[:1, :10], ret.iloc[:1, :10]
    one = compute_ic(factor, ret)
    assert one.ic_total_n == 1
    assert np.isnan(one.ic_std) and np.isnan(one.ic_ir) and np.isnan(one.ic_t_stat)
    for panel in (factor.iloc[:, :9], factor - factor, factor.iloc[:0]):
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
    factor, _ = _make_synthetic_data()
    decay = ic_decay(factor, {})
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


def test_grouping_equal_weights_compounding_and_annualization():
    factor, ret = _make_synthetic_data()
    factor, ret = factor.iloc[:3, :25], ret.iloc[:3, :25]
    report = grouping_backtest(factor, ret.iloc[:, ::-1], periods_per_year=12)
    order = np.argsort(factor.to_numpy(), axis=1)
    ordered = np.take_along_axis(ret.to_numpy(), order, axis=1)
    groups = ordered.reshape(3, 5, 5).mean(axis=2)
    spread = groups[:, -1] - groups[:, 0]
    np.testing.assert_allclose(report.group_returns, groups)
    np.testing.assert_allclose(report.group_cumulative, np.cumprod(1 + groups, axis=0) - 1)
    np.testing.assert_allclose(report.long_short_returns, spread)
    np.testing.assert_allclose(report.long_short_cumulative, np.cumprod(1 + spread) - 1)
    ann = spread.mean() * 12
    vol = spread.std(ddof=1) * np.sqrt(12)
    assert report.annualized_long_short == pytest.approx(ann)
    assert report.annualized_long_short_vol == pytest.approx(vol)
    assert report.long_short_sharpe == pytest.approx(ann / vol)


def test_grouping_skips_insufficient_or_constant_factor():
    factor, ret = _make_synthetic_data()
    factor, ret = factor.iloc[:2, :25], ret.iloc[:2, :25]
    for panel in (factor.iloc[:, :24], factor - factor):
        report = grouping_backtest(panel, ret)
        assert report.group_returns.isna().all().all()
        assert report.long_short_returns.isna().all()
        assert np.isnan(report.monotonicity_score)
        assert np.isnan(report.long_short_sharpe)


@pytest.mark.filterwarnings("error")
def test_constant_returns_have_no_correlation_or_sharpe():
    factor, ret = _make_synthetic_data()
    factor, ret = factor.iloc[:2, :25], ret.iloc[:2, :25]
    zero = ret - ret
    assert compute_ic(factor, zero).ic_series.empty
    report = grouping_backtest(factor, zero)
    assert report.annualized_long_short_vol == 0
    assert np.isnan(report.monotonicity_score) and np.isnan(report.long_short_sharpe)


@pytest.mark.parametrize("kwargs", [
    {"n_groups": 0}, {"n_groups": 1}, {"periods_per_year": 0}, {"periods_per_year": -1},
])
def test_grouping_invalid_parameters(kwargs):
    factor, ret = _make_synthetic_data()
    with pytest.raises(ValueError, match=next(iter(kwargs))):
        grouping_backtest(factor.iloc[:2], ret.iloc[:2], **kwargs)
