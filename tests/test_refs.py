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
