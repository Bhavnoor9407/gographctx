"""Small cross-language CLI check for docs/benchmarks.md. Run in a disposable environment."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time

import psutil
from tree_sitter_language_pack import get_language


FIXTURES = {
    "go": """package main
func leaf() int { return 1 }
func middle() int { return leaf() }
func main() { middle() }
""",
    "py": """def leaf(): return 1
def middle(): return leaf()
def main(): middle()
""",
    "js": """function leaf(){ return 1; }
function middle(){ return leaf(); }
function main(){ middle(); }
""",
}
EXPECTED = {("main", "middle"), ("middle", "leaf")}


def run(cmd, cwd, sample=False):
    """Include process startup. Sample the largest individual process in the CLI tree."""
    peak = 0
    with tempfile.TemporaryFile() as output:
        start = time.perf_counter()
        with subprocess.Popen(cmd, cwd=cwd, stdout=output, stderr=subprocess.STDOUT) as proc:
            if sample:
                try:
                    parent = psutil.Process(proc.pid)
                    while proc.poll() is None:
                        for child in [parent, *parent.children(recursive=True)]:
                            try:
                                peak = max(peak, child.memory_info().rss)
                            except psutil.NoSuchProcess:
                                pass
                        time.sleep(0.01)
                except psutil.NoSuchProcess:
                    pass
            status = proc.wait()
        elapsed = round((time.perf_counter() - start) * 1000, 2)
        output.seek(0)
        text = output.read().decode("utf-8", errors="replace")
    if status:
        raise RuntimeError(f"{cmd} failed: {text}")
    return text, elapsed, round(peak / 2**20, 2)


def measure(tool, ext, source):
    with tempfile.TemporaryDirectory() as root:
        repo = Path(root) / "app"
        repo.mkdir()
        (repo / f"main.{ext}").write_text(source, encoding="utf-8")
        cmd = [shutil.which(tool)]
        if tool == "cgc":
            cmd += ["--database", "kuzudb", "--db-path", str(Path(root) / "db")]
        log, duration, rss = run(cmd + ["index", "."], repo, sample=True)
        if tool == "cgc" and "Successfully finished indexing" not in log:
            raise RuntimeError(log)
        edges, samples, tiers = set(), [], []
        for name in ("main", "middle", "leaf"):
            if tool == "cgc":
                query = ("MATCH (a:Function)-[r:CALLS]->(b:Function) "
                         f"WHERE a.name = '{name}' RETURN b.name, r.resolution_tier")
                raw, ms, _ = run(cmd + ["query", query], repo)
                rows = json.loads(re.search(r"(?ms)^\[.*\]\s*$", raw).group())
                for row in rows:
                    edges.add((name, row["b.name"]))
                    tiers.append(row["r.resolution_tier"])
            else:
                raw, ms, _ = run(cmd + ["query", "--format", "json", "get_callees", name], repo)
                for row in json.loads(raw)["data"].get("callees") or []:
                    edges.add((name, row["symbol"]["name"]))
                    tiers.extend(site["tier"] for site in row["sites"])
            samples.append(ms)
        result = dict(tool=tool, language=ext, index_ms=duration, rss_mib=rss,
                      query_ms=samples, tiers=tiers, edges=sorted(edges),
                      tp=len(edges & EXPECTED), fp=len(edges - EXPECTED),
                      fn=len(EXPECTED - edges))
        if tool == "gographctx":
            raw, _, _ = run(cmd + ["stats", "--format", "json"], repo)
            result["stats"] = json.loads(raw)["graph_stats"]
        print(json.dumps(result), flush=True)


if __name__ == "__main__":
    os.environ["PYTHONUTF8"] = "1"
    for language in ("go", "python", "javascript"):
        get_language(language)
    for tool in ("gographctx", "cgc"):
        for ext, source in FIXTURES.items():
            measure(tool, ext, source)
