# 六只 ETF 周度动量轮动示例

[策略源码](strategy.py) · [对应模板](../../templates/03-etf-rotation.py) · [聚宽策略编辑器](https://www.joinquant.com/algorithm/index/list)

## 策略逻辑

候选池包含沪深 300（`510300.XSHG`）、中证 500（`510500.XSHG`）、创业板（`159915.XSHE`）、黄金（`518880.XSHG`）、国债（`511010.XSHG`）和纳指（`513100.XSHG`）六只场内 ETF，按固定回看窗口的动量选出前两只等权持有。

1. 每周首个交易日 `09:31` 触发调仓（`run_weekly(..., weekday=1)` 按周内交易日序号计数，遇节假日自动顺延）。
2. 取截至上一交易日（`context.previous_date`）的 21 个日收盘价计算 20 日涨跌幅，`skip_paused=False` 保持交易日历对齐。当日停牌、历史窗口不足 21 个交易日或存在缺失值的标的不参与当期排名。
3. 按涨幅降序取前 `TOP_K = 2` 只作为目标组合。调仓先卖出落选持仓，再按目标市值调整入选标的；合格标的不足两只时，剩余份额保留现金。
4. 下单前检查停牌、涨跌停与可卖数量（`closeable_amount`），申报数量按 100 份整手取整，并为最低佣金、比例佣金和滑点预留现金余量。

## 生成与静态检查

在仓库根目录运行以下命令，可生成与本目录 `strategy.py` 一致的单文件源码并执行严格静态检查：

```shell
python scripts/strategy_scaffold.py --type rotation --hold-num 2 --lookback 20 -o .tmp/rotation.py
python scripts/strategy_lint.py .tmp/rotation.py --strict
```

可通过 `--etf-pool`、`--lookback`、`--hold-num` 替换标的池、动量窗口和持仓数量：

```shell
python scripts/strategy_scaffold.py --type rotation --etf-pool 510300.XSHG,510500.XSHG,159915.XSHE --lookback 20 --hold-num 2 -o .tmp/custom_rotation.py
```

## 聚宽运行设置与验证

确认 `strategy_lint.py` 输出 `PASSED` 后，在聚宽「我的策略」新建空白策略，粘贴全部代码，按下列参数配置回测环境：

| 配置项 | 建议设置 |
|---|---|
| 运行环境与频率 | Python 3，每天（按策略内 `09:31` 定时调度执行），按需设定回测起止日期 |
| 初始资金与基准 | 如 `100,000` 元，基准 `000300.XSHG`（代码中已调用 `set_benchmark`） |
| 价格与时点控制 | `set_option('use_real_price', True)` 与 `set_option('avoid_future_data', True)` |
| 场内基金费用 | `OrderCost` 设 `type='fund'`，双边佣金 `0.0003`，最低佣金 `5` 元，印花税 `0` |
| 滑点模型 | `PriceRelatedSlippage(0.00246)` |

本源码已在聚宽 Python 3 回测环境验证可正常编译并完成完整回测流程。运行后可在平台「日志输出」与「交易详情」中核对首期信号截止日是否为调仓日前一交易日、委托数量是否为 100 份整数倍，以及是否存在停牌或资金不足导致的未成交记录。
