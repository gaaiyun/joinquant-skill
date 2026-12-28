<p align="center">
  <img src="assets/joinquant-skill-logo.svg" width="96" alt="JoinQuant Skill">
</p>

<h1 align="center">JoinQuant Skill</h1>

<p align="center"><strong>不是教 AI 做策略，而是让 AI 正确写聚宽（JoinQuant）代码。</strong></p>

<p align="center">Agent Skill, MCP Server &amp; zero-dependency CLI for writing valid JoinQuant Python 3 strategies.</p>

<p align="center">
  <a href="https://github.com/gaaiyun/joinquant-skill/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/gaaiyun/joinquant-skill/actions/workflows/ci.yml/badge.svg"></a>
  <a href="https://www.python.org/"><img alt="Python 3.10+" src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&amp;logoColor=white"></a>
  <a href="https://github.com/gaaiyun/joinquant-skill/releases"><img alt="Release v2.4.1" src="https://img.shields.io/badge/release-v2.4.1-0a7f73"></a>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-2ea44f.svg"></a>
</p>

<p align="center">
  <a href="#快速上手">快速上手</a> ·
  <a href="INSTALL_CN.md">安装与 MCP</a> ·
  <a href="#仓库里有什么">仓库里有什么</a> ·
  <a href="#不重造聚宽">设计定位</a> ·
  <a href="#文档与开发">配套文档</a>
</p>

