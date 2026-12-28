"""MCP 输入模型、工具实现及可选的 stdio 客户端契约测试。"""
from __future__ import annotations

import asyncio
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

from jqskill_mcp.server import (
    LintStrategyInput,
    ListFactorsInput,
    ScaffoldStrategyInput,
    SearchApiInput,
    extract_factors_from_research_impl,
    get_factor_impl,
    lint_strategy_impl,
    list_factors_impl,
    resolve_factor_id_impl,
    scaffold_strategy_impl,
    search_api_impl,
)


def test_list_factors_no_filter():
    out = list_factors_impl()
    # v2.2: list_factors_impl 返回带分页元数据的 dict（total / count / items）
    assert isinstance(out, dict)
    assert out["total"] >= 9
    assert len(out["items"]) >= 9
    assert all("name" in item for item in out["items"])


def test_list_factors_filter_by_category():
    out = list_factors_impl(category="value")
    assert out["total"] >= 1
    assert all(item["category"] == "value" for item in out["items"])


def test_list_factors_filter_by_keyword():
    out = list_factors_impl(keyword="PE")
    assert out["total"] >= 1


def test_list_factors_pagination():
    page1 = list_factors_impl(limit=3, offset=0)
    assert len(page1["items"]) == 3
    assert page1["has_more"] is True
    assert page1["next_offset"] == 3
    page2 = list_factors_impl(limit=3, offset=3)
    # 两页不重复
    names1 = {x["name"] for x in page1["items"]}
    names2 = {x["name"] for x in page2["items"]}
    assert names1.isdisjoint(names2)


def test_get_factor_returns_meta_and_source():
    out = get_factor_impl("pe_ttm_inverse")
    assert out["meta"]["name"] == "pe_ttm_inverse"
    assert out["meta"]["category"] == "value"
    assert "def compute_jq" in out["compute_jq_source"]


def test_get_factor_unknown_raises():
    with pytest.raises(KeyError):
        get_factor_impl("nope_factor")


def test_lint_strategy_passes_on_clean_code():
    code = '''
from jqdata import *

def initialize(context):
    set_benchmark("000300.XSHG")
    set_option("use_real_price", True)
    set_order_cost(OrderCost(close_tax=0.001, open_commission=0.0003,
                             close_commission=0.0003, min_commission=5), type="stock")
    set_slippage(FixedSlippage(0.002), type="stock")

def handle_data(context, data):
    pass
'''
    out = lint_strategy_impl(code)
    assert out["passed"], out


def test_lint_strategy_catches_hallucination():
    code = '''
def initialize(context):
    set_initial_cash(100000)   # 不存在的 API

def handle_data(context, data):
    place_order("000001.XSHE", 100)   # 不存在的 API
'''
    out = lint_strategy_impl(code)
    codes = {i["code"] for i in out["issues"]}
    assert "JQ001" in codes


def test_search_api_returns_results_for_existing_func():
    hits = search_api_impl("get_price", context=2)
    assert len(hits) >= 1
    assert "match" in hits[0]


def test_search_api_no_results_for_nonsense():
    hits = search_api_impl("xyzzyplugh_no_match", context=2)
    assert hits == []


def test_extract_factors_returns_prompts():
    out = extract_factors_from_research_impl("一些研报文字", source_hint="测试")
    assert "system_prompt" in out
    assert "user_prompt" in out
    assert "测试" in out["user_prompt"]


def test_scaffold_strategy_runs():
    out = scaffold_strategy_impl("basic", security="000300.XSHG", hold_num=1)
    assert out["returncode"] == 0
    assert "def initialize" in out["code"]
    assert "g.security = '000300.XSHG'" in out["code"]


def test_scaffold_invalid_flag_does_not_return_default_strategy():
    out = scaffold_strategy_impl("rotation", security="510300.XSHG")
    assert out["returncode"] != 0 and not out["code"]
    assert "--security" in out["stderr"]


@pytest.mark.parametrize("model,params", [
    (ListFactorsInput, {"offset": -1}),
    (ListFactorsInput, {"limit": 201}),
    (SearchApiInput, {"query": "  "}),
    (SearchApiInput, {"query": "get_price", "context": 21}),
    (ScaffoldStrategyInput, {"type": "rotation", "hold_num": 0}),
    (LintStrategyInput, {"code": "\ufeff \n"}),
    (LintStrategyInput, {"code": "get_current_data()", "output": "strategy.py"}),
])
def test_tool_schema_rejects_invalid_arguments(model, params):
    with pytest.raises(ValidationError):
        model.model_validate(params)


