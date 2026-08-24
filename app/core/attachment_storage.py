"""Private local storage for validated attachment content."""

from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from app.core.config import Settings
from app.core.exceptions import ApplicationError, NotFoundError


@dataclass(frozen=True, slots=True)
class ValidatedFile:
    content: bytes
    mime_type: str
    suffix: str


class AttachmentStorage:
    """Keep attachment content outside public web roots with opaque server names."""

    _SIGNATURES: tuple[tuple[bytes, str, str], ...] = (
        (b"%PDF-", "application/pdf", ".pdf"),
        (b"\x89PNG\r\n\x1a\n", "image/png", ".png"),
        (b"\xff\xd8\xff", "image/jpeg", ".jpg"),
        (b"GIF87a", "image/gif", ".gif"),
        (b"GIF89a", "image/gif", ".gif"),
    )

    def __init__(self, settings: Settings) -> None:
        self.root = settings.attachment_storage_dir
        self.max_size_bytes = settings.attachment_max_size_bytes

    def validate(self, content: bytes) -> ValidatedFile:
        if not content:
            raise ApplicationError("Uploaded file is empty", code="ATTACHMENT_EMPTY_FILE")
        if len(content) > self.max_size_bytes:
            raise ApplicationError(
                "Uploaded file exceeds the configured size limit", code="ATTACHMENT_TOO_LARGE"
            )
        for signature, mime_type, suffix in self._SIGNATURES:
            if content.startswith(signature):
                return ValidatedFile(content=content, mime_type=mime_type, suffix=suffix)
        if len(content) >= 12 and content.startswith(b"RIFF") and content[8:12] == b"WEBP":
            return ValidatedFile(content=content, mime_type="image/webp", suffix=".webp")
        raise ApplicationError(
            "Unsupported or invalid file content", code="ATTACHMENT_UNSUPPORTED_CONTENT"
        )

    def save(self, file: ValidatedFile) -> tuple[str, str]:
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        stored_name = f"{uuid4().hex}{file.suffix}"
        destination = self.root / stored_name
        temporary = self.root / f".{stored_name}.tmp"
        try:
            temporary.write_bytes(file.content)
            temporary.replace(destination)
        finally:
            temporary.unlink(missing_ok=True)
        return stored_name, stored_name

    def path_for(self, stored_name: str) -> Path:
        candidate = (self.root / stored_name).resolve()
        if candidate.parent != self.root:
            raise NotFoundError("Attachment content not found", code="ATTACHMENT_CONTENT_NOT_FOUND")
        return candidate

    def delete(self, stored_name: str) -> None:
        self.path_for(stored_name).unlink(missing_ok=True)

    def stage_delete(self, stored_name: str) -> Path | None:
        source = self.path_for(stored_name)
        if not source.exists():
            return None
        staged = self.root / f".{uuid4().hex}.delete"
        source.replace(staged)
        return staged

    def restore_staged_delete(self, stored_name: str, staged: Path | None) -> None:
        if staged is not None and staged.exists():
            staged.replace(self.path_for(stored_name))

    @staticmethod
    def finalize_staged_delete(staged: Path | None) -> None:
        if staged is not None:
            staged.unlink(missing_ok=True)
