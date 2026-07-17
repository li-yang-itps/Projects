# WebSocket 客户端封装。连接 Python 世界服务器，收发 JSON 消息。
extends Node
class_name NetClient

signal msg_received(data: Dictionary)
signal connected_to_server
signal disconnected_from_server

var _ws := WebSocketPeer.new()
var _was_open := false
var _url := ""
var _retry_timer := 0.0

func connect_to_server(url: String) -> void:
	_url = url
	_ws.connect_to_url(url)

func _process(delta: float) -> void:
	_ws.poll()
	var state := _ws.get_ready_state()
	if state == WebSocketPeer.STATE_OPEN:
		if not _was_open:
			_was_open = true
			connected_to_server.emit()
		while _ws.get_available_packet_count() > 0:
			var text := _ws.get_packet().get_string_from_utf8()
			var data = JSON.parse_string(text)
			if typeof(data) == TYPE_DICTIONARY:
				msg_received.emit(data)
	elif state == WebSocketPeer.STATE_CLOSED:
		if _was_open:
			_was_open = false
			disconnected_from_server.emit()
		# 每 3 秒自动重连
		_retry_timer += delta
		if _retry_timer >= 3.0 and _url != "":
			_retry_timer = 0.0
			_ws = WebSocketPeer.new()
			_ws.connect_to_url(_url)

func send_msg(d: Dictionary) -> void:
	if _ws.get_ready_state() == WebSocketPeer.STATE_OPEN:
		_ws.send_text(JSON.stringify(d))
