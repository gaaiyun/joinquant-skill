<p align="center">
  <img src="assets/joinquant-skill-logo.svg" width="108" alt="JoinQuant Skill">
</p>

<h1 align="center">聚宽策略助手 · JoinQuant Skill</h1>

<p align="center"><strong>让编程助手写出准确、可直接粘贴到聚宽运行的 Python 策略代码。</strong></p>

<p align="center">JoinQuant API lookup, strategy scaffolding, AST static checks, and factor workflows.<br>Agent Skill · MCP Server · Zero-Dependency CLI</p>

<p align="center">
  <a href="https://github.com/gaaiyun/joinquant-skill/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/gaaiyun/joinquant-skill/actions/workflows/ci.yml/badge.svg"></a>
  <a href="https://www.python.org/"><img alt="Python 3.10+" src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&amp;logoColor=white"></a>
  <a href="https://github.com/gaaiyun/joinquant-skill/releases"><img alt="Release v2.4.1" src="https://img.shields.io/badge/release-v2.4.1-0a7f73"></a>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-2ea44f.svg"></a>
</p>

<p align="center">
  <a href="#快速开始">快速开始</a> ·
  <a href="INSTALL_CN.md">安装 Skill 与 MCP</a> ·
  <a href="#核心功能">核心功能</a> ·
  <a href="#工作流与技术架构">技术架构</a> ·
  <a href="#策略模板与静态检查">模板与检查</a> ·
  <a href="#研究与工具接入">因子与研报</a> ·
  <a href="#文档与开发验证">文档索引</a>
</p>

通用大模型写聚宽（JoinQuant）策略时，容易编造 `jqdata.get_stock_data()` 或 `set_initial_cash()` 等不存在的接口，混用研究环境与回测环境的取数签名，遗漏动态复权、停牌涨跌停过滤、整手与科创板保护价，或在选股时误读尚未披露的财务数据。

`joinquant-skill` 将 294 KB 聚宽官方 API 文档拆成 14 份按需加载的专题参考，配合 5 类可运行单文件策略模板、Python AST 静态检查器、7 个只读 MCP 工具，以及本地单因子分析和研报转代码流水线，帮助 Codex、Claude Code、Cursor 等客户端先核对真实签名与交易约束，再交付可运行的聚宽 Python 3 代码。

## 快速开始

### 1. 安装到编程助手

在你的策略项目根目录任选对应客户端执行一条命令，即可把完整技能目录注册到当前工作区。使用 Release 压缩包或 Windows 全局目录链接见[安装指南](INSTALL_CN.md)。

```shell
# Codex
git clone https://github.com/gaaiyun/joinquant-skill.git .agents/skills/joinquant-skill

# Claude Code
git clone https://github.com/gaaiyun/joinquant-skill.git .claude/skills/joinquant-skill

# Cursor
git clone https://github.com/gaaiyun/joinquant-skill.git .cursor/skills/joinquant-skill
```

新建会话后直接描述策略需求：

> 用 joinquant-skill 写一份六只 ETF 周轮动策略：按截至上一交易日的 20 日涨幅选前 2 只，每周首个交易日 09:31 等权调仓，保留动态复权、整手取整与场内基金费用设置，并用严格模式检查生成代码。

### 2. 零依赖命令行体验

API 检索、模板渲染和静态检查仅依赖 Python 3.10+ 标准库，无需安装第三方包或登录聚宽账号：

```shell
git clone https://github.com/gaaiyun/joinquant-skill.git
cd joinquant-skill

# 1) 在官方 API 快照中检索函数签名与行号
python scripts/api_search.py "get_price(security, start_date" --context 0 -n 1

# 2) 按参数生成单文件 ETF 轮动策略
python scripts/strategy_scaffold.py --type rotation --lookback 20 --hold-num 2 -o .tmp/rotation.py

# 3) 执行 AST 严格静态检查
python scripts/strategy_lint.py .tmp/rotation.py --strict
```

