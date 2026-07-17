"""住户间自主互动（阶段5）：
- 当两位住户按日程处于同一地点时，以一定概率触发一段简短交谈（各说一句，2次调用）
- 交谈结算（1次调用）：双方各写入1句第一人称记忆，互相更新印象
- 八卦传播：若交谈中提到玩家，好感度按规则在住户间小幅传染（±1，受日上限钳制）
成本控制：每对住户每天最多1次，全体每天最多 MAX_EVENTS_PER_DAY 次。
"""
import random

from . import config, llm, prompts

MAX_EVENTS_PER_DAY = 4
EVENT_PROBABILITY = 0.55
GOSSIP_HIGH, GOSSIP_LOW = 60, 25   # 好感传染阈值


class SocialSystem:
    def __init__(self, world):
        self.world = world
        self.events_today = 0
        self._last_day = world.day
        self._pair_done: set[frozenset] = set()

    # ---------------- 调度 ----------------
    def _roll_day(self):
        if self.world.day != self._last_day:
            self._last_day = self.world.day
            self.events_today = 0
            self._pair_done.clear()

    def _eligible_pairs(self):
        by_place: dict[str, list] = {}
        for r in self.world.residents.values():
            if r.place == "公寓外" or r.in_dialogue:
                continue
            by_place.setdefault(r.place, []).append(r)
        pairs = []
        for rs in by_place.values():
            for i in range(len(rs)):
                for j in range(i + 1, len(rs)):
                    if frozenset((rs[i].name, rs[j].name)) not in self._pair_done:
                        pairs.append((rs[i], rs[j]))
        return pairs

    def maybe_event(self) -> dict | None:
        """由服务器/仿真定期调用（约每30游戏分钟一次）。返回事件或 None。"""
        self._roll_day()
        if self.events_today >= MAX_EVENTS_PER_DAY:
            return None
        pairs = self._eligible_pairs()
        if not pairs or random.random() > EVENT_PROBABILITY:
            return None
        a, b = random.choice(pairs)
        return self.run_event(a, b)

    # ---------------- 事件执行 ----------------
    def _speak(self, speaker, other, context_line: str) -> str:
        mem = "；".join(speaker.memory.retrieve(about=other.name, limit=3)) or "无"
        prompt = prompts.SOCIAL_SPEAK.format(
            name=speaker.name, age=speaker.age, job=speaker.job,
            personality=speaker.personality, speech_style=speaker.speech_style,
            day=self.world.day, time=self.world.time_str,
            place=speaker.place, activity=speaker.activity,
            other=other.name,
            relation=speaker.relations.get(other.name, "不太熟的邻居"),
            memories=mem, player_name=self.world.player_name,
            player_impression=speaker.impression_of_player,
            context_line=context_line,
        )
        line = llm.chat(config.DIALOGUE, [{"role": "user", "content": prompt}],
                        temperature=0.9, max_tokens=120)
        return line.strip().strip("「」\"'")

    def run_event(self, a, b) -> dict | None:
        try:
            line_a = self._speak(a, b, prompts.SOCIAL_OPENER_LINE)
            line_b = self._speak(b, a, prompts.SOCIAL_REPLY_LINE.format(
                other=a.name, line=line_a))
        except RuntimeError:
            return None
        transcript = f"{a.name}：{line_a}\n{b.name}：{line_b}"

        # 结算：记忆 + 印象 + 是否提到玩家
        mem_a = f"在{a.place}和{b.name}闲聊了几句。"
        mem_b = f"在{b.place}和{a.name}闲聊了几句。"
        mentioned = False
        try:
            settle = llm.chat_json(config.SUMMARY, [{"role": "user",
                "content": prompts.SOCIAL_SETTLE.format(
                    transcript=transcript, a=a.name, b=b.name,
                    player_name=self.world.player_name)}], temperature=0.3)
            mem_a = settle.get("memory_a") or mem_a
            mem_b = settle.get("memory_b") or mem_b
            if settle.get("impression_a_of_b"):
                a.relations[b.name] = str(settle["impression_a_of_b"])
            if settle.get("impression_b_of_a"):
                b.relations[a.name] = str(settle["impression_b_of_a"])
            mentioned = bool(settle.get("player_mentioned", False))
        except RuntimeError:
            pass

        day, t = self.world.day, self.world.time_str
        a.memory.add(day, t, mem_a, people=[b.name] + ([self.world.player_name] if mentioned else []))
        b.memory.add(day, t, mem_b, people=[a.name] + ([self.world.player_name] if mentioned else []))

        gossip = self._propagate_gossip(a, b) if mentioned else []

        self._pair_done.add(frozenset((a.name, b.name)))
        self.events_today += 1
        return {
            "type": "social_event", "a": a.name, "b": b.name, "place": a.place,
            "lines": [{"name": a.name, "say": line_a}, {"name": b.name, "say": line_b}],
            "player_mentioned": mentioned, "gossip": gossip,
        }

    # ---------------- 八卦传播（规则化，不经模型） ----------------
    def _propagate_gossip(self, a, b) -> list[str]:
        """聊到玩家时：好感高的一方会带高对方，低的一方会拉低对方（各±1，受钳制）。"""
        notes = []
        for x, y in ((a, b), (b, a)):
            if x.affinity >= GOSSIP_HIGH and y.affinity < x.affinity:
                if y.apply_affinity(1):
                    notes.append(f"{x.name}的好评影响了{y.name}")
            elif x.affinity <= GOSSIP_LOW and y.affinity > x.affinity:
                if y.apply_affinity(-1):
                    notes.append(f"{x.name}的抱怨影响了{y.name}")
        return notes
