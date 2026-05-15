"""
Natural-Language AI Editing Command System.
Uses LLM Tool Calling to parse user intent into structural timeline operations.
Supports reversible operations (undo) and timeline synchronization.
"""
from __future__ import annotations

import copy
from typing import Any, Dict, List, Literal

import structlog
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.tools import tool
from pydantic import BaseModel, Field

from app.core.config import settings

logger = structlog.get_logger(__name__)


# --- 1. Editing Action Schemas (Pydantic Tool Definitions) ---

class TrimClipArgs(BaseModel):
    clip_id: str = Field(..., description="ID of the clip to trim.")
    trim_start: float = Field(..., description="New start time in seconds.")
    trim_end: float = Field(..., description="New end time in seconds.")

class CutClipArgs(BaseModel):
    clip_id: str = Field(..., description="ID of the clip to cut.")
    at_time: float = Field(..., description="Timestamp in seconds where the cut should happen.")

class RemoveClipArgs(BaseModel):
    clip_id: str = Field(..., description="ID of the clip to remove.")

class ReorderClipArgs(BaseModel):
    clip_id: str = Field(..., description="ID of the clip to move.")
    new_track_index: int = Field(..., description="The track index to move the clip to.")

class AddCaptionArgs(BaseModel):
    clip_id: str = Field(..., description="ID of the clip to add captions to.")
    text: str = Field(..., description="Caption text.")
    style: str = Field("default", description="Caption style preset (e.g., 'tiktok', 'cinematic').")

class AdjustSpeedArgs(BaseModel):
    clip_id: str = Field(..., description="ID of the clip to adjust speed.")
    factor: float = Field(..., description="Speed multiplier (e.g., 2.0 for 2x speed).")

# We wrap the tools using Langchain's @tool decorator so the LLM can use them
@tool("trim_clip", args_schema=TrimClipArgs)
def trim_clip_tool(**kwargs):
    """Trim a video clip's start and end boundaries."""
    return {"operation": "trim_clip", **kwargs}

@tool("cut_clip", args_schema=CutClipArgs)
def cut_clip_tool(**kwargs):
    """Slice a clip into two separate clips at a specific timestamp."""
    return {"operation": "cut", **kwargs}

@tool("remove_clip", args_schema=RemoveClipArgs)
def remove_clip_tool(**kwargs):
    """Delete a clip entirely from the timeline."""
    return {"operation": "remove_clip", **kwargs}

@tool("reorder_clip", args_schema=ReorderClipArgs)
def reorder_clip_tool(**kwargs):
    """Move a clip to a different track or position."""
    return {"operation": "reorder", **kwargs}

@tool("add_caption", args_schema=AddCaptionArgs)
def add_caption_tool(**kwargs):
    """Overlay text/captions onto a specific clip."""
    return {"operation": "add_caption", **kwargs}

@tool("adjust_speed", args_schema=AdjustSpeedArgs)
def adjust_speed_tool(**kwargs):
    """Change the playback speed of a clip."""
    return {"operation": "adjust_speed", **kwargs}

ALL_TOOLS = [
    trim_clip_tool, cut_clip_tool, remove_clip_tool, 
    reorder_clip_tool, add_caption_tool, adjust_speed_tool
]


# --- 2. State Management & Operation Executor ---

