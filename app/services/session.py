"""Session management service."""

import uuid
from pathlib import Path


class SessionService:
    """Manages user sessions backed by filesystem directories."""

    def __init__(self, data_dir: Path) -> None:
        """Initialize with the base data directory."""
        self._data_dir = data_dir

    def create_session(self) -> str:
        """Create a new session with a UUIDv7 identifier.

        Returns:
            The new session ID string.
        """
        session_id = str(uuid.uuid7())
        session_path = self._data_dir / session_id
        session_path.mkdir(parents=True, exist_ok=True)
        return session_id

    def validate_session(self, session_id: str) -> bool:
        """Check whether a session ID is valid and its directory exists.

        Args:
            session_id: The session ID to validate.

        Returns:
            True if the session exists, False otherwise.
        """
        if not session_id:
            return False
        try:
            parsed = uuid.UUID(session_id)
            if parsed.version != 7:
                return False
        except ValueError:
            return False

        # Guard against path traversal
        session_path = (self._data_dir / session_id).resolve()
        if not str(session_path).startswith(str(self._data_dir.resolve())):
            return False

        return session_path.is_dir()

    def get_session_path(self, session_id: str) -> Path:
        """Return the filesystem path for a session directory.

        Args:
            session_id: A valid session ID.

        Returns:
            Path to the session directory.

        Raises:
            ValueError: If the session ID is invalid.
        """
        if not self.validate_session(session_id):
            raise ValueError(f"Invalid session: {session_id!r}")
        return self._data_dir / session_id
