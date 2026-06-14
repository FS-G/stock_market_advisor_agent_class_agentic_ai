import sys
from datetime import datetime, timezone


class EventLogger:
    """Prints structured agent events to the terminal in real time."""

    def __init__(self, stream=sys.stdout):
        self.__stream = stream

    def log(self, event):
        stamp = datetime.now(timezone.utc).strftime("%H:%M:%S")
        kind = str(event.get("type", "")).upper().ljust(9)
        label = event.get("label", event.get("type", ""))
        reason = event.get("reason", "")
        handoff = event.get("handoff_to", "")
        arrow = {True: f" -> {handoff}", False: ""}[bool(handoff)]
        print(f"[{stamp}] {kind} | {label} | {reason}{arrow}", file=self.__stream, flush=True)
        return True
