"""Shared tools used across the procurement workflows."""

from google.adk.tools import ToolContext

# When the cost critic is satisfied, it emits this exact phrase. The refiner
# watches for it and calls `exit_loop` to break the LoopAgent early.
COMPLETION_PHRASE = "The purchase order is approved and meets all constraints."


def exit_loop(tool_context: ToolContext):
    """Call this ONLY when the purchase order is approved, to end the loop."""
    print(f"  [Tool Call] exit_loop triggered by {tool_context.agent_name}")
    tool_context.actions.escalate = True
    return {}
