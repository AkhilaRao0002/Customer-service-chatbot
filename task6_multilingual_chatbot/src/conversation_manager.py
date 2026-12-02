
import re
from datetime import datetime, timezone

from .config import (
    ACTIVE_LANGUAGES,
    CONTEXT_MESSAGE_LIMIT,
)


# ---------------------------------------------------------
# CONVERSATION MANAGER
# ---------------------------------------------------------

class ConversationManager:
    """
    Maintains conversation context, language changes,
    multiple requests and explicit customer corrections.
    """

    CORRECTION_MARKERS = [
        "actually",
        "correction",
        "i mean",
        "i meant",
        "sorry",
        "rather",
        "to clarify",
        "nahi mera matlab",
        "illa",
        "kaadu",
    ]

    REQUEST_SEPARATORS = re.compile(
    r";|\n+|(?<!\w)(?:"
    r"also|additionally|another thing|one more thing|"
    r"इसके अलावा|एक और बात|एक अन्य बात|"
    r"ಇನ್ನೊಂದು ವಿಷಯ|ಮತ್ತೊಂದು ವಿಷಯ|ಇದಲ್ಲದೆ|"
    r"ఇంకో విషయం|మరో విషయం|అదనంగా|"
    r"अपरं च"
    r")(?!\w)",
    re.IGNORECASE,
)

    def __init__(self, context_limit=None):
        configured_limit = (
            context_limit
            if context_limit is not None
            else CONTEXT_MESSAGE_LIMIT
        )

        if configured_limit < 10:
            raise ValueError(
                "Conversation context must retain at least 10 messages."
            )

        self.context_limit = configured_limit
        self.messages = []
        self.current_language = "en"
        self.language_history = ["en"]
        self.corrections = []
        self.requests = []

    # -----------------------------------------------------
    # MESSAGE MANAGEMENT
    # -----------------------------------------------------

    def add_message(
        self,
        role,
        content,
        language=None,
        normalized_content=None,
    ):
        """Add a customer or assistant message to the history."""

        if role not in {"user", "assistant", "system"}:
            raise ValueError("Unsupported conversation role.")

        if not isinstance(content, str) or not content.strip():
            raise ValueError("Message content cannot be empty.")

        if language is not None:
            if language not in ACTIVE_LANGUAGES:
                raise ValueError("Unsupported conversation language.")

            self.set_language(language)

        message = {
            "role": role,
            "content": content,
            "normalized_content": (
                normalized_content
                if normalized_content is not None
                else content
            ),
            "language": self.current_language,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

        self.messages.append(message)

        if role == "user":
            self.requests.extend(
                self.split_multiple_requests(content)
            )

            correction = self.detect_correction(content)

            if correction["is_correction"]:
                correction["previous_user_message"] = (
                    self.get_previous_user_message()
                )
                self.corrections.append(correction)

        return message

    def get_context(self, limit=None):
        """Return the most recent conversation messages."""

        requested_limit = (
            limit if limit is not None else self.context_limit
        )

        if requested_limit < 1:
            raise ValueError("Context limit must be positive.")

        return self.messages[-requested_limit:]

    def get_context_text(self, limit=None):
        """Build a readable transcript for an LLM prompt."""

        lines = []

        for message in self.get_context(limit):
            lines.append(
                f'{message["role"].capitalize()}: '
                f'{message["normalized_content"]}'
            )

        return "\n".join(lines)

    def get_previous_user_message(self):
        """Find the preceding customer message."""

        for message in reversed(self.messages[:-1]):
            if message["role"] == "user":
                return message["content"]

        return None

    # -----------------------------------------------------
    # LANGUAGE SWITCHING
    # -----------------------------------------------------

    def set_language(self, language):
        """Update the active conversation language."""

        if language not in ACTIVE_LANGUAGES:
            raise ValueError("Unsupported conversation language.")

        if language != self.current_language:
            self.current_language = language
            self.language_history.append(language)

        return self.current_language

    def get_language_history(self):
        """Return languages used in this conversation."""

        return list(self.language_history)

    # -----------------------------------------------------
    # MULTIPLE REQUEST DETECTION
    # -----------------------------------------------------

    @classmethod
    def split_multiple_requests(cls, message):
        """
        Split clearly separated requests.

        Conservative splitting avoids breaking ordinary sentences
        containing words such as 'and'.
        """

        if not isinstance(message, str) or not message.strip():
            return []

        parts = cls.REQUEST_SEPARATORS.split(message)

        return [
            part.strip(" \t\r\n.,")
            for part in parts
            if part.strip(" \t\r\n.,")
        ]

    # -----------------------------------------------------
    # CORRECTION DETECTION
    # -----------------------------------------------------

    @classmethod
    def detect_correction(cls, message):
        """Identify explicit correction language."""

        if not isinstance(message, str) or not message.strip():
            return {
                "is_correction": False,
                "marker": None,
                "corrected_content": None,
            }

        lowered = message.lower()

        for marker in cls.CORRECTION_MARKERS:
            pattern = re.compile(
                r"\b" + re.escape(marker) + r"\b",
                re.IGNORECASE,
            )

            match = pattern.search(lowered)

            if match:
                corrected_content = message[match.end():].strip(
                    " \t:,-."
                )

                return {
                    "is_correction": bool(corrected_content),
                    "marker": marker,
                    "corrected_content": (
                        corrected_content or None
                    ),
                }

        return {
            "is_correction": False,
            "marker": None,
            "corrected_content": None,
        }

    def get_corrections(self):
        """Return recorded customer corrections."""

        return list(self.corrections)

    # -----------------------------------------------------
    # CONVERSATION SUMMARY
    # -----------------------------------------------------

    def get_summary(self):
        """
        Build a structured summary suitable for session persistence.

        The summary retains recent context and explicit corrections.
        """

        recent_messages = self.get_context()

        return {
            "message_count": len(self.messages),
            "current_language": self.current_language,
            "languages_used": self.get_language_history(),
            "recent_messages": [
                {
                    "role": message["role"],
                    "content": message["content"],
                    "language": message["language"],
                }
                for message in recent_messages
            ],
            "recent_requests": self.requests[-10:],
            "corrections": self.get_corrections(),
        }

    # -----------------------------------------------------
    # EXPORT AND RESTORE
    # -----------------------------------------------------

    def export_state(self):
        """Export conversation state for persistent storage."""

        return {
            "context_limit": self.context_limit,
            "messages": list(self.messages),
            "current_language": self.current_language,
            "language_history": self.get_language_history(),
            "corrections": self.get_corrections(),
            "requests": list(self.requests),
        }

    @classmethod
    def restore_state(cls, state):
        """Restore a conversation from previously exported state."""

        if not isinstance(state, dict):
            raise ValueError("Invalid conversation state.")

        manager = cls(
            context_limit=state.get(
                "context_limit",
                CONTEXT_MESSAGE_LIMIT,
            )
        )

        language = state.get("current_language", "en")

        if language not in ACTIVE_LANGUAGES:
            raise ValueError("Saved conversation language is invalid.")

        manager.messages = state.get("messages", [])
        manager.current_language = language

        language_history = state.get(
            "language_history",
            ["en"],
        )

        if not isinstance(language_history, list) or any(
            item not in ACTIVE_LANGUAGES
            for item in language_history
        ):
            raise ValueError("Saved language history is invalid.")

        manager.language_history = language_history or [language]
        manager.corrections = state.get("corrections", [])
        manager.requests = state.get("requests", [])

        return manager
