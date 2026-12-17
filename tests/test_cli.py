import pytest

import pypemex
from pypemex.cli import main


def test_version_flag(capsys):
    with pytest.raises(SystemExit) as exit_info:
        main(["--version"])
    assert exit_info.value.code == 0
    assert pypemex.__version__ in capsys.readouterr().out


def test_main_prints_help(capsys):
    assert main([]) == 0
    assert "pypemex" in capsys.readouterr().out
