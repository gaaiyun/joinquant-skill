#!/usr/bin/env python3
"""
strategy_scaffold.py — 根据策略类型生成聚宽策略骨架

用法:
    python scripts/strategy_scaffold.py --type rotation --output my_strategy.py
    python scripts/strategy_scaffold.py --type momentum --universe 000300.XSHG --output mom.py
    python scripts/strategy_scaffold.py --list

支持的 type:
    basic         单股票均线（最简单）
    multi-factor  多因子选股 + 月度调仓
    rotation      ETF 动量轮动
    momentum      股票横截面动量
    mean-reversion 布林带 + RSI 均值回归
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
TEMPLATE_DIR = SCRIPT_DIR.parent / 'templates'

TEMPLATE_MAP = {
    'basic': '01-basic-single-stock.py',
    'multi-factor': '02-multi-factor.py',
    'multi_factor': '02-multi-factor.py',
    'rotation': '03-etf-rotation.py',
    'etf': '03-etf-rotation.py',
    'momentum': '04-momentum-stock.py',
    'mean-reversion': '05-mean-reversion.py',
    'mean_reversion': '05-mean-reversion.py',
    'reversion': '05-mean-reversion.py',
}

DESCRIPTIONS = {
    '01-basic-single-stock.py': '单股票 5/20 日均线策略（入门）',
    '02-multi-factor.py': '多因子选股（PE/市值/动量），月度调仓',
    '03-etf-rotation.py': '6 ETF 动量轮动，周度调仓',
    '04-momentum-stock.py': '股票横截面动量，周度调仓',
    '05-mean-reversion.py': '布林带 + RSI 均值回归',
}


def list_templates() -> None:
    print('Available templates:')
    print('-' * 60)
    for name in sorted(set(TEMPLATE_MAP.values())):
        path = TEMPLATE_DIR / name
        size_kb = path.stat().st_size / 1024 if path.exists() else 0
        desc = DESCRIPTIONS.get(name, '')
        print(f'  {name:<30} {size_kb:.1f} KB  {desc}')
    print()
    print('Type aliases:')
    for alias, target in sorted(TEMPLATE_MAP.items()):
        if alias != target:
            print(f'  --type {alias:<18} → {target}')


def render_strategy(kind: str, security: str | None = None, universe: str | None = None,
                    hold_num: int | None = None, *, etf_pool: list[str] | None = None,
                    lookback: int | None = None) -> str:
    """CLI 与 MCP 共用模板渲染，仅读取仓库内的模板。"""
    if kind not in TEMPLATE_MAP:
        raise ValueError(f'Unknown type: {kind}')
    content = (TEMPLATE_DIR / TEMPLATE_MAP[kind]).read_text(encoding='utf-8')
    if hold_num is not None and hold_num < 1:
        raise ValueError('--hold-num must be positive')
    if kind == 'basic' and hold_num == 1:
        hold_num = None  # 单标的模板固定持有至多一只
    if lookback is not None and lookback < 1:
        raise ValueError('--lookback must be positive')
    if etf_pool is not None:
        pool = tuple(dict.fromkeys(s.strip().upper() for s in etf_pool if s.strip()))
        if not pool:
            raise ValueError('--etf-pool requires at least one ETF code')
    else:
        pool = None

    # 只替换模板赋值，保留行尾注释。参数不适用时不能静默生成默认策略。
    for flag, value, pattern in (
        ('--security', security, r"^([ \t]*g\.security = )'[^']+'"),
        ('--universe', universe, r"^((?:INDEX|UNIVERSE) = )'[^']+'"),
        ('--hold-num', hold_num, r"^((?:HOLD_NUM|TOP_K) = )\d+"),
        ('--lookback', lookback, r"^(LOOKBACK = )\d+"),
        ('--etf-pool', pool, r"^(ETF_POOL = )\([^)]*\)"),
    ):
        if value is None:
            continue
        content, changed = re.subn(pattern, lambda m: m[1] + repr(value), content,
                                   count=1, flags=re.MULTILINE)
        if not changed:
            raise ValueError(f'{flag} does not apply to {kind}')
    return content


def main() -> int:
    parser = argparse.ArgumentParser(
        description='Generate JoinQuant strategy scaffold from template',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='Run with --list to see all templates.',
    )
    parser.add_argument('--type', help='Strategy type (basic / multi-factor / rotation / momentum / mean-reversion)')
    parser.add_argument('--output', '-o', help='Output file path (default: stdout)')
    parser.add_argument('--security', help='Override security (basic)')
    parser.add_argument('--universe', help='Override universe index (multi-factor / momentum)')
    parser.add_argument('--hold-num', type=int, help='Override hold count (multi-factor / momentum / rotation)')
    parser.add_argument('--etf-pool', help='Comma-separated JoinQuant ETF codes (rotation)')
    parser.add_argument('--lookback', type=int, help='Momentum window in trading days (rotation / momentum)')
    parser.add_argument('--list', action='store_true', help='List available templates')

    args = parser.parse_args()

    if args.list:
        list_templates()
        return 0

    if not args.type:
        parser.error('--type is required (or use --list to see options)')
        return 2

    try:
        pool = re.split(r'[,，\s]+', args.etf_pool) if args.etf_pool is not None else None
        content = render_strategy(args.type, args.security, args.universe, args.hold_num,
                                  etf_pool=pool, lookback=args.lookback)
    except ValueError as exc:
        parser.error(str(exc))
    except OSError as exc:
        print(f'[error] Cannot read template: {exc}', file=sys.stderr)
        return 1

    if args.output:
        out = Path(args.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(content, encoding='utf-8')
        print(f'[ok] Strategy generated: {out}')
        print()
        print('Next steps:')
        print(f'  1. Edit {out.name} to customize parameters')
        print(f'  2. Run lint: python scripts/strategy_lint.py "{out}" --strict')
        print('  3. Paste into the JoinQuant Python 3 editor and run a full backtest')
    else:
        sys.stdout.write(content)

    return 0


if __name__ == '__main__':
    if sys.platform == 'win32' and not sys.stdout.isatty() and not os.getenv('PYTHONIOENCODING'):
        sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(main())
