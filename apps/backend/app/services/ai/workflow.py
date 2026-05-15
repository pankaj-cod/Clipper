"""
LangGraph Orchestration Pipeline for AI Video Editing.
Defines a parallel, interruptible workflow for transcribing, detecting clips,
suggesting b-roll, generating captions, and rendering video.
"""
from __future__ import annotations

import asyncio
from typing import Annotated, Any, Dict, List, Optional
from typing_extensions import TypedDict

import structlog
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from tenacity import retry, stop_after_attempt, wait_exponential

logger = structlog.get_logger(__name__)


# --- 1. LangGraph State Schema ---
def merge_lists(a: List, b: List) -> List:
    return a + b

class EditorState(TypedDict):
    """Shared state managed and updated by LangGraph nodes."""
    project_id: str
    video_path: str
    
    # Augmented state
    transcript: List[Dict[str, Any]]
    detected_clips: List[Dict[str, Any]]
    captions_style: str
    b_roll_suggestions: Annotated[List[Dict[str, Any]], merge_lists]
    
    # Control flow
    human_approved: bool
    render_status: str
    errors: Annotated[List[str], merge_lists]


# --- 2. Node Implementations with Retry Handling ---

@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
async def transcription_agent(state: EditorState) -> Dict:
    """Mock integration for WhisperX transcription."""
    logger.info("workflow.transcribe", project=state["project_id"])
    await asyncio.sleep(1) # Simulate async work
    
    return {
        "transcript": [
            {"start": 0.0, "end": 10.0, "text": "This is a viral hook!"},
            {"start": 10.0, "end": 20.0, "text": "And here is the punchline hahaha."}
        ]
    }

@retry(stop=stop_after_attempt(3))
async def clip_detection_agent(state: EditorState) -> Dict:
    """Invokes our ClipDetector service to find engaging windows."""
    logger.info("workflow.clip_detect", project=state["project_id"])
    await asyncio.sleep(1)
    
    return {
        "detected_clips": [
            {"start": 0.0, "end": 20.0, "score": 8.5, "title": "Viral Hook"}
        ]
    }

async def caption_agent(state: EditorState) -> Dict:
    """Determines optimal caption styling based on transcript sentiment."""
    logger.info("workflow.caption", project=state["project_id"])
    await asyncio.sleep(1)
    
    # Could use an LLM here to pick the best style
    return {"captions_style": "tiktok_dynamic"}

async def b_roll_recommendation_agent(state: EditorState) -> Dict:
    """Analyzes transcript semantics to suggest contextual B-Roll insertions."""
    logger.info("workflow.b_roll", project=state["project_id"])
    await asyncio.sleep(1)
    
    return {
        "b_roll_suggestions": [
            {"timestamp": 5.0, "search_query": "surprised audience"}
        ]
    }

async def human_approval_node(state: EditorState) -> Dict:
    """
    Placeholder node. 
    LangGraph will physically interrupt and pause execution BEFORE this node runs.
    A human via API must resume the graph and set `human_approved` to True or False.
    """
    logger.info("workflow.human_approval_checkpoint", project=state["project_id"])
    return {}

def route_after_approval(state: EditorState) -> str:
    """Conditional routing based on human input."""
    if state.get("human_approved") is True:
        return "render_agent"
    logger.info("workflow.rejected", project=state["project_id"])
    return END

async def render_agent(state: EditorState) -> Dict:
    """Final node that invokes FFmpeg based on the approved state."""
    logger.info("workflow.render", project=state["project_id"])
    await asyncio.sleep(2)
    return {"render_status": "success"}


# --- 3. Graph Builder & Orchestration Pipeline ---

def build_workflow_graph():
    """Constructs the directed acyclic graph (DAG) for the editor pipeline."""
    workflow = StateGraph(EditorState)

    # Add Nodes
    workflow.add_node("transcription_agent", transcription_agent)
    workflow.add_node("clip_detection_agent", clip_detection_agent)
    workflow.add_node("caption_agent", caption_agent)
    workflow.add_node("b_roll_agent", b_roll_recommendation_agent)
    workflow.add_node("human_approval", human_approval_node)
    workflow.add_node("render_agent", render_agent)

    # 1. Start with Transcription
    workflow.set_entry_point("transcription_agent")
    
    # 2. Transcription -> Clip Detection
    workflow.add_edge("transcription_agent", "clip_detection_agent")

    # 3. Parallel Fan-out: Clip Detection -> Captions AND B-Roll
    # LangGraph automatically executes these two nodes concurrently 
    # since they both branch off from the same upstream node.
    workflow.add_edge("clip_detection_agent", "caption_agent")
    workflow.add_edge("clip_detection_agent", "b_roll_agent")

    # 4. Fan-in Convergence: Wait for Captions and B-Roll to finish before Human Approval
    workflow.add_edge("caption_agent", "human_approval")
    workflow.add_edge("b_roll_agent", "human_approval")

    # 5. Conditional edge: Render only if human approves
    workflow.add_conditional_edges("human_approval", route_after_approval)
    workflow.add_edge("render_agent", END)

    # Compile with persistent memory and explicit interrupt
    # The checkpointer saves state to SQLite/Postgres in production
    memory = MemorySaver()
    app = workflow.compile(
        checkpointer=memory, 
        interrupt_before=["human_approval"] # Workflow pauses here automatically
    )
    return app

# Initialize the global application
editor_graph = build_workflow_graph()


# --- Example Execution Flow ---
if __name__ == "__main__":
    async def _test():
        config = {"configurable": {"thread_id": "project_123"}}
        initial_state = {
            "project_id": "proj_123",
            "video_path": "/tmp/video.mp4",
            "human_approved": False
        }
        
        print("▶️ Starting Workflow (Phase 1: Analysis)")
        # 1. Run until human_approval interruption
        async for output in editor_graph.astream(initial_state, config):
            for node_name, state_update in output.items():
                print(f"✅ Finished: {node_name}")
                
        # Get paused state
        current_state = editor_graph.get_state(config)
        print(f"⏸️ Workflow Paused at: {current_state.next}")
        
        print("\n🧑‍💻 Human clicks 'Approve' in UI...")
        # 2. Inject human decision into state
        editor_graph.update_state(config, {"human_approved": True})
        
        print("\n▶️ Resuming Workflow (Phase 2: Render)")
        # 3. Resume execution from the breakpoint
        async for output in editor_graph.astream(None, config):
            for node_name, state_update in output.items():
                print(f"✅ Finished: {node_name}")
                
        print("🎉 Workflow Complete!")

    asyncio.run(_test())
