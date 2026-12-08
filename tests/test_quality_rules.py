
import pytest

from ingestion.investigate_quality import (
    normalize_identifier,
    parse_brazilian_number,
)


@pytest.mark.parametrize(
    "value, expected",
    [
        ("7891234567890", "7891234567890"),
        ("0001234567890", "0001234567890"),
        ("7.89988852025001E+14", "789988852025001"),
        ("1.79E+20", "179000000000000000000"),
        ("789.123.456-00", "78912345600"),
        ("", None),
        ("   ", None),
        (None, None),
    ],
)
def test_normalize_identifier(value, expected):
    assert normalize_identifier(value) == expected


@pytest.mark.parametrize(
    "value, expected",
    [
        ("1.234,56", 1234.56),
        ("495.003,76", 495003.76),
        ("100,50", 100.50),
        ("-5.349,68", -5349.68),
        ("0,00", 0.0),
        ("", None),
        ("   ", None),
        ("valor inválido", None),
        (None, None),
    ],
)
def test_parse_brazilian_number(value, expected):
    assert parse_brazilian_number(value) == expected
