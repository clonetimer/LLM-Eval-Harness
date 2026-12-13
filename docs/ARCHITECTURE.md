# Architecture

## Layers

1. **Contracts** — dataset/case schemas, rubric versions, metric definitions, run manifests, per-item records.
2. **Execution adapters** — Inspect AI integration and future framework adapters.
3. **Scoring** — Gold/executable checks, rubric scoring, LLM judges, human adjudication.
4. **Audit kernel** — provenance, leakage probes, validation, deterministic aggregation.
5. **Publication** — release gates, reports, benchmark compatibility checks.

## Data flow

Dataset + rubric -> Inspect Task -> model/agent execution -> raw sample + trajectory -> Gold checks -> qualitative scorers -> per-item audit record -> aggregate -> publish gate -> report.

## Trust boundaries

- Model output, tool output, retrieved documents, and judge rationale are untrusted data.
- Judge outputs are claims, not ground truth.
- Tool-call intent and tool execution outcome are distinct events.
- Dataset, rubric, metric, prompt, model, and scorer versions are part of provenance.
