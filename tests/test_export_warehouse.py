"""WH-2b: structure of ``tools/export_warehouse.py`` (no Parquet is written, no network, no Pemex figure)."""
import importlib.util
import sys
from pathlib import Path

import pandas as pd
import pytest

from pypemex import schema

TOOL = Path(__file__).resolve().parents[1] / "tools" / "export_warehouse.py"
_ROW = {"date": "2026-01-31", "period": "2026-01", "period_type": "month", "concept": "c", "original_label": "c",
        "unit": "u", "currency": "MXN", "value": 1.0, "source": "s", "document": "d", "page_or_table": "p",
        "version": "v", "derived": False, "attribution": "", "cutoff_date": "2026-12-17"}


@pytest.fixture(scope="module")
def tool():
    spec = importlib.util.spec_from_file_location("export_warehouse", TOOL)
    module = importlib.util.module_from_spec(spec)
    sys.modules["export_warehouse"] = module
    spec.loader.exec_module(module)
    return module


def test_an_output_folder_inside_the_repository_is_refused(tool):
    with pytest.raises(SystemExit) as stop:
        tool.main(["--out", str(TOOL.parents[1] / "somewhere")])
    assert stop.value.code == 2 and not (TOOL.parents[1] / "somewhere").exists()


def test_the_schema_version_names_the_column_count(tool):
    assert tool.schema_version().startswith(f"unified-long-{len(schema.COLUMNS)}c-")


def test_the_manifest_entry_has_the_fields_and_the_newest_cutoff_date(tool, tmp_path):
    frame = schema.make_frame([_ROW, {**_ROW, "cutoff_date": "2026-12-20"}, {**_ROW, "cutoff_date": None}])
    path = tmp_path / "x.parquet"
    path.write_bytes(b"not parquet, only its size and hash are read")
    entry = tool.describe(frame, path, "2026-12-31T00:00:00+00:00")
    assert entry["file"] == "x.parquet" and entry["rows"] == 3 and entry["bytes"] == path.stat().st_size
    assert len(entry["sha256"]) == 64 and entry["latest_cutoff_date"] == "2026-12-20" and entry["rows_without_cutoff_date"] == 1
    assert {"schema_version", "generated_at", "pypemex_version"} <= set(entry) and "seconds" not in entry
    empty = tool.describe(schema.make_frame(), path, "2026-12-31T00:00:00+00:00")
    assert empty["latest_cutoff_date"] is None


def test_only_the_sources_with_a_version_policy_have_a_selection_function(tool):
    assert set(tool.POLICIES) == {"sec", "pemex_annexes"} and set(tool.POLICIES) < set(tool.SOURCES)
    rows = pd.concat([schema.make_frame([_ROW]), schema.make_frame([{**_ROW, "document": "e", "version": "w"}])], ignore_index=True)
    assert len(tool.POLICIES["sec"](rows, "all")) == 2


def test_text_columns_are_converted_one_by_one_without_touching_other_dtypes_or_global_options(tool):
    import pandas as pd
    frame = pd.DataFrame({"a": pd.array(["x", None], dtype="string"), "n": [1.0, 2.0], "o": ["p", "q"]})
    option = pd.options.mode.string_storage
    converted, changed = tool.to_python_strings(frame)
    assert pd.options.mode.string_storage == option
    assert converted["a"].dtype == pd.StringDtype("python") and converted["o"].dtype == pd.StringDtype("python")
    assert converted["n"].dtype == "float64" and "n" not in changed and converted["a"].isna().tolist() == [False, True]


def test_part_and_assemble_exclude_each_other_and_assemble_needs_no_cache(tool, tmp_path):
    with pytest.raises(SystemExit) as stop:
        tool.main(["--out", str(tmp_path), "--part", "--assemble"])
    assert stop.value.code == 2


def test_assemble_builds_the_combined_file_from_the_sources_present_and_check_validates_them(tool, tmp_path, capsys):
    pytest.importorskip("pyarrow")
    one = schema.make_frame([_ROW])
    two = schema.make_frame([{**_ROW, "concept": "d"}, {**_ROW, "concept": "e"}])
    tool.write_parquet(one, tmp_path / "sec.parquet")
    tool.write_parquet(two, tmp_path / "shcp.parquet")          # pemex_bdi is absent: a source cut short
    code = tool.main(["--out", str(tmp_path), "--assemble", "--check", "--sources", "sec", "pemex_bdi", "shcp",
                      "--generated-at", "2026-12-31T00:00:00+00:00"])
    assert code == 0
    manifest = __import__("json").loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))
    assert set(manifest["sources"]) == {"sec", "shcp", "combined"}
    assert [manifest["sources"][n]["rows"] for n in ("sec", "shcp", "combined")] == [1, 2, 3]
    assert manifest["generated_at"] == "2026-12-31T00:00:00+00:00"
    assert "absent: pemex_bdi" in capsys.readouterr().out


def test_check_files_fails_on_a_file_that_breaks_the_schema_and_ignores_a_table_column(tool, tmp_path):
    pytest.importorskip("pyarrow")
    good = schema.make_frame([_ROW])
    tool.write_parquet(good.assign(table="t"), tmp_path / "sec.parquet")      # BDI-style extra column: still valid
    assert tool.check_files(tmp_path, ["sec"]) is True
    tool.write_parquet(good.assign(period_type="decade"), tmp_path / "shcp.parquet")
    assert tool.check_files(tmp_path, ["sec", "shcp"]) is False
