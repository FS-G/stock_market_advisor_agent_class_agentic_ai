import json
import traceback
from datetime import datetime, timezone


class EventStream:
    """Streams real-time agent events (start/running/result/error) over SSE."""

    NODES = {"research", "analyst", "technical", "sentiment", "critic", "reporter"}

    LABELS = {
        "research": "Research Agent",
        "analyst": "Fundamental Analyst",
        "technical": "Technical Analyst",
        "sentiment": "Sentiment Analyst",
        "critic": "Critic Agent",
        "reporter": "Reporter Agent",
    }

    def __init__(self, graph, logger):
        self.__graph = graph
        self.__logger = logger

    async def run(self, query):
        state = {"query": query, "loop_depth": 0, "messages": []}
        yield self.__emit(
            {"type": "start", "label": "Query received", "reason": query, "payload": {"query": query}}
        )
        async for chunk in self.__safe_stream(state):
            yield chunk

    async def __safe_stream(self, state):
        # Streaming boundary: convert any failure into a visible error event
        # (required by the agent-transparency rule) instead of a dropped stream.
        failure = {}
        try:
            async for event in self.__graph.astream_events(state, version="v2"):
                for emitted in self.__handle(event):
                    yield self.__emit(emitted)
        except Exception as error:  # noqa: BLE001 - surfaced to the UI on purpose
            failure = {
                "type": "error",
                "label": "Agent failed",
                "reason": str(error),
                "payload": {"detail": traceback.format_exc()[-1200:]},
            }
        terminal = {
            True: failure,
            False: {"type": "done", "label": "Complete", "reason": "All agents finished."},
        }
        yield self.__emit(terminal[bool(failure)])

    def __handle(self, event):
        name = event.get("name", "")
        is_node = name in self.NODES
        builders = {"on_chain_start": self.__on_start, "on_chain_end": self.__on_end}
        builder = builders.get(event.get("event"), lambda *_: [])
        gate = {True: builder, False: lambda *_: []}[is_node]
        return gate(name, event)

    def __on_start(self, name, event):
        return [
            {
                "type": name,
                "phase": "running",
                "status": "running",
                "label": self.LABELS.get(name, name.capitalize()),
                "reason": "Started working...",
            }
        ]

    def __on_end(self, name, event):
        delta = event.get("data", {}).get("output") or {}
        handoff = delta.get("handoff")
        builders = {
            "research": lambda: self.__research_payload(delta),
            "analyst": lambda: self.__analyst_payload(delta),
            "technical": lambda: self.__technical_payload(delta),
            "sentiment": lambda: self.__sentiment_payload(delta),
            "critic": lambda: self.__critic_payload(delta, handoff),
            "reporter": lambda: {},
        }
        result = {
            "type": name,
            "phase": "result",
            "status": "completed",
            "label": self.LABELS.get(name, name.capitalize()),
            "reason": getattr(handoff, "reason", ""),
            "handoff_to": getattr(handoff, "target_node", ""),
            "payload": builders.get(name, lambda: {})(),
        }
        report = delta.get("report")
        extras = {True: {"report": report}, False: {}}
        result.update(extras[report is not None])
        return [result]

    def __research_payload(self, delta):
        research = delta.get("research_result")
        present = {
            True: lambda: {
                "summary": research.summary,
                "assumptions": research.assumptions,
                "sources": research.sources,
            },
            False: lambda: {},
        }
        return present[research is not None]()

    def __analyst_payload(self, delta):
        fundamental = delta.get("fundamental")
        present = {True: lambda: fundamental.model_dump(), False: lambda: {}}
        return present[fundamental is not None]()

    def __technical_payload(self, delta):
        technical = delta.get("technical_result")
        present = {True: lambda: technical.model_dump(), False: lambda: {}}
        return present[technical is not None]()

    def __sentiment_payload(self, delta):
        sentiment = delta.get("sentiment_result")
        present = {True: lambda: sentiment.model_dump(), False: lambda: {}}
        return present[sentiment is not None]()

    def __critic_payload(self, delta, handoff):
        gap = delta.get("gap_request")
        return {
            "score": getattr(handoff, "payload", {}).get("score"),
            "missing_facts": getattr(gap, "missing_facts", None),
        }

    def __emit(self, event):
        event.setdefault("timestamp", datetime.now(timezone.utc).isoformat())
        self.__logger.log(event)
        return self.__sse(event)

    def __sse(self, obj):
        return f"data: {json.dumps(obj, default=str)}\n\n"
