<p align="center">
  <img src="assets/joinquant-skill-logo.svg" width="72" alt="">
</p>

<h1 align="center">JoinQuant Skill</h1>

<p align="center"><strong>用中文描述交易规则，让 AI 生成聚宽回测策略。</strong></p>

<p align="center">
  <a href="#快速安装">快速安装</a> ·
  <a href="#试跑-etf-周轮动">试跑 ETF 周轮动</a> ·
  <a href="https://github.com/gaaiyun/joinquant-skill/releases/latest">下载最新版</a>
</p>

<table>
  <tr><th width="180" align="left">功能</th><th width="650" align="left">你可以用它做什么</th></tr>
  <tr><td><strong>策略生成</strong></td><td>生成均线、多因子、ETF 轮动、股票动量或均值回归策略</td></tr>
  <tr><td><strong>API 查询</strong></td><td>核对 <code>get_price</code> 等函数的参数和返回值，定位聚宽文档原文</td></tr>
  <tr><td><strong>代码纠错</strong></td><td>找出可疑的 API 调用、未来数据引用和遗漏的停牌或涨跌停判断</td></tr>
  <tr><td><strong>因子研究</strong></td><td>用本地数据检验因子，把研报中的选股逻辑转成策略草稿</td></tr>
  <tr><td><strong>MCP 接入</strong></td><td>通过 7 个只读工具，让编程助手查文档、生成策略和检查代码</td></tr>
</table>

我用 Claude 和 Cursor 写策略时，常得翻文档确认 AI 写的函数到底存不存在。后来干脆让它先查再写。

## 快速安装

需要 Git 和 Python 3.10+。在项目根目录运行对应客户端的命令，然后新建会话。

<details open>
<summary><strong>Codex</strong></summary>

```shell
git clone https://github.com/gaaiyun/joinquant-skill.git .agents/skills/joinquant-skill
```

</details>

<details>
<summary><strong>Claude Code</strong></summary>

```shell
git clone https://github.com/gaaiyun/joinquant-skill.git .claude/skills/joinquant-skill
```

</details>

<details>
<summary><strong>Cursor</strong></summary>

```shell
git clone https://github.com/gaaiyun/joinquant-skill.git .cursor/skills/joinquant-skill
```

</details>

[安装与验证](INSTALL_CN.md) · [命令行用法](INSTALL_CN.md#命令行) · [MCP 配置](INSTALL_CN.md#mcp)

## 试跑 ETF 周轮动

**发给 AI**

> 用 joinquant-skill 写 ETF 周轮动。按截至上一交易日的 20 日涨幅，从默认的 6 只 ETF 中选前 2 只，每周首个交易日 09:31 等权调仓。生成单个 Python 文件并做严格检查。

**示例输出 → [完整策略 `strategy.py`](examples/case-etf-rotation/strategy.py)**

1. 在[聚宽策略编辑器](https://www.joinquant.com/algorithm/index/list)新建空白 Python 3 策略，粘贴检查通过的代码或上面的示例。
2. 设置回测区间和初始资金，频率选「每天」，点击「运行回测」。

## 进阶文档

- **写策略**　[策略模板与参数](SKILL.md#策略生成) · [API 专题索引](SKILL.md#api-资料索引) · [回测结果核对](WORKFLOW.md#核对结果)
- **做研究**　[因子检验](WORKFLOW.md#因子研究工作流) · [研报复现](WORKFLOW.md#研报复现工作流)

## Star History

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/star-history-dark.svg">
  <img alt="gaaiyun/joinquant-skill GitHub Star History" src="assets/star-history-light.svg">
</picture>

[反馈问题](https://github.com/gaaiyun/joinquant-skill/issues) · [参与贡献](https://github.com/gaaiyun/joinquant-skill/pulls) · [MIT License](LICENSE)
