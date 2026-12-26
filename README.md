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
  <a href="https://github.com/gaaiyun/joinquant-skill/stargazers"><img alt="GitHub Stars" src="https://img.shields.io/github/stars/gaaiyun/joinquant-skill?style=flat&amp;logo=github"></a>
</p>

聚宽策略开发工具，提供 API 原文检索、策略模板、Python 静态检查和因子研究函数。可以从命令行直接使用，也可以通过 [SKILL.md](SKILL.md) 或 MCP 接入编程助手。

[功能](#功能) · [技术架构](#技术架构) · [3 分钟快速上手](#3-分钟快速上手) · [研究与接入](#研究与接入) · [已知边界](#已知边界)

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
    CLI["命令行 / MCP"] --> Search["检索 API 原文"]
    CLI --> Render["渲染策略模板"]
    JSON["研报抽取 JSON"] --> Generate["映射因子并生成代码"]
    Render --> Lint["AST 静态检查"]
    Generate --> Lint
    Lint --> Review["人工核对信号与交易条件"]
    Review --> Platform["聚宽编辑器编译与回测"]
```

## 3 分钟快速上手

使用 Python 3.10 或更高版本。下列三项工具只依赖标准库，无需聚宽账号。

```shell
git clone https://github.com/gaaiyun/joinquant-skill.git
cd joinquant-skill
python scripts/api_search.py "get_price(security, start_date" --context 0 -n 1
python scripts/strategy_scaffold.py --type rotation --hold-num 3 --output .tmp/rotation.py
python scripts/strategy_lint.py .tmp/rotation.py --strict
```

第一条 Python 命令返回 `get_price` 的签名和行号。打开 `.tmp/rotation.py`，可看到 `TOP_K = 3`。[ETF 轮动模板](templates/03-etf-rotation.py) 按动量排序，默认每周一 09:31 调仓。更换标的池时编辑 `ETF_POOL`。

```shell
python scripts/strategy_scaffold.py --list
python scripts/strategy_scaffold.py --type basic --security 000001.XSHE
python scripts/strategy_scaffold.py --type multi-factor --universe 000906.XSHG --hold-num 10
python scripts/strategy_lint.py examples/case-etf-rotation/strategy.py --json
```

不传 `--output` 时，策略源码写到标准输出。`--security` 用于单股模板，`--universe` 用于多因子和股票动量模板。`--hold-num` 可调整多因子、股票动量和 ETF 轮动模板的持仓数量。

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

```shell
python -m pip install -r requirements-dev.txt "mcp>=1.12,<2"
python -m jqskill_mcp.server
```

在客户端把工作目录设为仓库根目录，命令设为 `python`，参数为 `["-m", "jqskill_mcp.server"]`。服务通过标准输入输出通信。调用 `jq_scaffold_strategy` 的参数示例为 `{"params":{"type":"rotation","hold_num":3}}`。

使用 Skill 时保留完整仓库目录。下面的请求会用到 ETF 模板和策略检查。

> 按 20 日动量对 510300.XSHG、510500.XSHG、159915.XSHE 排序，每周一 09:31 调仓，最多持有两只。核对取数截止日和停牌、涨跌停处理，再运行严格检查。

[安装指南](INSTALL_CN.md) · [策略开发流程](WORKFLOW.md) · [示例目录](examples/)

### 运行测试

```shell
python -m pip install -r requirements-dev.txt
python -m ruff check .
python -m pytest tests -q -rs
```

默认测试无需外部行情或账号。安装 MCP SDK 后，测试会实际启动 stdio 服务。AkShare 和已授权的 `jqdatasdk` 各有一项[可选在线测试](tests/test_optional_live_integrations.py)，启用方法见[安装指南](INSTALL_CN.md)。

## 已知边界

- **静态检查**只覆盖可识别的写法。跨函数过滤、动态日期、变量别名和实际成交需要人工核对。负向 `shift` 也可能用于构造研究标签，需检查该列是否进入交易信号。
- **回测时间**以策略时钟为准。指数成分股的默认日期在研究和回测环境中不同。`use_real_price` 控制动态复权，仍需核对财报披露时间、行情截止日和 `avoid_future_data` 设置。
- **研报转换**默认拒绝未实现的因子。`--allow-placeholders` 只生成含 `NaN/TODO` 的骨架。无法识别的股票池会回退到中证 800，季度调仓会生成月度调度，次要因子、风险约束和成本参数需逐项复核。
- **平台验证**需要在聚宽编辑器编译和回测。离线测试不验证在线因子 ID、撮合结果、收益或实盘表现。

<details>
<summary>Star History</summary>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/star-history-dark.svg">
  <img alt="gaaiyun/joinquant-skill GitHub Star History" src="assets/star-history-light.svg">
</picture>

</details>

[MIT License](LICENSE)
