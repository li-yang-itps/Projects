"""配置加载。每个 LLM 角色（DIALOGUE / JUDGE / SUMMARY）可独立指定服务商与模型。"""
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

DATA_DIR = ROOT / "data"
SAVE_DIR = ROOT / "saves"
SAVE_DIR.mkdir(exist_ok=True)


@dataclass
class ModelConfig:
    base_url: str
    api_key: str
    model: str


def _role(prefix: str) -> ModelConfig:
    return ModelConfig(
        base_url=os.getenv(f"{prefix}_BASE_URL", "https://open.bigmodel.cn/api/paas/v4"),
        api_key=os.getenv(f"{prefix}_API_KEY", ""),
        model=os.getenv(f"{prefix}_MODEL", "glm-4-flash"),
    )


DIALOGUE = _role("DIALOGUE")
JUDGE = _role("JUDGE")
SUMMARY = _role("SUMMARY")

# 1 现实秒 = TIME_SCALE 游戏秒
TIME_SCALE = int(os.getenv("TIME_SCALE", "60"))

# ---- 好感度规则钳制（鲁棒性第三层） ----
AFFINITY_MIN, AFFINITY_MAX = 0, 100
PER_DIALOGUE_CAP = 5      # 单次对话好感变化上限（绝对值）
DAILY_CAP = 10            # 单日累计变化上限（绝对值）
REPEAT_PENALTY_WINDOW = 6 # 检测玩家最近 N 句内的复读
