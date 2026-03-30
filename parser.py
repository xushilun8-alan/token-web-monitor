"""
数据解析模块 - 从sessions.jsonl读取token消耗
"""
import json
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional
from dataclasses import dataclass

SESSIONS_DIR = Path.home() / ".openclaw" / "agents" / "main" / "sessions"

def find_all_sessions() -> List[Path]:
    """查找所有会话文件"""
    return sorted(SESSIONS_DIR.glob("*.jsonl"), key=lambda p: p.stat().st_mtime)

def calculate_cost(model: str, input_tokens: int, output_tokens: int, cache_tokens: int) -> float:
    """根据当前定价计算费用（元）- 使用config中的实时定价"""
    from config import PRICING
    pricing = PRICING.get(model)
    if not pricing:
        return 0.0
    return (
        input_tokens * pricing.input_price / 1_000_000
        + output_tokens * pricing.output_price / 1_000_000
        + cache_tokens * pricing.cache_read_price / 1_000_000
    )

@dataclass
class TokenTurn:
    model: str
    timestamp: str
    input_tokens: int
    output_tokens: int
    cache_read_tokens: int
    total_tokens: int
    cost_cny: float

@dataclass
class ModelStats:
    model: str
    turns: List[TokenTurn]
    total_input: int
    total_output: int
    total_cache: int
    total_cost: float

def parse_session(since: Optional[str] = None, until: Optional[str] = None) -> Dict[str, ModelStats]:
    """解析所有会话文件，聚合历史数据"""
    stats: Dict[str, ModelStats] = {}
    files = find_all_sessions()

    for path in files:
        with open(path) as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    d = json.loads(line)
                    msg = d.get("message", {})
                    model = msg.get("model", d.get("model", ""))
                    if "/" in model:
                        model = model.split("/")[-1]

                    u = msg.get("usage")
                    if not u or (u.get("input", 0) == 0 and u.get("cacheRead", 0) == 0):
                        continue

                    ts = d.get("timestamp", "")
                    if since and ts < since:
                        continue
                    if until and ts > until + "T23:59:59":
                        continue

                    input_tokens = u.get("input", 0)
                    output_tokens = u.get("output", 0)
                    cache_tokens = u.get("cacheRead", 0)

                    # 使用当前编辑的定价计算，不用会话内嵌费用
                    cost_cny = calculate_cost(model, input_tokens, output_tokens, cache_tokens)

                    turn = TokenTurn(
                        model=model,
                        timestamp=ts,
                        input_tokens=input_tokens,
                        output_tokens=output_tokens,
                        cache_read_tokens=cache_tokens,
                        total_tokens=u.get("totalTokens", 0),
                        cost_cny=cost_cny
                    )

                    if model not in stats:
                        stats[model] = ModelStats(
                            model=model,
                            turns=[],
                            total_input=0,
                            total_output=0,
                            total_cache=0,
                            total_cost=0
                        )

                    m = stats[model]
                    m.turns.append(turn)
                    m.total_input += turn.input_tokens
                    m.total_output += turn.output_tokens
                    m.total_cache += turn.cache_read_tokens
                    m.total_cost += turn.cost_cny

                except (json.JSONDecodeError, KeyError):
                    continue

    return stats
