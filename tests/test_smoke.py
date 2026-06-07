from gpdd_os import __version__
from gpdd_os.cli import main


def test_package_has_version():
    assert __version__ == "0.1.0"


def test_cli_help_returns_zero(capsys):
    code = main(["--help"])
    captured = capsys.readouterr()
    assert code == 0
    assert "GPDD Phase 1" in captured.out
