"""世界状态：游戏时钟、地图、住户集合、每日结算（日程生成+日记+关系更新）、存档。"""
import json

import yaml

from . import config, llm, prompts, schedule as sched
from .agent import Resident


class World:
    def __init__(self, player_name: str = "小新"):
        self.player_name = player_name
        self.day = 1
        self.minutes = 8 * 60  # 第1天 08:00 开始
        self.player_place = "庭院"
        self.intervention_count = 0  # 玩家干预次数（观察者结局用）
        self.endings_reached: list[str] = []

        with open(config.DATA_DIR / "map.yaml", encoding="utf-8") as f:
            map_data = yaml.safe_load(f)
        self.locations = {loc["name"]: loc for loc in map_data["locations"]}
        self.player_place = map_data.get("player_start", "庭院")

        with open(config.DATA_DIR / "residents.yaml", encoding="utf-8") as f:
            res_data = yaml.safe_load(f)
        self.residents: dict[str, Resident] = {
            r["name"]: Resident(r) for r in res_data["residents"]
        }
        self.sync_schedules()

    # ---------------- 时间 ----------------
    @property
    def time_str(self) -> str:
        return f"{self.minutes // 60:02d}:{self.minutes % 60:02d}"

    def advance(self, game_minutes: int) -> bool:
        """推进游戏时间。跨天时执行每日结算。返回是否发生了跨天。"""
        self.minutes += game_minutes
        crossed = False
        while self.minutes >= 24 * 60:
            self.minutes -= 24 * 60
            self.day += 1
            crossed = True
            self._daily_rollover()
        self.sync_schedules()
        return crossed

    def sync_schedules(self):
        for r in self.residents.values():
            sched.apply_schedule(r, self.time_str)

    def _daily_rollover(self):
        """每日 00:00：写日记、更新对玩家印象、生成新日程、重置日限。"""
        names = set(self.locations.keys())
        for r in self.residents.values():
            today = r.memory.today_entries(self.day - 1)
            if today:
                try:
                    result = llm.chat_json(config.SUMMARY, [
                        {"role": "user", "content": prompts.DAILY_DIARY.format(
                            name=r.name, player_name=self.player_name,
                            memories="\n".join(today))},
                    ], temperature=0.4)
                    diary = result.get("diary")
                    if diary:
                        r.memory.diaries.append(f"第{self.day - 1}天：{diary}")
                    imp = result.get("impression_of_player")
                    if imp:
                        r.impression_of_player = imp
                except RuntimeError:
                    pass
            yesterday = r.memory.diaries[-1] if r.memory.diaries else ""
            r.schedule = sched.generate_daily_schedule(r, self.day, names, yesterday)
            r.new_day_reset()

    # ---------------- 空间 ----------------
    def move_player(self, dest: str) -> tuple[bool, str]:
        if dest not in self.locations:
            return False, f"没有「{dest}」这个地方。可去：{'、'.join(self.locations)}"
        loc = self.locations[self.player_place]
        if dest not in loc.get("adjacent", []) and dest != self.player_place:
            return False, f"「{dest}」和「{self.player_place}」不相邻。相邻：{'、'.join(loc.get('adjacent', []))}"
        owner = self.locations[dest].get("private")
        if owner and self.residents[owner].place != dest:
            return False, f"「{dest}」是{owner}的房间，主人不在，你不能进去。"
        self.player_place = dest
        self.advance(2)  # 移动消耗2游戏分钟
        return True, f"你来到了「{dest}」。{self.locations[dest]['desc']}"

    def present_residents(self) -> list[Resident]:
        return [r for r in self.residents.values()
                if r.place == self.player_place and r.place != "公寓外"]

    # ---------------- 存读档 ----------------
    def save(self, path=None):
        path = path or (config.SAVE_DIR / "save.json")
        data = {
            "player_name": self.player_name, "day": self.day, "minutes": self.minutes,
            "player_place": self.player_place, "intervention_count": self.intervention_count,
            "endings_reached": self.endings_reached,
            "residents": {n: r.to_dict() for n, r in self.residents.items()},
        }
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return str(path)

    def load(self, path=None) -> bool:
        path = path or (config.SAVE_DIR / "save.json")
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
        except FileNotFoundError:
            return False
        self.player_name = data["player_name"]
        self.day = data["day"]
        self.minutes = data["minutes"]
        self.player_place = data["player_place"]
        self.intervention_count = data.get("intervention_count", 0)
        self.endings_reached = data.get("endings_reached", [])
        for name, rd in data["residents"].items():
            if name in self.residents:
                self.residents[name].load_state(rd)
        return True
