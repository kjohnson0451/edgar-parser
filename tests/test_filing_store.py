import logging
from datetime import UTC, datetime
from pathlib import Path

import pytest

from edgar_parser.filing_envelope_generated import FilingEnvelope
from edgar_parser.filing_store import LoggingFilingStore
from edgar_parser.process_filing import process_filing

FORM4_XML = (Path(__file__).parent / "fixtures" / "form4.xml").read_text()


def test_logging_store_logs_summary_without_raw_xml(
    caplog: pytest.LogCaptureFixture,
) -> None:
    envelope = FilingEnvelope(
        cik="1",
        accession_number="0009999991-26-000001",
        form_type="4",
        filed_at="2026-01-16",
        raw_xml=FORM4_XML,
        fetched_at=datetime(2026, 1, 16, 12, tzinfo=UTC),
    )

    with caplog.at_level(logging.INFO):
        process_filing(envelope, LoggingFilingStore())

    assert "0009999991-26-000001" in caplog.text
    assert "Example Widgets Inc." in caplog.text
    assert "non_derivative_transactions=2" in caplog.text
    assert "ownershipDocument" not in caplog.text
