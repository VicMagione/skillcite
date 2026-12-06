# CLI end-to-end com mocks (Sem rede)

from pathlib import Path

import pytest
import yaml

from app.cli import run_query
from app.config import Settings

ROOT = Path(__file__).resolve().parents[1]
CASES = {c["id"]: c for c in yaml.safe_load((ROOT / "evaluation" / "six-cases.yaml").read_text(encoding="utf-8"))["cases"]}


def _settings(fault=None):
    return Settings(use_mock_services=True, retry_backoff_seconds=0.0, simulate_fault=fault)


@pytest.mark.parametrize("case_id", [1, 2])
def test_casos_no_dominio_respondem(case_id, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    code, payload = run_query(CASES[case_id]["input_text"], as_json=True, settings=_settings())
    assert code == 0 and payload["decision"] == "RESPONDER"
    assert payload["answer"] and payload["evidences"]


def test_caso4_ambiguo_pede_esclarecimento(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    code, payload = run_query(CASES[4]["input_text"], as_json=True, settings=_settings())
    assert code == 1 and payload["decision"] == "PEDIR_ESCLARECIMENTO"


def test_caso5_ood_abstem(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    code, payload = run_query(CASES[5]["input_text"], as_json=True, settings=_settings())
    assert code == 1 and payload["decision"] == "ABSTER"
    assert "nenhum" in payload["justification"].lower()


def test_caso6_falha_degradacao(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    code, payload = run_query(CASES[6]["input_text"], as_json=True,
                              settings=_settings(CASES[6]["simulate_fault"]))
    assert code == 1 and payload["decision"] == "ABSTER"
    assert "TP1" in " ".join(payload["errors"])


def test_entrada_vazia_sai_2():
    code, payload = run_query("   ", as_json=True, settings=_settings())
    assert code == 2 and payload["decision"] == "ABSTER"


def test_json_e_humano_nao_quebram(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    run_query(CASES[1]["input_text"], as_json=False, settings=_settings())
    out = capsys.readouterr().out
    assert "decisão" in out and "[E1]" in out

def test_python_m_app_usa_a_cli(tmp_path):
    """Regressão: app/__main__.py redefinia main(argv) e `python -m app` quebrava com TypeError."""
    import os
    import subprocess
    import sys
    env = {**os.environ, "USE_MOCK_SERVICES": "true", "PYTHONPATH": str(ROOT), "PYTHONIOENCODING": "utf-8"}
    proc = subprocess.run([sys.executable, "-m", "app", "--json", CASES[1]["input_text"]],
                          cwd=tmp_path, env=env, capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert proc.returncode == 0, proc.stderr
    assert '"decision": "RESPONDER"' in proc.stdout
