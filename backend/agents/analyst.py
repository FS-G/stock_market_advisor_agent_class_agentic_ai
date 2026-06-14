import json
import math

from langchain_core.messages import AIMessage

from schemas.models import FundamentalResult, HandoffMessage


class AnalystAgent:
    """Fundamental analyst: DCF valuation, multiples, risks, with self-reflection."""

    def __init__(self, llm, reflection_passes=1):
        self.__llm = llm
        self.__reflection_passes = max(0, reflection_passes)

    def run(self, state):
        research = state["research_result"]
        metrics = self.__valuation(research.assumptions)
        risks = self.__risks(research, metrics)
        risks, note = self.__reflect(research, metrics, risks)
        result = FundamentalResult(
            intrinsic_value=metrics["intrinsic_value"],
            current_price=metrics["current_price"],
            upside_pct=metrics["upside_pct"],
            pe_ratio=metrics["pe_ratio"],
            peg_ratio=metrics["peg_ratio"],
            dividend_yield=metrics["dividend_yield"],
            price_to_book=metrics["price_to_book"],
            valuation_verdict=metrics["valuation_verdict"],
            risks=risks,
            reflection_note=note,
            metrics=metrics,
        )
        handoff = HandoffMessage(
            target_node="technical",
            reason="Built DCF valuation and multiples, then reflected on the thesis.",
            payload={
                "intrinsic_value": metrics["intrinsic_value"],
                "upside_pct": metrics["upside_pct"],
                "valuation_verdict": metrics["valuation_verdict"],
            },
        )
        return {
            "fundamental": result,
            "handoff": handoff,
            "messages": [AIMessage(content="[Analyst] Fundamental valuation complete.")],
        }

    def __valuation(self, a):
        price = float(a.get("current_price", 100.0))
        eps = float(a.get("eps", 5.0))
        growth = float(a.get("earnings_growth_rate", 0.10))
        rate = float(a.get("discount_rate", 0.10))
        terminal = float(a.get("terminal_growth_rate", 0.025))
        years = int(a.get("projection_years", 10))
        fcf = float(a.get("fcf_per_share", max(eps, 0.01)))
        dividend = float(a.get("dividend_per_share", 0.0))
        book = float(a.get("book_value_per_share", max(price * 0.3, 0.01)))

        intrinsic = self.__dcf(fcf, growth, rate, terminal, years)
        upside = (intrinsic - price) / price if price else None
        pe = price / eps if eps else None
        peg = (pe / (growth * 100)) if (pe and growth > 0) else None
        return {
            "intrinsic_value": self.__clean(intrinsic),
            "current_price": round(price, 2),
            "upside_pct": self.__clean(upside),
            "pe_ratio": self.__clean(pe),
            "peg_ratio": self.__clean(peg),
            "dividend_yield": self.__clean(dividend / price if price else None),
            "price_to_book": self.__clean(price / book if book else None),
            "valuation_verdict": self.__verdict(upside),
        }

    def __dcf(self, fcf, growth, rate, terminal, years):
        # Discount projected per-share free cash flow plus a Gordon-growth
        # terminal value; guard against rate <= terminal_growth.
        spread = max(rate - terminal, 1e-4)
        flow = fcf
        present = 0.0
        for year in range(1, years + 1):
            flow *= 1 + growth
            present += flow / ((1 + rate) ** year)
        terminal_value = flow * (1 + terminal) / spread
        present += terminal_value / ((1 + rate) ** years)
        return present

    def __verdict(self, upside):
        if upside is None or math.isnan(upside) or math.isinf(upside):
            return "Insufficient data"
        bands = [(0.15, "Undervalued"), (-0.15, "Fairly valued")]
        for threshold, label in bands:
            if upside >= threshold:
                return label
        return "Overvalued"

    def __clean(self, value):
        if value is None:
            return None
        invalid = math.isnan(value) or math.isinf(value)
        return {True: None, False: round(float(value), 4)}[invalid]

    def __risks(self, research, metrics):
        prompt = (
            "You are the Fundamental Analyst. Identify exactly the top 3 risks for "
            "this equity investment, covering valuation, business/competitive, and "
            "macro/market risk. Use this data:\n"
            f"Assumptions: {research.assumptions}\n"
            f"Valuation metrics: {metrics}\n"
            "Return JSON: {\"risks\": [{\"risk\": str, \"severity\": "
            "\"High|Medium|Low\", \"mitigation\": str}]}"
        )
        return json.loads(self.__llm.generate(prompt, as_json=True)).get("risks", [])

    def __reflect(self, research, metrics, risks):
        note = ""
        for _ in range(self.__reflection_passes):
            prompt = (
                "You are the Fundamental Analyst reflecting critically on your own "
                "valuation before publishing it. Challenge your assumptions: are the "
                "growth and discount rates defensible? Is the intrinsic value or the "
                "risk list missing anything important? Then return a refined view.\n"
                f"Assumptions: {research.assumptions}\n"
                f"Valuation metrics: {metrics}\n"
                f"Current risks: {risks}\n"
                "Return JSON: {\"reflection\": str (2-3 sentences on what you "
                "reconsidered and your confidence), \"risks\": [{\"risk\": str, "
                "\"severity\": \"High|Medium|Low\", \"mitigation\": str}]}"
            )
            data = json.loads(self.__llm.generate(prompt, as_json=True))
            risks = data.get("risks") or risks
            note = data.get("reflection", note)
        return risks, note
