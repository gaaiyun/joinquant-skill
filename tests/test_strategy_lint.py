"""Tests for scripts/strategy_lint.py."""
from __future__ import annotations

from pathlib import Path

import pytest

from scripts.strategy_lint import KNOWN_HALLUCINATIONS, lint_file, lint_source, render_report

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_lint_passes_clean_template(tmp_path: Path) -> None:
    """Real production template should pass lint."""
    template = PROJECT_ROOT / 'templates' / '01-basic-single-stock.py'
    assert template.exists(), 'template missing'
    report = lint_file(template)
    assert report.passed, f'Template should pass lint, got errors: {report.errors}'
    assert len(report.errors) == 0


def test_lint_catches_hallucinated_api(tmp_path: Path) -> None:
    """Calls to known-hallucinated APIs should be flagged as errors."""
    bad = tmp_path / 'bad.py'
    bad.write_text('''
import jqdata

def initialize(context):
    set_initial_cash(100000)
    set_benchmark('000300.XSHG')

def market_open(context):
    df = get_stock_data('000001.XSHE', days=20)
    cash = get_account_balance()
    place_order('000001.XSHE', 100)
''', encoding='utf-8')

    report = lint_file(bad)
    assert not report.passed
    error_codes = {i.code for i in report.errors}
    assert 'JQ001' in error_codes  # 至少抓到 hallucination
    error_messages = ' '.join(i.message for i in report.errors)
    assert 'set_initial_cash' in error_messages
    assert 'get_stock_data' in error_messages
    assert 'place_order' in error_messages


def test_lint_catches_order_in_before_trading_start(tmp_path: Path) -> None:
    """JQ004: 在 before_trading_start 中下单应该被抓到。"""
    bad = tmp_path / 'bad.py'
    bad.write_text('''
def initialize(context):
    set_benchmark('000300.XSHG')

def before_trading_start(context):
    order('000001.XSHE', 1000)
''', encoding='utf-8')
    report = lint_file(bad)
    error_codes = {i.code for i in report.errors}
    assert 'JQ004' in error_codes


def test_lint_warns_missing_use_real_price(tmp_path: Path) -> None:
    """JQ010: 没有 use_real_price 应该是 warning。"""
    bad = tmp_path / 'incomplete.py'
    bad.write_text('''
def initialize(context):
    set_benchmark('000300.XSHG')
    set_order_cost(OrderCost(open_tax=0, close_tax=0.001,
                              open_commission=0.0003, close_commission=0.0003,
                              close_today_commission=0, min_commission=5),
                   type='stock')
    set_slippage(FixedSlippage(0.02))
''', encoding='utf-8')
    report = lint_file(bad)
    warning_codes = {i.code for i in report.warnings}
    assert 'JQ010' in warning_codes


def test_lint_warns_missing_order_cost(tmp_path: Path) -> None:
    """JQ011: 没有 set_order_cost 应该是 warning。"""
    bad = tmp_path / 'incomplete.py'
    bad.write_text('''
def initialize(context):
    set_benchmark('000300.XSHG')
    set_option('use_real_price', True)
    set_slippage(FixedSlippage(0.02))
''', encoding='utf-8')
    report = lint_file(bad)
    warning_codes = {i.code for i in report.warnings}
    assert 'JQ011' in warning_codes


def test_lint_warns_hardcoded_future_get_price_dates(tmp_path: Path) -> None:
    """JQ003: get_price 里硬编码未来日期应被标成未来函数风险。"""
    bad = tmp_path / 'future_date.py'
    bad.write_text('''
def initialize(context):
    set_benchmark('000300.XSHG')
    set_option('use_real_price', True)
    set_order_cost(OrderCost(open_tax=0, close_tax=0.001,
                              open_commission=0.0003, close_commission=0.0003,
                              close_today_commission=0, min_commission=5),
                   type='stock')
    set_slippage(FixedSlippage(0.02))

def market_open(context):
    get_price('000001.XSHE', start_date='2099-01-01', end_date='2099-12-31')
''', encoding='utf-8')
    report = lint_file(bad)
    warnings = [(i.code, i.message) for i in report.warnings]
    assert any(code == 'JQ003' and '2099' in message for code, message in warnings)


