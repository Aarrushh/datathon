"""Tests of the small shared helpers and the tables helper: each returns the expected result on a fixed input."""

import hashlib
import math

import numpy as np
import pandas as pd
import pytest

from pipeline.common import (
    distance_km,
    file_checksum,
    html_to_text,
    pdf_to_text,
    read_table,
    write_table,
)
from pipeline.common.distance import EARTH_RADIUS_KM


def one_page_pdf(words):
    """The bytes of a one-page PDF that shows `words`."""
    stream = b"BT /F1 12 Tf 72 720 Td (" + words.encode("ascii") + b") Tj ET"
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length "
        + str(len(stream)).encode("ascii")
        + b" >>\nstream\n"
        + stream
        + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = b"%PDF-1.4\n"
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += str(number).encode("ascii") + b" 0 obj\n" + body + b"\nendobj\n"
    start = len(out)
    out += (
        b"xref\n0 " + str(len(objects) + 1).encode("ascii") + b"\n0000000000 65535 f \n"
    )
    for offset in offsets:
        out += ("%010d 00000 n \n" % offset).encode("ascii")
    out += (
        b"trailer\n<< /Size "
        + str(len(objects) + 1).encode("ascii")
        + b" /Root 1 0 R >>\n"
    )
    out += b"startxref\n" + str(start).encode("ascii") + b"\n%%EOF\n"
    return out


def test_distance_of_one_degree_along_the_equator():
    assert distance_km(0.0, 0.0, 0.0, 1.0) == pytest.approx(
        math.pi * EARTH_RADIUS_KM / 180, rel=1e-12
    )


def test_distance_from_the_equator_to_the_pole():
    assert distance_km(0.0, 10.0, 90.0, 10.0) == pytest.approx(
        math.pi * EARTH_RADIUS_KM / 2, rel=1e-12
    )


def test_distance_is_zero_for_the_same_point_and_the_same_both_ways():
    assert distance_km(40.4, -3.7, 40.4, -3.7) == 0
    assert distance_km(40.4, -3.7, 41.4, 2.2) == distance_km(41.4, 2.2, 40.4, -3.7)


def test_distance_works_on_arrays():
    result = distance_km(
        np.array([0.0, 0.0]),
        np.array([0.0, 0.0]),
        np.array([0.0, 90.0]),
        np.array([1.0, 0.0]),
    )
    expected = [math.pi * EARTH_RADIUS_KM / 180, math.pi * EARTH_RADIUS_KM / 2]
    assert result == pytest.approx(expected, rel=1e-12)


def test_checksum_of_a_fixed_file(tmp_path):
    path = tmp_path / "fixed.bin"
    path.write_bytes(b"abc")
    assert (
        file_checksum(path)
        == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    )


def test_checksum_of_a_file_longer_than_one_block(tmp_path):
    content = b"0123456789abcdef" * 100_000
    path = tmp_path / "long.bin"
    path.write_bytes(content)
    assert file_checksum(path) == hashlib.sha256(content).hexdigest()


def test_html_to_text_keeps_visible_text_only():
    html = (
        "<html><head><title>Hidden title</title><style>p {color: red}</style></head>"
        "<body><h1>Depot   list</h1><script>var hidden = 1;</script>"
        "<p>First &amp; second</p><div>Third<br>Fourth</div><table><tr><td>A</td><td>B</td></tr></table>"
        "</body></html>"
    )
    assert html_to_text(html) == "Depot list\nFirst & second\nThird\nFourth\nA\nB"


def test_pdf_to_text_marks_the_page_and_returns_its_text(tmp_path):
    path = tmp_path / "fixed.pdf"
    path.write_bytes(one_page_pdf("Hello depot"))
    assert pdf_to_text(str(path)) == "\n=== page 1 ===\nHello depot"


def test_a_table_written_and_read_back_is_the_same(tmp_path):
    frame = pd.DataFrame(
        {"line_id": ["001", "N26"], "daily_km": [1234.5, 0.25], "peak_buses": [12, 3]}
    )
    path = tmp_path / "table.csv"
    write_table(frame, path, index=False)
    assert (
        path.read_bytes().replace(b"\r\n", b"\n")
        == b"line_id,daily_km,peak_buses\n001,1234.5,12\nN26,0.25,3\n"
    )
    back = read_table(path, dtype={"line_id": str})
    assert list(back.columns) == ["line_id", "daily_km", "peak_buses"]
    assert back["line_id"].tolist() == ["001", "N26"]
    assert back["daily_km"].tolist() == [1234.5, 0.25]
    assert back["peak_buses"].tolist() == [12, 3]


def test_tables_use_the_pandas_defaults_unless_the_caller_says_otherwise(tmp_path):
    path = tmp_path / "defaults.csv"
    write_table(pd.DataFrame({"line_id": ["001"]}), path)
    assert path.read_bytes().replace(b"\r\n", b"\n") == b",line_id\n0,001\n"
    assert read_table(path)["line_id"].tolist() == [1]


def test_reading_a_missing_table_is_an_error(tmp_path):
    with pytest.raises(FileNotFoundError):
        read_table(tmp_path / "missing.csv")
