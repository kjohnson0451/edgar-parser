import logging
from typing import Protocol

from edgar_parser.filing_envelope_generated import FilingEnvelope
from edgar_parser.parsed_filing import ParsedFiling

logger = logging.getLogger(__name__)


class FilingStore(Protocol):
    def save(self, envelope: FilingEnvelope, parsed_filing: ParsedFiling) -> None:
        """Hand over a parsed filing and the envelope it came from.

        The envelope is included because the store also keeps the raw XML
        (ADR-0005).
        """


class LoggingFilingStore:
    """Temporary stand-in until edgar-store accepts filings. Persists nothing.

    Logs a summary of each filing and discards the data. Replace it with an
    HTTP client for edgar-store (ADR-0003).
    """

    def save(self, envelope: FilingEnvelope, parsed_filing: ParsedFiling) -> None:
        logger.info(
            "parsed filing, not persisted: accession_number=%s issuer_cik=%s "
            "issuer_name=%r non_derivative_transactions=%d",
            envelope.accession_number,
            parsed_filing.issuer.cik,
            parsed_filing.issuer.name,
            len(parsed_filing.non_derivative_transactions),
        )
