"""文字仿真入口：不依赖 Godot，用于验证 Agent、记忆、裁判与任务系统。
运行：python -m backend.text_sim
"""
from . import endings, judge
from .social import SocialSystem
from .tasks import TaskManager
from .world import World

HELP = """指令：
/look           查看当前位置与在场的人
/go <地点>      移动
/talk <名字>    与住户开始对话（之后直接输入即为发言）
/end            结束当前对话（触发好感度结算与记忆归档）
/wait <分钟>    等待，让游戏时间流逝
/status         所有住户的位置、活动、关系
/tasks          任务列表
/save /load     存档 / 读档
/help           显示本帮助
/quit           退出"""


def main():
    print("=" * 46)
    print("  庭院物语 · 文字仿真原型")
    print("=" * 46)
    name = input("给你的角色起个名字（回车默认「小新」）：").strip() or "小新"
    world = World(player_name=name)
    tasks = TaskManager(world)
    social = SocialSystem(world)
    talking: str | None = None

    print(f"\n第{world.day}天 {world.time_str}，你搬进了这座公寓。输入 /help 查看指令。")
    _look(world)

    while True:
        prompt = f"[第{world.day}天 {world.time_str}|{world.player_place}" + \
                 (f"|对话:{talking}] " if talking else "] ")
        try:
            line = input(prompt).strip()
        except (EOFError, KeyboardInterrupt):
            print("\n再见。")
            break
        if not line:
            continue

        if line.startswith("/"):
            parts = line.split(maxsplit=1)
            cmd, arg = parts[0], (parts[1].strip() if len(parts) > 1 else "")
            if cmd == "/quit":
                print("再见。")
                break
            elif cmd == "/help":
                print(HELP)
            elif cmd == "/look":
                _look(world)
            elif cmd == "/go":
                if talking:
                    print("先 /end 结束对话再移动。")
                    continue
                ok, msg = world.move_player(arg)
                print(msg)
                if ok:
                    _look(world)
            elif cmd == "/talk":
                target = next((r for r in world.present_residents() if r.name == arg), None)
                if not target:
                    print(f"这里没有「{arg}」。在场：{'、'.join(r.name for r in world.present_residents()) or '没有人'}")
                    continue
                talking = target.name
                world.intervention_count += 1
                print(f"你走向{target.name}（正在{target.activity}）。直接输入你想说的话，/end 结束。")
            elif cmd == "/end":
                talking = _end_dialogue(world, tasks, talking)
            elif cmd == "/wait":
                if talking:
                    print("对话中时间是暂停的，先 /end。")
                    continue
                minutes = int(arg) if arg.isdigit() else 30
                crossed = world.advance(minutes)
                print(f"时间来到 第{world.day}天 {world.time_str}。" +
                      ("（新的一天，住户们生成了新日程）" if crossed else ""))
                for _ in range(max(1, minutes // 30)):
                    event = social.maybe_event()
                    if event:
                        print(f"💬 【{event['place']}】{event['a']}和{event['b']}聊了起来——")
                        for ln in event['lines']:
                            print(f"　{ln['name']}：{ln['say']}")
                        for g in event.get('gossip', []):
                            print(f"　🗣 {g}")
                _announce_endings(world)
            elif cmd == "/status":
                for r in world.residents.values():
                    print(f"  {r.name}｜{r.place}｜{r.activity}｜关系：{r.relation_stage}({r.affinity})")
            elif cmd == "/tasks":
                for s in tasks.status_lines():
                    print("  " + s)
            elif cmd == "/save":
                print("已存档 →", world.save())
            elif cmd == "/load":
                print("读档成功。" if world.load() else "没有找到存档。")
                world.sync_schedules()
            else:
                print("未知指令，/help 查看帮助。")
            continue

        # ---------- 非指令输入：对话发言 ----------
        if not talking:
            print("你现在没有在和任何人对话。用 /talk <名字> 开始。")
            continue
        r = world.residents[talking]
        repeated = judge.note_player_line(line)
        present = [x.name for x in world.present_residents() if x.name != r.name]
        try:
            reply = r.talk(line, world.day, world.time_str, present, world.player_name)
        except RuntimeError as e:
            print(f"（网络波动，{r.name}没有听清：{e}）")
            continue
        print(f"　{r.name}[{reply['emotion']}]：{reply['say']}")
        if reply["action"] == "leave":
            print(f"　（{r.name}结束了对话，走开了。）")
            talking = _end_dialogue(world, tasks, talking, repeated_last=repeated)
        elif reply["action"] == "give_item":
            print(f"　（{r.name}递给你一样东西。）")
        elif reply["action"] == "follow":
            print(f"　（{r.name}表示愿意跟你走。）")


def _end_dialogue(world, tasks, talking, repeated_last=False):
    if not talking:
        print("当前没有进行中的对话。")
        return None
    r = world.residents[talking]
    transcript = r.dialogue_transcript(world.player_name)
    r.end_dialogue(world.day, world.time_str, world.player_name)
    delta, reason = judge.judge_dialogue(r, transcript, repeated_last)
    sign = "+" if delta > 0 else ""
    print(f"（对话结束。{r.name}对你的关系变化：{sign}{delta}，现在是「{r.relation_stage}」。{reason}）")
    for msg in tasks.on_dialogue_end(r.name, transcript):
        print(msg)
    world.advance(10)  # 一段对话约耗时10游戏分钟
    _announce_endings(world)
    return None


def _announce_endings(world):
    for e in endings.check_endings(world):
        print("=" * 46)
        print(f"🏆 结局达成：{e['name']}")
        print(e['text'])
        print("=" * 46)


def _look(world):
    loc = world.locations[world.player_place]
    print(f"📍 {world.player_place}：{loc['desc']}")
    present = world.present_residents()
    if present:
        for r in present:
            print(f"　👤 {r.name} 正在{r.activity}")
    else:
        print("　这里没有其他人。")


if __name__ == "__main__":
    main()
