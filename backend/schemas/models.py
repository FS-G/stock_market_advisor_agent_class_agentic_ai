from typing import Annotated, Optional, TypedDict

from langgraph.graph.message import add_messages
from pydantic import BaseModel, Field


class HandoffMessage(BaseModel):
    """Explicit handoff every agent emits naming its successor node."""

    target_node: str
    reason: str
    payload: dict = Field(default_factory=dict)
    loop_depth: int = 0


class ResearchResult(BaseModel):
    summary: str = ""
    assumptions: dict = Field(default_factory=dict)
    sources: list[str] = Field(default_factory=list)
    snippets: list[str] = Field(default_factory=list)


class FundamentalResult(BaseModel):
    intrinsic_value: Optional[float] = None
    current_price: Optional[float] = None
    upside_pct: Optional[float] = None
    pe_ratio: Optional[float] = None
    peg_ratio: Optional[float] = None
    dividend_yield: Optional[float] = None
    price_to_book: Optional[float] = None
    valuation_verdict: str = ""
    risks: list[dict] = Field(default_factory=list)
    reflection_note: str = ""
    metrics: dict = Field(default_factory=dict)


class TechnicalResult(BaseModel):
    trend: str = ""
    momentum_score: Optional[float] = None
    support_level: Optional[float] = None
    resistance_level: Optional[float] = None
    signals: list[dict] = Field(default_factory=list)
    note: str = ""


class SentimentResult(BaseModel):
    sentiment_label: str = ""
    sentiment_score: Optional[float] = None
    analyst_consensus: str = ""
    news_drivers: list[str] = Field(default_factory=list)
    note: str = ""


class GapRequest(BaseModel):
    missing_facts: list[str] = Field(default_factory=list)
    note: str = ""


class DocumentInfo(BaseModel):
    source: str
    chunks: int = 0


class AnalyzeRequest(BaseModel):
    query: str


class ResearchState(TypedDict, total=False):
    query: str
    research_result: Optional[ResearchResult]
    fundamental: Optional[FundamentalResult]
    technical_result: Optional[TechnicalResult]
    sentiment_result: Optional[SentimentResult]
    gap_request: Optional[GapRequest]
    handoff: Optional[HandoffMessage]
    report: Optional[str]
    loop_depth: int
    messages: Annotated[list, add_messages]
