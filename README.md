# 庭院物语 · LLM Courtyard

一个多智能体角色扮演游戏：玩家生活在一座公寓/庭院中，5~8 位住户各由一个独立的
LLM 会话驱动，拥有各自的人设、记忆、日程与关系。玩家可以完成任务、经营与住户的
关系，也可以袖手旁观，看住户们自行发展。

- 前端：Godot 4（2D 像素俯视，`godot/` 目录，阶段 3 接入）
- 后端：Python（世界服务器 + Agent + 裁判，`backend/` 目录）
- 模型：云 API，OpenAI 兼容接口（默认智谱 GLM-Flash，裁判可切 DeepSeek）

## 当前进度

| 阶段 | 内容 | 状态 |
|---|---|---|
| 1 | 单住户对话 + 记忆 + 好感度裁判（文字原型） | ✅ 已完成 |
| 2 | 多住户 + 时间系统 + 日程引擎 + 任务系统（文字仿真） | ✅ 已完成 |
| 3 | Godot 场景：地图 / 玩家移动 / 住户移动（程序化色块版） | ✅ 已完成 |
| 4 | WebSocket 打通前后端，对话 UI，关系 HUD | ✅ 已完成 |
| 5 | 住户间自主互动 + 八卦传播 + 双结局判定 | ✅ 已完成 |

## 快速开始（可视化游戏）

```bash
pip install -r requirements.txt
copy .env.example .env      # 填入 API Key
python -m backend.server    # 启动世界服务器（--load 读档）
# 然后用 Godot 4（免安装 zip 版）打开 godot/project.godot，按 F5 运行
```
详见 `godot/README.md`。

## 快速开始（文字仿真）

```bash
# 1. 安装依赖（建议虚拟环境）
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt

# 2. 配置 API Key
copy .env.example .env        # Windows（Linux/Mac 用 cp）
# 编辑 .env，填入智谱 API Key（https://open.bigmodel.cn 免费注册）

# 3. 运行文字仿真
python -m backend.text_sim
```

### 仿真内指令

```
/look               查看当前位置和在场的人
/go <地点>          移动（如 /go 花园）
/talk <名字>        与住户开始对话（之后直接打字即为发言）
/end                结束当前对话（触发好感度结算）
/wait <分钟>        让游戏时间流逝（住户会按日程移动）
/status             查看所有住户的位置、活动与关系
/tasks              查看任务列表与进度
/save  /load        存档 / 读档（saves/save.json）
/quit               退出
```

## 配置模型

`.env` 中每个"角色"可以独立指定模型与服务商（全部 OpenAI 兼容）：

- `DIALOGUE_*`：住户对话（高频，建议免费的 glm-4-flash）
- `JUDGE_*`：好感度裁判 / 导演（低频，建议 deepseek-chat，也可先用 glm）
- `SUMMARY_*`：记忆摘要 / 日记（高频但短，建议 glm-4-flash）

## 推送到 GitHub

见 `scripts/GIT_PUSH_指南.md`（含公司电脑免安装 PortableGit 方案）。

## 目录结构

```
backend/    Python 世界服务器与 Agent 逻辑
data/       住户人设、地图、任务（YAML，可自由改编）
docs/       架构设计文档
godot/      Godot 4 工程（阶段 3）
scripts/    git 推送脚本与指南
saves/      运行期生成的存档（已 gitignore）
```