def test_native_mapping_distinguishes_unknown_from_manual():
    assert resolve_factor_id_impl("pe_ttm_inverse")["factor_id"] == "EP"
    assert resolve_factor_id_impl("ret_5d")["has_native"] is False
    with pytest.raises(KeyError):
        resolve_factor_id_impl("nope_factor")


def test_empty_tail_page_has_no_next_offset():
    total = list_factors_impl()["total"]
    result = list_factors_impl(offset=total)
    assert result["items"] == []
    assert not result["has_more"]
    assert result["next_offset"] is None


def test_factor_registry_can_be_read_without_site_packages():
    """读取因子元数据不需要启动数值计算库。"""
    subprocess.run(
        [sys.executable, "-B", "-S", "-c",
         "import factors; assert factors.get('vol_60d') and factors.get('ret_5d')"],
        cwd=Path(__file__).resolve().parents[1], check=True, timeout=15,
    )


def test_stdio_tool_contract():
    """由官方 SDK 启动真实子进程，查询仓内 API 原文并将生成的策略交给 lint。"""
    pytest.importorskip("mcp")
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    async def run():
        server = StdioServerParameters(
            command=sys.executable, args=["-B", "-m", "jqskill_mcp.server"],
            cwd=str(Path(__file__).resolve().parents[1]),
            env={k: os.environ[k] for k in ("TEMP", "TMP", "TMPDIR") if k in os.environ},
        )
        async with stdio_client(server) as streams, ClientSession(*streams) as client:
            await client.initialize()
            tools = (await client.list_tools()).tools
            assert {t.name for t in tools} == {
                "jq_list_factors", "jq_get_factor", "jq_resolve_factor_id", "jq_lint_strategy",
                "jq_scaffold_strategy", "jq_search_api", "jq_build_research_extract_prompt",
            }
            for tool in tools:
                assert tool.annotations.readOnlyHint
                assert not tool.annotations.destructiveHint
                assert "params" in tool.inputSchema["required"]

            async def invoke(tool_name, **params):
                response = await client.call_tool(tool_name, {"params": params})
                assert not response.isError, response.content
                assert not response.content[0].text.startswith("Error:"), response.content[0].text
                return json.loads(response.content[0].text)

            signature = "get_index_stocks(index_symbol, date=None)"
            search = await invoke("jq_search_api", query=signature, limit=1, context=0)
            hit, = search["hits"]
            assert signature in hit["match"]
            assert hit["context"] == [hit["match"]]
            doc = Path(server.cwd) / "api文档" / "api.txt"
            assert doc.read_text(encoding="utf-8").splitlines()[hit["line_number"] - 1] == hit["match"]
            strategy = await invoke("jq_scaffold_strategy", type="rotation", hold_num=2, lookback=20)
            assert strategy["returncode"] == 0
            case = Path(server.cwd) / "examples/case-etf-rotation/strategy.py"
            assert strategy["code"] == case.read_text(encoding="utf-8")
            cli = subprocess.check_output(
                [sys.executable, "-X", "utf8", "scripts/strategy_scaffold.py",
                 "--type", "rotation", "--hold-num", "2", "--lookback", "20"],
                cwd=server.cwd, encoding="utf-8", timeout=15,
            )
            assert strategy["code"] == cli
            report = await invoke("jq_lint_strategy", code="\ufeff" + strategy["code"], strict=True)
            assert report["passed"] and report["file"] == "<string>"
            assert not report["issues"]
            assert {"order", "order_target", "get_trades"} <= set(report["api_calls"])
            pool = ["510300.XSHG", "510500.XSHG", "159915.XSHE"]
            custom = await invoke("jq_scaffold_strategy", type="rotation", etf_pool=pool, hold_num=2)
            assert f"ETF_POOL = {tuple(pool)!r}" in custom["code"]
            stocks = await invoke("jq_scaffold_strategy", type="multi-factor", universe="000906.XSHG")
            assert "INDEX = '000906.XSHG'" in stocks["code"]

            listing = await invoke("jq_list_factors", keyword="pe_ttm_inverse")
            factor = await invoke("jq_get_factor", name=listing["items"][0]["name"])
            mapping = await invoke("jq_resolve_factor_id", name=factor["meta"]["name"])
            assert mapping["factor_id"] == "EP"
            sample = Path(server.cwd) / "examples/case-research-replication/sample_extracted.json"
            source = json.loads(sample.read_text(encoding="utf-8"))
            prompt = await invoke("jq_build_research_extract_prompt",
                                  text="\n".join(source["paper_excerpts"]), source_hint=source["source"])
            assert source["source"] in prompt["user_prompt"]

    asyncio.run(asyncio.wait_for(run(), timeout=60))
