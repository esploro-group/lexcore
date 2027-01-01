import io
import json

import pytest

from lexcore.cli import main

OK_ID = "ecfr:17-CFR-230.144"
OK_SHA = "a6bdef99d93193d6e28e45be2c27108f4fc97bec2e9eee1bedf6c53be04954fd"


def test_verify_ref_reports_ok_changed_and_unknown(tmp_path, capsys):
    path = tmp_path / "refs.jsonl"
    refs = [
        {"id": OK_ID, "sha256": OK_SHA},
        {"id": OK_ID, "sha256": "0" * 64},
        {"id": "ecfr:does-not-exist", "sha256": "0" * 64},
    ]
    path.write_text("".join(json.dumps(ref) + "\n" for ref in refs), encoding="utf-8")

    assert main(["verify-ref", str(path)]) == 1

    assert capsys.readouterr().out.splitlines() == [
        f"ok  {OK_ID}",
        f"changed  {OK_ID}",
        "unknown  ecfr:does-not-exist",
        "1 ok, 1 changed, 1 unknown, 0 malformed",
    ]


def test_verify_ref_reports_malformed_lines_and_exits_2(tmp_path, capsys):
    path = tmp_path / "refs.jsonl"
    path.write_text(
        "\n".join(
            [
                json.dumps({"id": OK_ID, "sha256": OK_SHA}),
                "{not json",
                "[]",
                json.dumps({"id": OK_ID}),
                json.dumps({"id": OK_ID, "sha256": "0" * 64}),
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    assert main(["verify-ref", str(path)]) == 2

    assert capsys.readouterr().out.splitlines() == [
        f"ok  {OK_ID}",
        "malformed  line 2: invalid JSON",
        "malformed  line 3: not a JSON object",
        "malformed  line 4: missing sha256",
        f"changed  {OK_ID}",
        "1 ok, 1 changed, 0 unknown, 3 malformed",
    ]


@pytest.mark.parametrize(
    ("ref", "reason"),
    [
        ({"id": "", "sha256": OK_SHA}, "id must not be empty"),
        ({"id": OK_ID, "sha256": "abc"}, "sha256 must be 64 lowercase hex characters"),
        ({"id": OK_ID, "sha256": OK_SHA.upper()}, "sha256 must be 64 lowercase hex characters"),
        (
            {"schema": "lexcore-ref/2", "id": OK_ID, "sha256": OK_SHA},
            "schema must be lexcore-ref/1",
        ),
        ({"id": OK_ID, "sha256": OK_SHA, "as_of": 5}, "as_of must be a string"),
    ],
)
def test_verify_ref_rejects_invalid_fields(tmp_path, capsys, ref, reason):
    path = tmp_path / "refs.jsonl"
    path.write_text(json.dumps(ref) + "\n", encoding="utf-8")

    assert main(["verify-ref", str(path)]) == 2

    assert capsys.readouterr().out.splitlines() == [
        f"malformed  line 1: {reason}",
        "0 ok, 0 changed, 0 unknown, 1 malformed",
    ]


def test_verify_ref_notes_optional_fields_that_differ(tmp_path, capsys):
    path = tmp_path / "refs.jsonl"
    base = {
        "id": OK_ID,
        "sha256": OK_SHA,
        "doc": "17 CFR 230.144",
        "as_of": "2022-07-11",
        "content_digest": "83b0b4ab036c0814c6654b6bb831d243ae095f5c3cb4b01f36f974d5fe169e8f",
        "source_url": "https://www.ecfr.gov/current/title-17/section-230.144",
        "licence": "public-domain",
    }
    refs = [
        base,
        {**base, "as_of": "2020-01-01"},
        {**base, "as_of": "2020-01-01", "licence": "other"},
        {**base, "content_digest": "0" * 64},
    ]
    path.write_text("".join(json.dumps(ref) + "\n" for ref in refs), encoding="utf-8")

    assert main(["verify-ref", str(path)]) == 0

    assert capsys.readouterr().out.splitlines() == [
        f"ok  {OK_ID}",
        f"ok  {OK_ID}  (as_of differs)",
        f"ok  {OK_ID}  (as_of differs, licence differs)",
        f"ok  {OK_ID}  (content_digest differs)",
        "4 ok, 0 changed, 0 unknown, 0 malformed",
    ]


def test_verify_ref_ignores_unknown_fields(tmp_path, capsys):
    path = tmp_path / "refs.jsonl"
    path.write_text(
        json.dumps({"id": OK_ID, "sha256": OK_SHA, "x_pack": 5}) + "\n", encoding="utf-8"
    )

    assert main(["verify-ref", str(path)]) == 0

    assert capsys.readouterr().out.splitlines() == [
        f"ok  {OK_ID}",
        "1 ok, 0 changed, 0 unknown, 0 malformed",
    ]


def test_verify_ref_reads_stdin(monkeypatch, capsys):
    ref = json.dumps({"id": OK_ID, "sha256": OK_SHA}) + "\n"

    monkeypatch.setattr("sys.stdin", io.StringIO(ref))
    assert main(["verify-ref", "-"]) == 0
    assert capsys.readouterr().out.splitlines()[0] == f"ok  {OK_ID}"

    # the first StringIO has been read, so give the second call a fresh one
    monkeypatch.setattr("sys.stdin", io.StringIO(ref))
    assert main(["verify-ref"]) == 0
    assert capsys.readouterr().out.splitlines()[0] == f"ok  {OK_ID}"


def test_verify_ref_unreadable_file_exits_2(tmp_path, capsys):
    missing = tmp_path / "missing.jsonl"

    assert main(["verify-ref", str(missing)]) == 2

    captured = capsys.readouterr()
    assert captured.out == ""
    # the reason after the path depends on the operating system, so only the start is checked
    assert captured.err.startswith(f"lexcore verify-ref: cannot read {missing}")


def test_verify_ref_without_references_exits_2(tmp_path, capsys):
    path = tmp_path / "empty.jsonl"
    path.write_text("\n\n", encoding="utf-8")

    assert main(["verify-ref", str(path)]) == 2

    captured = capsys.readouterr()
    assert captured.out.splitlines() == ["0 ok, 0 changed, 0 unknown, 0 malformed"]
    assert captured.err.strip() == "lexcore verify-ref: no references"


def test_verify_ref_invalid_utf8_exits_2(tmp_path, capsys):
    path = tmp_path / "bad.jsonl"
    path.write_bytes(b"\xff\xfe\n")

    assert main(["verify-ref", str(path)]) == 2

    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith(f"lexcore verify-ref: cannot read {path}")


def test_verify_ref_json_prints_results_and_summary(tmp_path, capsys):
    path = tmp_path / "refs.jsonl"
    path.write_text(
        "\n".join(
            [
                json.dumps({"id": OK_ID, "sha256": OK_SHA, "as_of": "2020-01-01"}),
                json.dumps({"id": OK_ID, "sha256": "0" * 64}),
                "{not json",
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    assert main(["verify-ref", str(path), "--json"]) == 2

    assert json.loads(capsys.readouterr().out) == {
        "results": [
            {"line": 1, "status": "ok", "id": OK_ID, "sha256": OK_SHA, "notes": ["as_of differs"]},
            {"line": 2, "status": "changed", "id": OK_ID, "sha256": "0" * 64, "notes": []},
            {"line": 3, "status": "malformed", "error": "invalid JSON"},
        ],
        "summary": {"ok": 1, "changed": 1, "unknown": 0, "malformed": 1},
    }


def test_guide_documents_verify_ref_and_its_exit_codes():
    from lexcore.guide import GUIDE

    names = {command["name"] for command in GUIDE["commands"]}
    assert "verify-ref" in names
    # agents read the contract, so the precedence must be there and not only in --help (#111)
    assert "verify-ref" in GUIDE["exit_codes"]["2"]
    assert "precedence" in GUIDE["exit_codes"]["2"]


def test_schema_file_matches_the_validation():
    from lexcore.refs import OPTIONAL_FIELDS, SCHEMA, SHA256_PATTERN

    from .conftest import REPO

    schema = json.loads((REPO / "schemas" / "lexcore-ref-1.json").read_text(encoding="utf-8"))

    assert schema["required"] == ["id", "sha256"]
    assert set(schema["properties"]) == {"schema", "id", "sha256", *OPTIONAL_FIELDS}
    # consumers may keep their own fields next to the reference (#111)
    assert schema["additionalProperties"] is True
    assert schema["properties"]["schema"]["const"] == SCHEMA
    assert schema["properties"]["sha256"]["pattern"] == SHA256_PATTERN
    assert schema["properties"]["id"]["minLength"] == 1


def test_verify_ref_reads_a_single_object_over_several_lines(tmp_path, capsys):
    path = tmp_path / "ref.json"
    path.write_text(json.dumps({"id": OK_ID, "sha256": OK_SHA}, indent=2) + "\n", encoding="utf-8")

    assert main(["verify-ref", str(path)]) == 0

    assert capsys.readouterr().out.splitlines() == [
        f"ok  {OK_ID}",
        "1 ok, 0 changed, 0 unknown, 0 malformed",
    ]


def test_verify_ref_reports_stdin_decode_error(monkeypatch, capsys):
    stream = io.TextIOWrapper(io.BytesIO(b"\xff"), encoding="utf-8")
    monkeypatch.setattr("sys.stdin", stream)
    assert main(["verify-ref", "-", "--json"]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("lexcore verify-ref: cannot read stdin:")