第一条命令定位到[官方 API 快照第 903 行](api文档/api.txt#L903)。确认第三条命令输出 `PASSED` 后，打开[聚宽策略编辑器](https://www.joinquant.com/algorithm/index/list)新建空白 Python 3 策略，粘贴 `.tmp/rotation.py` 全文即可设置资金与回测区间运行。

## 核心功能

| 模块 | 入口 | 功能与产物 | 运行环境 |
|---|---|---|---|
| API 知识库与检索 | [`SKILL.md`](SKILL.md) · [`references/`](references/) · [`scripts/api_search.py`](scripts/api_search.py) | 按任务路由 14 类 API 与撮合机制文档，检索 [`api文档/api.txt`](api文档/api.txt) 返回精确行号和上下文 | Agent 上下文 / 本地标准库 CLI |
| 策略模板生成 | [`templates/`](templates/) · [`scripts/strategy_scaffold.py`](scripts/strategy_scaffold.py) | 按标的池、回看窗口与持仓数渲染 5 类聚宽单文件策略骨架 | 本地生成，粘贴至聚宽 Python 3 |
| AST 静态检查 | [`scripts/strategy_lint.py`](scripts/strategy_lint.py) | 检查虚构或废弃 API、数据时点风险、非交易时段下单、停牌涨跌停过滤与成本配置，支持文本和 JSON 输出 | 本地标准库 CLI / MCP |
| MCP 服务 | [`jqskill_mcp/server.py`](jqskill_mcp/server.py) | 通过 stdio 暴露 7 个 `jq_*` 只读工具，使用 Pydantic 校验请求参数 | Claude Desktop / Cursor / MCP 客户端 |
| 因子库与单因子分析 | [`factors/`](factors/) · [`factor_lab/`](factor_lab/) | 提供 9 个常用因子的文献元数据与 `jqfactor` 映射，计算面板 IC、Rank IC、衰减与分组收益 | 本地 Python 研究环境（[使用说明](factors/USAGE.md)） |
| 研报策略转换 | [`research_importer/`](research_importer/) | 提取本地 PDF 文本或公开研报摘要，构造结构化抽取提示词，将因子 JSON 转为聚宽候选策略与 `_meta.yaml` | 本地生成，候选代码粘贴至聚宽 |

## 工作流与技术架构

```mermaid
flowchart LR
    Entry["Agent Skill / CLI / MCP"] --> Lookup["检索 14 类专题与 API 原文"]
    Entry --> Scaffold["渲染 5 类策略模板"]
    Report["研报 PDF / 结构化 JSON"] --> Codegen["映射 jqfactor 并生成代码"]
    Lookup --> Strategy["聚宽 Python 3 单文件策略"]
    Scaffold --> Strategy
    Codegen --> Strategy
    Strategy --> Lint["AST 静态检查 (JQ000-JQ012)"]
    Lint --> Editor["聚宽策略编辑器编译与回测"]
```

命令行脚本与 `jqskill_mcp` 共用底层函数 `render_strategy` 和 `lint_source`，确保终端执行、Skill 调用与 MCP 客户端拿到一致的代码输出和检查结果。`jqskill_mcp` 采用独立包名避开与官方 `mcp` SDK 的同名导入冲突，7 个工具均声明只读属性，不修改本地文件，也不连接聚宽或券商账户。

资料层同时保留 [`api文档/api.txt`](api文档/api.txt) 的 294 KB 原始快照与 [`references/`](references/) 下的 14 份分类参考，覆盖初始化调度、行情财务取数、`jqfactor` 因子库、组合优化、交易对象、多组合、Tick、融资融券、期货、归因分析与撮合引擎机制。编程助手通过 [`SKILL.md`](SKILL.md) 按需读取对应章节，明确区分研究环境、回测环境与本地 `jqdatasdk` 的参数差异及数据可见时刻。

## 策略模板与静态检查

### 五类单文件策略模板

查看全部模板说明可运行 `python scripts/strategy_scaffold.py --list`。

| 类型参数 | 模板文件 | 策略结构与内置细节 | 可定制参数 |
|---|---|---|---|
| `basic` | [`01-basic-single-stock.py`](templates/01-basic-single-stock.py) | 单标的 5/20 日均线交叉，含停牌、涨跌停与可卖数量检查 | `--security` |
| `multi-factor` | [`02-multi-factor.py`](templates/02-multi-factor.py) | 按历史成分股与时点读取正 PE、总市值与 20 日动量，截面百分位合成，月度调仓 | `--universe`、`--hold-num` |
| `rotation` | [`03-etf-rotation.py`](templates/03-etf-rotation.py) | 多资产 ETF 周度动量轮动，先减后增、100 份整手取整并预留佣金与滑点现金 | `--etf-pool`、`--lookback`、`--hold-num` |
| `momentum` | [`04-momentum-stock.py`](templates/04-momentum-stock.py) | 指数历史成分股横截面周动量，内置科创板 200 股最小申报量与市价单双向保护价 | `--universe`、`--lookback`、`--hold-num` |
| `mean-reversion` | [`05-mean-reversion.py`](templates/05-mean-reversion.py) | 布林带与 RSI 双重信号均值回归，控制单标的仓位上限 | 生成后按需调整常量 |

仓库 [`examples/`](examples/) 目录提供三组配套示例：[六只 ETF 周度动量轮动](examples/case-etf-rotation/)、[布林带与 RSI 均值回归](examples/case-mean-reversion/)以及[研报多因子策略转换](examples/case-research-replication/)。五套模板与示例策略均通过 `--strict` 静态检查，并已在聚宽 Python 3 环境中验证可正常编译和完成完整回测流程。

### 接口核查与 AST 检查规则

检索易出错接口时，建议连同参数限制与可见时刻一起读取：

```shell
python scripts/api_search.py "get_call_auction(security" -C 4 -n 1
python scripts/strategy_lint.py examples/case-etf-rotation/strategy.py --json
python scripts/strategy_lint.py examples/bad-strategy-for-lint-test.py
```

第一条命令定位到[集合竞价接口说明](api文档/api.txt#L1564-L1570)，可核实起止日期参数虽在签名中默认为 `None`，实际调用均须填写，且当日 `09:25` 快照最晚在 `09:28` 返回。第三条命令在反例文件 [`bad-strategy-for-lint-test.py`](examples/bad-strategy-for-lint-test.py) 上展示完整报错格式。

`strategy_lint.py` 解析 Python AST 定位静态问题，不执行策略代码；添加 `--strict` 会启用 `JQ005` 函数白名单校验。

| 规则编号 | 检查范围 | 参考依据 |
|---|---|---|
| `JQ000–JQ002`、`JQ005` | Python 语法错误、常见虚构 API、已废弃函数（如 `update_universe`）、严格模式未识别函数 | [聚宽官方 API](https://www.joinquant.com/help/api/help?name=api) |
| `JQ003`、`JQ007` | 硬编码日期、向未来偏移的日期运算、按报告期取财务数据、负向 `shift`、股票池快照时点不一致 | [行情与财务取数](references/02-data-getters.md) |
| `JQ004`、`JQ008–JQ009` | 在 `before_trading_start` 或 `after_trading_end` 下单、下单路径缺少同一标的的停牌或涨跌停检查 | [交易函数说明](references/06-trading.md) |
| `JQ006`、`JQ010–JQ012` | 模块级可变全局状态（应改用 `g.*`）、缺少 `use_real_price`、未配置 `set_order_cost` 或 `set_slippage` | [策略设置说明](references/01-strategy-setup.md) |

## 研究与工具接入

### MCP 服务配置

安装官方 MCP SDK 后，在仓库根目录生成带当前 Python 解释器与脚本绝对路径的配置片段，合并到客户端 `mcpServers` 即可由客户端按需拉起 stdio 服务：

```shell
python -m pip install "mcp>=1.12,<2"
python -m jqskill_mcp.server --config
```

服务提供 `jq_search_api`、`jq_scaffold_strategy`、`jq_lint_strategy`、`jq_list_factors`、`jq_get_factor`、`jq_resolve_factor_id` 和 `jq_build_research_extract_prompt` 共 7 个工具。客户端验证步骤见[安装指南](INSTALL_CN.md#mcp)。

### 本地因子库与单因子分析

聚宽编辑器为单文件环境，线上策略可直接调用 `from jqfactor import get_factor_values`。仓库内的 [`factors/`](factors/) 将 8 个常用风格与基本面因子映射到聚宽官方 `factor_id`（另附 5 日反转手算实现），[`factor_lab/`](factor_lab/) 则在本地接收按交易日与证券代码对齐的面板计算 IC 与分组收益：

```python
from factor_lab import compute_ic, grouping_backtest

rank_ic = compute_ic(factor_panel, forward_returns, method="spearman")
groups = grouping_backtest(factor_panel, forward_returns, n_groups=5)
```

因子 ID 对照表、本地 `jqdatasdk` 取数方式与单文件函数移植方法见[因子模块使用说明](factors/USAGE.md)。

### 研报到聚宽候选策略

`research_importer` 在本地完成文本提取、抽取提示词构造与策略代码生成，本身不调用外部大模型 API，也不内置任何券商研报正文。可直接用仓内结构化样例体验代码生成与自动 lint：

```shell
python -m pip install -r requirements-dev.txt
python -m research_importer codegen examples/case-research-replication/sample_extracted.json --hold-num 30 -o .tmp/research
```

处理自备合法 PDF 时，安装 `pypdfium2` 后运行 `python -m research_importer pipeline report.pdf -o .tmp/report`，将生成的提示词交由所选模型抽取为 `03_extracted.json`，再执行 `codegen` 输出 `strategy.py` 与 `_meta.yaml`。生成器默认拒绝未映射的未知因子，避免静默产出全零打分。分步教程见[研报复现示例](examples/case-research-replication/)，合规要求见[研报合规声明](research_importer/disclaimer.md)。

## 文档与开发验证

| 文档 | 内容 |
|---|---|
| [`INSTALL_CN.md`](INSTALL_CN.md) | Codex、Claude Code、Cursor 安装、Windows 目录链接与 MCP 联调验证 |
| [`WORKFLOW.md`](WORKFLOW.md) | 策略编写、平台编译回测、结果差异排查、研报转换与因子研究完整流程 |
| [`SKILL.md`](SKILL.md) | 编程助手路由入口与 14 类 `references/` 触发索引 |
| [`factors/USAGE.md`](factors/USAGE.md) | 9 个内置因子的聚宽官方 `factor_id` 对照表与单文件移植方式 |
| [`research_importer/disclaimer.md`](research_importer/disclaimer.md) | 研报文本处理的版权与使用规范 |
| [`CHANGELOG.md`](CHANGELOG.md) | 版本演进记录 |

本地运行代码检查与完整测试套件（CI 在 Python 3.10 至 3.13 上自动执行并检查全部模板与示例）：

```shell
python -m pip install -r requirements-dev.txt
python -m ruff check .
python -m pytest tests -q
```

## 参与贡献

如果这个工具帮你省去了排查聚宽 API 与回测规则的时间，欢迎给仓库点一个 [Star](https://github.com/gaaiyun/joinquant-skill)。发现接口变更、检查规则误报或希望补充通用模板，欢迎提交 [Issue](https://github.com/gaaiyun/joinquant-skill/issues) 或 [Pull Request](https://github.com/gaaiyun/joinquant-skill/pulls)。

### Star History

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/star-history-dark.svg">
  <img alt="gaaiyun/joinquant-skill GitHub Star History" src="assets/star-history-light.svg">
</picture>

[版本说明](CHANGELOG.md) · [MIT License](LICENSE)
