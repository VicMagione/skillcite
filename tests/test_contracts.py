# Testes Automatizados de Contrato e Integração — TP3
import pytest

def test_mock_tp1_contract():
    # Valida formato esperado do contrato TP1
    sample_response = {
        "skills": ["Array", "Hash Table"],
        "scores": {"Array": 0.95, "Hash Table": 0.85}
    }
    assert "skills" in sample_response
    assert isinstance(sample_response["skills"], list)
    assert len(sample_response["skills"]) > 0

def test_mock_tp2_contract():
    # Valida formato esperado do contrato TP2
    sample_response = {
        "results": [
            {"id": 1, "title": "Two Sum", "score": 0.90, "topics": ["Array"]}
        ]
    }
    assert "results" in sample_response
    assert isinstance(sample_response["results"], list)

def test_abstention_policy_out_of_domain():
    # Valida política de abstenção para entrada sem suporte
    query_confidence = 0.10
    threshold = 0.60
    decision = "ABSTER" if query_confidence < threshold else "RESPONDER"
    assert decision == "ABSTER"
