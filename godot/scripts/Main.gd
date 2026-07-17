# 主控：程序化搭建公寓地图（色块占位，可日后替换为 Tilemap 素材）、
# 玩家与住户节点、UI，并对接 Python 世界服务器。
extends Node2D

const SERVER_URL := "ws://127.0.0.1:8765"
const INTERACT_DIST := 30.0

# 地点布局（与 data/map.yaml 的地点名一一对应）。俯视平面图，单位：像素。
const LOCATIONS := {
	"公寓外":   {"rect": Rect2(0, 0, 640, 36),    "color": Color(0.32, 0.32, 0.36)},
	"门房":     {"rect": Rect2(8, 44, 92, 84),    "color": Color(0.45, 0.38, 0.30)},
	"庭院":     {"rect": Rect2(108, 44, 420, 204), "color": Color(0.42, 0.52, 0.38)},
	"庭院长椅": {"rect": Rect2(300, 180, 130, 62), "color": Color(0.50, 0.58, 0.42)},
	"花园":     {"rect": Rect2(536, 44, 96, 156),  "color": Color(0.34, 0.55, 0.34)},
	"走廊":     {"rect": Rect2(8, 256, 624, 40),   "color": Color(0.55, 0.50, 0.44)},
	"101室":    {"rect": Rect2(8, 304, 96, 50),    "color": Color(0.58, 0.44, 0.40)},
	"102室":    {"rect": Rect2(112, 304, 96, 50),  "color": Color(0.48, 0.46, 0.55)},
	"103室":    {"rect": Rect2(216, 304, 96, 50),  "color": Color(0.60, 0.52, 0.38)},
	"201室":    {"rect": Rect2(320, 304, 96, 50),  "color": Color(0.44, 0.52, 0.58)},
	"202室":    {"rect": Rect2(424, 304, 96, 50),  "color": Color(0.52, 0.42, 0.52)},
	"203室":    {"rect": Rect2(528, 304, 104, 50), "color": Color(0.40, 0.55, 0.52)},
}
# 位置判定顺序：小区域优先（庭院长椅在庭院内部）
const DETECT_ORDER := ["庭院长椅", "门房", "花园", "101室", "102室", "103室",
	"201室", "202室", "203室", "走廊", "庭院", "公寓外"]

var FONT: SystemFont
var net: NetClient
var player: PlayerNode
var hud: HUD
var dialogue_ui: DialogueUI
var residents: Dictionary = {}       # name -> ResidentNode
var player_name := "小新"

var current_place := "庭院"          # 服务器已确认的位置
var _pending_place := ""             # 等待服务器确认的位置
var _pos_before_change := Vector2.ZERO
var in_dialogue := false

func _ready() -> void:
	FONT = SystemFont.new()
	FONT.font_names = PackedStringArray([
		"Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC", "SimHei", "sans-serif"])

	_build_map()
	_build_player()
	_build_ui()
	_build_net()

func _build_map() -> void:
	var bg := ColorRect.new()
	bg.size = Vector2(640, 360)
	bg.color = Color(0.12, 0.12, 0.14)
	add_child(bg)
	for lname in LOCATIONS:
		var info: Dictionary = LOCATIONS[lname]
		var rect: Rect2 = info["rect"]
		var area := ColorRect.new()
		area.position = rect.position
		area.size = rect.size
		area.color = info["color"]
		add_child(area)
		var label := Label.new()
		label.text = lname
		label.add_theme_font_override("font", FONT)
		label.add_theme_font_size_override("font_size", 9)
		label.add_theme_color_override("font_color", Color(1, 1, 1, 0.55))
		label.position = rect.position + Vector2(4, 2)
		add_child(label)

func _build_player() -> void:
	player = PlayerNode.new()
	player.position = Vector2(320, 140)
	_pos_before_change = player.position
	add_child(player)

func _build_ui() -> void:
	var canvas := CanvasLayer.new()
	add_child(canvas)
	var theme := Theme.new()
	theme.default_font = FONT
	theme.default_font_size = 11
	var ui_root := Control.new()
	ui_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	ui_root.theme = theme
	ui_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	canvas.add_child(ui_root)

	hud = HUD.new()
	hud.build(FONT)
	ui_root.add_child(hud)

	dialogue_ui = DialogueUI.new()
	dialogue_ui.build(FONT)
	dialogue_ui.mouse_filter = Control.MOUSE_FILTER_STOP
	ui_root.add_child(dialogue_ui)
	dialogue_ui.say_submitted.connect(_on_say)
	dialogue_ui.end_requested.connect(_on_end_dialogue_request)

func _build_net() -> void:
	net = NetClient.new()
	add_child(net)
	net.msg_received.connect(_on_msg)
	net.connected_to_server.connect(func(): hud.log_message("[color=#8f8]已连接世界服务器[/color]"))
	net.disconnected_from_server.connect(func(): hud.log_message("[color=#f88]与服务器断开，重连中……先启动 python -m backend.server[/color]"))
	net.connect_to_server(SERVER_URL)

# ---------------- 每帧：位置检测与交互提示 ----------------
func _process(_delta: float) -> void:
	player.frozen = in_dialogue
	if in_dialogue:
		return
	var place := _detect_place(player.position)
	if place == current_place:
		_pos_before_change = player.position
	elif place != _pending_place:
		_pending_place = place
		net.send_msg({"type": "player_move", "place": place})

	var nearest := _nearest_resident()
	if nearest != null and nearest.current_place != "公寓外":
		hud.set_interact_hint("按 E 与 %s 对话" % nearest.resident_name)
		hud._interact.position = Vector2(clampf(nearest.position.x - 40, 4, 500), nearest.position.y - 38)
	else:
		hud.set_interact_hint("")

