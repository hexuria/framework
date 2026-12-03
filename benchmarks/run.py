import argparse
import csv
import os
import re
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path


ENDPOINTS = {
    "/plain": (b"Hello, World!", "text/plain"),
    "/json": (b'{"message":"Hello, World!"}', "application/json"),
    "/users/12345": (b"12345", "text/plain"),
    "/db": (b"42", "text/plain"),
}
FRAMEWORKS = ("Ruvel", "Laravel Rust", "ntex")


def smoke(base):
    for path, (body, mime) in ENDPOINTS.items():
        with urllib.request.urlopen(base + path, timeout=1) as response:
            assert (response.status, response.read(), response.headers.get_content_type()) == (
                200, body, mime
            ), f"unexpected response for {path}: {response.status} {response.headers}"


def rss_kib(pid):
    status = Path(f"/proc/{pid}/status").read_text()
    return int(re.search(r"^VmRSS:\s+(\d+)", status, re.MULTILINE)[1])


def latency_ms(output, percentile):
    match = re.search(rf"^\s*{percentile}%\s+([\d.]+)(us|ms|s|m)\b", output, re.MULTILINE)
    return float(match[1]) * {"us": 0.001, "ms": 1, "s": 1000, "m": 60000}[match[2]]


def measure(args, url, server, log, duration):
    command = [
        "taskset", "-c", args.client_cpus, args.wrk, "-t", str(args.client_threads),
        "-c", str(args.connections), "-d", f"{duration}s", "--timeout", "2s",
        "--latency", url,
    ]
    with log.open("w") as output:
        client = subprocess.Popen(command, stdout=output, stderr=subprocess.STDOUT)
        peak = rss_kib(server.pid)
        while client.poll() is None:
            peak = max(peak, rss_kib(server.pid))
            time.sleep(0.25)
    output = log.read_text()
    if client.returncode or "Socket errors:" in output or "Non-2xx or 3xx responses:" in output:
        raise RuntimeError(f"failed load run; see {log}")
    return (
        float(re.search(r"Requests/sec:\s+([\d.]+)", output)[1]),
        latency_ms(output, 50), latency_ms(output, 99), peak,
    )


def run(args):
    args.output.mkdir(parents=True, exist_ok=True)
    base = f"http://127.0.0.1:{args.port}"
    env = dict(os.environ, TOKIO_WORKER_THREADS=str(args.server_workers))
    binaries = dict(zip(FRAMEWORKS, (args.ruvel, args.laravel, args.ntex), strict=True))
    with (args.output / "measurements.csv").open("w", newline="") as data:
        writer = csv.writer(data)
        writer.writerow(("framework", "round", "path", "rps", "p50_ms", "p99_ms", "peak_rss_kib"))
        for round_number in range(args.rounds):
            rotation = round_number % len(FRAMEWORKS)
            order = FRAMEWORKS[rotation:] + FRAMEWORKS[:rotation]
            for name in order:
                tag = f"{round_number + 1}-{name.lower().replace(' ', '-')}"
                with (args.output / f"{tag}-server.log").open("w") as server_log:
                    server = subprocess.Popen(
                        ["taskset", "-c", args.server_cpus, binaries[name], f"127.0.0.1:{args.port}"],
                        env=env, stdout=server_log, stderr=subprocess.STDOUT,
                    )
                    try:
                        for _ in range(100):
                            if server.poll() is not None:
                                raise RuntimeError(f"{name} exited; see {server_log.name}")
                            try:
                                smoke(base)
                                break
                            except urllib.error.HTTPError as error:
                                raise RuntimeError(f"{name} smoke check: {error.url} returned {error.code}") from error
                            except urllib.error.URLError:
                                time.sleep(0.1)
                        else:
                            raise RuntimeError(f"smoke check failed for {name}; see {server_log.name}")
                        for index, path in enumerate(ENDPOINTS):
                            label = args.output / f"{tag}-{index}"
                            measure(args, base + path, server, label.with_suffix(".warmup"), args.warmup)
                            result = measure(args, base + path, server, label.with_suffix(".wrk"), args.duration)
                            row = (name, round_number + 1, path, *result)
                            writer.writerow(row)
                            data.flush()
                            print(*row, sep="\t", flush=True)
                    finally:
                        server.terminate()
                        try:
                            server.wait(timeout=5)
                        except subprocess.TimeoutExpired:
                            server.kill()
                            server.wait()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compare the three release benchmark apps on Linux.")
    for name in ("wrk", "ruvel", "laravel", "ntex"):
        parser.add_argument(f"--{name}", required=True, type=Path)
    parser.add_argument("--output", type=Path, default=Path("benchmarks/results"))
    parser.add_argument("--server-cpus", default="0-3")
    parser.add_argument("--client-cpus", default="4-7")
    parser.add_argument("--server-workers", type=int, default=4)
    parser.add_argument("--client-threads", type=int, default=4)
    parser.add_argument("--connections", type=int, default=64)
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--duration", type=int, default=5)
    parser.add_argument("--warmup", type=int, default=2)
    parser.add_argument("--port", type=int, default=18080)
    run(parser.parse_args())
