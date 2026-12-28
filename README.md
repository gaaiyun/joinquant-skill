<p align="center">
  <img src="assets/joinquant-skill-logo.svg" width="180" alt="JoinQuant Skill 项目标识">
</p>

<h1 align="center">聚宽策略助手 · JoinQuant Skill</h1>

<p align="center">
  <a href="https://github.com/gaaiyun/joinquant-skill/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/gaaiyun/joinquant-skill/actions/workflows/ci.yml/badge.svg"></a>
  <a href="https://www.python.org/"><img alt="Python 3.10+" src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&amp;logoColor=white"></a>
  <a href="references/"><img alt="14 API references" src="https://img.shields.io/badge/references-14-0a7f73"></a>
  <a href="templates/"><img alt="5 strategy templates" src="https://img.shields.io/badge/templates-5-0969da"></a>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-2ea44f.svg"></a>
  <a href="https://github.com/gaaiyun/joinquant-skill"><img alt="GitHub Stars" src="https://img.shields.io/github/stars/gaaiyun/joinquant-skill?style=flat&amp;logo=github"></a>
</p>

通过编程助手用自然语言描述策略，生成可粘贴到聚宽编辑器的 Python 文件。命令行、Agent Skill 和 MCP 共用模板与检查规则。命令行查 API、生成代码和检查策略只需 Python 标准库。

<p align="center">
  <a href="#3-分钟快速上手">快速上手</a> ·
  <a href="#聚宽在线回测">在线回测</a> ·
  <a href="INSTALL_CN.md">安装 Skill 与 MCP</a> ·
  <a href="#功能">功能</a> ·
  <a href="#技术架构">架构</a> ·
  <a href="#已知边界">边界</a>
</p>

## 3 分钟快速上手

