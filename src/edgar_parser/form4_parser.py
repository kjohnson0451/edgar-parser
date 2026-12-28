import re
from datetime import date
from decimal import Decimal, InvalidOperation
from xml.etree import ElementTree
from xml.etree.ElementTree import Element

from edgar_parser.errors import UnparseableFilingError
from edgar_parser.filing_envelope_generated import FilingEnvelope
from edgar_parser.parsed_filing import (
    Issuer,
    NonDerivativeTransaction,
    ParsedFiling,
    ReportingOwner,
)

# XML dates may carry a time zone, e.g. "2026-01-15-05:00".
DATE_PATTERN = re.compile(r"([0-9]{4}-[0-9]{2}-[0-9]{2})(?:Z|[+-][0-9]{2}:[0-9]{2})?")

FLAG_VALUES = {"1": True, "true": True, "0": False, "false": False}


class Form4Parser:
    """Parses the parts of a Form 4 that ADR-0006 puts in scope."""

    def parse(self, envelope: FilingEnvelope) -> ParsedFiling:
        """Raise UnparseableFilingError if the XML isn't a usable Form 4."""
        try:
            document = ElementTree.fromstring(envelope.raw_xml)
        except ElementTree.ParseError as error:
            raise UnparseableFilingError(f"malformed XML: {error}") from error

        if document.tag != "ownershipDocument":
            raise UnparseableFilingError(
                f"expected root element ownershipDocument, got {document.tag}"
            )

        return ParsedFiling(
            accession_number=envelope.accession_number,
            form_type=envelope.form_type,
            period_of_report=_required_date(document, "periodOfReport"),
            issuer=_parse_issuer(document),
            reporting_owners=_parse_reporting_owners(document),
            non_derivative_transactions=_parse_non_derivative_transactions(document),
        )


def _parse_issuer(document: Element) -> Issuer:
    return Issuer(
        cik=_required_text(document, "issuer/issuerCik"),
        name=_required_text(document, "issuer/issuerName"),
        trading_symbol=_optional_text(document, "issuer/issuerTradingSymbol"),
    )


def _parse_reporting_owners(document: Element) -> list[ReportingOwner]:
    owners = [
        ReportingOwner(
            cik=_required_text(owner, "reportingOwnerId/rptOwnerCik"),
            name=_required_text(owner, "reportingOwnerId/rptOwnerName"),
            is_director=_flag(owner, "reportingOwnerRelationship/isDirector"),
            is_officer=_flag(owner, "reportingOwnerRelationship/isOfficer"),
            officer_title=_optional_text(
                owner, "reportingOwnerRelationship/officerTitle"
            ),
            is_ten_percent_owner=_flag(
                owner, "reportingOwnerRelationship/isTenPercentOwner"
            ),
            is_other=_flag(owner, "reportingOwnerRelationship/isOther"),
        )
        for owner in document.findall("reportingOwner")
    ]
    if not owners:
        raise UnparseableFilingError("missing required element reportingOwner")
    return owners


def _parse_non_derivative_transactions(
    document: Element,
) -> list[NonDerivativeTransaction]:
    return [
        NonDerivativeTransaction(
            security_title=_required_text(transaction, "securityTitle/value"),
            transaction_date=_required_date(transaction, "transactionDate/value"),
            transaction_code=_required_text(
                transaction, "transactionCoding/transactionCode"
            ),
            shares=_required_decimal(
                transaction, "transactionAmounts/transactionShares/value"
            ),
            price_per_share=_optional_decimal(
                transaction, "transactionAmounts/transactionPricePerShare/value"
            ),
            acquired_disposed_code=_required_text(
                transaction,
                "transactionAmounts/transactionAcquiredDisposedCode/value",
            ),
            shares_owned_after_transaction=_optional_decimal(
                transaction,
                "postTransactionAmounts/sharesOwnedFollowingTransaction/value",
            ),
            direct_or_indirect_ownership=_required_text(
                transaction, "ownershipNature/directOrIndirectOwnership/value"
            ),
        )
        for transaction in document.findall(
            "nonDerivativeTable/nonDerivativeTransaction"
        )
    ]


def _optional_text(parent: Element, path: str) -> str | None:
    """Return the element's trimmed text, or None if it's absent or blank."""
    return (parent.findtext(path) or "").strip() or None


def _required_text(parent: Element, path: str) -> str:
    text = _optional_text(parent, path)
    if text is None:
        raise UnparseableFilingError(f"missing required element {path} in {parent.tag}")
    return text


def _required_date(parent: Element, path: str) -> date:
    text = _required_text(parent, path)
    match = DATE_PATTERN.fullmatch(text)
    if match is None:
        raise UnparseableFilingError(f"invalid date in {path}: {text!r}")
    try:
        return date.fromisoformat(match.group(1))
    except ValueError as error:
        raise UnparseableFilingError(f"invalid date in {path}: {text!r}") from error


def _optional_decimal(parent: Element, path: str) -> Decimal | None:
    text = _optional_text(parent, path)
    if text is None:
        return None
    try:
        number = Decimal(text)
    except InvalidOperation as error:
        raise UnparseableFilingError(f"invalid number in {path}: {text!r}") from error
    # Decimal accepts "NaN" and "Infinity", which aren't share counts or prices.
    if not number.is_finite():
        raise UnparseableFilingError(f"invalid number in {path}: {text!r}")
    return number


def _required_decimal(parent: Element, path: str) -> Decimal:
    number = _optional_decimal(parent, path)
    if number is None:
        raise UnparseableFilingError(f"missing required element {path} in {parent.tag}")
    return number


def _flag(parent: Element, path: str) -> bool:
    """Return the element's boolean value. Filers may omit flags that are false."""
    text = _optional_text(parent, path)
    if text is None:
        return False
    if text not in FLAG_VALUES:
        raise UnparseableFilingError(f"invalid flag in {path}: {text!r}")
    return FLAG_VALUES[text]