def test_lint_warns_hardcoded_historical_get_price_dates(tmp_path: Path) -> None:
    """历史回测中，早于电脑当天的固定日期也可能位于回测时点之后。"""
    bad = tmp_path / 'historical_fixed_date.py'
    bad.write_text('''
def initialize(context):
    set_benchmark('000300.XSHG')
    set_option('use_real_price', True)
    set_order_cost(OrderCost(open_tax=0, close_tax=0.001,
                              open_commission=0.0003, close_commission=0.0003,
                              close_today_commission=0, min_commission=5),
                   type='stock')
    set_slippage(FixedSlippage(0.02))

def market_open(context):
    get_price('000001.XSHE', end_date='2020-12-31', count=20)
''', encoding='utf-8')
    report = lint_file(bad)
    warnings = [(i.code, i.message) for i in report.warnings]
    assert any(code == 'JQ003' and '2020-12-31' in message for code, message in warnings)


def test_lint_warns_module_level_strategy_state(tmp_path: Path) -> None:
    """JQ006: 策略状态应放到 g.*，不要用模块级变量。"""
    bad = tmp_path / 'global_state.py'
    bad.write_text('''
HOLDINGS = []
threshold = 0.8
MAX_HOLD = 10

def initialize(context):
    set_benchmark('000300.XSHG')
    set_option('use_real_price', True)
    set_order_cost(OrderCost(open_tax=0, close_tax=0.001,
                              open_commission=0.0003, close_commission=0.0003,
                              close_today_commission=0, min_commission=5),
                   type='stock')
    set_slippage(FixedSlippage(0.02))
''', encoding='utf-8')
    report = lint_file(bad)
    jq006 = [i for i in report.warnings if i.code == 'JQ006']
    assert len(jq006) == 2
    assert 'HOLDINGS' in ' '.join(i.message for i in jq006)
    assert 'threshold' in ' '.join(i.message for i in jq006)
    assert 'MAX_HOLD' not in ' '.join(i.message for i in jq006)


def test_lint_detects_deprecated_api(tmp_path: Path) -> None:
    """JQ002: update_universe 已废弃。"""
    bad = tmp_path / 'deprecated.py'
    bad.write_text('''
def initialize(context):
    set_benchmark('000300.XSHG')

def market_open(context):
    update_universe(['000001.XSHE'])
''', encoding='utf-8')
    report = lint_file(bad)
    warning_codes = {i.code for i in report.warnings}
    assert 'JQ002' in warning_codes


def test_lint_handles_syntax_error(tmp_path: Path) -> None:
    """语法错误应该报告但不崩溃。"""
    bad = tmp_path / 'broken.py'
    bad.write_text('def initialize(context):\n    set_benchmark(\n', encoding='utf-8')
    report = lint_file(bad)
    assert not report.passed
    assert any(i.code == 'JQ000' for i in report.errors)


@pytest.mark.parametrize('hallu,fix_keyword', [
    ('get_stock_data', 'get_price'),
    ('get_history_data', 'history'),
    ('get_realtime_quote', 'get_current_data'),
    ('get_account_balance', 'available_cash'),
    ('place_order', 'order'),
])
def test_lint_fix_hint_for_hallucinations(tmp_path: Path, hallu: str, fix_keyword: str) -> None:
    """Fix hint should suggest the correct API."""
    bad = tmp_path / 'h.py'
    bad.write_text(f'def m(context):\n    {hallu}()\n', encoding='utf-8')
    report = lint_file(bad)
    assert any(fix_keyword in i.fix_hint for i in report.errors), \
        f'No fix hint with {fix_keyword} found for {hallu}'


def test_known_hallucinations_set_is_complete() -> None:
    """At least these well-known hallucinations should be in the blacklist."""
    must_have = {
        'get_stock_data', 'get_history_data', 'get_realtime_quote',
        'get_account_balance', 'place_order', 'submit_order', 'set_initial_cash',
    }
    missing = must_have - KNOWN_HALLUCINATIONS
    assert not missing, f'Missing in blacklist: {missing}'


