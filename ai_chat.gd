
extends Control

const API_URL = "http://127.0.0.1:8000/chat"
const MAX_HISTORY = 10

const ASTRA_COLOR = Color("#7DD3FC")
const USER_COLOR = Color("#FFFFFF")
const ERROR_COLOR = Color("#F87171")

@onready var chat_history: RichTextLabel = $ChatPanel/MarginContainer/VBoxContainer/ChatHistory
@onready var message_input: LineEdit = $ChatPanel/MarginContainer/VBoxContainer/HBoxContainer/MessageInput
@onready var send_button: Button = $ChatPanel/MarginContainer/VBoxContainer/HBoxContainer/SendButton
@onready var http_request: HTTPRequest = $HTTPRequest

var is_waiting: bool = false

# Conversation memory
var conversation_history: Array = []
var pending_message: String = ""


# =========================
# INITIALIZATION
# =========================

func _ready() -> void:

	chat_history.clear()
	chat_history.scroll_following = true
	message_input.max_length = 500

	add_message(
		"ASTRA",
		"Welcome, Commander! How can I assist you today?",
		ASTRA_COLOR
	)

	send_button.pressed.connect(_on_send_pressed)
	message_input.text_submitted.connect(_on_text_submitted)
	http_request.request_completed.connect(_on_request_completed)

	http_request.timeout = 30.0

	message_input.grab_focus()


# =========================
# SEND MESSAGE
# =========================

func _on_send_pressed() -> void:

	if is_waiting:
		return

	var message = message_input.text.strip_edges()

	if message.is_empty():
		return

	pending_message = message

	add_message("You", message, USER_COLOR)

	message_input.clear()

	set_loading(true)

	var headers = [
		"Content-Type: application/json"
	]

	var body = JSON.stringify({
		"message": message,
		"history": conversation_history
	})

	var error = http_request.request(
		API_URL,
		headers,
		HTTPClient.METHOD_POST,
		body
	)

	if error != OK:

		handle_error(
			"Unable to send your message, Commander. Please try again."
		)


func _on_text_submitted(_text: String) -> void:

	_on_send_pressed()


# =========================
# HANDLE SERVER RESPONSE
# =========================

func _on_request_completed(
	result: int,
	response_code: int,
	_headers: PackedStringArray,
	body: PackedByteArray
) -> void:

	# Network timeout
	if result == HTTPRequest.RESULT_TIMEOUT:

		handle_error(
			"Connection timed out, Commander. Please try again."
		)

		return

	# Server unavailable
	if result == HTTPRequest.RESULT_CANT_CONNECT:

		handle_error(
			"ASTRA is currently offline. Please check the server."
		)

		return

	# Other connection errors
	if result != HTTPRequest.RESULT_SUCCESS:

		handle_error(
			"Connection failed, Commander. Please check your network."
		)

		return

	# Parse server response
	var data = JSON.parse_string(
		body.get_string_from_utf8()
	)

	# Handle HTTP errors
	if response_code != 200:

		handle_http_error(response_code, data)

		return

	# Validate successful response
	if not (data is Dictionary):

		handle_error(
			"Invalid response from ASTRA."
		)

		return

	if not data.has("reply"):

		handle_error(
			"ASTRA returned an invalid response."
		)

		return

	if not (data["reply"] is String):

		handle_error(
			"ASTRA returned an invalid message."
		)

		return

	var reply: String = str(data["reply"]).strip_edges()

	if reply.is_empty():

		handle_error(
			"ASTRA returned an empty response. Please try again."
		)

		return

	# Display ASTRA response
	add_message(
		"ASTRA",
		reply,
		ASTRA_COLOR
	)

	# Save conversation memory
	save_conversation(pending_message, reply)

	# Optional cache information for debugging
	if data.get("cached", false):

		print("ASTRA: Cached response received.")

	else:

		print("ASTRA: AI response received.")

	pending_message = ""

	set_loading(false)


# =========================
# CONVERSATION MEMORY
# =========================

func save_conversation(
	user_message: String,
	assistant_reply: String
) -> void:

	conversation_history.append({
		"role": "user",
		"content": user_message
	})

	conversation_history.append({
		"role": "assistant",
		"content": assistant_reply.left(4000)
	})

	# Keep the last five exchanges
	while conversation_history.size() > MAX_HISTORY:

		conversation_history.pop_front()


# =========================
# HTTP ERROR HANDLING
# =========================

func handle_http_error(
	response_code: int,
	data: Variant
) -> void:

	var detail: String = ""

	if data is Dictionary:

		if data.get("detail") is String:

			detail = str(data["detail"])

	match response_code:

		400:

			handle_error(
				"Invalid message, Commander. Please try again."
			)

		422:

			handle_error(
				"Your message could not be processed."
			)

		429:

			if not detail.is_empty():

				handle_error(detail)

			else:

				handle_error(
					"Too many messages, Commander. Please wait before trying again."
				)

		502:

			handle_error(
				"ASTRA is unable to reach the AI service. Please try again."
			)

		503:

			handle_error(
				"ASTRA is temporarily unavailable. Please try again later."
			)

		504:

			handle_error(
				"ASTRA is taking too long to respond. Please try again."
			)

		_:

			handle_error(
				"Something went wrong, Commander. Error (" +
				str(response_code) + ")."
			)


# =========================
# GENERAL ERROR HANDLING
# =========================

func handle_error(error_message: String) -> void:

	add_message(
		"ASTRA",
		error_message,
		ERROR_COLOR
	)

	# Restore the player's message for retry
	message_input.text = pending_message

	pending_message = ""

	set_loading(false)

	message_input.caret_column = message_input.text.length()


# =========================
# LOADING STATE
# =========================

func set_loading(loading: bool) -> void:

	is_waiting = loading

	send_button.disabled = loading

	message_input.editable = not loading

	if loading:

		send_button.text = "Thinking..."

		message_input.placeholder_text = "ASTRA is thinking..."

	else:

		send_button.text = "Send"

		message_input.placeholder_text = "Type your message..."

		message_input.grab_focus()


# =========================
# DISPLAY CHAT MESSAGES
# =========================

func add_message(
	sender: String,
	message: String,
	color: Color
) -> void:

	chat_history.push_color(color)

	chat_history.push_bold()

	chat_history.add_text(sender + ": ")

	chat_history.pop()

	chat_history.pop()

	if color == ERROR_COLOR:

		chat_history.push_color(ERROR_COLOR)

		chat_history.add_text(message + "\n\n")

		chat_history.pop()

	else:

		chat_history.add_text(message + "\n\n")
