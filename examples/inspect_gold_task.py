"""Minimal Inspect AI task using the deterministic Gold-first scorer.

Run:
  pip install -e ".[inspect]"
  inspect eval examples/inspect_gold_task.py --model openai/gpt-4o-mini
"""
from inspect_ai import Task, task
from inspect_ai.dataset import Sample
from inspect_ai.solver import generate

from llm_eval_harness.inspect_adapter import gold_exact_scorer


@task
def gold_exact_demo():
    return Task(
        dataset=[
            Sample(
                input="What is the capital of France? Reply with the city only.",
                target="Paris",
                id="capital-fr",
            ),
        ],
        solver=generate(),
        scorer=gold_exact_scorer(),
    )
