"""Local Streamlit UI for inspecting model evaluation runs."""
# ruff: noqa: I001
from __future__ import annotations

import json

import pandas as pd
import streamlit as st

from llm_eval_harness import analysis, audit, rubric_io
from llm_eval_harness.benchmark import run_manifest_from_dict, manifest_sha256


st.set_page_config(page_title="LLM Evaluation Workbench", layout="wide")
st.title("LLM Evaluation Workbench")
st.caption("Gold-first · Per-item audit · Evidence traceability · Release gates")

uploaded = st.file_uploader("Upload per-item audit JSONL", type=["jsonl", "ndjson"])
if uploaded is None:
    st.info("Upload a JSONL file exported by LLM-Eval-Harness to inspect a run.")
    st.stop()

records = []
for line_number, line in enumerate(uploaded.getvalue().decode("utf-8").splitlines(), start=1):
    if not line.strip():
        continue
    raw = json.loads(line)
    records.append(audit.ItemAudit(
        case_id=raw["case_id"],
        model=raw["model"],
        output=raw["output"],
        input_text=raw.get("input_text", ""),
        rubric_version=raw["rubric_version"],
        scorer_version=raw["scorer_version"],
        status=raw["status"],
        score=raw.get("score"),
        evidence=tuple(raw.get("evidence", [])),
        rationale=raw.get("rationale", ""),
        generation_config=raw.get("generation_config", {}),
        judge_id=raw.get("judge_id"),
        judge_family=raw.get("judge_family"),
        metadata=raw.get("metadata", {}),
    ))

if not records:
    st.error("No audit records were found.")
    st.stop()

rubric_upload = st.sidebar.file_uploader("Optional Rubric JSON", type=["json"])
if rubric_upload is not None:
    try:
        rubric_payload = json.loads(rubric_upload.getvalue().decode("utf-8"))
        rubric = rubric_io.rubric_from_dict(rubric_payload)
        st.sidebar.success(f"Rubric validated: {rubric.rubric_id} v{rubric.version}")
        st.subheader("Rubric preview")
        rubric_table = pd.DataFrame([{
            "criterion": criterion.criterion_id,
            "description": criterion.description,
            "weight": criterion.weight,
            "requires_evidence": criterion.requires_evidence,
            "anchors": " | ".join(criterion.anchors),
        } for criterion in rubric.criteria])
        st.dataframe(rubric_table, use_container_width=True, hide_index=True)
        normalized = json.dumps(
            rubric_io.rubric_to_dict(rubric), ensure_ascii=False, indent=2
        )
        st.download_button(
            "Download validated Rubric JSON",
            normalized.encode("utf-8"),
            f"{rubric.rubric_id}-{rubric.version}.json",
            "application/json",
        )
    except (ValueError, TypeError, UnicodeDecodeError) as exc:
        st.sidebar.error(f"Invalid Rubric: {exc}")

manifest_upload = st.sidebar.file_uploader("Optional run manifest JSON", type=["json"], key="run-manifest")
if manifest_upload is not None:
    try:
        manifest_payload = json.loads(manifest_upload.getvalue().decode("utf-8"))
        run_manifest = run_manifest_from_dict(manifest_payload)
        st.sidebar.success(f"Run manifest valid: {run_manifest.run_id}")
        st.subheader("Run provenance")
        st.json({
            "run_id": run_manifest.run_id,
            "model_id": run_manifest.model_id,
            "dataset_id": run_manifest.dataset.dataset_id,
            "dataset_version": run_manifest.dataset.version,
            "dataset_split": run_manifest.dataset.split,
            "dataset_items": len(run_manifest.dataset.item_ids),
            "rubric": f"{run_manifest.rubric_id} v{run_manifest.rubric_version}",
            "scorer_version": run_manifest.scorer_version,
            "manifest_sha256": manifest_sha256(run_manifest),
        })
        manifest_download = json.dumps(
            manifest_payload, ensure_ascii=False, sort_keys=True, indent=2
        )
        st.download_button(
            "Download normalized run manifest",
            manifest_download.encode("utf-8"),
            f"{run_manifest.run_id}-manifest.json",
            "application/json",
        )
    except (ValueError, TypeError, UnicodeDecodeError, KeyError) as exc:
        st.sidebar.error(f"Invalid run manifest: {exc}")

models = sorted({row.model for row in records})
selected_models = st.sidebar.multiselect("Models", models, default=models)
statuses = sorted({row.status for row in records})
selected_statuses = st.sidebar.multiselect("Statuses", statuses, default=statuses)
filtered = [
    row for row in records
    if row.model in selected_models and row.status in selected_statuses
]

