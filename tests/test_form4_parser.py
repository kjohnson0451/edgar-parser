from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path

import pytest

from edgar_parser.errors import UnparseableFilingError
from edgar_parser.filing_envelope_generated import FilingEnvelope
from edgar_parser.form4_parser import Form4Parser
from edgar_parser.parsed_filing import (
    Issuer,
    NonDerivativeTransaction,
    ParsedFiling,
    ReportingOwner,
)

FIXTURES = Path(__file__).parent / "fixtures"
FORM4_XML = (FIXTURES / "form4.xml").read_text()


def make_envelope(raw_xml: str) -> FilingEnvelope:
    return FilingEnvelope(
        # Differs from every CIK in the fixtures, to show it isn't used.
        cik="1",
        accession_number="0009999991-26-000001",
        form_type="4",
        filed_at="2026-01-16",
        raw_xml=raw_xml,
        fetched_at=datetime(2026, 1, 16, 12, tzinfo=UTC),
    )


def replace_once(old: str, new: str) -> str:
    """Return the Form 4 fixture with the first occurrence of old replaced."""
    assert old in FORM4_XML
    return FORM4_XML.replace(old, new, 1)


def test_parses_every_in_scope_field() -> None:
    parsed_filing = Form4Parser().parse(make_envelope(FORM4_XML))

    assert parsed_filing == ParsedFiling(
        accession_number="0009999991-26-000001",
        form_type="4",
        period_of_report=date(2026, 1, 15),
        issuer=Issuer(
            cik="0009999991", name="Example Widgets Inc.", trading_symbol="EXWI"
        ),
        reporting_owners=[
            ReportingOwner(
                cik="0009999992",
                name="Sample Pat",
                is_director=True,
                is_officer=True,
                officer_title="Chief Executive Officer",
                is_ten_percent_owner=False,
                is_other=False,
            ),
            ReportingOwner(
                cik="0009999993",
                name="Example Holdings LLC",
                is_director=False,
                is_officer=False,
                officer_title=None,
                is_ten_percent_owner=True,
                is_other=False,
            ),
        ],
        non_derivative_transactions=[
            NonDerivativeTransaction(
                security_title="Common Stock",
                transaction_date=date(2026, 1, 14),
                transaction_code="S",
                shares=Decimal("1000.5"),
                price_per_share=Decimal("12.10"),
                acquired_disposed_code="D",
                shares_owned_after_transaction=Decimal(5000),
                direct_or_indirect_ownership="D",
            ),
            NonDerivativeTransaction(
                security_title="Common Stock",
                transaction_date=date(2026, 1, 15),
                transaction_code="G",
                shares=Decimal(200),
                price_per_share=None,
                acquired_disposed_code="A",
                shares_owned_after_transaction=None,
                direct_or_indirect_ownership="I",
            ),
        ],
    )


def test_shares_and_prices_are_decimal() -> None:
    parsed_filing = Form4Parser().parse(make_envelope(FORM4_XML))

    transaction = parsed_filing.non_derivative_transactions[0]
    # Decimal("1000.5") == 1000.5, so comparing values wouldn't catch a float.
    assert isinstance(transaction.shares, Decimal)
    assert isinstance(transaction.price_per_share, Decimal)
    assert isinstance(transaction.shares_owned_after_transaction, Decimal)


def test_derivative_only_filing_has_no_transactions() -> None:
    raw_xml = (FIXTURES / "form4_derivative_only.xml").read_text()

    parsed_filing = Form4Parser().parse(make_envelope(raw_xml))

    assert parsed_filing.non_derivative_transactions == []


def test_blank_trading_symbol_is_none() -> None:
    raw_xml = replace_once("EXWI", " ")

    parsed_filing = Form4Parser().parse(make_envelope(raw_xml))

    assert parsed_filing.issuer.trading_symbol is None


@pytest.mark.parametrize(
    ("raw_xml", "expected_message"),
    [
        pytest.param("", "malformed XML", id="empty"),
        pytest.param("<ownershipDocument>", "malformed XML", id="unclosed element"),
        pytest.param("<html/>", "expected root element", id="wrong root element"),
        pytest.param(
            replace_once("<issuerCik>0009999991</issuerCik>", ""),
            "missing required element issuer/issuerCik",
            id="missing element",
        ),
        pytest.param(
            replace_once("<value>1000.5</value>", "<value/>"),
            "missing required element transactionAmounts/transactionShares",
            id="blank shares",
        ),
        pytest.param(
            FORM4_XML.replace("reportingOwner>", "ignored>"),
            "missing required element reportingOwner",
            id="no reporting owners",
        ),
        pytest.param(
            replace_once("2026-01-15", "01/15/2026"), "invalid date", id="date format"
        ),
        pytest.param(
            replace_once("2026-01-15", "2026-02-30"), "invalid date", id="no such day"
        ),
        pytest.param(
            replace_once("1000.5", "many"), "invalid number", id="not a number"
        ),
        pytest.param(replace_once("1000.5", "NaN"), "invalid number", id="NaN"),
        pytest.param(
            replace_once("12.10", "Infinity"), "invalid number", id="infinity"
        ),
        pytest.param(
            replace_once("<isDirector>1<", "<isDirector>yes<"),
            "invalid flag",
            id="flag",
        ),
    ],
)
def test_unparseable_filing_is_rejected(raw_xml: str, expected_message: str) -> None:
    with pytest.raises(UnparseableFilingError, match=expected_message):
        Form4Parser().parse(make_envelope(raw_xml))
