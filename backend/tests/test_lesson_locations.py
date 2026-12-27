import json

from guitar_lab.generation import api


def test_lessons_resolve_workspace_and_legacy_locations(tmp_path, monkeypatch):
    monkeypatch.delenv("GUITAR_LAB_GENERATED_DIR", raising=False)
    monkeypatch.setattr(api, "ROOT", tmp_path)
    for base, name in [
        (tmp_path / "workspace", "gimme-shelter"),
        (tmp_path / "workspace/generated", "older"),
    ]:
        directory = base / name
        directory.mkdir(parents=True)
        (directory / "manifest.json").write_text(json.dumps({"status": "completed"}))
    assert api.lesson_dir("gimme-shelter") == tmp_path / "workspace/gimme-shelter"
    assert api.lesson_dir("older") == tmp_path / "workspace/generated/older"


def test_configured_root_is_exclusive(tmp_path, monkeypatch):
    monkeypatch.setenv("GUITAR_LAB_GENERATED_DIR", str(tmp_path / "custom"))
    monkeypatch.setattr(api, "ROOT", tmp_path)
    assert api.lesson_roots() == [tmp_path / "custom"]
