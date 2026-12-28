from datetime import UTC, datetime
from pathlib import Path

import pytest

from edgar_parser.errors import UnparseableFilingError
from edgar_parser.filing_envelope_generated import FilingEnvelope
from edgar_parser.form4_parser import Form4Parser
from edgar_parser.parsed_filing import ParsedFiling
from edgar_parser.process_filing import process_filing

FORM4_XML = (Path(__file__).parent / "fixtures" / "form4.xml").read_text()


class RecordingFilingStore:
    """Remembers what it was asked to save."""

    def __init__(self) -> None:
        self.saved: list[tuple[FilingEnvelope, ParsedFiling]] = []

    def save(self, envelope: FilingEnvelope, parsed_filing: ParsedFiling) -> None:
        self.saved.append((envelope, parsed_filing))


def make_envelope(form_type: str = "4", raw_xml: str = FORM4_XML) -> FilingEnvelope:
    return FilingEnvelope(
        cik="1",
        accession_number="0009999991-26-000001",
        form_type=form_type,
        filed_at="2026-01-16",
        raw_xml=raw_xml,
        fetched_at=datetime(2026, 1, 16, 12, tzinfo=UTC),
    )


def test_saves_parsed_filing_with_unchanged_envelope() -> None:
    store = RecordingFilingStore()

    process_filing(make_envelope(), store)

    expected_envelope = make_envelope()
    assert store.saved == [(expected_envelope, Form4Parser().parse(expected_envelope))]


@pytest.mark.parametrize("form_type", ["4/A", "3", "10-Q", ""])
def test_unsupported_form_type_is_rejected(form_type: str) -> None:
    store = RecordingFilingStore()

    with pytest.raises(UnparseableFilingError, match="unsupported form type"):
        process_filing(make_envelope(form_type=form_type), store)

    assert store.saved == []


def test_unparseable_filing_is_not_saved() -> None:
    store = RecordingFilingStore()

    with pytest.raises(UnparseableFilingError, match="malformed XML"):
        process_filing(make_envelope(raw_xml="<ownershipDocument>"), store)

    assert store.saved == []
