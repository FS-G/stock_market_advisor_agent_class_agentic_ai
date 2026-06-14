import json

from langchain_core.messages import AIMessage

from schemas.models import HandoffMessage, ResearchResult


class ResearchAgent:
    """Gathers equity evidence from Qdrant RAG + Tavily; handles Critic re-entry."""

    def __init__(self, retriever, searcher, llm, max_gap_searches=4):
        self.__retriever = retriever
        self.__searcher = searcher
        self.__llm = llm
        self.__max_gap_searches = max_gap_searches

    def run(self, state):
        has_gap = state.get("gap_request") is not None
        modes = {True: self.__reentry, False: self.__first_pass}
        return modes[has_gap](state)

    def __first_pass(self, state):
        query = state["query"]
        chunks = self.__retriever.retrieve(query)
        web = self.__searcher.search(self.__broad_query(query))
        result = self.__synthesize(query, chunks, web, [], None)
        return self.__emit(result, "Completed initial research from RAG + live market web.", False)

    def __reentry(self, state):
        gap = state["gap_request"]
        query = state["query"]
        facts = gap.missing_facts[: self.__max_gap_searches]
        focus = " ".join(facts)
        chunks = self.__retriever.retrieve(focus)
        web = self.__search_gaps(facts)
        result = self.__synthesize(
            query, chunks, web, gap.missing_facts, state.get("research_result")
        )
        return self.__emit(result, "Filled the specific evidence gaps Critic requested.", True)

    def __search_gaps(self, facts):
        suffix = " stock earnings valuation analyst 2026"
        queries = [f"{fact}{suffix}" for fact in facts]
        nested = [self.__searcher.search(query) for query in queries]
        flat = [hit for batch in nested for hit in batch]
        return list({hit["url"]: hit for hit in flat}.values())

    def __broad_query(self, query):
        return (
            f"{query} 2025 2026 stock price earnings EPS revenue P/E ratio "
            "free cash flow analyst price target guidance latest quarter results"
        )

    def __synthesize(self, query, chunks, web, missing, prior):
        prompt = self.__prompt(query, self.__context(chunks, web), missing, prior)
        data = json.loads(self.__llm.generate(prompt, as_json=True))
        prior_assumptions = getattr(prior, "assumptions", {})
        merged = {**prior_assumptions, **data.get("assumptions", {})}
        sources = [chunk["source"] for chunk in chunks] + [item["url"] for item in web]
        snippets = [chunk["text"][:300] for chunk in chunks] + [
            item["content"][:300] for item in web
        ]
        return ResearchResult(
            summary=data.get("summary", ""),
            assumptions=merged,
            sources=sources,
            snippets=snippets,
        )

    def __context(self, chunks, web):
        rag = "\n\n".join(f"[RAG {c['source']}] {c['text']}" for c in chunks)
        live = "\n\n".join(f"[WEB {w['url']}] {w['content']}" for w in web)
        return f"{rag}\n\n{live}"

    def __prompt(self, query, context, missing, prior):
        gaps = "\n".join(f"- {fact}" for fact in missing)
        prior_note = f"Prior assumptions to refine: {getattr(prior, 'assumptions', {})}"
        return (
            "You are the Research Agent for a stock-market investment decision.\n"
            f"Decision question: {query}\n\n"
            f"Evidence context:\n{context}\n\n"
            f"{prior_note}\n"
            f"Specifically missing facts to prioritise:\n{gaps}\n\n"
            "Extract concrete numeric inputs for an equity valuation model. "
            "Return JSON with keys 'summary' (string, 3-5 sentences on the company, "
            "business, and the bull/bear case) and 'assumptions' (object) where "
            "assumptions includes: ticker (string), current_price, eps, revenue, "
            "revenue_growth_rate (decimal), earnings_growth_rate (decimal), "
            "fcf_per_share, shares_outstanding, discount_rate (decimal), "
            "terminal_growth_rate (decimal), projection_years, dividend_per_share, "
            "book_value_per_share. "
            "Base values on the evidence; use reasonable current-market estimates "
            "where evidence is thin, and keep all monetary values in USD."
        )

    def __emit(self, result, reason, clear_gap):
        handoff = HandoffMessage(
            target_node="analyst",
            reason=reason,
            payload={"assumptions": result.assumptions, "source_count": len(result.sources)},
        )
        update = {
            "research_result": result,
            "handoff": handoff,
            "messages": [AIMessage(content=f"[Research] {reason}")],
        }
        cleanup = {True: {"gap_request": None}, False: {}}
        update.update(cleanup[clear_gap])
        return update
