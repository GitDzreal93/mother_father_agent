from fastapi.testclient import TestClient

from backend.app.evals import GOLDEN_CASES
from backend.app.main import app


client = TestClient(app)


def test_list_skills_returns_registry():
    response = client.get("/api/skills")

    assert response.status_code == 200
    skills = response.json()
    ids = [skill["id"] for skill in skills]
    assert "shopping_decision_skill" in ids
    assert "adversarial_review_skill" in ids
    assert "report_writing_skill" in ids


def test_get_skill_manifest():
    response = client.get("/api/skills/investment_review_skill")

    assert response.status_code == 200
    skill = response.json()
    assert skill["id"] == "investment_review_skill"
    assert skill["steps"]
    assert "no_short_term_prediction" in skill["safety"]


def test_get_skill_returns_404_for_unknown():
    response = client.get("/api/skills/does_not_exist")

    assert response.status_code == 404


def test_list_eval_cases_matches_golden_set():
    response = client.get("/api/evals/cases")

    assert response.status_code == 200
    cases = response.json()
    assert {case["id"] for case in cases} == {case.id for case in GOLDEN_CASES}


def test_run_evals_passes_all_golden_cases():
    response = client.post("/api/evals/run")

    assert response.status_code == 200
    run = response.json()
    assert run["total"] == len(GOLDEN_CASES)
    assert run["passed"] == run["total"]
    assert run["pass_rate"] == 1.0
    assert run["safety_gate_accuracy"] == 1.0
    assert run["results"][0]["rubric"]
    assert len(run["results"][0]["rubric"]) == 15
