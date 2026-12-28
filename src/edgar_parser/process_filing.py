from collections.abc import Mapping
from typing import Protocol

from edgar_parser.errors import UnparseableFilingError
from edgar_parser.filing_envelope_generated import FilingEnvelope
from edgar_parser.filing_store import FilingStore
from edgar_parser.form4_parser import Form4Parser
from edgar_parser.parsed_filing import ParsedFiling


class FilingParser(Protocol):
    def parse(self, envelope: FilingEnvelope) -> ParsedFiling:
        """Raise UnparseableFilingError if the filing can't be parsed."""


# To support another form type, add its parser here.
PARSERS_BY_FORM_TYPE: Mapping[str, FilingParser] = {"4": Form4Parser()}


def process_filing(envelope: FilingEnvelope, store: FilingStore) -> None:
    """Parse the filing and hand the result to the store.

    Raises UnparseableFilingError if the form type is unsupported or the
    filing can't be parsed. Nothing is saved in either case.
    """
    parser = PARSERS_BY_FORM_TYPE.get(envelope.form_type)
    if parser is None:
        raise UnparseableFilingError(f"unsupported form type: {envelope.form_type!r}")

    store.save(envelope, parser.parse(envelope))