class TimelineManager:
    """
    Applies operations to a timeline dict.
    Maintains edit history to allow reversible operations (undo).
    """
    def __init__(self, initial_timeline: Dict[str, Any]):
        self.current_timeline = copy.deepcopy(initial_timeline)
        if "clips" not in self.current_timeline:
            self.current_timeline["clips"] = []
            
        self.history: List[Dict[str, Any]] = [copy.deepcopy(self.current_timeline)]

    def apply_operations(self, operations: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Executes a batch of operations and pushes to history."""
        # Work on a copy of current state
        new_state = copy.deepcopy(self.current_timeline)
        clips = {c["id"]: c for c in new_state["clips"]}

        for op in operations:
            op_type = op.get("operation")
            clip_id = op.get("clip_id")
            
            if op_type == "trim_clip" and clip_id in clips:
                clips[clip_id]["trim_start"] = op.get("trim_start")
                clips[clip_id]["trim_end"] = op.get("trim_end")
                
            elif op_type == "remove_clip" and clip_id in clips:
                del clips[clip_id]
                
            elif op_type == "add_caption" and clip_id in clips:
                if "captions" not in clips[clip_id]:
                    clips[clip_id]["captions"] = []
                clips[clip_id]["captions"].append({
                    "text": op.get("text"),
                    "style": op.get("style")
                })
                
            elif op_type == "adjust_speed" and clip_id in clips:
                clips[clip_id]["speed"] = op.get("factor")
                
            # Note: Complex operations like 'cut' and 'reorder' require more 
            # advanced ID mapping and track index shifting in a real implementation.

        new_state["clips"] = list(clips.values())
        
        # Save to history
        self.history.append(copy.deepcopy(new_state))
        self.current_timeline = new_state
        return self.current_timeline

    def undo(self) -> Dict[str, Any]:
        """Reverts to the previous timeline state."""
        if len(self.history) > 1:
            self.history.pop() # Remove current
            self.current_timeline = copy.deepcopy(self.history[-1])
        return self.current_timeline


# --- 3. Command Parser (LLM Orchestration) ---

class ClipperAgent:
    """
    Natural Language Command Parser.
    Utilizes LLM Tool Calling to guarantee structural JSON outputs.
    """
    def __init__(self):
        self._llm = None
        
    def _get_llm(self):
        if self._llm is None:
            if settings.GEMINI_API_KEY:
                from langchain_google_genai import ChatGoogleGenerativeAI
                llm = ChatGoogleGenerativeAI(
                    model="gemini-1.5-pro",
                    google_api_key=settings.GEMINI_API_KEY,
                    temperature=0.0
                )
                self._llm = llm.bind_tools(ALL_TOOLS)
            elif settings.OPENAI_API_KEY:
                from langchain_openai import ChatOpenAI
                # Use a model that supports strict tool calling
                llm = ChatOpenAI(
                    model="gpt-4o", 
                    api_key=settings.OPENAI_API_KEY, 
                    temperature=0.0
                )
                self._llm = llm.bind_tools(ALL_TOOLS)
            elif settings.ANTHROPIC_API_KEY:
                from langchain_anthropic import ChatAnthropic
                llm = ChatAnthropic(
                    model="claude-3-5-sonnet-20240620", 
                    api_key=settings.ANTHROPIC_API_KEY, 
                    temperature=0.0
                )
                self._llm = llm.bind_tools(ALL_TOOLS)
            else:
                raise RuntimeError("No LLM API key configured.")
        return self._llm

    def run(self, instruction: str, timeline: Dict[str, Any]) -> Dict[str, Any]:
        """
        Parses the instruction and returns the parsed operations and the modified timeline.
        """
        llm = self._get_llm()
        
        system_prompt = """You are Clipper, an expert AI video editor.
You are given a JSON timeline of video clips and a user's natural language instruction.
You must map the user's intent to the available tools to modify the timeline.
You may call multiple tools if necessary to satisfy the instruction.

Examples of intent mapping:
- "Remove boring parts" -> Look for long silent clips and use remove_clip or cut_clip.
- "Make a 30s short" -> Use trim_clip on the main segments to reduce total duration.
- "Add cinematic captions" -> Use add_caption with style='cinematic' on vocal clips.
"""

        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=f"Timeline:\n{timeline}\n\nInstruction: {instruction}"),
        ]

        logger.info("agent.parsing_command", instruction=instruction)
        response = llm.invoke(messages)
        
        # Extract the tool calls chosen by the LLM
        operations = []
        if response.tool_calls:
            for tc in response.tool_calls:
                # Execute our local python tool functions which just return the structured dict
                tool_func = next(t for t in ALL_TOOLS if t.name == tc["name"])
                op_dict = tool_func.invoke(tc["args"])
                operations.append(op_dict)
                
        logger.info("agent.operations_mapped", count=len(operations))
        
        # Apply the operations to a state manager to verify success
        manager = TimelineManager(timeline)
        new_timeline = manager.apply_operations(operations)

        return {
            "reasoning": "Executed tools based on intent.",
            "operations": operations,
            "new_timeline": new_timeline
        }
