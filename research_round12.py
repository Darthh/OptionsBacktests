"""Optional offline check of the Round 12 signals against Qlib. See README for research dependencies."""
import numpy as np
import pandas as pd
from arcticdb import Arctic
from dtale.describe import load_describe
from dtale.views import calc_outlier_range
from qlib.config import C
from qlib.contrib.data.loader import Alpha158DL
from qlib.data.data import FeatureD, LocalExpressionProvider
from qlib.data.ops import register_all_ops
from rdagent.scenarios.qlib.developer.factor_runner import QlibFactorRunner

import engine as E
from strategies import STRATEGIES, _slot, morning_factor


def snapshot(d):
    bars = pd.DataFrame({name: d[name[0] + "5"] for name in ("open", "high", "low", "close")})

    class Bars:
        def feature(self, instrument, field, start, end, freq):
            return bars[field[1:]].iloc[start:end + 1]

    register_all_ops(C)
    FeatureD.register(Bars())
    provider = LocalExpressionProvider()
    fields, names = Alpha158DL.get_feature_config(
        {"kbar": {}, "rolling": {"windows": [6], "include": ["RSV", "IMXD", "CNTD", "SUMD", "STD"]}})
    expr = dict(zip(names, fields))
    expr["pressure"] = f"Mean({expr['KSFT2']}, 6)"
    frame = pd.DataFrame({name: provider.get_expression_instance(f).load("QQQ", 0, len(bars) - 1, "5min")
                          for name, f in expr.items()})
    frame.index = pd.DatetimeIndex(d["e5"].astype("datetime64[m]")).as_unit("ns")
    frame = pd.concat([frame.at_time(t) for t in ("10:30", "11:00")]).sort_index()
    db = Arctic("lmdb://" + (E.ROOT / "data" / "round12").resolve().as_posix())
    lib = db.get_library("signals", create_if_missing=True)
    version = lib.write("Alpha158", frame).version
    return lib.read("Alpha158", as_of=version).data


def main():
    d = E.load()
    frame = snapshot(d)
    for name in ("KMID2", "KLOW2", "RSV6", "IMXD6", "SUMD6", "pressure"):
        x = frame.loc["2019", name].dropna()
        print(name, load_describe(x)[0], "outlier limits", calc_outlier_range(x))

    active = {}
    for s in STRATEGIES:
        if s.fn is not morning_factor:
            continue
        at = s.spec.window_start
        k = _slot(at)
        j = d["J"][:, k - 6:k + 1]
        ok = (j >= 0).all(axis=1) & (d["n5"][j] == 5).all(axis=1)
        q = frame.reindex(d["days"] + pd.Timedelta(minutes=E._minute(at)))
        c = d["C"][:, k - 6:k + 1]
        h, l = d["h5"][j[:, 1:]], d["l5"][j[:, 1:]]
        steps = np.diff(c, axis=1)
        ok &= h.max(axis=1) > l.min(axis=1)
        if s.spec.sell:
            vol = pd.Series(d["vol"])
            ok &= (vol < vol.shift().rolling(60).median()).values
        # Independent reference rules using the upstream expressions at the two decision times.
        loc = q.RSV6 - 0.5
        gap = d["O"] - d["P"]
        ranges = h - l
        expected = {
            "sequence": np.sign(loc) * ((loc.abs() >= 0.325) & (q.IMXD6 * loc > 0)),
            "breadth": np.sign(q.SUMD6) * ((q.SUMD6.abs() >= 0.45) & (np.sign(q.SUMD6) * q.CNTD6 >= 0.3)),
            "wick": np.select([(loc < 0) & (q.KLOW2 > 0.4), (loc > 0) & (q.KUP2 > 0.4)], [1, -1]),
            "thrust": np.select([(c[:, -1] > c[:, :-1].max(axis=1)) & (q.KMID2 > 0.5),
                                 (c[:, -1] < c[:, :-1].min(axis=1)) & (q.KMID2 < -0.5)], [1, -1]),
            "pullback": np.sign(q.IMXD6) * ((q.IMXD6.abs() >= 0.5) & (q.IMXD6 * q.KMID2 < 0) & (q.IMXD6 * loc > 0)),
            "gap": np.sign(q.pressure) * ((q.pressure.abs() >= 0.2) & (q.pressure * gap < 0)
                                          & (q.pressure * (c[:, -1] - d["P"]) > 0)),
            "center": loc.abs() < 0.25,
            "churn": q.SUMD6.abs() < 0.45,
            "cooling": ranges[:, 3:].sum(axis=1) < 0.9 * ranges[:, :3].sum(axis=1),
            "alternation": (np.abs(np.diff(np.sign(steps), axis=1)) == 2).sum(axis=1) >= 3,
            "balance": q.pressure.abs() < 0.25,
            "cluster": q.STD6 * c[:, -1] < 0.75 * ranges.mean(axis=1),
        }[s.params["factor"]]
        signals = s.signals(d, s.spec)
        actual = signals["long"][:, k].astype(int) - signals["short"][:, k]
        np.testing.assert_array_equal(actual, np.where(ok, expected, 0), err_msg=s.key)
        active[s.key] = (signals["long"] | signals["short"])[:, k]
    entries = pd.DataFrame(active, index=d["days"])[d["tradable"]].loc["2019"].astype(float)
    # Compare entry days on one underlying. RD-Agent normally compares factors across stocks.
    n = entries.shape[1]
    ic = QlibFactorRunner.calculate_information_coefficient(None, pd.concat([entries, entries], axis=1), n, n)
    corr = ic.to_numpy(float).reshape(n, n)
    print(pd.DataFrame(corr, index=entries.columns, columns=entries.columns).round(2).to_string())
    assert np.abs(corr - np.eye(n)).max() < 0.99


if __name__ == "__main__":
    main()
