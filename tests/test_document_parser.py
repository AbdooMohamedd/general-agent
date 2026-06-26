from agent.tools.document_parser import _parse


def test_parse_missing_file():
    assert _parse("/no/such/file.txt").startswith("Error: file not found")


def test_parse_text_file(tmp_path):
    f = tmp_path / "note.txt"
    f.write_text("Hello from a plain text file.", encoding="utf-8")
    out = _parse(str(f))
    assert "Hello from a plain text file." in out


def test_parse_csv_file(tmp_path):
    f = tmp_path / "data.csv"
    f.write_text("name,score\nAlice,10\nBob,7\n", encoding="utf-8")
    out = _parse(str(f))
    assert "Alice" in out and "Bob" in out
