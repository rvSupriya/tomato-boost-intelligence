import pytest

from app.services import analytical_intelligence as ai


@pytest.mark.parametrize(
    "intent",
    ["causal", "rca"]
)
def test_load_analysis(intent):

    result = ai.load_analysis(intent)

    assert isinstance(result, dict)

    assert result


def test_unsupported_analysis():

    with pytest.raises(
        ai.AnalyticalIntelligenceError
    ):

        ai.load_analysis("unknown")


def test_missing_analysis(
    monkeypatch, tmp_path
):

    monkeypatch.setattr(
        ai, "OUTPUT_DIR", tmp_path
    )

    with pytest.raises(
        ai.AnalyticalIntelligenceError
    ):

        ai.load_analysis("causal")


def test_invalid_analysis_json(
    monkeypatch, tmp_path
):

    monkeypatch.setattr(
        ai, "OUTPUT_DIR", tmp_path
    )

    path = (
        tmp_path
        / "incrementality_summary.json"
    )

    path.write_text(
        "invalid JSON",
        encoding="utf-8"
    )

    with pytest.raises(
        ai.AnalyticalIntelligenceError
    ):

        ai.load_analysis("causal")


def test_incrementality_overview():

    result = ai.answer_causal_question(
        "Is Boost advertising incremental?"
    )

    assert "2,196" in result["answer"]

    assert "0.58x" in result["answer"]

    assert "2.99x" in result["answer"]

    assert result["sql"] == ""


def test_incremental_roas():

    result = ai.answer_causal_question(
        "What is incremental ROAS?"
    )

    assert result["value"] == (
        pytest.approx(0.5762, abs=0.0001)
    )

    assert "confidence interval" in (
        result["answer"]
    )

    assert "0.19x" in result["answer"]


def test_incremental_orders():

    result = ai.answer_causal_question(
        "How many incremental orders?"
    )

    assert result["value"] == (
        pytest.approx(2195.60, abs=0.1)
    )


def test_incremental_gmv():

    result = ai.answer_causal_question(
        "What is incremental GMV?"
    )

    assert result["value"] == (
        pytest.approx(1097380.70, abs=1)
    )


def test_causal_limitations():

    result = ai.answer_causal_question(
        "Is advertising incremental?"
    )

    answer = result["answer"].lower()

    assert "provisional" in answer

    assert "parallel-trends" in answer

    assert "assumption-dependent" in answer

    assert "city-level" in answer


def test_cannibalization_interpretation():

    result = ai.answer_causal_question(
        "How much cannibalization is there?"
    )

    assert "cannot be interpreted" in (
        result["answer"]
    )

    assert result["value"] is None


@pytest.mark.parametrize(
    "question",
    [
        "Incremental ROAS in Bengaluru?",
        "Incremental GMV for Pizza cuisine?",
        "Incremental orders for one restaurant?",
        "Campaign-level incremental ROAS?"
    ]
)
def test_unsupported_causal_segments(question):

    result = ai.answer_causal_question(
        question
    )

    assert "not available" in result["answer"]

    assert result["value"] is None


def test_rca_overview():

    result = ai.answer_rca_question(
        "Why did Kolkata GMV decline?"
    )

    answer = result["answer"]

    assert "3,96,176" in answer

    assert "7.4.0" in answer

    assert "UPI" in answer

    assert "606" in answer

    assert "64.47%" in answer

    assert result["sql"] == ""


def test_rca_failure_rate():

    result = ai.answer_rca_question(
        "What was the payment failure rate?"
    )

    assert result["value"] == (
        pytest.approx(64.4681, abs=0.001)
    )

    assert "1.43%" in result["answer"]


def test_rca_recovery():

    result = ai.answer_rca_question(
        "How much GMV could be recovered?"
    )

    assert result["value"] == (
        pytest.approx(335795.47, abs=1)
    )

    assert "84.76%" in result["answer"]


def test_rca_limitations():

    result = ai.answer_rca_question(
        "What caused the Kolkata incident?"
    )

    assert "not been independently verified" in (
        result["answer"]
    )

    assert "not guaranteed" in result["answer"]


def test_unsupported_rca_city():

    result = ai.answer_rca_question(
        "Why did Mumbai GMV decline?"
    )

    assert "not available" in result["answer"]

    assert result["value"] is None


@pytest.mark.parametrize(
    "intent, question",
    [
        (
            "causal",
            "Is Boost incremental?"
        ),
        (
            "rca",
            "Why did Kolkata GMV decline?"
        )
    ]
)
def test_response_contract(intent, question):

    result = ai.answer_analytical_question(
        intent, question
    )

    assert set(result.keys()) == {
        "answer", "value", "sql"
    }

    assert result["sql"] == ""


def test_invalid_analytical_intent():

    with pytest.raises(
        ai.AnalyticalIntelligenceError
    ):

        ai.answer_analytical_question(
            "sql", "Total GMV?"
        )
