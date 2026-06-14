from langgraph.graph import END, StateGraph

from schemas.models import ResearchState


class GraphBuilder:
    """Assembles the LangGraph state machine connecting the six agents."""

    def __init__(self, research, analyst, technical, sentiment, critic, reporter, router):
        self.__research = research
        self.__analyst = analyst
        self.__technical = technical
        self.__sentiment = sentiment
        self.__critic = critic
        self.__reporter = reporter
        self.__router = router

    def build(self):
        graph = StateGraph(ResearchState)
        graph.add_node("research", self.__research.run)
        graph.add_node("analyst", self.__analyst.run)
        graph.add_node("technical", self.__technical.run)
        graph.add_node("sentiment", self.__sentiment.run)
        graph.add_node("critic", self.__critic.run)
        graph.add_node("reporter", self.__reporter.run)

        graph.set_entry_point("research")
        graph.add_edge("research", "analyst")
        graph.add_edge("analyst", "technical")
        graph.add_edge("technical", "sentiment")
        graph.add_edge("sentiment", "critic")
        graph.add_conditional_edges(
            "critic",
            self.__router.route,
            {"research": "research", "reporter": "reporter"},
        )
        graph.add_edge("reporter", END)
        return graph.compile()
