from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(frozen=True)
class Issuer:
    cik: str
    name: str
    trading_symbol: str | None


@dataclass(frozen=True)
class ReportingOwner:
    cik: str
    name: str
    is_director: bool
    is_officer: bool
    officer_title: str | None
    is_ten_percent_owner: bool
    is_other: bool


@dataclass(frozen=True)
class NonDerivativeTransaction:
    security_title: str
    transaction_date: date
    transaction_code: str
    shares: Decimal
    # None when the filer left it blank, usually to explain it in a footnote.
    price_per_share: Decimal | None
    acquired_disposed_code: str
    # None when the filer reported the value owned instead of a share count.
    shares_owned_after_transaction: Decimal | None
    direct_or_indirect_ownership: str


@dataclass(frozen=True)
class ParsedFiling:
    accession_number: str
    form_type: str
    period_of_report: date
    issuer: Issuer
    reporting_owners: list[ReportingOwner]
    non_derivative_transactions: list[NonDerivativeTransaction]
