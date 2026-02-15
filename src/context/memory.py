"""External memory store for archived context."""

import json
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

from ..utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class MemoryEntry:
    """A single entry in external memory."""

    key: str
    summary: str
    full_content: str
    timestamp: float
    relevance_score: float = 0.5
    task_id: str = ""
    metadata: dict = field(default_factory=dict)


class ExternalMemory:
    """Persistent store for archived tool outputs and findings.

    Uses simple keyword matching for retrieval (no vector search for MVP).
    Automatically persists to disk on each store operation.
    """

    def __init__(self, storage_path: Path | None = None) -> None:
        self._store: dict[str, MemoryEntry] = {}
        self._counter: int = 0
        self._storage_path = storage_path or Path(".output/memory.json")
        self._load_from_disk()

    def store(
        self,
        content: str,
        summary: str = "",
        task_id: str = "",
        metadata: dict | None = None,
        timestamp: float | None = None,
    ) -> str:
        """Store content in external memory.

        Args:
            content: Full content to archive.
            summary: Short summary for retrieval display.
            task_id: Associated task ID.
            metadata: Additional metadata.
            timestamp: Event timestamp.

        Returns:
            Memory key for later retrieval.
        """
        self._counter += 1
        key = f"mem_{self._counter:04d}"

        if not summary:
            summary = content[:200] + ("..." if len(content) > 200 else "")

        entry = MemoryEntry(
            key=key,
            summary=summary,
            full_content=content,
            timestamp=timestamp or time.time(),
            task_id=task_id,
            metadata=metadata or {},
        )

        self._store[key] = entry
        self._save_to_disk()
        logger.debug("memory_stored", key=key, task_id=task_id, summary_len=len(summary))
        return key

    def retrieve(self, query: str, top_k: int = 3) -> str:
        """Retrieve relevant memories using keyword matching.

        Args:
            query: Search query.
            top_k: Maximum number of results.

        Returns:
            Formatted string of matching memories.
        """
        if not self._store:
            return ""

        query_words = set(query.lower().split())
        scored: list[tuple[float, MemoryEntry]] = []

        for entry in self._store.values():
            content_words = set(entry.summary.lower().split())
            overlap = len(query_words & content_words)
            if overlap > 0:
                score = overlap / max(len(query_words), 1)
                scored.append((score, entry))

        scored.sort(key=lambda x: x[0], reverse=True)
        top = scored[:top_k]

        if not top:
            return ""

        lines = []
        for score, entry in top:
            lines.append(f"[{entry.key}] (task: {entry.task_id}) {entry.summary}")

        return "\n".join(lines)

    def get(self, key: str) -> str | None:
        """Get full content by memory key.

        Args:
            key: Memory key.

        Returns:
            Full content or None if not found.
        """
        entry = self._store.get(key)
        return entry.full_content if entry else None

    @property
    def size(self) -> int:
        """Number of entries in memory."""
        return len(self._store)

    def _save_to_disk(self) -> None:
        """Persist memory store to disk as JSON."""
        try:
            self._storage_path.parent.mkdir(parents=True, exist_ok=True)
            data = {
                "counter": self._counter,
                "entries": {k: asdict(v) for k, v in self._store.items()},
            }
            with open(self._storage_path, "w") as f:
                json.dump(data, f, indent=2)
            logger.debug("memory_saved", path=str(self._storage_path), entries=len(self._store))
        except Exception as e:
            logger.warning("memory_save_failed", error=str(e))

    def _load_from_disk(self) -> None:
        """Load memory store from disk if exists."""
        if not self._storage_path.exists():
            return
        try:
            with open(self._storage_path) as f:
                data = json.load(f)
            self._counter = data.get("counter", 0)
            entries_data = data.get("entries", {})
            for key, entry_dict in entries_data.items():
                self._store[key] = MemoryEntry(**entry_dict)
            logger.info(
                "memory_loaded",
                path=str(self._storage_path),
                entries=len(self._store),
                counter=self._counter,
            )
        except Exception as e:
            logger.warning("memory_load_failed", error=str(e))
