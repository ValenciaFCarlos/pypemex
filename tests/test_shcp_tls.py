"""SHCP-CERT: the YR2 intermediate certificate, trusted only for the SHCP host, with TLS verification always on. No network."""
import hashlib
import ssl
import urllib.error
import urllib.request
import warnings
from datetime import datetime, timezone
from importlib import resources
from pathlib import Path

import pytest

from pypemex.sources import shcp
from pypemex.sources.edgar import RateLimiter

YR2_SHA256 = "238B85A0099C65B970477D5724F1A1D475CE5058CFFE4EFA8733899BDB863C47"  # wh3c.md, from the AIA of the SHCP leaf
WARN_DAYS = 180
ROOT = Path(__file__).resolve().parent.parent


def _pem() -> str:
    return resources.files("pypemex.sources").joinpath("certs", shcp.INTERMEDIATE_PEM).read_text(encoding="ascii")


def _der(context: ssl.SSLContext) -> set[str]:
    return {hashlib.sha256(c).hexdigest().upper() for c in context.get_ca_certs(binary_form=True)}


def test_pem_loads_from_the_package_and_matches_the_expected_fingerprint():
    pem = _pem()
    assert pem.startswith("-----BEGIN CERTIFICATE-----")
    assert hashlib.sha256(ssl.PEM_cert_to_DER_cert(pem)).hexdigest().upper() == YR2_SHA256


def test_pem_is_declared_as_package_data():
    assert 'certs/*.pem' in (ROOT / "pyproject.toml").read_text(encoding="utf-8")


def test_the_extra_certificate_only_goes_into_the_shcp_context():
    # compare with the plain default context: some systems (Windows) may already hold YR2 in their own store
    baseline = _der(ssl.create_default_context())
    assert _der(shcp.ssl_context_for(shcp.SHCP_HOST)) == baseline | {YR2_SHA256}
    for other in ("www.sec.gov", "www.pemex.com", "yr2.i.lencr.org", None):
        assert _der(shcp.ssl_context_for(other)) == baseline


def test_contexts_keep_verification_on():
    for host in (shcp.SHCP_HOST, "www.sec.gov"):
        context = shcp.ssl_context_for(host)
        assert context.verify_mode == ssl.CERT_REQUIRED and context.check_hostname is True


def test_the_default_opener_hands_the_shcp_context_to_urlopen_for_the_shcp_url(monkeypatch):
    seen = {}

    def fake(request, timeout=None, context=None):
        seen["context"] = context
        raise urllib.error.URLError("stop")

    monkeypatch.setattr(urllib.request, "urlopen", fake)
    with pytest.raises(shcp.ShcpDownloadError):
        shcp.remote_status(limiter=RateLimiter(clock=lambda: 0.0, sleep=lambda s: None))
    assert YR2_SHA256 in _der(seen["context"])  # the SHCP URL gets the SHCP context


def test_a_tls_failure_says_host_cause_and_to_update_pypemex_without_retrying():
    calls = []

    def failing(request, timeout=None):
        calls.append(request.get_method())
        raise urllib.error.URLError(ssl.SSLCertVerificationError("unable to get local issuer certificate"))

    with pytest.raises(shcp.ShcpDownloadError) as caught:
        shcp.remote_status(failing, RateLimiter(clock=lambda: 0.0, sleep=lambda s: None))
    message = str(caught.value)
    assert shcp.SHCP_HOST in message and "unable to get local issuer certificate" in message
    assert "Update pypemex" in message and "never turned off" in message
    assert calls == ["HEAD"]  # one attempt, no insecure retry


def test_no_code_or_test_path_turns_verification_off():
    forbidden = ["CERT" + "_NONE", "verify" + "=False", "verify" + " = False", "_create_unverified" + "_context",
                 "check_hostname" + " = False", "check_hostname" + "=False", "curl" + " -k", "--insec" + "ure"]
    offenders = []
    for folder in (ROOT / "src", ROOT / "tests", ROOT / "tools"):
        for path in folder.rglob("*.py"):
            text = path.read_text(encoding="utf-8", errors="replace")
            offenders += [f"{path.name}: {word}" for word in forbidden if word in text]
    assert offenders == []


def test_the_certificate_is_not_expired_and_warns_before_it_does():
    probe = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    probe.load_verify_locations(cadata=_pem())
    expiry = datetime.fromtimestamp(ssl.cert_time_to_seconds(probe.get_ca_certs()[0]["notAfter"]), timezone.utc)
    days = (expiry - datetime.now(timezone.utc)).days
    assert days > 0, f"the bundled YR2 certificate expired on {expiry:%Y-%m-%d}: replace {shcp.INTERMEDIATE_PEM}"
    if days < WARN_DAYS:
        warnings.warn(f"the bundled YR2 certificate expires in {days} days ({expiry:%Y-%m-%d}); replace it", stacklevel=1)
    assert expiry.date().isoformat() == "2028-09-02"
