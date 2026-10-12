import pytest

from es0_file_transfer.core.errors import Es0Error
from es0_file_transfer.infra.config import load_config


def test_load_config_defaults():
    cfg = load_config(explicit_path=None)
    assert cfg.ftc.profile in ("internet", "intranet")
    assert cfg.behavior.window_mode in ("minimized", "offscreen", "normal")


def test_load_config_invalid_file(tmp_path):
    ini = tmp_path / "bad.ini"
    ini.write_text("[behavior]\nwindow_mode = invalid_mode\n", encoding="utf-8")
    with pytest.raises(Es0Error) as exc_info:
        load_config(explicit_path=ini)
    assert exc_info.value.code == "E_CONFIG"


def test_load_config_override(tmp_path):
    ini = tmp_path / "custom.ini"
    ini.write_text("[ftc]\nprofile = internet\n[receive]\nmax_items = 50\n", encoding="utf-8")
    cfg = load_config(explicit_path=ini, profile_override="intranet", timeout_override=25)
    assert cfg.ftc.profile == "intranet"
    assert cfg.behavior.ui_timeout_sec == 25
    assert cfg.receive.max_items == 50
