# 玩家角色：WASD/方向键自由移动。对话或输入框聚焦时由 Main 冻结。
extends Node2D
class_name PlayerNode

const SPEED := 110.0
var frozen := false
var world_bounds := Rect2(4, 4, 632, 352)

func _ready() -> void:
	var body := ColorRect.new()
	body.size = Vector2(10, 14)
	body.position = Vector2(-5, -7)
	body.color = Color(1.0, 0.95, 0.8)
	add_child(body)
	var head := ColorRect.new()
	head.size = Vector2(6, 4)
	head.position = Vector2(-3, -11)
	head.color = Color(0.35, 0.25, 0.2)
	add_child(head)

func _process(delta: float) -> void:
	if frozen:
		return
	var dir := Vector2.ZERO
	if Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_UP):
		dir.y -= 1
	if Input.is_physical_key_pressed(KEY_S) or Input.is_physical_key_pressed(KEY_DOWN):
		dir.y += 1
	if Input.is_physical_key_pressed(KEY_A) or Input.is_physical_key_pressed(KEY_LEFT):
		dir.x -= 1
	if Input.is_physical_key_pressed(KEY_D) or Input.is_physical_key_pressed(KEY_RIGHT):
		dir.x += 1
	if dir != Vector2.ZERO:
		position += dir.normalized() * SPEED * delta
		position.x = clampf(position.x, world_bounds.position.x, world_bounds.end.x)
		position.y = clampf(position.y, world_bounds.position.y, world_bounds.end.y)
