# 安装与验证

选择一个入口。使用命令行或 Agent Skill 生成策略只需 Git 和 Python 3.10+。MCP 另外安装 Python SDK。完整回测在[聚宽策略编辑器](https://www.joinquant.com/algorithm/index/list)运行，需要已登录的聚宽账户。

## 作为项目技能安装

从准备写策略的项目根目录执行，按客户端任选一条。Git 会创建所需的子目录。也可以从 [GitHub Releases](https://github.com/gaaiyun/joinquant-skill/releases) 下载 `joinquant-skill-2.4.0.zip`，将解压出的整个 `joinquant-skill` 文件夹放入下方对应的 `skills` 目录。若已安装，请先核对现有版本，避免重复安装同名技能。

**Codex**

```shell
git clone https://github.com/gaaiyun/joinquant-skill.git .agents/skills/joinquant-skill
```

**Claude Code**

```shell
git clone https://github.com/gaaiyun/joinquant-skill.git .claude/skills/joinquant-skill
```

**Cursor**　使用支持项目技能的版本，目标目录为 `.cursor/skills/joinquant-skill`。

```shell
git clone https://github.com/gaaiyun/joinquant-skill.git .cursor/skills/joinquant-skill
```

确保 `SKILL.md`、`templates/`、`references/` 和 `scripts/` 位于同一层。例如 Codex 项目中应能直接找到 `.agents/skills/joinquant-skill/SKILL.md`。在客户端打开项目根目录，新建会话。Codex 可输入 `$joinquant-skill` 选择项目技能，Claude Code 可用 `/joinquant-skill`。

先用一次只读查询确认加载成功。

> 用 joinquant-skill 检索 get_call_auction 的原始签名、日期参数限制、数据对应时刻和当日最晚返回时刻。给出原文行号。

应定位到[第 1564–1570 行](api文档/api.txt#L1564-L1570)。09:25 是集合竞价快照时刻，当日最晚 09:28 返回。两个日期参数实际都要传。接下来可发送策略需求。

> 用 joinquant-skill 生成六 ETF 周轮动，按 20 日动量选前两只，每周首个交易日 09:31 调仓。给出单文件代码并执行严格检查。

预期看到 `TOP_K = 2`、`LOOKBACK = 20` 和实际检查结果。对照[完整案例](examples/case-etf-rotation/README.md)核对。技能未出现时，检查当前打开的项目根目录与 [Codex](https://developers.openai.com/codex/skills)、[Claude Code](https://code.claude.com/docs/en/skills) 或 [Cursor](https://cursor.com/docs/context/skills) 的发现规则。

<details>
<summary>Windows 已有独立克隆时，可链接到个人技能目录</summary>

在已有仓库根目录运行，按需修改技能目录。只创建选定的链接。目标已存在时先查看其内容。

```powershell
$repo = (Get-Location).Path
$skills = Join-Path $HOME '.agents/skills'
New-Item -ItemType Directory -Force -Path $skills | Out-Null
New-Item -ItemType Junction -Path (Join-Path $skills 'joinquant-skill') -Target $repo
```

这是当前用户的 Codex 技能目录。可用 `Get-Item` 检查 `LinkType` 和 `Target`。链接与原仓库共享文件。

</details>

## 命令行

下列命令在单独克隆后执行。已作为技能安装时，直接进入上面对应的 `joinquant-skill` 目录。

```shell
git clone https://github.com/gaaiyun/joinquant-skill.git
cd joinquant-skill
python scripts/strategy_scaffold.py --list
python scripts/api_search.py "get_price(security, start_date" --context 0 -n 1
python scripts/strategy_scaffold.py --type rotation --lookback 20 --hold-num 2 -o .tmp/rotation.py
python scripts/strategy_lint.py .tmp/rotation.py --strict
```

应列出五个模板，在快照第 903 行找到 `get_price` 的签名，并看到 `PASSED`。Windows 用户可在 PowerShell 中运行 `Get-Content .tmp/rotation.py -Raw -Encoding utf8 | Set-Clipboard`，然后将源码粘贴到聚宽新建的空白策略。

## MCP

在仓库根目录，用运行服务的 Python 安装 SDK。建议使用单独的虚拟环境。

```shell
python -m pip install "mcp>=1.12,<2"
python -m jqskill_mcp.server --config
```

第二条命令仅打印 JSON。将其中 `mcpServers` 下的 `joinquant-skill` 合并到支持该格式的客户端配置。保留已有服务。对于分字段配置的客户端，选择 stdio，把 `command` 和 `args` 分别填入对应字段。生成配置使用绝对路径，移动仓库或更换解释器后需重新生成。配置文件含本地路径，请勿公开。

用 `python -m jqskill_mcp.server` 手动启动时，进程会等待标准输入。正常接入时由客户端启动，无需预先运行。

| 验证步骤 | 工具与请求体 | 预期 |
|---|---|---|
| 查看可用工具 | 客户端刷新工具列表 | 7 个 `jq_` 工具 |
| 查询文档 | `jq_search_api` · `{"params":{"query":"get_price(security, start_date","context":0,"limit":1}}` | `hits[0].line_number` 为 903 |
| 生成策略 | `jq_scaffold_strategy` · `{"params":{"type":"rotation","lookback":20,"hold_num":2}}` | `returncode` 为 0，`code` 是 Python 源码 |
| 审查源码 | `jq_lint_strategy` · 把返回的源码作为 `params.code`，`params.strict` 设为 `true` | `passed` 为真，`issues` 为空 |

其余工具是 `jq_list_factors`、`jq_get_factor`、`jq_resolve_factor_id`、`jq_build_research_extract_prompt`。服务读取本地资料，不需要聚宽账号。

## 可选研究和测试

```shell
python -m pip install -r requirements-dev.txt
python -m ruff check .
python -m pytest -q -rs tests/test_mcp_server.py::test_stdio_tool_contract
```

运行这项测试前需要安装 MCP SDK。完整套件命令为 `python -m pytest tests -q -rs`，其中包含历史构造样本测试。以下数据源均可选。

- **本地日线**　安装 `pyarrow`，将 `JQSKILL_DAILY_PARQUET` 设为有权使用的日线文件路径。参见[读取条件](tests/test_factor_lab.py)，列为 `trade_date`（日期）、`code`、`volume`、`close`、`paused`，覆盖 2024-01-02 至 2024-01-16。运行 `python -m pytest tests/test_factor_lab.py -k test_daily_ -q -rs`。需要包含足够多的连续交易标的及自然持平截面。缺少路径会跳过对应测试。
- **外部数据接口**　安装对应依赖，分别设置 `JQSKILL_ENABLE_AKSHARE_LIVE=1` 或 `JQSKILL_ENABLE_JQDATA_LIVE=1` 后运行 `python -m pytest tests/test_optional_live_integrations.py -q -rs`。JQData 需已有授权。接口测试与聚宽网站完整回测分开进行。

[返回首页](README.md) · [策略工作流](WORKFLOW.md) · [API 专题](references/) · [聚宽 API](https://www.joinquant.com/help/api/help?name=api)
