# -*- coding: utf-8 -*-
"""
04 — 截面动量选股策略
适用场景：周度调仓，从指数成分股中选近期涨幅最大的 N 只持有。
使用方法：修改 UNIVERSE, HOLD_NUM, LOOKBACK 后粘贴到聚宽运行。
"""

from jqdata import *


UNIVERSE = '000905.XSHG'  # 股票池与基准指数
HOLD_NUM = 20              # ← 持仓数量
LOOKBACK = 20              # ← 动量回看天数


def initialize(context):
    set_benchmark(UNIVERSE)
    set_option('use_real_price', True)
    set_option('avoid_future_data', True)
    set_slippage(PriceRelatedSlippage(0.00246))
    g.nav_sum = g.turnover = g.fills = 0
    log.set_level('order', 'error')
    run_weekly(rebalance, weekday=1, time='09:31')
    run_daily(report, time='after_close')


def rebalance(context):
    stamp = 0.0005 if str(context.current_dt.date()) >= '2023-08-28' else 0.001
    set_order_cost(OrderCost(
        open_tax=0, close_tax=stamp,
        open_commission=0.0003, close_commission=0.0003,
        close_today_commission=0, min_commission=5,
    ), type='stock')
    date = context.current_dt.strftime('%Y-%m-%d')
    stocks = get_index_stocks(UNIVERSE, date)
    stocks = filter_stocks(stocks)

    if len(stocks) < HOLD_NUM:
        return

    momentum = calc_momentum(stocks, context.previous_date)
    if momentum.empty:
        return
    target = momentum.nlargest(HOLD_NUM).index.tolist()

    current = get_current_data()
    positions = context.portfolio.positions
    for s in list(positions.keys()):
        if s not in target:
            quote = current[s]
            if quote.paused or quote.last_price <= quote.low_limit or not positions[s].closeable_amount:
                continue
            order_target(s, 0, style=market_style(s, quote, False))

    value = context.portfolio.total_value / HOLD_NUM
    for s in sorted(target, key=lambda code: positions[code].value if code in positions else 0,
                    reverse=True):
        quote = current[s]
        if quote.paused or not (quote.low_limit < quote.last_price < quote.high_limit):
            continue
        price = quote.last_price
        held = positions[s].total_amount if s in positions else 0
        # 科创板单笔最少 200 股，其余按 100 股一手调整。
        minimum = 200 if s.startswith(('688', '689')) else 100
        shares = int((value / price - held) / 100) * 100
        if shares > 0:
            if not held and len(positions) >= HOLD_NUM:
                continue
            cash = context.portfolio.available_cash - 5
            lot_cost = (price * (1 + 0.00246 / 2) + 0.01) * 1.0003 * 100
            shares = min(shares, max(0, int(cash / lot_cost)) * 100)
        elif shares < 0:
            shares = -min(-shares, positions[s].closeable_amount // 100 * 100)
        if abs(shares) >= minimum:
            order(s, shares, style=market_style(s, quote, shares > 0))


def market_style(s, quote, buying):
    """科创板市价单按现价上下 2% 设置保护价，且不越过当日涨跌停。"""
    if not s.startswith(('688', '689')):
        return MarketOrderStyle()
    if buying:
        limit = min(quote.high_limit, quote.last_price * 1.02, 9999.99)
    else:
        limit = max(quote.low_limit, quote.last_price * 0.98, 0.01)
    return MarketOrderStyle(round(limit, 2))


def calc_momentum(stocks, end_date):
    """计算截面动量：过去 LOOKBACK 天收益率"""
    prices = get_price(
        stocks, count=LOOKBACK + 1, end_date=end_date,
        fields=['close'], panel=False,
    )
    close = prices.sort_values('time').groupby('code')['close']
    valid = (close.count() == LOOKBACK + 1) & (close.first() > 0)
    return (close.last() / close.first() - 1)[valid]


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


def report(context):
    g.nav_sum += context.portfolio.total_value
    for trade in get_trades().values():
        g.fills += 1
        g.turnover += abs(trade.amount * trade.price)
    if context.current_dt.date() == context.run_params.end_date and g.nav_sum:
        log.info('成交 %d 笔，年单边换手 %.2f 倍' % (g.fills, g.turnover * 122 / g.nav_sum))
