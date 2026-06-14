import json

from langchain_core.messages import AIMessage

from schemas.models import HandoffMessage, SentimentResult


class SentimentAgent:
    """Market sentiment analyst: news tone, analyst consensus, key narratives."""

    def __init__(self, llm):
        self.__llm = llm

    def run(self, state):
        research = state["research_result"]
        data = self.__gauge(research)
        result = SentimentResult(
            sentiment_label=data.get("sentiment_label", ""),
            sentiment_score=self.__num(data.get("sentiment_score")),
            analyst_consensus=data.get("analyst_consensus", ""),
            news_drivers=data.get("news_drivers", []),
            note=data.get("note", ""),
        )
        handoff = HandoffMessage(
            target_node="critic",
            reason=f"Gauged market sentiment as {result.sentiment_label or 'n/a'}.",
            payload={
                "sentiment_label": result.sentiment_label,
                "sentiment_score": result.sentiment_score,
            },
        )
        return {
            "sentiment_result": result,
            "handoff": handoff,
            "messages": [AIMessage(content="[Sentiment] Market sentiment read complete.")],
        }

    def __gauge(self, research):
        prompt = (
            "You are the Market Sentiment Analyst. From the news, narratives and "
            "analyst commentary in the evidence, judge how the market currently "
            "feels about this stock and what is driving that mood.\n"
            f"Research summary: {research.summary}\n"
            f"Evidence snippets: {research.snippets[:6]}\n"
            "Return JSON: {\"sentiment_label\": \"Positive|Neutral|Negative\", "
            "\"sentiment_score\": float (-1 to 1), \"analyst_consensus\": "
            "\"Strong Buy|Buy|Hold|Sell|Strong Sell\", \"news_drivers\": [str], "
            "\"note\": str}"
        )
        return json.loads(self.__llm.generate(prompt, as_json=True))

    def __num(self, value):
        try:
            return round(float(value), 4)
        except (TypeError, ValueError):
            return None