func _detect_place(pos: Vector2) -> String:
	for lname in DETECT_ORDER:
		if (LOCATIONS[lname]["rect"] as Rect2).has_point(pos):
			return lname
	return "庭院"

func _nearest_resident() -> ResidentNode:
	var best: ResidentNode = null
	var best_d := INF
	for r in residents.values():
		var d: float = player.position.distance_to(r.position)
		if d < INTERACT_DIST and d < best_d:
			best_d = d
			best = r
	return best

# ---------------- 输入 ----------------
func _unhandled_input(event: InputEvent) -> void:
	if not (event is InputEventKey and event.pressed and not event.echo):
		return
	match event.keycode:
		KEY_E:
			if not in_dialogue:
				var r := _nearest_resident()
				if r != null:
					net.send_msg({"type": "dialogue_start", "target": r.resident_name})
		KEY_TAB:
			hud.toggle_panel()
		KEY_F5:
			net.send_msg({"type": "save"})
		KEY_ESCAPE:
			if in_dialogue:
				_on_end_dialogue_request()
		KEY_ENTER, KEY_KP_ENTER:
			if hud.ending_visible:
				hud.hide_ending()

func _on_say(text: String) -> void:
	dialogue_ui.add_player_line(player_name, text)
	dialogue_ui.set_waiting(true)
	net.send_msg({"type": "dialogue_say", "text": text})

func _on_end_dialogue_request() -> void:
	if in_dialogue:
		dialogue_ui.add_system_line("（正在告别……）")
		net.send_msg({"type": "dialogue_end"})

# ---------------- 服务器消息 ----------------
func _on_msg(data: Dictionary) -> void:
	match str(data.get("type", "")):
		"world_state":
			_apply_world_state(data)
		"move_ok":
			current_place = str(data.get("place", current_place))
			_pending_place = ""
		"move_denied":
			player.position = _pos_before_change
			_pending_place = ""
			hud.log_message("[color=#faa]" + str(data.get("reason", "过不去")) + "[/color]")
		"dialogue_started":
			in_dialogue = true
			dialogue_ui.open_dialogue(str(data.get("target", "")), str(data.get("activity", "")))
		"dialogue_denied":
			hud.log_message("[color=#faa]" + str(data.get("reason", "")) + "[/color]")
		"dialogue_reply":
			dialogue_ui.add_partner_line(str(data.get("say", "")), str(data.get("emotion", "平静")))
			var act := str(data.get("action", "stay"))
			if act == "give_item":
				dialogue_ui.add_system_line("（%s递给你一样东西。）" % str(data.get("name", "")))
			elif act == "follow":
				dialogue_ui.add_system_line("（%s表示愿意跟你走。）" % str(data.get("name", "")))
			elif act == "leave":
				dialogue_ui.add_system_line("（%s结束了话题，准备离开。）" % str(data.get("name", "")))
		"dialogue_end":
			in_dialogue = false
			dialogue_ui.close_dialogue()
			var delta := int(data.get("delta", 0))
			var sign := "+" if delta > 0 else ""
			hud.log_message("与%s的对话结束：关系%s%d → %s。%s" % [
				str(data.get("name", "")), sign, delta,
				str(data.get("stage", "")), str(data.get("reason", ""))])
			for m in data.get("task_messages", []):
				hud.log_message("[color=#ffd166]" + str(m) + "[/color]")
		"info":
			hud.log_message(str(data.get("text", "")))
		"social_event":
			_on_social_event(data)
		"ending":
			hud.show_ending(str(data.get("name", "")), str(data.get("text", "")), FONT)

func _on_social_event(data: Dictionary) -> void:
	var a := str(data.get("a", ""))
	var b := str(data.get("b", ""))
	hud.log_message("[color=#b5e48c]💬 【%s】%s 和 %s 聊了起来[/color]" % [
		str(data.get("place", "")), a, b])
	var lines: Array = data.get("lines", [])
	for i in lines.size():
		var ln: Dictionary = lines[i]
		var speaker := str(ln.get("name", ""))
		var say := str(ln.get("say", ""))
		hud.log_message("[color=#b5e48c]　%s：%s[/color]" % [speaker, say])
		if residents.has(speaker):
			var node: ResidentNode = residents[speaker]
			if i == 0:
				node.show_bubble(say, FONT)
			else:
				get_tree().create_timer(2.5).timeout.connect(func():
					if is_instance_valid(node):
						node.show_bubble(say, FONT))

func _apply_world_state(data: Dictionary) -> void:
	hud.set_clock(int(data.get("day", 1)), str(data.get("time", "")), current_place)
	var rlist: Array = data.get("residents", [])
	for rd in rlist:
		var rname := str(rd.get("name", ""))
		if not residents.has(rname):
			var node := ResidentNode.new()
			node.setup(rname, FONT)
			var rect: Rect2 = LOCATIONS.get(str(rd.get("place", "庭院")), LOCATIONS["庭院"])["rect"]
			node.position = rect.get_center()
			add_child(node)
			residents[rname] = node
		var pname := str(rd.get("place", "庭院"))
		var prect: Rect2 = LOCATIONS.get(pname, LOCATIONS["庭院"])["rect"]
		residents[rname].update_state(pname, str(rd.get("emotion", "平静")), prect)
	hud.update_panel(rlist, data.get("tasks", []))
