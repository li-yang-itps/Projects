"""日程引擎：每游戏日为每位住户生成当日日程；平时按日程驱动位置/活动（零推理成本）。"""
from . import config, llm, prompts
from .agent import Resident


def _valid(schedule, location_names: set[str]) -> bool:
    if not isinstance(schedule, list) or not (4 <= len(schedule) <= 12):
        return False
    return all(
        isinstance(s, dict) and s.get("time") and s.get("place") in location_names
        for s in schedule
    )


def generate_daily_schedule(resident: Resident, day: int,
                            location_names: set[str], yesterday: str) -> list[dict]:
    """LLM 生成当日日程，校验失败则回退默认作息。"""
    try:
        raw = llm.chat(config.SUMMARY, [
            {"role": "system", "content": prompts.SCHEDULE_SYSTEM.format(
                locations="、".join(sorted(location_names)))},
            {"role": "user", "content": prompts.SCHEDULE_USER.format(
                name=resident.name, job=resident.job, personality=resident.personality,
                default_schedule=resident.schedule_default,
                yesterday=yesterday or "无特别的事", day=day)},
        ], temperature=0.6, max_tokens=600)
        parsed = llm.parse_json_loose(raw)
        schedule = parsed if isinstance(parsed, list) else parsed.get("schedule")
        if schedule is None:
            import json as _json
            import re as _re
            m = _re.search(r"\[.*\]", raw, flags=_re.DOTALL)
            schedule = _json.loads(m.group(0)) if m else None
        if schedule and _valid(schedule, location_names):
            return sorted(schedule, key=lambda s: s["time"])
    except Exception:  # noqa: BLE001
        pass
    return list(resident.schedule_default)


def current_slot(schedule: list[dict], time_str: str) -> dict | None:
    """返回 time_str 时刻应处于的日程项（最后一个开始时间 <= 当前时间的项）。"""
    slot = None
    for s in schedule:
        if s["time"] <= time_str:
            slot = s
        else:
            break
    return slot or (schedule[-1] if schedule else None)  # 凌晨延续前一天最后一项


def apply_schedule(resident: Resident, time_str: str):
    """按日程更新住户位置与活动（不调用模型，对话中不打断）。"""
    if resident.in_dialogue:
        return
    slot = current_slot(resident.schedule, time_str)
    if slot:
        resident.place = slot["place"]
        resident.activity = slot["activity"]
