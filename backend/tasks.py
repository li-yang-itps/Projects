"""任务系统：talk / talk_count 由规则硬判定；semantic 步骤在相关对话结束后交导演判定。"""
import yaml

from . import config, judge
from .world import World


class TaskState:
    def __init__(self, data: dict):
        self.data = data
        self.id = data["id"]
        self.name = data["name"]
        self.desc = data["desc"]
        self.steps = data["steps"]
        self.active = bool(data.get("auto_start", False))
        self.step_index = 0
        self.done = False
        self.talked_to: set[str] = set()  # talk_count 用

    @property
    def current_step(self) -> dict | None:
        return self.steps[self.step_index] if not self.done else None

    def advance_step(self):
        self.step_index += 1
        if self.step_index >= len(self.steps):
            self.done = True


class TaskManager:
    def __init__(self, world: World):
        self.world = world
        with open(config.DATA_DIR / "tasks.yaml", encoding="utf-8") as f:
            data = yaml.safe_load(f)
        self.tasks = [TaskState(t) for t in data["tasks"]]

    def _check_preconditions(self) -> list[str]:
        """解锁满足前置条件的任务，返回新解锁的任务名。"""
        unlocked = []
        for t in self.tasks:
            if t.active or t.done:
                continue
            pre = t.data.get("precondition", {})
            ok = all(
                self.world.residents[name].affinity >= need
                for name, need in pre.get("affinity", {}).items()
            )
            if ok:
                t.active = True
                unlocked.append(t.name)
        return unlocked

    def on_dialogue_end(self, resident_name: str, transcript: str) -> list[str]:
        """每次对话结束后调用。返回给玩家看的任务进度消息。"""
        messages = []
        for t in self.tasks:
            if not t.active or t.done:
                continue
            step = t.current_step
            if step is None:
                continue
            stype = step["type"]
            if stype == "talk" and step.get("target") == resident_name:
                t.advance_step()
                messages.append(f"【任务·{t.name}】进度更新：{step.get('hint', '')} ✓")
            elif stype == "talk_count":
                t.talked_to.add(resident_name)
                if len(t.talked_to) >= step.get("count", 3):
                    t.advance_step()
                    messages.append(f"【任务·{t.name}】进度更新：{step.get('hint', '')} ✓")
            elif stype == "semantic":
                done, reason = judge.check_semantic_task(step["check"], transcript)
                if done:
                    t.advance_step()
                    messages.append(f"【任务·{t.name}】进度更新：{step.get('hint', '')} ✓（{reason}）")
            if t.done:
                messages.append(f"🎉 任务完成：{t.name}！")
                messages += self._grant_reward(t)
        for name in self._check_preconditions():
            messages.append(f"📋 新任务解锁：{name}")
        return messages

    def _grant_reward(self, t: TaskState) -> list[str]:
        msgs = []
        reward = t.data.get("reward", {})
        for name, delta in reward.get("affinity", {}).items():
            applied = self.world.residents[name].apply_affinity(delta)
            if applied:
                msgs.append(f"　{name}的关系提升了（+{applied}）")
        if "affinity_all" in reward:
            for r in self.world.residents.values():
                r.apply_affinity(reward["affinity_all"])
            msgs.append(f"　全体住户的关系都略有提升（+{reward['affinity_all']}）")
        return msgs

    def status_lines(self) -> list[str]:
        lines = []
        for t in self.tasks:
            if t.done:
                lines.append(f"✅ {t.name} — 已完成")
            elif t.active:
                hint = t.current_step.get("hint", "") if t.current_step else ""
                lines.append(f"▶ {t.name}（{t.step_index}/{len(t.steps)}）：{hint}")
        return lines or ["（暂无进行中的任务，先和住户们多聊聊吧）"]
