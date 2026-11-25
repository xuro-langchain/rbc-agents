"""Worked example 3: a trajectory evaluator. It runs on a whole thread, not on one run.

How many tool results did the agent read before it wrote the memo?

Paste the function into LangSmith: Online Evaluators, new code evaluator, Enable advanced features,
Threads, and Trajectory as the evaluator input.
"""


def evaluate(ctx):
    messages = ctx.trajectory["messages"]
    return {"tool_results": sum(message.get("role") == "tool" for message in messages)}
