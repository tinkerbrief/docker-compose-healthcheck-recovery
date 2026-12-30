"""Pure, bounded decision policy; no Docker access or external dependency."""
from dataclasses import dataclass

@dataclass
class Policy:
    threshold: int = 3
    cooldown: float = 12.0
    cap: int = 2
    consecutive: int = 0
    attempts: int = 0
    last_attempt: float | None = None

    def __post_init__(self):
        if self.threshold < 1 or self.cooldown < 0 or self.cap < 1:
            raise ValueError("invalid policy")

    def observe(self, now, status, dependency, running=True):
        if not running or status != "unhealthy" or dependency != "healthy":
            self.consecutive = 0
            return "skip_dependency" if dependency != "healthy" else "observe"
        self.consecutive += 1
        if self.attempts >= self.cap:
            return "cap"
        if self.consecutive < self.threshold:
            return "observe"
        if self.last_attempt is not None and now - self.last_attempt < self.cooldown:
            return "cooldown"
        self.attempts += 1
        self.last_attempt = now
        self.consecutive = 0
        return "restart"
