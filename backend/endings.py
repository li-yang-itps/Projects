"""结局判定（阶段5）。结局达成后游戏可继续（沙盒式），每个结局只宣告一次。"""

ENDINGS = [
    {
        "id": "beloved_neighbor",
        "name": "全楼的好邻居",
        "text": "公寓里的每一位住户都把你当成了可以交心的朋友。傍晚的庭院长椅上，"
                "总有人给你留着位置。这座公寓，已经是你的家了。",
    },
    {
        "id": "quiet_observer",
        "name": "旁观者",
        "text": "两个星期过去了，你几乎没有介入住户们的生活。但你看到了：争执与和解、"
                "深夜的灯与清晨的问候。生活自己会生长，你是它安静的见证者。",
    },
]


def check_endings(world) -> list[dict]:
    """返回本次新达成的结局列表（并记入 world.endings_reached）。"""
    newly = []
    reached = set(world.endings_reached)

    if "beloved_neighbor" not in reached:
        if all(r.affinity >= 70 for r in world.residents.values()):
            newly.append(ENDINGS[0])

    if "quiet_observer" not in reached:
        if world.day >= 15 and world.intervention_count < 5:
            newly.append(ENDINGS[1])

    for e in newly:
        world.endings_reached.append(e["id"])
    return newly