@pytest.mark.parametrize('call,expected', [
    # api文档/api.txt 的 get_price、get_factor_values 和 get_fundamentals 签名。
    ("get_price(s, None, '2015-01-01 10:00:00', 'minute')", 1),
    ("get_price(s, start_date=context.previous_date, end_date=None)", 1),
    ("get_price(s, None, context.previous_date, count=20)", 0),
    ("get_price(s, end_date=datetime.date.today(), count=20)", 1),
    ("get_price(s, end_date=context.previous_date + timedelta(days=1))", 1),
    ("get_price(s, end_date=context.previous_date - timedelta(days=1))", 0),
    ("get_price(s, end_date=context.current_dt + timedelta(days=-1))", 0),
    ("get_price(s, end_date=context.current_dt + timedelta(0))", 0),
    ("get_price(s, end_date=context.current_dt - timedelta(days=-1))", 1),
    ("get_price(s, end_date=context.current_dt + datetime.timedelta(minutes=1))", 1),
    ("get_price(s, end_date=context.current_dt + timedelta(days=1, hours=-24))", 0),
    ("get_price(s, end_date=datetime.datetime(2015, 1, 1, 10, 0, 0))", 1),
    ("get_price(s, end_date=context.current_dt, frequency='minute', count=1)", 0),
    ("get_factor_values(stocks, ['Skewness60'], '2017-01-01', '2017-03-04')", 2),
    ("get_fundamentals(q, statDate='2015q1')", 1),
    ("get_fundamentals(q, date=context.previous_date, statDate=None)", 0),
    ("prices.shift(-1)", 1),
    ("prices['close'].shift(-1)", 1),
    ("prices.pct_change().shift(periods=-1)", 1),
    ("prices.shift(-1, axis='columns')", 0),
    ("prices['close'].shift(-1, axis=1)", 0),
    ("prices.shift(periods=1)", 0),
])
def test_time_risk_uses_api_argument_positions(call, expected):
    issues = lint_source(call).warnings
    assert sum(i.code == 'JQ003' for i in issues) == expected


@pytest.mark.parametrize('call,expected', [
    ("get_all_securities(['stock'])", True),
    ("get_all_securities(date=None)", True),
    ("get_all_securities(['stock'], context.previous_date)", False),
    ("get_index_stocks('000300.XSHG', '2018-05-02')", True),
    ("get_index_stocks('000300.XSHG', date=datetime.date.today())", True),
    ("get_index_stocks('000300.XSHG', date=context.current_dt)", False),
    # 回测中成分股接口的默认日期跟随回测时钟。
    ("get_index_stocks('000300.XSHG')", False),
    ("get_industry_stocks(industry, date=context.previous_date)", False),
    ("get_concept_stocks(concept, date='2015-10-10')", True),
])
def test_universe_snapshot_in_rebalance(call, expected):
    report = lint_source(f'def rebalance(context):\n    stocks = {call}')
    assert any(i.code == 'JQ007' for i in report.warnings) is expected


@pytest.mark.parametrize('statement,missing', [
    ('order(s, 1000)', {'JQ008', 'JQ009'}),
    ('if not bar.paused: order(s, 1000)', {'JQ009'}),
    ('if bar.last_price < bar.high_limit: order(s, 1000)', {'JQ008'}),
    ('if not bar.paused and bar.last_price < bar.high_limit: order(s, 1000)', set()),
    ('if not bar.paused and bar.last_price < bar.high_limit: order(s, -1000)', {'JQ009'}),
    ('if not bar.paused and bar.last_price > bar.low_limit: order_value(s, value=-30000)', set()),
    ('if bar.paused or bar.last_price <= bar.low_limit: return\n    order_target(s, 0)', set()),
    ('if bar.paused or bar.last_price >= bar.high_limit: return\n    order(s, 1000)', set()),
    ('if not bar.paused and bar.low_limit < bar.last_price < bar.high_limit: order_target_value(s, v)', set()),
    ('if not bar.paused or bar.last_price < bar.high_limit: order(s, 1000)', {'JQ008', 'JQ009'}),
    ('if not bar.paused and bar.last_price <= bar.high_limit: order(s, 1000)', {'JQ009'}),
    ('if not bar.paused and bar.low_limit < bar.high_limit: order(s, 1000)', {'JQ009'}),
    ('if not bar.paused and bar.last_price < bar.high_limit: order(other, 1000)', {'JQ008', 'JQ009'}),
    ('if not data[s].paused and data[s].close < data[s].high_limit: order(s, 1000)', set()),
    ('order(s, 1000)\n    log.info(bar.paused, bar.high_limit)', {'JQ008', 'JQ009'}),
    ('cancel_order(o)', set()),
])
def test_order_checks_are_directional_and_branch_local(statement, missing):
    code = f'def trade(context):\n    bar = get_current_data()[s]\n    {statement}'
    report = lint_source(code)
    assert report.passed
    assert {i.code for i in report.warnings} == missing


def test_strict_text_report_shows_info_even_without_warnings():
    report = lint_source('fetch_some_unknown_api(context)', strict=True)
    assert 'JQ005' in render_report(report)
