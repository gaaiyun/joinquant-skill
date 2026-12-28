# 版本说明

## 2.4.1

- 重构 [README](README.md) 信息架构，聚焦聚宽 API 原文检索、单文件策略生成、AST 静态检查、MCP 工具接入与本地因子/研报工作流。
- 更新 [ETF 周轮动示例说明](examples/case-etf-rotation/README.md) 与配套工作流文档，保留完整可运行源码、参数配置、静态检查命令与平台功能验证步骤。
- 修正文档锚点与发布包版本指引，保持 CLI、Agent Skill 与 MCP 全部接口向后兼容。

## 2.4.0

### 策略与静态检查

- [ETF 周轮动模板](templates/03-etf-rotation.py) 与 [示例策略](examples/case-etf-rotation/strategy.py) 使用完整回看窗口计算动量，调仓先减后增，按 100 份整手调整并预留费用和滑点现金余量。
- [股票动量模板](templates/04-momentum-stock.py) 按历史成分股和前一交易日收盘价排名，补充科创板最小申报股数（200 股）与市价单双向保护价设置。
- [多因子选股模板](templates/02-multi-factor.py) 按历史时点读取正市盈率与总市值，结合 21 个收盘价计算 20 日动量并在截面内按百分位合成打分。
- [静态检查器](scripts/strategy_lint.py) 区分日期偏移方向，识别链式负向 `shift`，按标的和买卖方向检查停牌与涨跌停过滤。

### 接入与研究

- [安装指南](INSTALL_CN.md) 补充项目级技能的压缩包安装方式与 `get_call_auction` 接口核对示例，说明参数必填限制与数据可见时刻。
- CLI 与 MCP 共用模板渲染与静态检查逻辑，支持通过参数指定 ETF 池、动量窗口、成分股指数和持仓数量。
- `python -m jqskill_mcp.server --config` 输出带绝对路径的 stdio 启动配置，现有模块入口、工具名和 `params` 结构保持不变。
- `factor_lab` 按日期与证券标签对齐面板，识别重复标签和无效截面；`research_importer` 补充主要因子映射与持仓数校验。

升级技能时请同步替换整个 `joinquant-skill` 目录，单独更新 `SKILL.md` 不会同步脚本与模板。详见 [安装指南](INSTALL_CN.md)。
