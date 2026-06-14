import json

from langchain_core.messages import AIMessage

from schemas.models import HandoffMessage, TechnicalResult


class TechnicalAnalystAgent:
    """Technical analyst: reads price action, trend, momentum and key levels."""

    def __init__(self, llm):
        self.__llm = llm

    def run(self, state):
        research = state["research_result"]
        data = self.__assess(research)
        result = TechnicalResult(
            trend=data.get("trend", ""),
            momentum_score=self.__num(data.get("momentum_score")),
            support_level=self.__num(data.get("support_level")),
            resistance_level=self.__num(data.get("resistance_level")),
            signals=data.get("signals", []),
            note=data.get("note", ""),
        )
        handoff = HandoffMessage(
            target_node="sentiment",
            reason=f"Assessed price trend ({result.trend or 'n/a'}) and key levels.",
            payload={"trend": result.trend, "momentum_score": result.momentum_score},
        )
        return {
            "technical_result": result,
            "handoff": handoff,
            "messages": [AIMessage(content="[Technical] Price/trend analysis complete.")],
        }

    def __assess(self, research):
        prompt = (
            "You are the Technical Analyst. Based on the price level, recent action "
            "and any momentum cues in the evidence, judge the stock's technical "
            "posture. Reason about trend, momentum, and likely support/resistance "
            "even if exact chart data is sparse.\n"
            f"Research summary: {research.summary}\n"
            f"Assumptions: {research.assumptions}\n"
            "Return JSON: {\"trend\": \"Bullish|Bearish|Neutral\", "
            "\"momentum_score\": float (-1 to 1), \"support_level\": float, "
            "\"resistance_level\": float, \"signals\": [{\"indicator\": str, "
            "\"reading\": str, \"signal\": \"Buy|Sell|Hold\"}], \"note\": str}"
        )
        return json.loads(self.__llm.generate(prompt, as_json=True))

    def __num(self, value):
        try:
            return round(float(value), 4)
        except (TypeError, ValueError):
            return None
