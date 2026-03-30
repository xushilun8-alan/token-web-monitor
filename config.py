"""
配置管理模块 - 模型定价、过滤规则
"""
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional
from pathlib import Path
import json

@dataclass
class ModelPricing:
    input_price: float
    output_price: float
    cache_read_price: float
    reasoning: bool

# 默认定价配置
DEFAULT_PRICING: Dict[str, ModelPricing] = {
    "MiniMax-M2.7": ModelPricing(0.0, 0.0, 0.0, False),
    "glm-5-turbo": ModelPricing(1.2, 4.0, 0.24, True),
    "glm-5": ModelPricing(1.0, 3.2, 0.2, True),
    "glm-4.7": ModelPricing(0.6, 2.2, 0.11, False),
    "glm-4.7-flash": ModelPricing(0.07, 0.4, 0.0, False),
    "glm-4.7-flashx": ModelPricing(0.06, 0.4, 0.01, False),
    "glm-4.6": ModelPricing(0.6, 2.2, 0.11, False),
    "glm-4.5": ModelPricing(0.6, 2.2, 0.11, False),
    "glm-4.5-air": ModelPricing(0.2, 1.1, 0.03, False),
    "kimi-k2.5": ModelPricing(0.0, 0.0, 0.0, False),
}

# 运行时定价（可被用户修改覆盖）
PRICING: Dict[str, ModelPricing] = {k: ModelPricing(**asdict(v)) for k, v in DEFAULT_PRICING.items()}

SESSIONS_DIR = Path.home() / ".openclaw" / "agents" / "main" / "sessions"
PRICING_FILE = Path(__file__).parent / "pricing.json"
FILTER_MODELS: List[str] = []

def _load_pricing():
    """启动时从文件加载定价（可选）"""
    global PRICING
    if PRICING_FILE.exists():
        try:
            data = json.loads(PRICING_FILE.read_text())
            load_pricing_from_dict(data)
        except Exception:
            pass

def save_pricing():
    """保存当前定价到文件"""
    try:
        PRICING_FILE.write_text(json.dumps(get_pricing_dict(), ensure_ascii=False, indent=2))
    except Exception:
        pass

def set_filter_models(models: List[str]):
    global FILTER_MODELS
    FILTER_MODELS = models

def get_filtered_pricing():
    return {k: v for k, v in PRICING.items() if k not in FILTER_MODELS}

def update_pricing(model: str, input_price: float, output_price: float, cache_read_price: float):
    """更新指定模型的定价"""
    global PRICING
    if model in PRICING:
        reasoning = PRICING[model].reasoning
        PRICING[model] = ModelPricing(input_price, output_price, cache_read_price, reasoning)
        save_pricing()
        return True
    return False

def reset_pricing_to_default():
    """重置所有定价为默认值"""
    global PRICING
    PRICING = {k: ModelPricing(**asdict(v)) for k, v in DEFAULT_PRICING.items()}

def get_pricing_dict() -> Dict[str, dict]:
    """获取定价字典（用于序列化）"""
    return {k: asdict(v) for k, v in PRICING.items()}

def load_pricing_from_dict(data: Dict[str, dict]):
    """从字典加载定价配置"""
    global PRICING
    for model, prices in data.items():
        if model in PRICING:
            PRICING[model] = ModelPricing(
                input_price=prices.get("input_price", 0.0),
                output_price=prices.get("output_price", 0.0),
                cache_read_price=prices.get("cache_read_price", 0.0),
                reasoning=prices.get("reasoning", False)
            )

# 启动时尝试加载持久化定价
_load_pricing()
