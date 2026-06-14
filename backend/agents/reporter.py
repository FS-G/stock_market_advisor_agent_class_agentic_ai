from langchain_core.messages import AIMessage

from schemas.models import HandoffMessage


class ReporterAgent:
    """Terminal agent: writes the Markdown equity research note and persists it."""

    def __init__(self, llm, store):
        self.__llm = llm
        self.__store = store

    def run(self, state):
        report = self.__write(state)
        self.__store.save({"query": state["query"], "report": report})
        handoff = HandoffMessage(
            target_node="end",
            reason="Final structured research note generated and persisted.",
            payload={"length": len(report)},
        )
        return {
            "report": report,
            "handoff": handoff,
            "messages": [AIMessage(content="[Reporter] Research note ready.")],
        }

    def __write(self, state):
        research = state["research_result"]
        fundamental = state["fundamental"]
        technical = state.get("technical_result")
        sentiment = state.get("sentiment_result")
        prompt = (
            "You are the Reporter Agent. Write a structured Markdown equity research "
            "note with these sections: '## Executive Summary', '## Valuation' (a "
            "Markdown table of intrinsic value, current price, upside %, P/E, PEG, "
            "dividend yield), '## Technical & Sentiment' (trend, momentum, key levels, "
            "sentiment label and analyst consensus), '## Risk Matrix' (a Markdown "
            "table of risk, severity, mitigation), and '## Recommendation' with a "
            "clear BUY / HOLD / SELL call, a target price, and a suggested time "
            "horizon.\n\n"
            f"Decision question: {state['query']}\n"
            f"Research summary: {research.summary}\n"
            f"Assumptions: {research.assumptions}\n"
            f"Fundamentals: {fundamental.model_dump()}\n"
            f"Technical: {technical.model_dump() if technical else {}}\n"
            f"Sentiment: {sentiment.model_dump() if sentiment else {}}\n"
            f"Sources: {research.sources}"
        )
        return self.__llm.generate(prompt)