if not filtered:
    st.warning("No records match the selected filters.")
    st.stop()

summary = audit.aggregate(filtered)
col1, col2, col3, col4 = st.columns(4)
col1.metric("Items", summary["n_total"])
col2.metric("Scored", summary["n_scored"])
col3.metric("Coverage", f"{summary['coverage']:.1%}")
col4.metric("Mean score", "—" if summary["mean_score"] is None else f"{summary['mean_score']:.3f}")

gate_ok, gate_reasons = audit.publish_gate(records)
if gate_ok:
    st.success("Full uploaded run coverage gate: PASS")
else:
    st.error("Full uploaded run coverage gate: BLOCKED")
    st.write(", ".join(gate_reasons))

st.subheader("Model comparison")
model_rows = []
for model in selected_models:
    subset = [row for row in filtered if row.model == model]
    if subset:
        stats = audit.aggregate(subset)
        model_rows.append({
            "model": model,
            "items": stats["n_total"],
            "scored": stats["n_scored"],
            "coverage": stats["coverage"],
            "mean_score": stats["mean_score"],
        })
if model_rows:
    comparison = pd.DataFrame(model_rows).set_index("model")
    st.dataframe(comparison, use_container_width=True)
    chart = comparison[["mean_score"]].dropna()
    if not chart.empty:
        st.bar_chart(chart)

if len(selected_models) == 2:
    model_a, model_b = selected_models
    a = {row.case_id: row.score for row in filtered if row.model == model_a and row.status == "scored"}
    b = {row.case_id: row.score for row in filtered if row.model == model_b and row.status == "scored"}
    common = set(a) & set(b)
    if common:
        try:
            paired = analysis.paired_model_comparison(
                {key: a[key] for key in common},
                {key: b[key] for key in common},
            )
            st.caption(
                f"Paired B−A delta: {paired['mean_delta_b_minus_a']:.3f}; "
                f"95% bootstrap CI [{paired['confidence_low']:.3f}, {paired['confidence_high']:.3f}] "
                f"(n={paired['n_pairs']})"
            )
        except ValueError as exc:
            st.warning(str(exc))

st.subheader("Per-item audit")
table = pd.DataFrame([{
    "model": row.model,
    "case_id": row.case_id,
    "status": row.status,
    "score": row.score,
    "rubric": row.rubric_version,
    "scorer": row.scorer_version,
    "judge": row.judge_id or "",
    "rationale": row.rationale,
} for row in filtered])
st.dataframe(table, use_container_width=True, hide_index=True)

case_ids = [f"{row.model} · {row.case_id}" for row in filtered]
selected = st.selectbox("Inspect an individual case", case_ids)
item = filtered[case_ids.index(selected)]
left, right = st.columns(2)
with left:
    st.markdown("**Input**")
    st.text(item.input_text or "(not recorded)")
    st.markdown("**Model output**")
    st.text(item.output)
with right:
    st.markdown("**Scoring rationale**")
    st.write(item.rationale or "(no rationale recorded)")
    st.markdown("**Evidence**")
    st.write(list(item.evidence) or "(no evidence spans recorded)")
    st.json(item.metadata)

st.subheader("Agent trajectory")
tool_events = item.metadata.get("tool_events", [])
if tool_events:
    trajectory = pd.DataFrame([{
        "index": event.get("index", index),
        "tool": event.get("tool_name", ""),
        "status": event.get("status", "unknown"),
        "arguments": json.dumps(event.get("arguments", {}), ensure_ascii=False),
        "result": event.get("result", ""),
    } for index, event in enumerate(tool_events)])
    st.dataframe(trajectory, use_container_width=True, hide_index=True)
else:
    st.caption("No tool-call trajectory is attached to this item.")

policy_metrics = item.metadata.get("trace_policy_metrics")
if policy_metrics is not None:
    st.markdown("**Tool-use policy assessment**")
    if policy_metrics.get("policy_compliant"):
        st.success("Trajectory policy: PASS")
    else:
        st.warning("Trajectory policy: " + ", ".join(policy_metrics.get("violations", [])))
    st.json(policy_metrics)

csv = table.to_csv(index=False).encode("utf-8")
st.download_button("Download filtered audit CSV", csv, "audit-filtered.csv", "text/csv")

jsonl = "\\n".join(
    json.dumps(row.to_dict(), ensure_ascii=False, sort_keys=True)
    for row in filtered
) + "\\n"
st.download_button(
    "Download filtered audit JSONL",
    jsonl.encode("utf-8"),
    "audit-filtered.jsonl",
    "application/x-ndjson",
)
