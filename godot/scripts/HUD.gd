# HUD：左上时间、右上操作提示、左下消息日志、Tab 呼出关系&任务面板。
extends Control
class_name HUD

var _clock: Label
var _hint: Label
var _log: RichTextLabel
var _panel: PanelContainer
var _panel_text: RichTextLabel
var _interact: Label
var _log_lines: Array[String] = []
var _ending_panel: PanelContainer
var ending_visible: bool:
	get: return _ending_panel != null and _ending_panel.visible

func build(font: Font) -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE

	_clock = Label.new()
	_clock.position = Vector2(8, 6)
	_clock.add_theme_font_size_override("font_size", 12)
	_clock.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.8))
	_clock.add_theme_constant_override("outline_size", 3)
	add_child(_clock)

	_hint = Label.new()
	_hint.text = "E 对话  Tab 关系/任务  F5 存档"
	_hint.add_theme_font_size_override("font_size", 10)
	_hint.add_theme_color_override("font_color", Color(1, 1, 1, 0.75))
	_hint.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.8))
	_hint.add_theme_constant_override("outline_size", 3)
	_hint.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	_hint.position = Vector2(640 - 210, 6)
	add_child(_hint)

	_interact = Label.new()
	_interact.add_theme_font_size_override("font_size", 11)
	_interact.add_theme_color_override("font_color", Color(1, 0.95, 0.6))
	_interact.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.9))
	_interact.add_theme_constant_override("outline_size", 3)
	_interact.position = Vector2(240, 200)
	add_child(_interact)

	_log = RichTextLabel.new()
	_log.bbcode_enabled = true
	_log.scroll_active = false
	_log.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_log.position = Vector2(8, 236)
	_log.size = Vector2(400, 118)
	_log.add_theme_font_size_override("normal_font_size", 10)
	add_child(_log)

	_panel = PanelContainer.new()
	_panel.position = Vector2(400, 24)
	_panel.size = Vector2(232, 300)
	_panel.visible = false
	add_child(_panel)
	_panel_text = RichTextLabel.new()
	_panel_text.bbcode_enabled = true
	_panel_text.add_theme_font_size_override("normal_font_size", 10)
	_panel.add_child(_panel_text)

func set_clock(day: int, time: String, place: String) -> void:
	_clock.text = "第%d天 %s ｜ %s" % [day, time, place]

func set_interact_hint(text: String) -> void:
	_interact.text = text

func toggle_panel() -> void:
	_panel.visible = not _panel.visible

func update_panel(residents: Array, tasks: Array) -> void:
	var s := "[b]—— 关系 ——[/b]\n"
	for r in residents:
		s += "%s　[color=#ffb703]%s[/color]（%s，%s）\n" % [
			r.get("name", ""), r.get("stage", ""),
			r.get("place", ""), r.get("activity", "")]
	s += "\n[b]—— 任务 ——[/b]\n"
	for t in tasks:
		s += str(t) + "\n"
	_panel_text.text = s

func log_message(text: String) -> void:
	_log_lines.append(text)
	if _log_lines.size() > 6:
		_log_lines = _log_lines.slice(_log_lines.size() - 6)
	_log.text = "\n".join(_log_lines)

func show_ending(title: String, body: String, font: Font) -> void:
	if _ending_panel == null:
		_ending_panel = PanelContainer.new()
		_ending_panel.position = Vector2(120, 90)
		_ending_panel.size = Vector2(400, 180)
		add_child(_ending_panel)
		var vb := VBoxContainer.new()
		vb.name = "VB"
		_ending_panel.add_child(vb)

		var title_label := Label.new()
		title_label.name = "Title"
		title_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		title_label.add_theme_font_override("font", font)
		title_label.add_theme_font_size_override("font_size", 14)
		vb.add_child(title_label)

		var body_text := RichTextLabel.new()
		body_text.name = "Body"
		body_text.bbcode_enabled = true
		body_text.size_flags_vertical = Control.SIZE_EXPAND_FILL
		body_text.add_theme_font_override("normal_font", font)
		body_text.add_theme_font_size_override("normal_font_size", 11)
		vb.add_child(body_text)

		var tip := Label.new()
		tip.name = "Tip"
		tip.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		tip.add_theme_font_override("font", font)
		tip.add_theme_font_size_override("font_size", 10)
		tip.modulate = Color(1, 1, 1, 0.7)
		vb.add_child(tip)

	var vb2 := _ending_panel.get_node("VB")
	(vb2.get_node("Title") as Label).text = "🏆 结局达成：" + title
	(vb2.get_node("Body") as RichTextLabel).text = "\n" + body
	(vb2.get_node("Tip") as Label).text = "（按 Enter 继续游戏——公寓的生活还在继续）"
	_ending_panel.visible = true

func hide_ending() -> void:
	if _ending_panel != null:
		_ending_panel.visible = false