**直接试用**　打开[完整策略源码](examples/case-etf-rotation/strategy.py)，复制到[聚宽策略回测](https://www.joinquant.com/algorithm/index/list)的新建空白策略中。运行参数见[下方](#聚宽在线回测)。

**用编程助手生成**　按[安装指南](INSTALL_CN.md)将仓库放进客户端的技能目录，然后发送这段需求。

> 用 joinquant-skill 写一个聚宽 ETF 轮动策略。用模板里的沪深 300、中证 500、创业板、黄金、国债和纳指六只 ETF，按截至前一交易日的 20 日动量取前两只，每周首个交易日 09:31 等权调仓。保留费用、滑点和整手限制，给我单文件源码、严格检查结果和回测设置。

**用命令行复现**　需要 Git 和 Python 3.10+。从源码压缩包安装时，解压后进入仓库目录，直接执行两条 Python 命令。

```shell
git clone https://github.com/gaaiyun/joinquant-skill.git
cd joinquant-skill
python scripts/strategy_scaffold.py --type rotation --lookback 20 --hold-num 2 -o .tmp/rotation.py
python scripts/strategy_lint.py .tmp/rotation.py --strict
```

检查输出应包含 `PASSED`。生成的 `.tmp/rotation.py` 与[回测案例](examples/case-etf-rotation/)的代码一致。改成三只 ETF 选两只时，只需更换标的池。

```shell
python scripts/strategy_scaffold.py --type rotation --etf-pool 510300.XSHG,510500.XSHG,159915.XSHE --hold-num 2 -o .tmp/three.py
```

## 聚宽在线回测

在[我的策略](https://www.joinquant.com/algorithm/index/list)选择「新建策略 → 空白模版」，粘贴六只 ETF 版本的全部代码。选择 Python 3、每天、初始资金 100,000 元，起止日期为 **2018-01-01 至 2025-12-31**。点击「运行回测」，等待状态变为「回测完成」。[编译运行和运行回测的区别](https://www.joinquant.com/faq)

| 策略累计收益 | 沪深 300 累计收益 | 策略年化收益 | 最大回撤 | 夏普比率 | 年单边换手 |
|---:|---:|---:|---:|---:|---:|
| +151.96% | +14.86% | +12.63% | 22.62% | 0.468 | 14.76 倍 |

这组数字来自聚宽完整历史回测，适用于上述代码和参数。**最大回撤发生在 2018-01-24 至 2018-11-26**。策略每周最多调仓一次，仍产生了 826 笔成交。评估交易成本时要看成交金额，不能只看调仓频率。

- **日志输出**　第一期使用截至 2017-12-29 的日线。末日汇总显示 410 次调仓、826 笔成交。
- **交易详情**　2018-01-02 09:31 首次买入 300ETF 12,200 份、黄金 ETF 18,300 份。信号、委托和成交可分别核对。
- **复现口径**　使用动态复权，开启未来数据检查，基金双边佣金万三、每笔最低 5 元，滑点设为 `PriceRelatedSlippage(0.00246)`。详见[费用、成交明细与对账步骤](examples/case-etf-rotation/README.md)。

<details>
<summary>股票案例 · 中证 800 周动量，如何查出回测完成后的拒单</summary>

在每周首个交易日 09:31，从当时的中证 800 成分股中剔除停牌、ST 和开盘涨跌停股票，按上一交易日收盘时的 20 日动量选前 10 只。以中证 800 为基准。

```shell
python scripts/strategy_scaffold.py --type momentum --universe 000906.XSHG --lookback 20 --hold-num 10 -o .tmp/market.py
python scripts/strategy_lint.py .tmp/market.py --strict
```

将 `.tmp/market.py` 粘贴到聚宽，选择 **2025-01-01 至 2025-12-31**、Python 3、每天、100,000 元。佣金双边万三，每笔最低 5 元，卖出印花税万五，滑点参数为 0.00246。

| 策略累计收益 | 中证 800 累计收益 | 最大回撤 | 夏普比率 | 成交笔数 | 年单边换手 |
|---:|---:|---:|---:|---:|---:|
| +7.85% | +20.89% | 21.78% | 0.154 | 399 | 16.63 倍 |

初次运行也显示「回测完成」，但在「日志输出」中查到 27 笔科创板市价单因缺少保护价被拒。[股票动量模板](templates/04-momentum-stock.py)按现价上下 2% 设置买入上限和卖出下限，受当日涨跌停约束。相同设置下复测，保护价报错消失，成交从 376 笔增至 399 笔，全年仍落后基准 13.04 个百分点。核对策略时要同时看[委托条件](references/06-trading.md)、成交和持仓。

</details>

历史回测不代表未来表现。更换标的、区间或成本假设后，请重新回测。

## 功能

| 任务 | 入口 | 输出 |
|---|---|---|
| 查接口 | [API 搜索](scripts/api_search.py) · [14 类参考资料](references/) | 原文行号、匹配行与上下文，可按函数名、关键词或正则检索 |
| 生成策略 | [模板](templates/) · [生成脚本](scripts/strategy_scaffold.py) | 单股均线、多因子、ETF 轮动、股票动量或均值回归的 Python 骨架 |
| 审查代码 | [策略检查](scripts/strategy_lint.py) | 按行列列出规则编号、风险说明和修改建议，支持文本与 JSON |
| 研究因子 | [因子库](factors/) · [单因子分析](factor_lab/) | 9 个因子的定义和实现、IC 与 Rank IC、衰减、分组及多空收益 |
| 整理研报 | [研报导入](research_importer/) | 从 PDF 提取文本、构造提示词，根据结构化 JSON 生成候选策略和元数据 |
| 接入 MCP | [stdio 服务](jqskill_mcp/server.py) | 7 个只读工具，涵盖检索、因子查询、模板生成、静态检查和研报提示词 |

## 技术架构

| 层次 | 组件与职责 |
|---|---|
| 接入层 | 命令行接受文件或参数，MCP 用 Pydantic 校验请求并返回文本。`SKILL.md` 按任务指向相关资料和脚本。 |
| 生成与检查层 | CLI 和 MCP 共用 `render_strategy` 渲染模板，共用 `lint_source` 遍历 Python AST。检查过程不执行策略。 |
| 研究层 | `research_importer` 把主要因子映射到聚宽因子或已有手算实现。`factor_lab` 独立接收因子面板与前向收益面板，按日期和证券标签对齐。 |
| 资料与模板层 | [API 原文快照](api文档/api.txt)、[专题说明](references/)、[策略模板](templates/) 和 [因子注册表](factors/__init__.py) 分别维护。 |

```mermaid
flowchart LR
    CLI["Agent Skill · CLI · MCP"] --> Search["检索 API 原文"]
    CLI --> Render["渲染策略模板"]
    JSON["研报抽取 JSON"] --> Generate["映射因子并生成代码"]
    Render --> Lint["AST 静态检查"]
    Generate --> Lint
    Lint --> Review["人工核对信号与交易条件"]
    Review --> Platform["聚宽编辑器运行回测"]
    Platform --> Audit["核对信号、成交、回撤与换手"]
```

## 查接口与检查策略

```shell
python scripts/api_search.py "get_price(security, start_date" --context 0 -n 1
python scripts/strategy_scaffold.py --list
python scripts/strategy_scaffold.py --type basic --security 000001.XSHE
python scripts/strategy_scaffold.py --type multi-factor --universe 000906.XSHG --hold-num 10
python scripts/strategy_lint.py examples/case-etf-rotation/strategy.py --json
```

第一条命令定位到[快照第 903 行](api文档/api.txt#L903)。不传 `--output` 时源码写到标准输出。`--universe` 指定多因子或股票动量的成分股指数，`--lookback` 指定股票动量或 ETF 轮动的回看交易日数。

### 阅读检查结果

`--strict` 增加未识别函数的提示。`passed` 和退出码只根据错误判定，警告与提示仍需逐条复核。可用[故意写错的策略](examples/bad-strategy-for-lint-test.py) 查看报错格式。

| 编号 | 检查内容 | 核对依据 |
|---|---|---|
| `JQ000–002`、`JQ005` | 语法、已知错误或废弃 API、严格模式下未识别的函数 | [API 文档](https://www.joinquant.com/help/api/help) |
| `JQ003` | 固定日期、向未来偏移的日期运算、按报告期取财务数据、负向 `shift` | [行情](api文档/api.txt#L903-L906) · [财务数据](api文档/api.txt#L1175) |
| `JQ007` | 股票池与历史调仓日期可能不一致 | [指数成分股](api文档/api.txt#L1359-L1362) · [证券列表](api文档/api.txt#L1432) |
| `JQ004`、`JQ008–009` | 非交易时段下单，在下单路径中未识别到同一标的的停牌或涨跌停检查 | [当前行情字段](api文档/api.txt#L1094) · [交易接口](references/06-trading.md) |
| `JQ006`、`JQ010–012` | 模块级状态、动态复权、交易费用与滑点设置 | [策略设置](references/01-strategy-setup.md) |

## 研究与接入

### 用已有 JSON 生成候选策略

```shell
python -m pip install -r requirements-dev.txt
python -m research_importer codegen examples/case-research-replication/sample_extracted.json --hold-num 30 -o .tmp/research
```

输出 `strategy.py` 和 `_meta.yaml`。可对照[仓内生成样例](examples/case-research-replication/sample_strategy.py)复核因子、方向和权重。样例在建池时过滤停牌证券，下单前仍需核对持仓股和目标股的实时交易状态。

处理有权使用的 PDF 时，先安装 `pypdfium2`，再运行 `python -m research_importer pipeline report.pdf -o .tmp/report`。将生成的提示词交给所选模型，保存结果为 `.tmp/report/03_extracted.json` 后运行 `codegen`。导入器不调用模型。详见[分步示例](examples/case-research-replication/)与[授权边界](research_importer/disclaimer.md)。

### 本地因子研究

准备两个以交易日为行、证券代码为列的 DataFrame。`forward_returns` 由调用方按可成交时点和持有期构造。

```python
from factor_lab import compute_ic, grouping_backtest

rank_ic = compute_ic(factor_panel, forward_returns, method="spearman")
groups = grouping_backtest(factor_panel, forward_returns, n_groups=5)
```

面板按标签取交集，重复的日期或证券代码会报错。IC 跳过有效样本少于 10 的截面，分组要求每期至少有 `5 × n_groups` 个有效样本。聚宽取数与因子映射见[因子使用说明](factors/USAGE.md)。

### MCP 与编程助手

在仓库根目录运行以下命令，生成当前解释器与服务脚本的绝对路径配置。将输出合并到客户端的 `mcpServers`，服务由客户端启动。

```shell
python -m pip install "mcp>=1.12,<2"
python -m jqskill_mcp.server --config
```

调用 `jq_scaffold_strategy` 复现首页案例。读取返回值中的 `code`，再交给 `jq_lint_strategy` 检查。

```json
{"params":{"type":"rotation","lookback":20,"hold_num":2}}
```

[客户端安装和验证](INSTALL_CN.md) · [策略开发流程](WORKFLOW.md) · [示例目录](examples/)

### 开发验证

```shell
python -m pip install -r requirements-dev.txt
python -m ruff check .
python -m pytest -q tests/test_mcp_server.py::test_stdio_tool_contract tests/test_lint_dogfood.py::test_strict_mode_on_clean_template
```

上面第一项测试需安装 MCP SDK。它通过真实 stdio 会话调用 7 个工具，并比对 CLI、MCP 和案例源码。其他可选数据源见[安装指南](INSTALL_CN.md)。

## 已知边界

- **静态检查**只覆盖可识别的写法。跨函数过滤、动态日期、变量别名和实际成交需要人工核对。负向 `shift` 也可能用于构造研究标签，需检查该列是否进入交易信号。
- **回测时间**以策略时钟为准。指数成分股的默认日期在研究和回测环境中不同。`use_real_price` 控制动态复权，仍需核对财报披露时间、行情截止日和 `avoid_future_data` 设置。
- **研报转换**默认拒绝未实现的因子。`--allow-placeholders` 只生成含 `NaN/TODO` 的骨架。无法识别的股票池会回退到中证 800，季度调仓会生成月度调度，次要因子、风险约束和成本参数需逐项复核。
- **证据范围**　首页数字只覆盖六只 ETF 轮动与中证 800 周动量的指定参数。其他模板、因子 ID、研报转换结果需要分别验证。仓库工具不登录聚宽，不向券商提交订单。

<details>
<summary>Star History</summary>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/star-history-dark.svg">
  <img alt="gaaiyun/joinquant-skill GitHub Star History" src="assets/star-history-light.svg">
</picture>

</details>

[版本说明](CHANGELOG.md) · [MIT License](LICENSE)
