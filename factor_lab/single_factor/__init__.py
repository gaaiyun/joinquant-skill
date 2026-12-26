import pandas as pd


def _align_panels(
    factor: pd.DataFrame, returns: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """取日期和股票交集，避免重复标签使同一观测被多次计入。"""
    for panel in (factor, returns):
        if not panel.index.is_unique:
            raise ValueError("面板日期不能重复")
        if not panel.columns.is_unique:
            raise ValueError("面板股票代码不能重复")
    return factor.align(returns, join="inner")
