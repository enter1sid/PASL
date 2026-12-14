from typer.testing import CliRunner
from pasl.cli.main import app
from unittest.mock import patch, MagicMock
from pathlib import Path

runner = CliRunner()

def test_cli_llm_list():
    result = runner.invoke(app, ["llm", "list"])
    assert result.exit_code == 0
    assert "Available Providers" in result.stdout
    assert "ollama" in result.stdout

def test_cli_mem_list(tmp_path, monkeypatch):
    (tmp_path / "memory").mkdir(parents=True, exist_ok=True)
    (tmp_path / "embeddings").mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr("pasl.core.config.ConfigManager.load", lambda self: MagicMock(home_dir=str(tmp_path)))
    
    with patch("pasl.memory.manager.SQLiteStorage.list_memories", return_value=[
        {"id": "1", "type": "pref", "content": "I like tea", "confidence": 1.0, "importance": 1.0, "created_at": "now", "updated_at": "now", "source": "test", "metadata": {}}
    ]):
        result = runner.invoke(app, ["memory", "list"])
        assert result.exit_code == 0
        assert "I like tea" in result.stdout

def test_cli_mem_search(tmp_path, monkeypatch):
    (tmp_path / "memory").mkdir(parents=True, exist_ok=True)
    (tmp_path / "embeddings").mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr("pasl.core.config.ConfigManager.load", lambda self: MagicMock(home_dir=str(tmp_path)))
    
    with patch("pasl.memory.retriever.MemoryRetriever.retrieve", return_value=[
        MagicMock(type="pref", content="I like Python")
    ]):
        result = runner.invoke(app, ["memory", "search", "python"])
        assert result.exit_code == 0
        assert "I like Python" in result.stdout

def test_cli_doctor():
    with patch("socket.socket") as mock_sock:
        mock_sock.return_value.connect.return_value = None
        result = runner.invoke(app, ["doctor"])
        assert result.exit_code == 0
        assert "Ollama: Running" in result.stdout

def test_cli_update_uninstall():
    res_up = runner.invoke(app, ["update"])
    assert res_up.exit_code == 0
    assert "up to date" in res_up.stdout
    
    res_un = runner.invoke(app, ["uninstall"])
    assert res_un.exit_code == 0
    assert "Uninstall process" in res_un.stdout
