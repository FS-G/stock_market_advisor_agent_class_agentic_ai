class Router:
    """Conditional router after Critic: reads the handoff's target node."""

    def route(self, state):
        return state["handoff"].target_node
