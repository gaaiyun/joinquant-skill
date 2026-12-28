---
name: joinquant-skill
description: 用于聚宽（JoinQuant）策略编写、ETF 轮动和选股、API 查询、代码审查与回测对账。根据需求生成聚宽 Python 单文件策略，检查信号时点、股票池、停牌、价格限制和交易费用。
---

# 聚宽策略助手

以下脚本路径均相对于本文件。先确定当前选中的 `SKILL.md` 所在目录，调用时将脚本路径解析为绝对路径，结果写到用户的工作目录。例如项目技能的查询入口是 `.agents/skills/joinquant-skill/scripts/api_search.py`。保留模板原件。

## 从需求到交付

- **写策略**　提取标的池、信号窗口、持仓上限、调仓时间和费用。用户已给出参数时直接使用。未指定的参数沿用对应模板并说明假设。自然周一和每周首个交易日是不同条件。
- **查接口**　先用 `python scripts/api_search.py "函数名(" -C 4 -n 3` 定位签名，连同下方的参数限制和注意事项一起读。分别说明签名默认值、调用时必填项、数据对应时刻和可见时刻。涉及平台变更时核对[官方文档](https://www.joinquant.com/help/api/help?name=api)。
- **审查代码**　执行 `python scripts/strategy_lint.py 策略文件 --strict`，按行号解释命中原因。检查同一证券的可交易状态、买卖方向和交易时点。手工阅读和实际执行的结果分别说明。
- **解释回测**　先确认平台状态为「回测完成」。核对区间、初始资金、频率、基准和成本，再查首期信号、首笔成交、委托拒绝、回撤区间与换手。不要从本地检查推断收益。

## 策略生成

| 类型 | 模板 | 可传参数 |
|---|---|---|
| `basic` | `templates/01-basic-single-stock.py` 单股均线 | `--security` |
| `multi-factor` | `templates/02-multi-factor.py` 多因子 | `--universe`、`--hold-num` |
| `rotation` | `templates/03-etf-rotation.py` ETF 轮动 | `--etf-pool`（逗号分隔）、`--lookback`、`--hold-num` |
| `momentum` | `templates/04-momentum-stock.py` 股票动量 | `--universe`、`--lookback`、`--hold-num` |
| `mean-reversion` | `templates/05-mean-reversion.py` 均值回归 | 生成后修改参数 |

例如“六只 ETF 按 20 日动量选两只，每周首个交易日调仓”可执行以下命令。

```shell
python scripts/strategy_scaffold.py --type rotation --lookback 20 --hold-num 2 -o .tmp/rotation.py
python scripts/strategy_lint.py .tmp/rotation.py --strict
```

使用 MCP 时调用 `jq_scaffold_strategy`，传入 `{"params":{"type":"rotation","lookback":20,"hold_num":2}}`。自定义 `etf_pool` 用代码数组。检查 `returncode`，将成功返回的 `code` 传给 `jq_lint_strategy` 的 `params.code`，设置 `params.strict=true`。

生成后逐项检查需求与代码。模板未覆盖的逻辑应修改生成文件，再检查最终版本。交付可复制的单文件源码或文件链接、参数、实际检查结果和平台运行步骤。策略内只使用聚宽可导入的模块。期货、融资融券和 Tick 请另核交易时段、账户类型、保证金和数据权限。

## 聚宽运行注意事项

- 回测中用 `context.previous_date` 确定上一交易日。排序前校验回看窗口，财务数据以公告可见日为准。动态复权与避免未来数据要分别设置。
- 调仓先检查卖出条件和可卖数量，再按可用现金、最小交易单位、费用及滑点安排买入。用 `get_trades()` 核对成交，避免把委托日志当作成交。
- 股票池含科创板时，检查单笔申报数量与买卖两侧的[市价单保护价](references/06-trading.md)。报告即使显示完成，也应查看拒单原因和实际持仓。
- `context.run_params.type` 在「运行回测」时为 `full_backtest`，在「编译运行」时为 `simple_backtest`。只在用户授权的环境执行相应操作。
- 排查导入后的同名函数覆盖。聚宽中对字典值求和可用 `sum(list(weights.values()))`。对照[已验证案例](examples/case-etf-rotation/README.md)与[工作流](WORKFLOW.md)。
- 迁移策略时，在每个调仓时点从当时可见的数据重建股票池、特征和排序。模型推理需要当时已训练的权重与同口径特征。原始排名和成交表只用于事后对账。缺少必需数据或模型时指出缺口，不把逐期名单写入策略。

## API 资料索引

| Category | Reference file | Triggered by keywords |
|---|---|---|
| 策略设置 | `references/01-strategy-setup.md` | initialize, set_benchmark, set_option, set_order_cost, set_slippage, run_daily, run_weekly, run_monthly |
| 数据获取 | `references/02-data-getters.md` | get_price, attribute_history, history, get_current_data, get_fundamentals, get_money_flow, get_concept, get_industry |
| jqlib 因子库 | `references/03-jqlib.md` | alpha101, alpha191, technical_analysis, jqfactor |
| 数据处理 | `references/04-data-processing.md` | get_factor_values, calc_factor_history, neutralize, winsorize, standardlize |
| 组合优化 | `references/05-portfolio-optimization.md` | optimizer, max_sharpe, min_variance, target_return, mean_variance |
| 交易函数 | `references/06-trading.md` | order, order_value, order_target, order_target_value, cancel_order, get_open_orders |
| 对象 | `references/07-objects.md` | Order, Position, Portfolio, OrderCost, OrderStyle, MarketOrderStyle, LimitOrderStyle |
| 其他函数 | `references/08-misc-functions.md` | record, log, write_file, send_message |
| 多投资组合 | `references/09-multi-portfolio.md` | set_subportfolios, SubPortfolioConfig, transfer_cash |
| Tick 级 | `references/10-tick-strategy.md` | tick, get_ticks, every_tick |
| 融资融券 | `references/11-margin-trading.md` | margincash_open, margincash_close, marginsec_open, marginsec_close, set_margin_rate |
| 期货 | `references/12-futures.md` | get_dominant_future, futures, set_future_commission |
| 归因分析 | `references/13-attribution-analysis.md` | brinson, factor analysis, attribution |
| 引擎机制 | `references/14-strategy-engine.md` | 撮合, 复权, 滑点, 税费, 风险指标, alpha, beta, sharpe, max drawdown |

## 研究工具

查因子定义和聚宽映射见 [factors/USAGE.md](factors/USAGE.md)。`factor_lab` 接收日期与证券对齐的面板。研报转换使用 `python -m research_importer`，先核对来源授权和抽取结果。安装、工具调用与运行边界见 [README](README.md) 和 [安装指南](INSTALL_CN.md)。
