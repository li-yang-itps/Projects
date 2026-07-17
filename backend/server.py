"""WebSocket 世界服务器（阶段 4）。
运行：python -m backend.server [--load]
协议见 godot/README.md。所有 LLM 调用在线程池中执行，不阻塞时钟循环。
"""
import argparse
import asyncio
import json

import websockets

from . import config, endings, judge
from .social import SocialSystem
from .tasks import TaskManager
from .world import World

HOST, PORT = "127.0.0.1", 8765
TICK_REAL_SECONDS = 1.0
BROADCAST_EVERY_TICKS = 2


class GameServer:
    def __init__(self, load_save: bool):
        self.world = World()
        self.tasks = TaskManager(self.world)
        if load_save and self.world.load():
            print("已读取存档。")
        self.world.sync_schedules()
        self.social = SocialSystem(self.world)
        self.dialogue_target: str | None = None
        self._minute_carry = 0.0
        self._since_social = 0
        self._ws = None
        self._repeated_flag = False

    # ---------------- 出站消息 ----------------
    async def send(self, obj: dict):
        if self._ws is not None:
            try:
                await self._ws.send(json.dumps(obj, ensure_ascii=False))
            except websockets.ConnectionClosed:
                pass

    def world_state(self) -> dict:
        return {
            "type": "world_state",
            "day": self.world.day,
            "time": self.world.time_str,
            "player_place": self.world.player_place,
            "in_dialogue": self.dialogue_target,
            "residents": [
                {"name": r.name, "place": r.place, "activity": r.activity,
                 "emotion": r.emotion, "stage": r.relation_stage, "affinity": r.affinity}
                for r in self.world.residents.values()
            ],
            "tasks": self.tasks.status_lines(),
            "endings": self.world.endings_reached,
        }

    async def info(self, text: str):
        await self.send({"type": "info", "text": text})

    # ---------------- 时钟循环 ----------------
    async def tick_loop(self):
        tick = 0
        loop = asyncio.get_event_loop()
        while True:
            await asyncio.sleep(TICK_REAL_SECONDS)
            tick += 1
            if self.dialogue_target is None:          # 对话中时间暂停
                self._minute_carry += config.TIME_SCALE / 60.0
                mins = int(self._minute_carry)
                if mins:
                    self._minute_carry -= mins
                    day_before = self.world.day
                    # 跨天结算含 LLM 调用（日记+日程），放入线程池
                    crossed = await loop.run_in_executor(None, self.world.advance, mins)
                    if crossed:
                        await self.info(f"🌅 第{self.world.day}天开始了，住户们有了新的安排。")
                        await self._check_endings()
                    self._since_social += mins
                    if self._since_social >= 30:
                        self._since_social = 0
                        event = await loop.run_in_executor(None, self.social.maybe_event)
                        if event:
                            await self.send(event)
                            for g in event.get("gossip", []):
                                await self.info("🗣 " + g)
            if tick % BROADCAST_EVERY_TICKS == 0:
                await self.send(self.world_state())

    # ---------------- 入站消息处理 ----------------
    async def handle(self, msg: dict):
        mtype = msg.get("type")
        if mtype == "player_move":
            await self._on_move(str(msg.get("place", "")))
        elif mtype == "dialogue_start":
            await self._on_dialogue_start(str(msg.get("target", "")))
        elif mtype == "dialogue_say":
            await self._on_dialogue_say(str(msg.get("text", "")))
        elif mtype == "dialogue_end":
            await self._end_dialogue()
        elif mtype == "save":
            path = self.world.save()
            await self.info(f"💾 已存档（{path}）")

    async def _on_move(self, dest: str):
        if dest not in self.world.locations:
            await self.send({"type": "move_denied", "place": dest, "reason": "没有这个地方"})
            return
        owner = self.world.locations[dest].get("private")
        if owner and self.world.residents[owner].place != dest:
            await self.send({"type": "move_denied", "place": dest,
                             "reason": f"这是{owner}的房间，主人不在，不能进去"})
            return
        self.world.player_place = dest
        await self.send({"type": "move_ok", "place": dest})
        await self.send(self.world_state())

    async def _on_dialogue_start(self, target: str):
        r = self.world.residents.get(target)
        if r is None or self.dialogue_target is not None:
            await self.send({"type": "dialogue_denied", "reason": "现在无法开始对话"})
            return
        if r.place == "公寓外":
            await self.send({"type": "dialogue_denied", "reason": f"{target}正在外面忙，不在公寓里"})
            return
        if r.place != self.world.player_place:
            await self.send({"type": "dialogue_denied", "reason": f"{target}不在你附近"})
            return
        self.dialogue_target = target
        self.world.intervention_count += 1
        await self.send({"type": "dialogue_started", "target": target,
                         "activity": r.activity})

    async def _on_dialogue_say(self, text: str):
        if not self.dialogue_target or not text.strip():
            return
        r = self.world.residents[self.dialogue_target]
        self._repeated_flag = judge.note_player_line(text) or self._repeated_flag
        present = [x.name for x in self.world.present_residents() if x.name != r.name]
        loop = asyncio.get_event_loop()
        try:
            reply = await loop.run_in_executor(
                None, r.talk, text, self.world.day, self.world.time_str,
                present, self.world.player_name)
        except RuntimeError as e:
            await self.info(f"（网络波动，{r.name}没听清：{e}）")
            return
        await self.send({"type": "dialogue_reply", "name": r.name, **reply})
        if reply["action"] == "leave":
            await self._end_dialogue()

    async def _end_dialogue(self):
        if not self.dialogue_target:
            return
        r = self.world.residents[self.dialogue_target]
        name, self.dialogue_target = r.name, None
        transcript = r.dialogue_transcript(self.world.player_name)
        repeated, self._repeated_flag = self._repeated_flag, False

        def settle():
            """归档记忆 → 裁判 → 任务判定（全部阻塞调用，跑在线程池）。"""
            if not transcript:
                return 0, "", []
            r.end_dialogue(self.world.day, self.world.time_str, self.world.player_name)
            delta, reason = judge.judge_dialogue(r, transcript, repeated)
            msgs = self.tasks.on_dialogue_end(name, transcript)
            return delta, reason, msgs

        loop = asyncio.get_event_loop()
        delta, reason, task_msgs = await loop.run_in_executor(None, settle)
        # 一段对话约消耗 10 游戏分钟（可能触发跨天结算，同样放线程池）
        await loop.run_in_executor(None, self.world.advance, 10)
        await self.send({"type": "dialogue_end", "name": name, "delta": delta,
                         "stage": r.relation_stage, "reason": reason,
                         "task_messages": task_msgs})
        await self.send(self.world_state())
        await self._check_endings()

    async def _check_endings(self):
        for e in endings.check_endings(self.world):
            await self.send({"type": "ending", "id": e["id"],
                             "name": e["name"], "text": e["text"]})

    # ---------------- 连接管理 ----------------
    async def client_handler(self, ws):
        if self._ws is not None:
            await ws.close(reason="已有客户端连接")
            return
        self._ws = ws
        print("Godot 客户端已连接。")
        await self.send(self.world_state())
        await self.info(f"欢迎来到公寓，{self.world.player_name}。靠近住户按 E 开始对话。")
        try:
            async for raw in ws:
                try:
                    msg = json.loads(raw)
                except json.JSONDecodeError:
                    continue
                await self.handle(msg)
        except websockets.ConnectionClosed:
            pass
        finally:
            print("客户端断开。自动存档中……")
            self.dialogue_target = None
            self.world.save()
            self._ws = None


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--load", action="store_true", help="启动时读取存档")
    args = parser.parse_args()

    server = GameServer(load_save=args.load)
    asyncio.create_task(server.tick_loop())
    async with websockets.serve(server.client_handler, HOST, PORT):
        print(f"世界服务器已启动 ws://{HOST}:{PORT} ，等待 Godot 连接……")
        print("（现在可以打开 Godot 工程并运行游戏）")
        await asyncio.Future()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n服务器已关闭。")
