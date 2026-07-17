"""裁判与导演：好感度判定、语义任务判定。与住户模型完全隔离（鲁棒性第二层）。"""
import hashlib
from collections import deque

from . import config, llm, prompts
from .agent import Resident

# 玩家最近发言指纹，用于复读检测（鲁棒性第三层的一部分）
_recent_player_lines: deque[str] = deque(maxlen=config.REPEAT_PENALTY_WINDOW)


def _fingerprint(text: str) -> str:
    return hashlib.md5(text.strip().lower().encode()).hexdigest()


def note_player_line(text: str) -> bool:
    """记录玩家发言，返回是否为近期复读。"""
    fp = _fingerprint(text)
    repeated = fp in _recent_player_lines
    _recent_player_lines.append(fp)
    return repeated


def judge_dialogue(resident: Resident, transcript: str, repeated: bool) -> tuple[int, str]:
    """对一段完整对话做好感度判定，返回（实际生效delta, 理由）。"""
    if repeated:
        return resident.apply_affinity(0), "重复的对话没有新意"
    profile = (f"{resident.name}，{resident.age}岁，{resident.job}。"
               f"性格：{resident.personality}")
    try:
        result = llm.chat_json(config.JUDGE, [
            {"role": "system", "content": prompts.JUDGE_SYSTEM.format(
                profile=profile, affinity=resident.affinity)},
            {"role": "user", "content": prompts.JUDGE_USER.format(transcript=transcript)},
        ], temperature=0.2)
        delta = int(result.get("delta", 0))
        reason = str(result.get("reason", ""))
    except (RuntimeError, ValueError, TypeError):
        delta, reason = 0, "（裁判暂时无法判定）"
    applied = resident.apply_affinity(delta)
    return applied, reason


def check_semantic_task(check: str, transcript: str) -> tuple[bool, str]:
    """导演判定语义型任务步骤是否达成。"""
    try:
        result = llm.chat_json(config.JUDGE, [
            {"role": "system", "content": prompts.TASK_CHECK_SYSTEM},
            {"role": "user", "content": prompts.TASK_CHECK_USER.format(
                check=check, transcript=transcript)},
        ], temperature=0.1)
        return bool(result.get("done", False)), str(result.get("reason", ""))
    except RuntimeError:
        return False, "（导演暂时无法判定）"