装进 Codex、Claude Code 或 Cursor 之后，你可以直接用中文描述选股池、信号窗口和调仓频率，让编程助手生成不用来回改函数名就能粘进[聚宽策略编辑器](https://www.joinquant.com/algorithm/index/list)编译和回测的 Python 3 单文件策略；也可以按原文行号核对聚宽接口签名，或者静态检查现成代码里的虚构函数与时点错误。

它面向平时在聚宽写回测、验交易想法或复现研报的人。我自己用 Claude 和 Cursor 写聚宽策略时，反复撞上同一批问题：模型会从训练语料里猜出 `jqdata.get_stock_data()`、`set_initial_cash()` 这类根本不存在的函数；分不清 `get_price` 在回测和研究环境里的参数差异；漏开动态复权（`use_real_price`），或者把下单写进 `before_trading_start`；查财务数据时直接按报告期取数，回测能跑过，放到实盘全是未来函数。聚宽官方 API 文档有 294 KB，没法每次整份塞进对话，只贴几段又经常漏掉撮合约束。

我把这份官方文档拆成 14 份按需加载的专题参考，配上 5 套单文件策略骨架和本地 AST 静态检查器，封成一套可直接安装的 Skill，同时提供零依赖命令行和只读 MCP 服务。助手写代码前先按任务查真实签名和交易规则，生成单文件代码后再跑一遍静态检查，把乱编的接口、常见时点错位和停牌涨跌停漏检拦在粘贴进聚宽之前。

## 快速上手

### 1. 一行命令装进编程助手

在准备写策略的项目根目录，按在用的客户端任选一条执行。使用 Release 压缩包（`joinquant-skill-2.4.1.zip`）、Windows 个人目录链接或配置 MCP 服务，见[安装与验证指南](INSTALL_CN.md)。

```shell
# Codex
git clone https://github.com/gaaiyun/joinquant-skill.git .agents/skills/joinquant-skill

# Claude Code
git clone https://github.com/gaaiyun/joinquant-skill.git .claude/skills/joinquant-skill

# Cursor
git clone https://github.com/gaaiyun/joinquant-skill.git .cursor/skills/joinquant-skill
```

### 2. 示例一：一句话生成策略，检查后粘进聚宽回测

新建会话后直接发策略需求（Codex 可输入 `$joinquant-skill` 选择技能，Claude Code 可用 `/joinquant-skill`）：

> 用 joinquant-skill 写一个六只场内 ETF 周轮动策略：按截至上一交易日的 20 日涨幅选前 2 只，每周首个交易日 09:31 等权调仓，带上场内基金佣金、滑点和 100 份整手取整，严格检查通过后给我单文件代码。

助手会从 [`SKILL.md`](SKILL.md) 路由到 ETF 轮动模板以及行情、交易参考文档，生成源码并执行严格检查。不打开 IDE、直接用 Python 3.10+ 标准库在终端跑也是同一套脚本（无需安装第三方包，也不用登录聚宽账号）：

```shell
python scripts/strategy_scaffold.py --type rotation --lookback 20 --hold-num 2 -o .tmp/rotation.py
python scripts/strategy_lint.py .tmp/rotation.py --strict
```

生成的单文件策略（完整源码见 [`examples/case-etf-rotation/strategy.py`](examples/case-etf-rotation/strategy.py)）已开启 `use_real_price` 与 `avoid_future_data`，取 `context.previous_date` 往前 21 个收盘价计算 20 日涨幅，先卖落选持仓再买目标标的，按 100 份整手取整并按 `type='fund'` 配置场内基金佣金与零印花税。看到输出 `PASSED` 后，打开[聚宽策略编辑器](https://www.joinquant.com/algorithm/index/list)新建空白 Python 3 策略，粘贴 `.tmp/rotation.py` 全文，设好回测区间、初始资金和“每天”频率即可点击「编译运行」或「运行回测」。

### 3. 示例二：核对易错接口，拦住大模型乱编的草稿

拿不准某个聚宽接口的调用限制，或者想检查手头一份大模型刚写出来的策略草稿时，可以直接问：

> 用 joinquant-skill 查一下 `get_call_auction` 的日期参数要求和当日数据返回时间，再检查我这份策略有没有虚构 API、非交易时段下单和漏掉的停牌涨跌停过滤。

底层对应的检索与 AST 静态检查命令如下：

```shell
# 在 294 KB 官方文档快照中检索签名、参数限制与原文行号
python scripts/api_search.py "get_call_auction(security" -C 4 -n 1

# 对策略文件做离线 AST 静态检查（此处以仓内反例演示报错格式）
python scripts/strategy_lint.py examples/bad-strategy-for-lint-test.py
```

第一条命令直接定位到 [`api文档/api.txt` 第 1564–1570 行](api文档/api.txt#L1564-L1570)：虽然函数签名写着 `start_date=None, end_date=None`，但正文注明两个参数实际都不能为 `None`，且当日 `09:25` 集合竞价快照最晚在 `09:28` 返回。第二条命令不运行策略，直接解析语法树报出具体行号与修改提示：

```text
[ERROR] JQ001 L9:4: 调用了不存在的 API：set_initial_cash
         fix: 初始资金在聚宽 Web 界面回测设置中配置，代码里不需要设
[ERROR] JQ004 L25:4: 在 before_trading_start 中调用 order：聚宽不允许在非交易时段下单
         fix: 把下单逻辑放到 handle_data 或通过 run_daily 调度的函数里
[ERROR] JQ001 L30:9: 调用了不存在的 API：get_stock_data
         fix: 改用 get_price(...) 或 attribute_history(...)
[WARN]  JQ008 L25:4: order 前未识别到停牌检查
```

## 仓库里有什么

### 14 份 API 专题参考与原文快照

[`api文档/api.txt`](api文档/api.txt) 保存了 294 KB 聚宽官方文档快照供 [`scripts/api_search.py`](scripts/api_search.py) 按行号核查；[`references/`](references/) 按初始化与调度、行情财务取数、`jqlib` 因子库、数据处理、组合优化、下单与订单对象、多投资组合、Tick 策略、融资融券、期货、归因分析以及撮合复权机制拆成 14 份中文文档，专门标出同一函数在回测环境、研究环境与本地 `jqdatasdk` 里的行为差异，由 [`SKILL.md`](SKILL.md) 按任务路由读取。

### 5 套单文件模板、静态检查与实际验证范围

[`templates/`](templates/) 与 [`scripts/strategy_scaffold.py`](scripts/strategy_scaffold.py) 提供五类聚宽 Python 3 单文件骨架：单股均线（[`01-basic-single-stock.py`](templates/01-basic-single-stock.py)，`--type basic`）、月度多因子选股（[`02-multi-factor.py`](templates/02-multi-factor.py)，`--type multi-factor`）、多资产 ETF 周轮动（[`03-etf-rotation.py`](templates/03-etf-rotation.py)，`--type rotation`，配套 [`examples/case-etf-rotation/`](examples/case-etf-rotation/)）、指数历史成分股周动量（[`04-momentum-stock.py`](templates/04-momentum-stock.py)，`--type momentum`，内置科创板 200 股最小申报量与市价单双向保护价），以及布林带加 RSI 均值回归（[`05-mean-reversion.py`](templates/05-mean-reversion.py)，`--type mean-reversion`，配套 [`examples/case-mean-reversion/`](examples/case-mean-reversion/)）。运行 `python scripts/strategy_scaffold.py --list` 或查阅 [`SKILL.md`](SKILL.md#策略生成) 可看全部可传参数。

[`scripts/strategy_lint.py`](scripts/strategy_lint.py) 解析 Python AST 执行 `JQ000` 至 `JQ012` 静态检查（加 `--strict` 开启聚宽函数白名单，加 `--json` 输出 JSON），检查虚构或已废弃 API、非交易时段下单、下单路径缺少同一标的的停牌或涨跌停判断、负向 `shift` 与未来日期偏移、按报告期查询财务数据、未挂在 `g.*` 上的可变全局变量，以及动态复权、手续费和滑点配置。

五套模板全部通过本地 `--strict` 静态检查。其中 ETF 周轮动（`rotation`）、股票周动量（`momentum`）、月度多因子（`multi-factor`）三种公开模板已在聚宽 Python 3 在线环境中实际跑完编译与完整回测流程，核对过调仓调度、历史成分股与时点取数、整手及科创板保护价等撮合细节；单股均线（`basic`）与均值回归（`mean-reversion`）两套模板目前仅做本地严格静态检查。静态检查只负责在代码粘进聚宽前拦截语法错误、虚构接口和可识别的规则疏漏，本身不连接聚宽，也不代表策略收益或实盘成交结果；实际成交、拒单日志与回测表现请在自己的聚宽账户中运行核对，差异排查步骤见 [`WORKFLOW.md`](WORKFLOW.md#核对结果)。

### MCP 服务、本地因子分析与研报转代码

给 Claude Desktop、Cursor 等客户端接入结构化工具时，安装 `"mcp>=1.12,<2"` 后在仓库根目录执行 `python -m jqskill_mcp.server --config` 即可生成 [`jqskill_mcp`](jqskill_mcp/server.py) 的 stdio 配置，暴露 `jq_search_api`、`jq_scaffold_strategy`、`jq_lint_strategy` 等 7 个只读工具，不改写本地文件也不连接账户（联调验证见 [`INSTALL_CN.md#mcp`](INSTALL_CN.md#mcp)）。

做离线因子检验时，[`factors/`](factors/) 整理了 9 个常用因子的文献出处、已知陷阱与聚宽官方 `jqfactor` ID 映射（8 个官方因子映射加 1 个 5 日反转手算），配合 [`factor_lab/`](factor_lab/) 在按交易日与证券代码对齐的本地面板上计算 IC、Rank IC 与分组收益，用法见 [`factors/USAGE.md`](factors/USAGE.md)。复现券商研报时，[`research_importer/`](research_importer/) 支持从本地自备 PDF 或 akshare 公开研报摘要提取文本、构造结构化抽取提示词，再将因子 JSON 转为通过静态检查的聚宽候选单文件策略与 `_meta.yaml`；工具本身不调用外部大模型 API，不内置任何研报正文，遇到未映射因子默认报错避免静默产出全零打分，分步教程见 [`examples/case-research-replication/`](examples/case-research-replication/) 与 [`research_importer/disclaimer.md`](research_importer/disclaimer.md)。

## 不重造聚宽

我们不重写 `jqdatasdk`，也不在本地复刻聚宽回测撮合引擎。想在本地拉聚宽数据请用官方 [`JoinQuant/jqdatasdk`](https://github.com/joinquant/jqdatasdk)，需要本地 IDE 代码补全可看 [`stairclimber/joinquant_api`](https://github.com/stairclimber/joinquant_api)。这个仓库只专注把聚宽的真实 API 签名、复权口径与交易约束整理成编程助手读得准、能自检的工具。

## 文档与开发

具体配置、对账清单与模块说明已按主题放在以下文档：

- [安装、Windows 目录链接与 MCP 联调（`INSTALL_CN.md`）](INSTALL_CN.md)
- [从策略需求到回测对账、研报与因子工作流（`WORKFLOW.md`）](WORKFLOW.md)
- [Agent 路由入口与 14 类 API 触发索引（`SKILL.md`）](SKILL.md)
- [内置因子对照表（`factors/USAGE.md`）](factors/USAGE.md) · [研报处理合规声明（`research_importer/disclaimer.md`）](research_importer/disclaimer.md) · [版本记录（`CHANGELOG.md`）](CHANGELOG.md)

本地运行代码检查与测试（CI 在 Python 3.10 至 3.13 上自动执行）：

```shell
python -m pip install -r requirements-dev.txt
python -m ruff check .
python -m pytest tests -q
```

如果这个项目帮你省去了反复纠正 AI 聚宽接口错误的时间，欢迎点一个 [Star](https://github.com/gaaiyun/joinquant-skill)。遇到聚宽接口变更、静态检查误报或希望补充模板，欢迎提 [Issue](https://github.com/gaaiyun/joinquant-skill/issues) 或 [Pull Request](https://github.com/gaaiyun/joinquant-skill/pulls)。

### Star History

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/star-history-dark.svg">
  <img alt="gaaiyun/joinquant-skill GitHub Star History" src="assets/star-history-light.svg">
</picture>

[MIT License](LICENSE)
