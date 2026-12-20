"""Freeze the data a round ran on with Man Group's ArcticDB (github.com/man-group/ArcticDB): the QQQ minute bars, the
daily VXN file and the OPRA quote grid go into a local, versioned ArcticDB library (data/arctic, not committed), and a
named snapshot pins the versions this round used. results/snapshot.json records them, so a later test can read the
same rows back:  Arctic(uri).get_library("qqq").read("qqq_m1", as_of="round13").data
A file whose contents have not changed is not written again (same SHA-256), so a snapshot costs nothing then.

pip install arcticdb   (optional: nothing else in the repo needs it)
python snapshot.py round13
"""
from __future__ import annotations

import hashlib
import json
import sys

import pandas as pd

import engine as E
import realcheck

# LMDB reserves its whole map on disk on Windows: 1 GB holds about eight versions of the ~110 MB of data
URI = f"lmdb://{(E.ROOT / 'data' / 'arctic').as_posix()}?map_size=1GB"
OUT = E.ROOT / "results" / "snapshot.json"


def frames() -> dict[str, pd.DataFrame]:
    return {"qqq_m1": pd.read_pickle(E.M1_FILE),  # pickle is safe here: written locally by OptionsBacktests' fetch_data.py
            "daily": pd.read_csv(E.DAILY_FILE, index_col=0, parse_dates=True),
            "opra_grid": pd.read_csv(realcheck.GRID)}


def sha(df: pd.DataFrame) -> str:
    return hashlib.sha256(pd.util.hash_pandas_object(df, index=True).values.tobytes()).hexdigest()


def main(name: str) -> None:
    from arcticdb import Arctic
    lib = Arctic(URI).get_library("qqq", create_if_missing=True)
    rows = {}
    for sym, df in frames().items():
        h = sha(df)
        old = lib.read_metadata(sym).metadata if lib.has_symbol(sym) else None
        if (old or {}).get("sha256") != h:
            lib.write(sym, df, metadata={"sha256": h, "source": str(E.DATA)})
        v = lib.read_metadata(sym)
        back = lib.read(sym, as_of=v.version).data
        assert sha(back) == h, f"{sym}: ArcticDB returned different rows"
        rows[sym] = dict(version=v.version, rows=len(df), first=str(df.index[0]) if sym != "opra_grid" else
                         str(df["date"].min()), last=str(df.index[-1]) if sym != "opra_grid" else str(df["date"].max()),
                         sha256=h)
        print(sym, rows[sym], flush=True)
    if name in lib.list_snapshots():
        lib.delete_snapshot(name)
    lib.snapshot(name, metadata={"symbols": {k: v["version"] for k, v in rows.items()}})
    OUT.write_text(json.dumps(dict(library="qqq", uri="lmdb://data/arctic", snapshot=name,
                                   arcticdb=__import__("arcticdb").__version__, symbols=rows), indent=1))
    print("snapshot", name)


if __name__ == "__main__":
    main(sys.argv[1] if sys.argv[1:] else "latest")
