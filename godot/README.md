# Godot 前端（阶段 3-4 已实装）

本目录是完整的 Godot 4 工程。当前为**程序化色块场景**（无美术素材依赖）：
地图、人物、UI 全部由脚本生成，跑通后可随时替换为像素 Tilemap 素材。

## 运行步骤

1. 下载 Godot 4.x **免安装 zip 版**（https://godotengine.org/download/windows/
   选 "Godot Engine - Windows x86_64"，解压即用，无需管理员权限）
2. 先启动后端：项目根目录下 `python -m backend.server`（加 `--load` 可读档）
3. 打开 Godot → Import → 选择本目录的 `project.godot` → 打开后按 F5 运行
4. 游戏会自动连接 `ws://127.0.0.1:8765`（断线每 3 秒自动重连）

## 操作

- WASD / 方向键：移动
- E：与附近住户对话（对话中直接打字，Enter 发送，Esc 或"结束"按钮告别）
- Tab：关系 & 任务面板
- F5（游戏内）：存档；关闭客户端时服务器也会自动存档

## 文件

- `scenes/Main.tscn`：最小主场景（只挂 Main.gd，其余全部代码生成）
- `scripts/Main.gd`：地图布局、位置检测、输入、消息分发
- `scripts/NetClient.gd`：WebSocket 客户端（自动重连）
- `scripts/Player.gd` / `Resident.gd`：玩家与住户节点
- `scripts/DialogueUI.gd` / `HUD.gd`：对话框与 HUD

中文渲染使用 SystemFont 回退（微软雅黑/PingFang/Noto CJK），无需字体文件。

## 通信协议（已实装）

服务器 → 客户端：
```json
{"type": "world_state", "day": 1, "time": "08:30", "player_place": "庭院",
 "in_dialogue": null,
 "residents": [{"name": "陈奶奶", "place": "花园", "activity": "浇花",
                "emotion": "平静", "stage": "熟人", "affinity": 35}],
 "tasks": ["▶ 初来乍到（0/1）：与 3 位不同住户各完成一次对话"]}
{"type": "dialogue_started", "target": "陈奶奶", "activity": "浇花"}
{"type": "dialogue_denied", "reason": "..."}
{"type": "dialogue_reply", "name": "陈奶奶", "say": "...", "emotion": "开心", "action": "stay"}
{"type": "dialogue_end", "name": "陈奶奶", "delta": 3, "stage": "熟人",
 "reason": "...", "task_messages": ["..."]}
{"type": "move_ok", "place": "花园"}
{"type": "move_denied", "place": "201室", "reason": "..."}
{"type": "info", "text": "..."}
{"type": "social_event", "a": "陈奶奶", "b": "老周", "place": "庭院长椅",
 "lines": [{"name": "陈奶奶", "say": "..."}, {"name": "老周", "say": "..."}],
 "player_mentioned": true, "gossip": ["陈奶奶的好评影响了老周"]}
{"type": "ending", "id": "beloved_neighbor", "name": "全楼的好邻居", "text": "..."}
```

客户端 → 服务器：
```json
{"type": "player_move", "place": "花园"}
{"type": "dialogue_start", "target": "陈奶奶"}
{"type": "dialogue_say", "text": "..."}
{"type": "dialogue_end"}
{"type": "save"}
```

## 替换美术素材（可选）

推荐 itch.io 的 LimeZu「Modern Interiors」（可商用需署名）或 Kenney.nl
CC0 素材。替换方式：在 Main.tscn 中加入 TileMapLayer 绘制地图，把
`Main.gd` 的 `LOCATIONS` 各 Rect2 对准你画的房间区域即可，其余逻辑不变；
`Player.gd`/`Resident.gd` 中的 ColorRect 换成 AnimatedSprite2D。
