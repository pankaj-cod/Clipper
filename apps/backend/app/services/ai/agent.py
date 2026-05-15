"""
LangGraph AI editing agent for Clipper.
"""
from __future__ import annotations

from typing import Any, TypedDict

import structlog
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langgraph.graph import END, StateGraph

from app.core.config import settings

logger = structlog.get_logger(__name__)

SYSTEM_PROMPT = """You are Clipper, an expert AI video editor.
You receive a video project timeline (JSON) and a natural-language editing instruction.
You produce a JSON diff of operations to apply to the timeline.

Operations:
  - trim_clip:   { clip_id, start, end }
  - cut:         { clip_id, at_time }
  - merge:       { clip_ids: [id1, id2] }
  - add_caption: { clip_id, start, end, text }
  - remove_clip: { clip_id }
  - reorder:     { from_index, to_index }
  - adjust_speed:{ clip_id, factor }

Always return a JSON object:
{
  "reasoning": "...",
  "operations": [ ... ]
}
"""


class AgentState(TypedDict):
    instruction: str
    timeline: dict
    messages: list
    result: dict | None


class ClipperAgent:
    """
    LangGraph-based AI editing agent.
    Uses an LLM to parse instructions and produce timeline operations.
    """

    def __init__(self):
        self._llm = None
        self._graph = None

    def _get_llm(self):
        if self._llm is None:
            if settings.OPENAI_API_KEY:
                from langchain_openai import ChatOpenAI
                self._llm = ChatOpenAI(
                    model="gpt-4o-mini",
                    api_key=settings.OPENAI_API_KEY,
                    temperature=0.1,
                )
            elif settings.ANTHROPIC_API_KEY:
                from langchain_anthropic import ChatAnthropic
                self._llm = ChatAnthropic(
                    model="claude-3-haiku-20240307",
                    api_key=settings.ANTHROPIC_API_KEY,
                    temperature=0.1,
                )
            else:
                raise RuntimeError("No LLM API key configured (OPENAI_API_KEY or ANTHROPIC_API_KEY)")
        return self._llm

    def _build_graph(self) -> StateGraph:
        builder = StateGraph(AgentState)
        builder.add_node("parse_instruction", self._parse_instruction)
        builder.add_node("generate_operations", self._generate_operations)
        builder.set_entry_point("parse_instruction")
        builder.add_edge("parse_instruction", "generate_operations")
        builder.add_edge("generate_operations", END)
        return builder.compile()

    def _parse_instruction(self, state: AgentState) -> AgentState:
        messages = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=f"Timeline:\n{state['timeline']}\n\nInstruction: {state['instruction']}"),
        ]
        state["messages"] = messages
        return state

    def _generate_operations(self, state: AgentState) -> AgentState:
        import json
        llm = self._get_llm()
        response: AIMessage = llm.invoke(state["messages"])
        content = response.content
        try:
            result = json.loads(content)
        except json.JSONDecodeError:
            # Try to extract JSON from markdown code block
            import re
            match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", content, re.DOTALL)
            result = json.loads(match.group(1)) if match else {"reasoning": content, "operations": []}

        state["result"] = result
        logger.info("agent.operations", n=len(result.get("operations", [])))
        return state

    def run(self, instruction: str, timeline: dict) -> dict:
        if self._graph is None:
            self._graph = self._build_graph()

        initial_state: AgentState = {
            "instruction": instruction,
            "timeline": timeline,
            "messages": [],
            "result": None,
        }
        final_state = self._graph.invoke(initial_state)
        return final_state["result"]
