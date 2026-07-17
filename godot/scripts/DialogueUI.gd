# 对话界面：底部面板，自由文本输入。Enter 发送，Esc 结束对话。
extends PanelContainer
class_name DialogueUI

signal say_submitted(text: String)
signal end_requested

var _history: RichTextLabel
var _input: LineEdit
var _title: Label
var _waiting := false
var _partner := ""

func build(font: Font) -> void:
	set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	offset_top = -128
	offset_left = 8
	offset_right = -8
	offset_bottom = -6
	visible = false

	var vbox := VBoxContainer.new()
	add_child(vbox)

	_title = Label.new()
	_title.add_theme_font_size_override("font_size", 11)
	vbox.add_child(_title)

	_history = RichTextLabel.new()
	_history.bbcode_enabled = true
	_history.scroll_following = true
	_history.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_history.add_theme_font_size_override("normal_font_size", 11)
	vbox.add_child(_history)

	var hbox := HBoxContainer.new()
	vbox.add_child(hbox)

	_input = LineEdit.new()
	_input.placeholder_text = "想说什么就直接打字…（Enter 发送，Esc 结束对话）"
	_input.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_input.add_theme_font_size_override("font_size", 11)
	_input.text_submitted.connect(_on_submit)
	_input.gui_input.connect(_on_input_gui)
	hbox.add_child(_input)

	var send_btn := Button.new()
	send_btn.text = "发送"
	send_btn.add_theme_font_size_override("font_size", 11)
	send_btn.pressed.connect(func(): _on_submit(_input.text))
	hbox.add_child(send_btn)

	var end_btn := Button.new()
	end_btn.text = "结束"
	end_btn.add_theme_font_size_override("font_size", 11)
	end_btn.pressed.connect(func(): end_requested.emit())
	hbox.add_child(end_btn)

func open_dialogue(partner: String, activity: String) -> void:
	_partner = partner
	_waiting = false
	_title.text = "与 %s 对话中（TA正在%s）" % [partner, activity]
	_history.clear()
	_input.text = ""
	visible = true
	_input.grab_focus()

func close_dialogue() -> void:
	visible = false
	_partner = ""

func add_player_line(player_name: String, text: String) -> void:
	_history.append_text("[color=#8ecae6]%s：[/color]%s\n" % [player_name, text])

func add_partner_line(text: String, emotion: String) -> void:
	var emo := "" if emotion == "平静" else "（%s）" % emotion
	_history.append_text("[color=#ffb703]%s%s：[/color]%s\n" % [_partner, emo, text])
	set_waiting(false)

func add_system_line(text: String) -> void:
	_history.append_text("[color=#999999]%s[/color]\n" % text)

func set_waiting(w: bool) -> void:
	_waiting = w
	_input.editable = not w
	if w:
		_history.append_text("[color=#666666]……[/color]\n")
	else:
		_input.grab_focus()

func _on_submit(text: String) -> void:
	text = text.strip_edges()
	if text == "" or _waiting:
		return
	_input.text = ""
	say_submitted.emit(text)

func _on_input_gui(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and event.keycode == KEY_ESCAPE:
		end_requested.emit()
		accept_event()
