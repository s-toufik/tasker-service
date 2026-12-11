MAX_RESPONSE_BYTES: int = 1024 * 1024
MAX_STORED_OUTPUT_BYTES: int = 256 * 1024
PREVIEW_CHARACTERS: int = 4096
TABLE_NAME_PATTERN: str = r"[a-z_][a-z0-9_]*(\.[a-z_][a-z0-9_]*)?"
NOTIFICATION_EVENT_TYPE: str = "notification.requested"
TURN_OPTIONS_URI: str = "https://github.com/s-toufik/agent-runtime/a2a/turn-options/v1"
AUTO_APPROVE_KEY: str = f"{TURN_OPTIONS_URI}/autoApprove"
CODE_INPUT_NAME: str = "input"
