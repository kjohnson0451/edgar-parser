from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from edgar_parser import main
from edgar_parser.filing_envelope_generated import FilingEnvelope
from edgar_parser.parsed_filing import ParsedFiling

FILINGS_PATH = "/api/v1/filings"
FORM4_XML = (Path(__file__).parent / "fixtures" / "form4.xml").read_text()

# By default the client re-raises unhandled exceptions. Turning that off shows
# the 500 a real caller would get.
client = TestClient(main.app, raise_server_exceptions=False)


def make_envelope_json(**overrides: str) -> dict[str, str]:
    return {
        "cik": "1",
        "accession_number": "0009999991-26-000001",
        "form_type": "4",
        "filed_at": "2026-01-16",
        "raw_xml": FORM4_XML,
        "fetched_at": "2026-01-16T12:00:00Z",
        **overrides,
    }


def test_healthz_returns_ok() -> None:
    response = client.get("/healthz")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_parsed_filing_returns_200() -> None:
    response = client.post(FILINGS_PATH, json=make_envelope_json())

    assert response.status_code == 200


@pytest.mark.parametrize(
    ("overrides", "expected_reason"),
    [
        pytest.param(
            {"form_type": "4/A"}, "unsupported form type", id="unsupported form type"
        ),
        pytest.param(
            {"raw_xml": "<ownershipDocument>"}, "malformed XML", id="malformed XML"
        ),
    ],
)
def test_unparseable_filing_returns_422_with_reason(
    overrides: dict[str, str], expected_reason: str
) -> None:
    response = client.post(FILINGS_PATH, json=make_envelope_json(**overrides))

    assert response.status_code == 422
    assert expected_reason in response.json()["detail"]


def test_missing_envelope_field_returns_500_without_filing_content(
    caplog: pytest.LogCaptureFixture,
) -> None:
    envelope_json = make_envelope_json()
    del envelope_json["cik"]

    response = client.post(FILINGS_PATH, json=envelope_json)

    assert response.status_code == 500
    assert "cik" in response.text
    assert "cik" in caplog.text
    # Pydantic reports the whole envelope as the input of a missing field.
    assert "ownershipDocument" not in response.text
    assert "ownershipDocument" not in caplog.text


def test_unknown_envelope_field_returns_500() -> None:
    response = client.post(FILINGS_PATH, json=make_envelope_json(new_field="value"))

    assert response.status_code == 500


def test_invalid_json_returns_500() -> None:
    response = client.post(
        FILINGS_PATH, content="{", headers={"Content-Type": "application/json"}
    )

    assert response.status_code == 500


def test_unexpected_exception_returns_500(monkeypatch: pytest.MonkeyPatch) -> None:
    class BrokenFilingStore:
        def save(self, envelope: FilingEnvelope, parsed_filing: ParsedFiling) -> None:
            raise RuntimeError("store is broken")

    monkeypatch.setattr(main, "filing_store", BrokenFilingStore())

    response = client.post(FILINGS_PATH, json=make_envelope_json())

    assert response.status_code == 500
