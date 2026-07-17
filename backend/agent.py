"""住户 Agent。每位住户持有独立的上下文、记忆与关系，互不共享（信息天然隔离）。"""
from . import config, llm, prompts
from .memory import Memory

ALLOWED_ACTIONS = {"stay", "leave", "follow", "give_item"}
ALLOWED_EMOTIONS = {"平静", "开心", "难过", "生气", "尴尬", "好奇", "感动"}


class Resident:
    def __init__(self, data: dict):
        self.name: str = data["name"]
        self.age: int = data["age"]
        self.job: str = data["job"]
        self.room: str = data["room"]
        self.personality: str = data["personality"]
        self.speech_style: str = data["speech_style"]
        self.secret: str = data.get("secret", "无")
        self.affinity: int = int(data.get("affinity", 30))
        self.relations: dict[str, str] = dict(data.get("relations", {}))
        self.schedule_default: list[dict] = data.get("schedule_default", [])
        self.schedule: list[dict] = list(self.schedule_default)

        self.memory = Memory()
        self.impression_of_player: str = "刚见面的新住户，还不了解"
        self.place: str = self.schedule_default[0]["place"] if self.schedule_default else "庭院"
        self.activity: str = "待着"
        self.emotion: str = "平静"

        # 当前对话（短期记忆），对话结束即摘要归档
        self._dialogue: list[dict] = []
        self._daily_delta: int = 0  # 当日好感度累计变化（用于日上限钳制）

    # ---------------- 对话 ----------------
    def _system_prompt(self, day: int, time_str: str, present: list[str], player_name: str) -> str:
        relations = "\n".join(f"- {k}：{v}" for k, v in self.relations.items()) or "（无）"
        relations += f"\n- {player_name}（玩家）：{self.impression_of_player}"
        memories = "\n".join(self.memory.retrieve(about=player_name)) or "（暂无特别的记忆）"
        return prompts.RESIDENT_SYSTEM.format(
            name=self.name, age=self.age, job=self.job,
            personality=self.personality, speech_style=self.speech_style,
            secret=self.secret, relations=relations, memories=memories,
            day=day, time=time_str, place=self.place, activity=self.activity,
            present="、".join(present) or "只有你们两人",
        )

    def talk(self, player_input: str, day: int, time_str: str,
             present: list[str], player_name: str) -> dict:
        """玩家对住户说一句话，返回 {say, action, emotion}。"""
        sys = {"role": "system", "content": self._system_prompt(day, time_str, present, player_name)}
        self._dialogue.append({
            "role": "user",
            "content": prompts.RESIDENT_PLAYER_PREFIX.format(player_name=player_name) + player_input,
        })
        raw = llm.chat_json(config.DIALOGUE, [sys] + self._dialogue, temperature=0.85)

        say = str(raw.get("say", "")).strip() or "……（%s似乎走神了）" % self.name
        action = raw.get("action", "stay")
        if action not in ALLOWED_ACTIONS:   # 动作白名单：自由输入影响世界的唯一通道
            action = "stay"
        emotion = raw.get("emotion", "平静")
        if emotion not in ALLOWED_EMOTIONS:
            emotion = "平静"
        self.emotion = emotion

        self._dialogue.append({"role": "assistant",
                               "content": f'{{"say": "{say}", "action": "{action}", "emotion": "{emotion}"}}'})
        return {"say": say, "action": action, "emotion": emotion}

    def dialogue_transcript(self, player_name: str) -> str:
        lines = []
        for m in self._dialogue:
            if m["role"] == "user":
                text = m["content"].split("）", 1)[-1]
                lines.append(f"{player_name}：{text}")
            else:
                parsed = llm.parse_json_loose(m["content"])
                lines.append(f"{self.name}：{parsed.get('say', m['content'])}")
        return "\n".join(lines)

    def end_dialogue(self, day: int, time_str: str, player_name: str) -> str | None:
        """结束对话：生成记忆摘要并清空短期上下文。返回摘要文本。"""
        if not self._dialogue:
            return None
        transcript = self.dialogue_transcript(player_name)
        try:
            summary = llm.chat(config.SUMMARY, [
                {"role": "user",
                 "content": prompts.SUMMARIZE_DIALOGUE.format(name=self.name, transcript=transcript)},
            ], temperature=0.3, max_tokens=200)
        except RuntimeError:
            summary = f"和{player_name}聊了几句。"
        self.memory.add(day, time_str, summary, people=[player_name])
        self._dialogue.clear()
        return summary

    @property
    def in_dialogue(self) -> bool:
        return bool(self._dialogue)

    # ---------------- 好感度（数值只由裁判+规则改动） ----------------
    def apply_affinity(self, delta: int) -> int:
        """应用规则钳制后的好感变化，返回实际生效值。"""
        delta = max(-config.PER_DIALOGUE_CAP, min(config.PER_DIALOGUE_CAP, delta))
        # 高好感增长放缓：>=60 减半，>=80 再减
        if delta > 0 and self.affinity >= 80:
            delta = max(1, delta // 3)
        elif delta > 0 and self.affinity >= 60:
            delta = max(1, delta // 2)
        # 单日上限
        room = config.DAILY_CAP - abs(self._daily_delta)
        if room <= 0:
            return 0
        if abs(delta) > room:
            delta = room if delta > 0 else -room
        self.affinity = max(config.AFFINITY_MIN, min(config.AFFINITY_MAX, self.affinity + delta))
        self._daily_delta += delta
        return delta

    def new_day_reset(self):
        self._daily_delta = 0

    @property
    def relation_stage(self) -> str:
        a = self.affinity
        return "陌生" if a < 30 else "熟人" if a < 55 else "朋友" if a < 80 else "挚友"

    # ---------------- 存档 ----------------
    def to_dict(self) -> dict:
        return {
            "name": self.name, "affinity": self.affinity,
            "impression_of_player": self.impression_of_player,
            "place": self.place, "activity": self.activity,
            "relations": self.relations, "schedule": self.schedule,
            "memory": self.memory.to_dict(),
        }

    def load_state(self, d: dict):
        self.affinity = d.get("affinity", self.affinity)
        self.impression_of_player = d.get("impression_of_player", self.impression_of_player)
        self.place = d.get("place", self.place)
        self.activity = d.get("activity", self.activity)
        self.relations = d.get("relations", self.relations)
        self.schedule = d.get("schedule", self.schedule)
        self.memory = Memory.from_dict(d.get("memory", {}))
