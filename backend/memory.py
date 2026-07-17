"""住户记忆系统：中期事件摘要 + 长期日记，简单检索（无需向量库）。"""
from dataclasses import dataclass, field, asdict


@dataclass
class MemoryEntry:
    day: int
    time: str
    text: str
    people: list[str] = field(default_factory=list)


class Memory:
    def __init__(self):
        self.entries: list[MemoryEntry] = []   # 事件摘要
        self.diaries: list[str] = []           # 每日日记（按天）

    def add(self, day: int, time: str, text: str, people: list[str] | None = None):
        self.entries.append(MemoryEntry(day, time, text, people or []))

    def retrieve(self, about: str | None = None, limit: int = 8) -> list[str]:
        """检索：与某人相关的全部记忆 + 最近的记忆，去重后取最新 limit 条。"""
        related = [e for e in self.entries if about and about in e.people]
        recent = self.entries[-limit:]
        seen, out = set(), []
        for e in related + recent:
            key = (e.day, e.time, e.text)
            if key not in seen:
                seen.add(key)
                out.append(f"第{e.day}天{e.time}：{e.text}")
        return out[-limit:]

    def today_entries(self, day: int) -> list[str]:
        return [e.text for e in self.entries if e.day == day]

    def to_dict(self) -> dict:
        return {"entries": [asdict(e) for e in self.entries], "diaries": self.diaries}

    @classmethod
    def from_dict(cls, d: dict) -> "Memory":
        m = cls()
        m.entries = [MemoryEntry(**e) for e in d.get("entries", [])]
        m.diaries = d.get("diaries", [])
        return m
