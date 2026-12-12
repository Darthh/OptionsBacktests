"""NakedOptionsBacktests dashboard.  Run:  python app.py   (opens http://127.0.0.1:8767)

Serves the UI in ui/, results/dashboard.json (built by report.py), and one endpoint:
  GET /api/day   QQQ 5-minute candles, EMA16, noise band and a top-3 strategy's options for one session
"""
from __future__ import annotations

import json
import mimetypes
import socket
import sys
import threading
import webbrowser
from argparse import ArgumentParser
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import numpy as np
import pandas as pd

import engine as E
from report import DASH, legs_text, r2
from run import FULL, OUT as RESULTS
from strategies import STRATEGIES

ROOT = Path(__file__).parent
UI = ROOT / "ui"
LOCK = threading.Lock()  # the engine keeps module-level state; one run at a time
NO_DATA = "No market data yet: see Getting started in the README, then restart the app."


def leaders() -> dict:
    keys = set(json.loads(RESULTS.read_text())["meta"]["top"])
    return {s.key: s for s in STRATEGIES if s.key in keys}


@lru_cache(maxsize=4)
def _trades(key: str) -> pd.DataFrame:
    return E.to_frame(E.run(leaders()[key], start=FULL[0], end=FULL[1], keep_paths=False))


@lru_cache(maxsize=1)
def _bands():
    d = E.load()
    m = E.noise_m(d, 14)
    ema = pd.Series(d["c5"]).ewm(span=16, adjust=False).mean().values
    return d, m, ema


def day_payload(key: str, date: str) -> dict:
    if key not in leaders():
        raise ValueError("key must be one of the top 3 strategies")
    with LOCK:
        d, m, ema = _bands()
        trades = _trades(key)
    day = pd.Timestamp(date).normalize()
    i = int(np.searchsorted(d["days"], day))
    if i >= len(d["days"]) or d["days"][i] != day:
        raise ValueError(f"{date} is not a full NYSE session in the data")
    J = d["J"][i]
    ok, jj = J >= 0, J.clip(min=0)
    pick = lambda a: [round(float(x), 2) if k else None for x, k in zip(a[jj], ok)]
    O, P = d["O"][i], d["P"][i]
    up, lo = np.fmax(O, P) * (1 + m[i]), np.fmin(O, P) * (1 - m[i])
    fin = lambda a: [round(float(x), 2) if np.isfinite(x) else None for x in a]
    labels = [f"{(E.FIRST_SLOT + 5 * k) // 60:02d}:{(E.FIRST_SLOT + 5 * k) % 60:02d}" for k in range(E.SLOTS)]
    tday = trades[trades["entry_t"].dt.normalize() == day] if len(trades) else trades
    return dict(key=key, date=str(day.date()), labels=labels, open=pick(d["o5"]), high=pick(d["h5"]),
                low=pick(d["l5"]), close=pick(d["c5"]), ema=pick(ema), upper=fin(up), lower=fin(lo),
                day_open=None if np.isnan(O) else round(float(O), 2), vxn=round(float(d["vol"][i]) * 100, 2),
                trades=[dict(side="Long" if t.side == 1 else "Short", entry_t=t.entry_t.strftime("%H:%M"),
                             exit_t=t.exit_t.strftime("%H:%M"), spot=round(t.spot, 2), spot_exit=round(t.spot_exit, 2),
                             option=legs_text(t.legs, t.sell), strikes=[K for _, K in t.legs],
                             value=round(t.value, 3), exit_value=round(t.exit_value, 3), r=round(t.r, 3),
                             reason=t.reason, book=getattr(t, "book", "") if "book" in tday else "")
                        for t in tday.itertuples()])


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):  # keep the console quiet
        pass

    def _send(self, code: int, body: bytes, ctype: str):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, code=200):
        self._send(code, json.dumps(r2(obj), default=str).encode(), "application/json")

    def _trusted(self) -> bool:
        """Only this machine's own pages: a foreign Host is DNS rebinding, a foreign Origin a cross-site request."""
        port = self.server.server_port
        allowed = {f"127.0.0.1:{port}", f"localhost:{port}"}
        origin = self.headers.get("Origin")
        return self.headers.get("Host", "") in allowed and (origin is None or origin.removeprefix("http://") in allowed)

    def do_GET(self):
        if not self._trusted():
            return self._send(403, b"forbidden", "text/plain")
        url = urlparse(self.path)
        if url.path == "/dashboard.json":
            return self._send(200, DASH.read_bytes(), "application/json")
        if url.path == "/api/day":
            q = parse_qs(url.query)
            try:
                return self._json(day_payload(q.get("key", [""])[0], q.get("date", [""])[0]))
            except FileNotFoundError:
                return self._json({"error": NO_DATA}, 503)
            except (ValueError, TypeError, KeyError) as e:
                return self._json({"error": str(e)}, 400)
        name = "index.html" if url.path in ("", "/") else url.path.lstrip("/")
        f = (UI / name).resolve()
        if UI.resolve() not in f.parents or not f.is_file():  # no path traversal out of ui/
            return self._send(404, b"not found", "text/plain")
        self._send(200, f.read_bytes(), mimetypes.guess_type(f.name)[0] or "application/octet-stream")


class DashboardServer(ThreadingHTTPServer):
    def server_bind(self) -> None:
        if sys.platform == "win32":
            # Windows address reuse can let two dashboard processes bind the same port.
            self.allow_reuse_address = False
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def main(port: int = 8767, *, scan_ports: bool = True, open_browser: bool = True) -> None:
    if not DASH.exists():
        if not E.M1_FILE.exists():
            sys.exit("No results and no market data. See Getting started in the README.")
        print("Building the dashboard data first ...")
        import report
        report.main()
    if not E.M1_FILE.exists():
        print("Showing the committed results. Session charts need the market data (see the README).")
    last_port = min(port + 19, 65535) if scan_ports else port
    for p in range(port, last_port + 1):
        try:
            srv = DashboardServer(("127.0.0.1", p), Handler)
            break
        except OSError:
            continue
    else:
        if last_port == port:
            sys.exit(f"Could not listen on 127.0.0.1:{port}. Choose another port.")
        sys.exit(f"No free port between {port} and {last_port}.")
    url = f"http://127.0.0.1:{srv.server_port}"
    print(f"Dashboard: {url}   (Ctrl+C to stop)")
    if open_browser:
        threading.Timer(0.5, webbrowser.open, args=(url,)).start()
    with srv:
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    parser = ArgumentParser(description="Run the NakedOptionsBacktests dashboard on localhost.")
    parser.add_argument("--port", type=int, help="Listen on this port. By default, try ports 8767 through 8786.")
    parser.add_argument("--no-browser", action="store_true", help="Skip opening a browser.")
    args = parser.parse_args()
    if args.port is not None and not 1 <= args.port <= 65535:
        parser.error("--port must be between 1 and 65535")
    main(port=args.port if args.port is not None else 8767, scan_ports=args.port is None,
         open_browser=not args.no_browser)
