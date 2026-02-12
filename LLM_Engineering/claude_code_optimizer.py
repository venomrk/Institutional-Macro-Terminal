import asyncio
import os
from agentlightning import LightningStoreClient, OtelTracer, emit_reward
# This template is based on the official Microsoft Agent-Lightning examples
# It allows you to run Claude Code tasks and record traces for RL optimization.

async def run_claude_code_task(task_description: str):
    """
    Executes a computer task via Claude Code and records the execution spans.
    """
    store = LightningStoreClient("http://localhost:45993")
    tracer = OtelTracer()
    
    # Start a rollout for the computer task
    rollout = await store.start_rollout(input={"task": task_description})
    
    print(f"🚀 Starting optimized Claude Code task: {task_description}")
    
    async with tracer.trace_context(
        "claude-code-computer-task",
        store=store,
        rollout_id=rollout.rollout_id,
        attempt_id=rollout.attempt.attempt_id
    ):
        with tracer.start_as_current_span("computer-execution"):
            # In a real scenario, this would trigger the 'claude' CLI or SDK
            # For now, we simulate the execution flow
            print(f"Executing: {task_description}")
            await asyncio.sleep(2) 
            
            # Logic to determine success/failure and emit rewards
            success = True # Placeholder for actual execution result
            
            if success:
                emit_reward(1.0, attributes={"status": "success"})
                print("✅ Task completed successfully. Trace recorded.")
            else:
                emit_reward(-1.0, attributes={"status": "fail"})
                print("❌ Task failed. Negative reward recorded.")

if __name__ == "__main__":
    # Example usage:
    # asyncio.run(run_claude_code_task("List all files in the current directory"))
    print("Agent-Lightning Claude Code Optimizer template loaded.")
    print("To use: import this script and call run_claude_code_task()")
