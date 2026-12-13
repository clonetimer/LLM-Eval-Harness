from llm_eval_harness.audit import ItemAudit
from llm_eval_harness.report import render_html_report


def test_html_report_escapes_untrusted_model_and_case_text():
    row = ItemAudit(
        case_id="<script>alert(1)</script>",
        model="model<&>",
        input_text="question",
        output="answer",
        rubric_version="r1",
        scorer_version="s1",
        status="scored",
        score=0.75,
        rationale="<img src=x onerror=alert(1)>",
    )
    html = render_html_report([row], title="<Evaluation>")
    assert "&lt;Evaluation&gt;" in html
    assert "&lt;script&gt;" in html
    assert "&lt;img" in html
    assert "<script>" not in html


def test_html_report_rejects_empty_runs():
    try:
        render_html_report([])
    except ValueError as exc:
        assert "empty" in str(exc)
    else:
        raise AssertionError("empty report must be rejected")
