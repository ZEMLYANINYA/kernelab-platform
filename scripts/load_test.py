"""Bounded local load check: N clients loop over public URLs for a fixed time.

Standard library only. The result describes one local machine and says nothing
about production capacity.
"""
import argparse
import json
import os
import platform
import statistics
import threading
import time
import urllib.request


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="http://127.0.0.1:8000")
    parser.add_argument("--path", action="append", help="repeatable; default /en/")
    parser.add_argument("--clients", type=int, default=5)
    parser.add_argument("--seconds", type=int, default=60)
    args = parser.parse_args()
    paths = args.path or ["/en/"]
    latencies, errors = [], []
    deadline = time.monotonic() + args.seconds

    def client():
        count = 0
        while time.monotonic() < deadline:
            url = args.base + paths[count % len(paths)]
            count += 1
            start = time.perf_counter()
            try:
                with urllib.request.urlopen(url, timeout=10) as response:
                    response.read()
                latencies.append((time.perf_counter() - start) * 1000)
            except Exception as exc:  # every failure is counted
                errors.append(type(exc).__name__)

    threads = [threading.Thread(target=client) for _ in range(args.clients)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    cuts = statistics.quantiles(latencies, n=100) if len(latencies) > 1 else [0] * 99
    print(json.dumps({
        "clients": args.clients, "seconds": args.seconds, "paths": paths,
        "requests_ok": len(latencies), "errors": len(errors),
        "requests_per_second": round(len(latencies) / args.seconds, 1),
        "latency_ms": {"p50": round(cuts[49], 1), "p95": round(cuts[94], 1),
                       "p99": round(cuts[98], 1),
                       "max": round(max(latencies, default=0), 1)},
        "host": platform.platform(), "cpus": os.cpu_count(),
    }, indent=2))
    return 1 if errors or not latencies else 0


if __name__ == "__main__":
    raise SystemExit(main())
