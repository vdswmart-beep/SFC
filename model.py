"""The model in one call: data -> scores -> LONG/SHORT book -> backtest -> summary.

Only this file reads config.py; src/ gets every parameter as an argument.
"""
import pandas as pd

import config
from src.backtest import past_beta, run_backtest
from src.data import monthly_returns
from src.metrics import summary
from src.portfolio import build_weights
from src.risk import risk_snapshot
from src.scores import factor_tree
from src.signals import raw_signals


def evaluation_window(table: pd.DataFrame, show_holdout: bool,
                      holdout_start: str) -> pd.DataFrame:
    """Keep the months from the first invested one, stopping before the hold-out if hidden."""
    invested = table.index[table["net_weight"].abs() + table["turnover"] > 0]
    window = table.loc[invested[0]:] if len(invested) else table.iloc[0:0]
    if not show_holdout:
        window = window.loc[:pd.Timestamp(holdout_start) - pd.offsets.MonthEnd(1)]
    return window


def run_model(data: dict) -> dict:
    """Run the buy process and its backtest with the settings of config.py."""
    returns = monthly_returns(data["tr"])
    raw = raw_signals(data, returns, config.FUND_LAG, config.MIN_SECTOR_SIZE, config.WINSOR,
                      config.MOM_LOOKBACK, config.VOL_WINDOW, config.VOL_MIN)
    scores = factor_tree(raw, config.FACTORS, data["member"], data["sector"],
                         config.MIN_SECTOR_SIZE, config.Z_CAP)
    weights = build_weights(scores["score"], [scores[name] for name in config.FACTORS],
                            data["sector"], config.N_LONG, config.N_SHORT,
                            config.MAX_SECTOR_SHARE, config.EXCL_THRESHOLD,
                            config.MIN_STOCKS_DATE, config.BUFFER_MULT)
    bench = data["bench"]["bench"]
    table = run_backtest(weights, returns, bench / bench.shift(1) - 1,
                         config.TC_BPS, config.BORROW_BPS_YR, config.BETA_WINDOW,
                         config.BETA_MIN)
    window = evaluation_window(table, config.SHOW_HOLDOUT, config.HOLDOUT_START)
    rf = data["bench"]["rf"].shift(1).reindex(window.index).fillna(0.0) / 100 / 12
    beta = past_beta(table["before_hedge"], table["index"], config.BETA_WINDOW, config.BETA_MIN)
    risk = risk_snapshot(weights.iloc[-1], data["sector"], window["pocket"],
                         float(beta.iloc[-1]), config.VAR_LEVEL)
    return {"scores": scores, "weights": weights, "table": table, "window": window,
            "summary": summary(window, rf) if len(window) > 1 else {}, "risk": risk}
