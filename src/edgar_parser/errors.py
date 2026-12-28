class UnparseableFilingError(Exception):
    """The filing itself can't be parsed, so sending it again will never succeed.

    This is the only exception reported as a permanent failure (ADR-0007).
    Raise it only for conditions that are known to be the filing's fault.
    """
