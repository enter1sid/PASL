from typer.testing import CliRunner
from pasl.cli.main import app

runner = CliRunner()

def test_cli_status():
    result = runner.invoke(app, ["status"])
    assert result.exit_code == 0
    assert "PASL Status: STOPPED" in result.stdout

def test_cli_start_help():
    result = runner.invoke(app, ["start", "--help"])
    assert result.exit_code == 0
    assert "Path to config file" in result.stdout
