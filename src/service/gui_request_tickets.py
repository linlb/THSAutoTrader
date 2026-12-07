"""给可恢复的 GUI 请求绑定一次性执行凭证。"""

import threading
import time
from dataclasses import dataclass
from uuid import uuid4


OPERATIONS = frozenset(("balance", "position", "F12"))
PROTOCOL = "gui-ticket-v1"
START_TIMEOUT = 30
PROOF_RETENTION = 15 * 60
MAX_TICKETS = 512


@dataclass
class GuiRequest:
    operation: str
    deadline: float
    app_path: str
    proof_expires_at: float
    state: str = "pending"
    f12_launch: bool = False


class GuiRequestTickets:
    def __init__(self):
        self._lock = threading.Lock()
        self._requests = {}

    def reserve(self, operation, app_path):
        with self._lock:
            now = time.monotonic()
            self._requests = {
                ticket: entry for ticket, entry in self._requests.items()
                if entry.state == "running" or entry.proof_expires_at > now
            }
            if len(self._requests) >= MAX_TICKETS:
                return None
            ticket = uuid4().hex
            deadline = now + START_TIMEOUT
            self._requests[ticket] = GuiRequest(operation, deadline, app_path, deadline + PROOF_RETENTION)
            return ticket

    # 认领、完成和查证均由调用方在同一把 GUI 锁内执行。
    def claim(self, ticket, operation, app_path):
        with self._lock:
            entry = self._requests.get(ticket)
            if (entry is None or entry.operation != operation or entry.app_path != app_path or
                    entry.state != "pending" or entry.deadline <= time.monotonic()):
                return None
            entry.state = "running"
            return entry

    def finish(self, entry, f12_launch):
        with self._lock:
            entry.state = "finished"
            entry.f12_launch = f12_launch
            entry.proof_expires_at = time.monotonic() + PROOF_RETENTION

    def state(self, ticket, operation, app_path):
        with self._lock:
            entry = self._requests.get(ticket)
            if entry is None or entry.operation != operation or entry.app_path != app_path:
                return "unknown"
            now = time.monotonic()
            if entry.proof_expires_at <= now:
                return "unknown"
            state = entry.state
            if state == "pending" and entry.deadline <= now:
                state = "expired"
            if state == "finished" and operation == "F12" and not entry.f12_launch:
                return "unknown"
            # 页面持续核验期间保留已知结果。执行截止时间和单次使用限制保持原值。
            if state in ("finished", "expired"):
                entry.proof_expires_at = now + PROOF_RETENTION
            return state
