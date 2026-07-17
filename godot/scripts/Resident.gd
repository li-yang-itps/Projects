# 住户精灵：色块小人 + 名牌 + 情绪，收到新位置时平滑移动过去。
extends Node2D
class_name ResidentNode

var resident_name := ""
var current_place := ""
var _name_label: Label
var _emotion_label: Label
var _tween: Tween
var _bubble: Label
var _bubble_seq := 0

const EMOTION_MARK := {
	"平静": "", "开心": "♪", "难过": "…", "生气": "!!",
	"尴尬": ";;", "好奇": "?", "感动": "❤",
}

func setup(p_name: String, font: Font) -> void:
	resident_name = p_name
	var hue := fposmod(float(p_name.hash()) * 0.61803, 1.0)
	var body := ColorRect.new()
	body.size = Vector2(10, 14)
	body.position = Vector2(-5, -7)
	body.color = Color.from_hsv(hue, 0.55, 0.9)
	add_child(body)
	var head := ColorRect.new()
	head.size = Vector2(6, 4)
	head.position = Vector2(-3, -11)
	head.color = Color.from_hsv(hue, 0.3, 0.35)
	add_child(head)

	_name_label = Label.new()
	_name_label.text = p_name
	_name_label.add_theme_font_override("font", font)
	_name_label.add_theme_font_size_override("font_size", 9)
	_name_label.add_theme_color_override("font_color", Color(1, 1, 1))
	_name_label.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.8))
	_name_label.add_theme_constant_override("outline_size", 3)
	_name_label.position = Vector2(-20, -26)
	_name_label.size = Vector2(40, 12)
	_name_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	add_child(_name_label)

	_emotion_label = Label.new()
	_emotion_label.add_theme_font_override("font", font)
	_emotion_label.add_theme_font_size_override("font_size", 9)
	_emotion_label.add_theme_color_override("font_color", Color(1, 0.9, 0.4))
	_emotion_label.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.8))
	_emotion_label.add_theme_constant_override("outline_size", 3)
	_emotion_label.position = Vector2(6, -14)
	add_child(_emotion_label)

func update_state(place: String, emotion: String, place_rect: Rect2) -> void:
	_emotion_label.text = EMOTION_MARK.get(emotion, "")
	if place == current_place:
		return
	current_place = place
	# 在目标区域内取一个带随机偏移的落点
	var target := Vector2(
		place_rect.position.x + 14 + randf() * maxf(place_rect.size.x - 28, 1.0),
		place_rect.position.y + 18 + randf() * maxf(place_rect.size.y - 28, 1.0),
	)
	if _tween and _tween.is_valid():
		_tween.kill()
	_tween = create_tween()
	var dur: float = clampf(position.distance_to(target) / 90.0, 0.4, 4.0)
	_tween.tween_property(self, "position", target, dur)

# 头顶临时气泡（住户间自主交谈用），duration 秒后自动消失
func show_bubble(text: String, font: Font, duration := 4.5) -> void:
	if _bubble == null:
		_bubble = Label.new()
		_bubble.add_theme_font_override("font", font)
		_bubble.add_theme_font_size_override("font_size", 9)
		_bubble.add_theme_color_override("font_color", Color(1, 1, 1))
		_bubble.add_theme_color_override("font_outline_color", Color(0.1, 0.1, 0.2, 0.95))
		_bubble.add_theme_constant_override("outline_size", 4)
		_bubble.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		_bubble.size = Vector2(120, 30)
		_bubble.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		add_child(_bubble)
	if text.length() > 30:
		text = text.substr(0, 30) + "…"
	_bubble.text = text
	_bubble.position = Vector2(-60, -44)
	_bubble.visible = true
	_bubble_seq += 1
	var seq := _bubble_seq
	get_tree().create_timer(duration).timeout.connect(func():
		if _bubble_seq == seq and _bubble != null:
			_bubble.visible = false)
