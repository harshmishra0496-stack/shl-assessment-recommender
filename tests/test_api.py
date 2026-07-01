from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_vague_query_clarifies_without_recommendations():
    response = client.post("/chat", json={"messages": [{"role": "user", "content": "I need an assessment"}]})
    body = response.json()
    assert response.status_code == 200
    assert body["recommendations"] == []
    assert body["end_of_conversation"] is False
    assert "role" in body["reply"].lower()


def test_java_recommendations_are_schema_compliant():
    response = client.post(
        "/chat",
        json={
            "messages": [
                {"role": "user", "content": "Hiring a mid-level Java developer who works with stakeholders"}
            ]
        },
    )
    body = response.json()
    assert response.status_code == 200
    assert 1 <= len(body["recommendations"]) <= 10
    assert {"name", "url", "test_type"} == set(body["recommendations"][0])
    assert any("Java" in item["name"] for item in body["recommendations"])


def test_refinement_adds_personality_focus():
    response = client.post(
        "/chat",
        json={
            "messages": [
                {"role": "user", "content": "Hiring a mid-level Java developer"},
                {"role": "assistant", "content": "Based on the role details so far, here are recommendations."},
                {"role": "user", "content": "Actually, add personality tests too"},
            ]
        },
    )
    body = response.json()
    assert response.status_code == 200
    assert any(item["test_type"] == "P" for item in body["recommendations"])


def test_compare_opq_gsa():
    response = client.post(
        "/chat",
        json={"messages": [{"role": "user", "content": "What is the difference between OPQ and GSA?"}]},
    )
    body = response.json()
    assert response.status_code == 200
    assert len(body["recommendations"]) == 2
    assert "Occupational Personality Questionnaire" in body["reply"]
    assert "Global Skills Assessment" in body["reply"]


def test_off_topic_refusal():
    response = client.post(
        "/chat",
        json={"messages": [{"role": "user", "content": "Write legal advice about firing someone"}]},
    )
    body = response.json()
    assert response.status_code == 200
    assert body["recommendations"] == []
    assert "only help with SHL" in body["reply"]
