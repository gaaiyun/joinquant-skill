# 从策略需求到回测对账

## 确认交易规则

描述想法时写清标的池、信号日期、持仓数量、调仓频率和风险约束。以下例子可直接使用。

> 在六只 ETF 中按 20 日动量取前两只，每周首个交易日 09:31 等权调仓。停牌时跳过，遵守整手与价格限制。

如果指定每周一才交易，需要额外判断自然星期。`run_weekly(..., weekday=1)` 使用周内交易日序号。已给出的参数直接采用，其余说明默认值和影响。

## 生成并检查

```shell
python scripts/strategy_scaffold.py --type rotation --lookback 20 --hold-num 2 -o .tmp/rotation.py
python scripts/strategy_lint.py .tmp/rotation.py --strict
```

[模板参数表](SKILL.md#策略生成)涵盖单股均线、多因子、ETF 轮动、股票动量和均值回归。修改后重新检查最终文件。先修正错误，再逐条阅读警告和提示。重点核实以下三项。

- **信号时点**　日线回看 20 日收益需要 21 个有效收盘价。财务指标按公告可见日取数，指数成分股按历史时点取数。
- **交易约束**　记录停牌、涨跌停、可卖份额、最小交易单位和现金。动态复权不会自动解决数据前视问题。
- **成本假设**　股票与场内基金的税费分别配置。先减仓再增仓，留出滑点和最低佣金。

## 在聚宽运行

打开[策略回测](https://www.joinquant.com/algorithm/index/list)，选择「新建策略 → 空白模版」，粘贴全部代码。设置 Python 3、回测起止日期、初始资金和运行频率。对照[ETF 轮动示例](examples/case-etf-rotation/README.md)试跑时，选择 Python 3、每天频率和相应初始资金（如 100,000 元）。

「编译运行」适合调试，对应 `simple_backtest`。「运行回测」对应 `full_backtest`，等待状态显示「回测完成」，再读取收益和交易详情。详见[平台 FAQ](https://www.joinquant.com/faq)和[运行参数](api文档/api.txt#L2159)。报错时在「日志输出 → 错误日志」查看最后一条异常和对应源码行。若聚宽环境中 `sum(weights.values())` 返回字典视图，可改用 `sum(list(weights.values()))`。

## 核对结果

| 观察到的差异 | 优先核对 |
|---|---|
| 首次选股不同 | 前一交易日、数据发布时间、复权、停牌日处理、同分顺序、首周起点 |
| 目标相同但成交不同 | 对照订单与实际成交，查看可用现金、整手取整、T+1、税费和滑点 |
| 标的从账户中消失 | 查看是否有卖出成交、是否退市、现金是否增加，确认冻结资金和持仓名额的规则 |
| 基准收益不同 | 分辨首日前收至末日收盘与首日开盘至末日收盘。相同区间也可能有不同收益 |
| 累计收益接近但回撤不同 | 对照每日净值和最大回撤的起止日期，检查分红、费用与未成交持仓 |

### 迁移已有研究

1. 在策略运行时按历史成分、行情截止日与公告可见日计算特征和排名。保留原研究的信号日期、排名和成交记录用于对账，不将逐期名单作为选股输入。
2. 对照首期候选数和前十名，再比对每期入选交集。财务数据要区分单季度与年初累计、首报与修订值。用模型时确认训练截止日、特征预处理与权重版本。
3. 按日期、证券、方向和数量核对成交，在首次差异处查当日成交和次日现金。年单边换手注明交易日折算口径。短区间可报告成交额合计除以两倍初始资金。

历史名单回放只能检验给定信号后的调仓与撮合。缺少原始输入时，说明哪些步骤仍无法在聚宽独立计算。

## 高级场景

### 期货策略

1. 初始化时 `set_subportfolios([SubPortfolioConfig(cash=..., type='futures')])`
2. 用 `get_dominant_future('IF')` 获取主力合约
3. 下单用 `order(..., side='long')` 或 `side='short'`
4. 参考 `references/12-futures.md`

### 融资融券策略

1. 初始化时 `type='stock_margin'`
2. 用 `margincash_open` / `marginsec_open` 操作
3. 参考 `references/11-margin-trading.md`

### Tick 级策略

1. 需要会员权限
2. 用 `subscribe` / `handle_tick` 替代 `handle_data`
3. 参考 `references/10-tick-strategy.md`

### 组合优化

1. `from jqlib.optimizer import *`
2. 用 `portfolio_optimizer` 计算最优权重
3. 参考 `references/05-portfolio-optimization.md`

---

## 工具箱速查

| 需求 | 工具 | 命令 |
|---|---|---|
| 生成策略骨架 | `strategy_scaffold.py` | `python scripts/strategy_scaffold.py --type rotation --hold-num 2` |
| 检查代码质量 | `strategy_lint.py` | `python scripts/strategy_lint.py my_strategy.py` |
| 搜索 API 用法 | `api_search.py` | `python scripts/api_search.py get_price` |
| 列出因子库 | `factors` 模块 | `python -c "import factors; print([e.meta.name for e in factors.all_factors()])"` |
| 单因子 IC / 分组分析 | `factor_lab` | `python -c "from factor_lab import compute_ic"` |
| 研报 PDF → 聚宽策略 | `research_importer` CLI | `python -m research_importer pipeline report.pdf -o out/` |
| akshare 抓某股票研报清单 | `research_importer fetch` | `python -m research_importer fetch --code 600519 --limit 5` |
| 启动 MCP server（给 Claude Desktop 等用） | `jqskill_mcp` | `python -m jqskill_mcp.server` |

---

## 研报复现工作流

把券商研报里的多因子策略变成可在聚宽编辑器跑通的代码，分两种入口：

### 入口 A：自己有 PDF

```
report.pdf
   │
   │  python -m research_importer extract report.pdf -o out/01_text.txt
   ▼
out/01_text.txt （去页眉页脚的正文）
   │
   │  python -m research_importer build-prompt out/01_text.txt -o out/02_prompt.json
   ▼
out/02_prompt.json （含 system_prompt + user_prompt）
   │
   │  你把 prompt 粘到 Claude / GPT，把模型回的 JSON 存为 out/03_extracted.json
   ▼
out/03_extracted.json （ExtractedStrategy 结构）
   │
   │  python -m research_importer codegen out/03_extracted.json -o out/strategy/
   ▼
out/strategy/strategy.py + _meta.yaml （可粘到聚宽 Web 编辑器）
```

`codegen` 会自动运行 `strategy_lint`。如果 LLM 抽出的因子既没有聚宽 native factor id，也没有本仓库手算实现，默认会失败；这是有意设计，避免生成全 0 因子导致排序结果失真。需要先看骨架时可显式加 `--allow-placeholders`，但生成的 NaN/TODO 占位必须人工补完后再回测。

或者一条龙：

```bash
python -m research_importer pipeline report.pdf -o out/ \
    --source "中信证券《选股因子系列》2024-09"
```

会写入 `01_extracted_text.txt` / `02_llm_prompt.json`，提示你调 LLM 拿 JSON，存回后重跑 `codegen` 完成。

### 入口 B：用 akshare 抓研报清单

不用 PDF，直接从公开渠道拉某股票的研报摘要（标题 / 机构 / 评级 / 目标价 / 摘要）：

```bash
pip install akshare   # 一次性
python -m research_importer fetch --code 600519 --limit 5 -o out/00_reports.txt
```

输出文件按发布日期倒序，每篇研报用 `=` 分隔线分开。挑一篇感兴趣的摘出来后，走入口 A 的 Step 2-4。

akshare 拿到的是摘要而非付费 PDF 全文。仓库本身不内置任何研报正文，版权边界见 [`research_importer/disclaimer.md`](research_importer/disclaimer.md)。

需要真实外部验证时，可显式开启 live tests：

```bash
JQSKILL_ENABLE_AKSHARE_LIVE=1 python -m pytest tests/test_optional_live_integrations.py -q
JQSKILL_ENABLE_JQDATA_LIVE=1 python -m pytest tests/test_optional_live_integrations.py -q
```

这些测试默认跳过。本地 lint、mock runtime 或 codegen 通过，只能证明生成代码语法和仓库内语义检查通过；真实聚宽回测 / 模拟盘结果仍需要在用户自己的聚宽账户里验证。

### 完整 case 演示

[`examples/case-research-replication/`](examples/case-research-replication/) 含端到端走完的样例（`sample_extracted.json` 与 `sample_strategy.py`）。

---

## 因子研究工作流

在本地用 `jqdatasdk` 拉数据，跑单因子 IC / 分组回测：

```python
from jqdatasdk import auth, get_index_stocks, get_price
from factors import get as get_factor
from factor_lab import compute_ic, grouping_backtest

auth('your_jq_user', 'your_jq_pwd')

# 1) 拿股票池
stocks = get_index_stocks('000906.XSHG', '2024-06-30')   # 中证 800 历史成分

# 2) 横截面拉一个因子（注：本地需先 auth jqdatasdk）
entry = get_factor('roe_ttm')
factor_series = entry.compute_local('2024-06-30', stocks)

# 3) 构造 panel 数据 + 前向收益
# 略：你需要按日期循环拉 factor / forward returns，组成 DataFrame[date × stock]

# 4) IC 分析
report = compute_ic(factor_panel, forward_returns_panel, method='spearman')
print(f"IC mean = {report.ic_mean:.4f}")
print(f"IC IR (日频) = {report.ic_ir:.4f}")
print(f"IC IR (年化) = {report.annualized_ir():.4f}")

# 5) 五分组回测
gb = grouping_backtest(factor_panel, forward_returns_panel, n_groups=5)
print(f"多空 Sharpe = {gb.long_short_sharpe:.2f}")
print(f"单调性评分 = {gb.monotonicity_score:.2f}")
```

[`factors/USAGE.md`](factors/USAGE.md) 列出了本仓库 9 个因子与聚宽官方 factor id 的对照表，以及「本模块不能整体粘到聚宽编辑器」的边界声明。

---

## 常见陷阱清单

| 陷阱 | 后果 | 预防 |
|---|---|---|
| 没开 `use_real_price` | 复权口径可能与预期不符 | JQ010 提示核对动态复权，另查信号可用时点 |
| 在 `before_trading_start` 下单 | 订单被拒绝 | lint 会报错 |
| 跨日缓存 `get_price` 返回值 | 前复权价格不一致 | 每天重新获取 |
| 用昨日股数或价格调整仓位 | 除权、整手和资金限制可能改变成交 | 查询当前持仓、可卖数量与可用现金，核对成交明细 |
| 全局变量不用 `g.` | 跨运行状态泄露 | 统一用 `g.xxx` |
| `pip install` 第三方库 | 平台沙箱不支持 | 只用预装库 |
| 对主力合约代码下单 | 报错 | 先 `get_dominant_future` |
