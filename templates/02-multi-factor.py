# -*- coding: utf-8 -*-
"""
02 — 多因子选股策略
适用场景：月度调仓，从指数成分股中按 PE/市值/动量 多因子打分选股。
使用方法：修改 INDEX, HOLD_NUM, 因子权重后粘贴到聚宽运行。
"""

from jqdata import *


INDEX = '000300.XSHG'   # 股票池与基准指数
HOLD_NUM = 10            # ← 持仓股票数量


def initialize(context):
    set_benchmark(INDEX)
    set_option('use_real_price', True)
    set_option('avoid_future_data', True)
    set_slippage(PriceRelatedSlippage(0.00246))
    g.nav_sum = g.turnover = g.fills = 0
    log.set_level('order', 'error')
    run_monthly(rebalance, monthday=1, time='09:31')
    run_daily(report, time='after_close')


def rebalance(context):
    stamp = 0.0005 if str(context.current_dt.date()) >= '2023-08-28' else 0.001
    set_order_cost(OrderCost(
        open_tax=0, close_tax=stamp,
        open_commission=0.0003, close_commission=0.0003,
        close_today_commission=0, min_commission=5,
    ), type='stock')
    date = context.previous_date
    stocks = filter_paused_and_st(get_index_stocks(INDEX, date))
    if not stocks:
        return

    scored = score_stocks(stocks, date)
    if scored.empty:
        log.info('截至 %s 没有满足估值与行情条件的标的，本期不调仓' % date)
        return
    target = scored.nlargest(HOLD_NUM).index.tolist()
    log.info('截至 %s 参与排名 %d 只，目标 %s' % (date, len(scored), target))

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


def score_stocks(stocks, date):
    """在同一有效截面内以正 PE 倒数、小市值和 20 日动量打分。"""
    q = query(valuation.code, valuation.pe_ratio, valuation.market_cap).filter(
        valuation.code.in_(stocks), valuation.pe_ratio > 0, valuation.market_cap > 0
    )
    data = get_fundamentals(q, date=date).set_index('code').sort_index()
    prices = get_price(stocks, end_date=date, count=21, fields=['close'], panel=False)
    close = prices.sort_values('time').groupby('code')['close']
    valid = (close.count() == 21) & (close.first() > 0)
    data['momentum'] = (close.last() / close.first() - 1)[valid]
    data = data.dropna()
    pe_score = (1.0 / data.pe_ratio).rank(pct=True)
    mcap_score = (-data.market_cap).rank(pct=True)
    mom_score = data.momentum.rank(pct=True)
    return pe_score * 0.4 + mcap_score * 0.3 + mom_score * 0.3


def filter_paused_and_st(stocks):
    """过滤停牌和 ST 股票"""
    current = get_current_data()
    return [s for s in stocks
            if not current[s].paused
            and not current[s].is_st
            and 'ST' not in current[s].name
            and '*' not in current[s].name]


def report(context):
    g.nav_sum += context.portfolio.total_value
    for trade in get_trades().values():
        g.fills += 1
        g.turnover += abs(trade.amount * trade.price)
    if context.current_dt.date() == context.run_params.end_date and g.nav_sum:
        log.info('成交 %d 笔，年单边换手 %.2f 倍' % (g.fills, g.turnover * 122 / g.nav_sum))
