# -*- coding: utf-8 -*-
"""ETF 轮动。按回看窗口内的动量排序，每周首个交易日调仓。"""
from jqdata import *


ETF_POOL = (
    '510300.XSHG',  # 沪深300ETF
    '510500.XSHG',  # 中证500ETF
    '159915.XSHE',  # 创业板ETF
    '518880.XSHG',  # 黄金ETF
    '511010.XSHG',  # 国债ETF
    '513100.XSHG',  # 纳指ETF
)
TOP_K = 2
LOOKBACK = 20
REBALANCE_WEEKDAY = 1  # 周内交易日序号，遇节假日顺延


def initialize(context):
    set_benchmark('000300.XSHG')
    set_option('use_real_price', True)
    set_option('avoid_future_data', True)
    set_order_cost(OrderCost(
        open_tax=0, close_tax=0,
        open_commission=0.0003, close_commission=0.0003,
        close_today_commission=0, min_commission=5,
    ), type='fund')
    set_slippage(PriceRelatedSlippage(0.00246))
    g.turnover = g.nav_sum = g.fills = g.rebalances = 0
    log.set_level('order', 'error')
    run_daily(report, time='after_close')
    run_weekly(rebalance, weekday=REBALANCE_WEEKDAY, time='09:31')


def rebalance(context):
    current = get_current_data()
    scores = {}
    for etf in ETF_POOL:
        if current[etf].paused:
            continue
        # 日线截至上一个交易日。使用同一段交易日历，不向前跳过停牌日。
        close = attribute_history(etf, LOOKBACK + 1, '1d', ['close'],
                                  skip_paused=False)['close']
        if len(close) != LOOKBACK + 1 or close.isnull().any() or close.iloc[0] <= 0:
            continue
        scores[etf] = close.iloc[-1] / close.iloc[0] - 1

    if not scores:
        log.info('没有满足回看窗口的标的，本周不调仓')
        return

    target = sorted(scores, key=scores.get, reverse=True)[:TOP_K]
    g.rebalances += 1
    if g.rebalances == 1:
        log.info('截至 %s 的首期目标 %s' % (context.previous_date, target))
    positions = context.portfolio.positions
    for etf in list(positions.keys()):
        if etf not in target:
            quote = current[etf]
            if quote.paused or quote.last_price <= quote.low_limit or not positions[etf].closeable_amount:
                continue
            order_target(etf, 0)

    # 先减仓再增仓。可用标的不足时保留对应现金。
    value = context.portfolio.total_value / TOP_K
    for etf in sorted(target, key=lambda s: positions[s].value if s in positions else 0,
                      reverse=True):
        quote = current[etf]
        if quote.paused or not (quote.low_limit < quote.last_price < quote.high_limit):
            continue
        # 聚宽按 100 份整手调整。保留最低佣金、比例佣金、半幅滑点和一档价格余量。
        price = quote.last_price
        held = positions[etf].total_amount if etf in positions else 0
        lots = int((value / price - held) / 100)
        if lots > 0:
            if not held and len(positions) >= TOP_K:
                continue
            cash = context.portfolio.available_cash - 5
            lot_cost = (price * (1 + 0.00246 / 2) + 0.001) * 1.0003 * 100
            lots = min(lots, max(0, int(cash / lot_cost)))
        elif lots < 0:
            lots = -min(-lots, positions[etf].closeable_amount // 100)
        if lots:
            order(etf, lots * 100)


def report(context):
    g.nav_sum += context.portfolio.total_value
    for trade in get_trades().values():
        g.fills += 1
        g.turnover += abs(trade.amount * trade.price)
    if context.current_dt.date() == context.run_params.end_date and g.nav_sum:
        # 单边年换手 = 成交额合计 / 2 / 日均总资产 × 244 / 交易日数
        log.info('调仓 %d 次，成交 %d 笔，年单边换手 %.2f 倍' %
                 (g.rebalances, g.fills, g.turnover * 122 / g.nav_sum))
