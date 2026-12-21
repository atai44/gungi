"""Model access for the LLM arm.

`ClaudeCLI` shells out to the headless Claude Code CLI (`claude -p`) with tools disabled and the
system prompt replaced, so each call is a plain single-turn completion. `MockClient` plays random
legal moves for free and is used to test the harness.
"""
from __future__ import annotations

import json
import os
import random
import re
import subprocess
import tempfile
import threading
import time
from dataclasses import dataclass


@dataclass
class Reply:
    text: str
    cost_usd: float = 0.0
    input_tokens: int = 0
    output_tokens: int = 0
    seconds: float = 0.0
    model: str = ""


class Ledger:
    """Append-only JSONL record of every call (thread-safe), with running totals."""

    def __init__(self, path: str | None):
        self.path = path
        self.lock = threading.Lock()
        self.calls = 0
        self.cost = 0.0
        self.input_tokens = 0
        self.output_tokens = 0
        if path and os.path.exists(path):
            with open(path) as f:
                for line in f:
                    if line.strip():
                        row = json.loads(line)
                        self.calls += 1
                        self.cost += row.get("cost_usd", 0.0)
                        self.input_tokens += row.get("input_tokens", 0)
                        self.output_tokens += row.get("output_tokens", 0)

    def add(self, kind: str, reply: Reply) -> None:
        with self.lock:
            self.calls += 1
            self.cost += reply.cost_usd
            self.input_tokens += reply.input_tokens
            self.output_tokens += reply.output_tokens
            if self.path:
                with open(self.path, "a") as f:
                    f.write(json.dumps({
                        "t": round(time.time(), 1), "kind": kind, "model": reply.model,
                        "cost_usd": reply.cost_usd, "input_tokens": reply.input_tokens,
                        "output_tokens": reply.output_tokens, "seconds": round(reply.seconds, 2),
                    }) + "\n")


class ClaudeCLI:
    def __init__(self, model: str, effort: str | None = None, timeout: int = 900, retries: int = 8):
        self.model = model
        self.effort = effort
        self.timeout = timeout
        self.retries = retries
        # An empty working directory so no project files or settings leak into the prompt.
        self.cwd = tempfile.mkdtemp(prefix="gungi_llm_")

    def ask(self, system: str, user: str) -> Reply:
        cmd = [
            "claude", "-p", "--system-prompt", system, "--tools", "", "--model", self.model,
            "--output-format", "json", "--no-session-persistence", "--strict-mcp-config",
            "--disable-slash-commands", "--setting-sources", "",
        ]
        if self.effort:
            cmd += ["--effort", self.effort]
        last = ""
        for attempt in range(self.retries):
            t = time.time()
            try:
                proc = subprocess.run(cmd, input=user, capture_output=True, text=True, timeout=self.timeout,
                                      cwd=self.cwd)
                try:
                    data = json.loads(proc.stdout)
                except json.JSONDecodeError:
                    raise RuntimeError((proc.stdout or proc.stderr or "no output")[-300:]) from None
                if data.get("is_error"):
                    raise RuntimeError(str(data.get("result"))[:300])
                usage = data.get("usage", {})
                served = list(data.get("modelUsage", {}))
                # Never accept an answer produced by a different model than the one asked for
                # (the CLI can fall back when a model is busy or out of quota).
                if self.model in ("haiku", "sonnet", "opus", "fable") and any(self.model not in m for m in served):
                    raise RuntimeError(f"asked for {self.model} but was served {served}")
                if self.model.startswith("claude-") and served != [self.model]:
                    raise RuntimeError(f"asked for {self.model} but was served {served}")
                return Reply(
                    text=data.get("result", ""),
                    cost_usd=float(data.get("total_cost_usd", 0.0)),
                    input_tokens=int(usage.get("input_tokens", 0)) + int(usage.get("cache_read_input_tokens", 0))
                    + int(usage.get("cache_creation_input_tokens", 0)),
                    output_tokens=int(usage.get("output_tokens", 0)),
                    seconds=time.time() - t,
                    model=",".join(served) or self.model,
                )
            except Exception as exc:  # noqa: BLE001 - retry on any failure of the external call
                last = f"{type(exc).__name__}: {exc}"
                time.sleep(min(120, 10 * 2 ** attempt))
        raise RuntimeError(f"claude call failed after {self.retries} attempts: {last}")


class MockClient:
    """Free stand-in: plays a random legal move and returns a canned playbook."""

    model = "mock"

    def __init__(self, seed: int = 0):
        self.rng = random.Random(seed)
        self.lock = threading.Lock()

    def ask(self, system: str, user: str) -> Reply:
        if "LEGAL MOVES" in user:
            body = user.split("LEGAL MOVES", 1)[1]
            moves = []
            for line in body.splitlines()[1:]:
                if ":" not in line:
                    moves += line.split()
                    continue
                head, tail = line.rsplit(":", 1)
                m = re.search(r"drop ([\w/]+) ", head)
                if m:
                    moves += [f"{letter}*{sq}" for letter in m.group(1).split("/") for sq in tail.split()]
                else:
                    moves += tail.split()
            with self.lock:
                mv = self.rng.choice(moves)
            return Reply(text=f"PLAN: random mock move\nMOVE: {mv}", model="mock")
        return Reply(text="analysis\n<playbook>\n- mock playbook\n</playbook>", model="mock")
