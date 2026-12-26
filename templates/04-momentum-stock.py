# -*- coding: utf-8 -*-
"""
04 — 截面动量选股策略
适用场景：周度调仓，从指数成分股中选近期涨幅最大的 N 只持有。
使用方法：修改 UNIVERSE, HOLD_NUM, LOOKBACK 后粘贴到聚宽运行。
"""

from jqdata import *


UNIVERSE = '000905.XSHG'  # ← 股票池来源（中证500）
HOLD_NUM = 20              # ← 持仓数量
LOOKBACK = 20              # ← 动量回看天数


def initialize(context):
    set_benchmark(UNIVERSE)
    set_option('use_real_price', True)

    set_order_cost(OrderCost(
        open_tax=0, close_tax=0.001,
        open_commission=0.0003, close_commission=0.0003,
        close_today_commission=0, min_commission=5,
    ), type='stock')
    set_slippage(PriceRelatedSlippage(0.00246))

    run_weekly(rebalance, weekday=1, time='09:31')


def rebalance(context):
    date = context.current_dt.strftime('%Y-%m-%d')
    stocks = get_index_stocks(UNIVERSE, date)
    stocks = filter_stocks(stocks)

    if len(stocks) < HOLD_NUM:
        return

    momentum = calc_momentum(stocks, context.previous_date)
    target = momentum.nlargest(HOLD_NUM).index.tolist()

    current = get_current_data()
    for s in list(context.portfolio.positions.keys()):
        if s not in target:
            quote = current[s]
            if quote.paused or quote.last_price <= quote.low_limit:
                continue
            order_target(s, 0)

    weight = 1.0 / HOLD_NUM
    for s in target:
        quote = current[s]
        if quote.paused or not (quote.low_limit < quote.last_price < quote.high_limit):
            continue
        order_target_value(s, context.portfolio.total_value * weight)


def calc_momentum(stocks, end_date):
    """计算截面动量：过去 LOOKBACK 天收益率"""
    prices = get_price(
        stocks, count=LOOKBACK + 1, end_date=end_date,
        fields=['close'], panel=False,
    )
    ret = prices.groupby('code')['close'].apply(
        lambda x: x.iloc[-1] / x.iloc[0] - 1 if len(x) > 1 else 0
    )
    return ret


def filter_stocks(stocks):
    """过滤停牌、ST 和开盘涨跌停股票。"""
    current = get_current_data()
    result = []
    for s in stocks:
        d = current[s]
        if d.paused:
            continue
        if d.is_st or 'ST' in d.name or '*' in d.name:
            continue
        if d.day_open == d.high_limit or d.day_open == d.low_limit:
            continue
        result.append(s)
    return result
