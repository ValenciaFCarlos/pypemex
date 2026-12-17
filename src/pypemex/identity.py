"""Who is asking the SEC: name and email, kept in memory only.

The SEC asks every program that downloads from it to say who is asking. The
name and the email given here are used for one thing: the ``User-Agent``
header of the request to the SEC. They are never written to disk, logged or
sent anywhere else, and pypemex has no telemetry and no server.
"""
from __future__ import annotations

import os
import re
import sys
from dataclasses import dataclass

NAME_ENV = "PYPEMEX_NAME"
EMAIL_ENV = "PYPEMEX_EMAIL"

NAME_MARKER = "<your name or organization>"
EMAIL_MARKER = "<an email where the SEC could reach you>"

OTHER_SOURCES_MESSAGE = "Other sources are coming in later versions"
CONSENT_QUESTION = "Include data from the SEC? [y/N] "

SEC_EXPLANATION = f"""\
The SEC (U.S. Securities and Exchange Commission) is the U.S. financial regulator.
Pemex files its reports there, and the SEC publishes them as free public data.

The SEC asks every program that downloads from it to say who is asking, so it can
get in touch if a program misbehaves. For that, pypemex needs {NAME_MARKER}
and {EMAIL_MARKER}.

No account and no password are needed. pypemex does not save, log or send these
two items anywhere except in the header of its request to the SEC. They stay in
memory only while this session lasts.
"""

_EMAIL_FORMAT = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_MAX_ATTEMPTS = 3


class IdentityError(ValueError):
    """The name or the email is missing or has an invalid format."""


@dataclass(frozen=True)
class Identity:
    name: str
    email: str

    @property
    def user_agent(self) -> str:
        """The header value the SEC asks for: ``<name> <email>``."""
        return f"{self.name} {self.email}"


# In-memory state of this session. Nothing here is ever persisted.
_session: dict = {"identity": None, "declined": False}


def reset_session() -> None:
    """Forget the identity and the answer to the question (used by tests)."""
    _session["identity"] = None
    _session["declined"] = False


def is_valid_email(email: str) -> bool:
    return bool(_EMAIL_FORMAT.match(email))


def _clean(value: str | None) -> str:
    return (value or "").strip()


def _is_windows_nul(stdin) -> bool:
    """On Windows the NUL device reports isatty() as True; a real console accepts GetConsoleMode."""
    if sys.platform != "win32" or stdin is not sys.__stdin__:
        return False
    try:
        import ctypes
        import msvcrt

        handle = msvcrt.get_osfhandle(stdin.fileno())
        return not ctypes.windll.kernel32.GetConsoleMode(handle, ctypes.byref(ctypes.c_uint32()))
    except Exception:
        return False


def _interactive() -> bool:
    stdin = sys.stdin
    if stdin is None or not hasattr(stdin, "isatty") or not stdin.isatty():
        return False
    return not _is_windows_nul(stdin)


def has_sec_identity_input(name: str | None = None, email: str | None = None) -> bool:
    """True if any identity data is at hand: arguments, environment or this session's memory."""
    return bool(
        _clean(name) or _clean(email)
        or _clean(os.environ.get(NAME_ENV)) or _clean(os.environ.get(EMAIL_ENV))
        or _session["identity"] is not None
    )


def can_ask_user() -> bool:
    """True when pypemex may ask questions: the process is attached to a terminal."""
    return _interactive()


def _ask(prompt: str, valid) -> str:
    for _ in range(_MAX_ATTEMPTS):
        answer = input(prompt).strip()
        if valid(answer):
            return answer
        print("That does not look right. Please try again.")
    raise IdentityError("No valid answer was given.")


def _missing_error(missing: list[str]) -> IdentityError:
    return IdentityError(
        f"The SEC requires every automated request to say who is asking. Missing: "
        f"{', '.join(missing)}. Pass name=... and email=... or set the "
        f"{NAME_ENV} and {EMAIL_ENV} environment variables "
        f"(name: {NAME_MARKER}; email: {EMAIL_MARKER}). pypemex does not store them."
    )


def sec_identity(name: str | None = None, email: str | None = None) -> Identity | None:
    """Return who is asking the SEC, or None if the user declined the SEC.

    Order: arguments, then ``PYPEMEX_NAME`` / ``PYPEMEX_EMAIL``, then this
    session's memory. If nothing is known and the terminal is interactive,
    explain what the SEC is and ask "Include data from the SEC? [y/N]". In an
    automated process nothing is asked: missing data is an error.
    """
    name = _clean(name) or _clean(os.environ.get(NAME_ENV))
    email = _clean(email) or _clean(os.environ.get(EMAIL_ENV))
    known = _session["identity"]
    if known is not None:
        name, email = name or known.name, email or known.email
    if email and not is_valid_email(email):
        raise IdentityError("The email does not look like an email address (a name, an at sign and a domain).")

    if not name and not email:
        if _session["declined"]:
            return None
        if not _interactive():
            raise _missing_error(["name", "email"])
        print(SEC_EXPLANATION)
        if input(CONSENT_QUESTION).strip().lower() not in ("y", "yes"):
            _session["declined"] = True
            return None

    if not name or not email:
        if not _interactive():
            raise _missing_error([n for n, v in (("name", name), ("email", email)) if not v])
        if not name:
            name = _ask(f"Enter {NAME_MARKER}: ", bool)
        if not email:
            email = _ask(f"Enter {EMAIL_MARKER}: ", is_valid_email)

    identity = Identity(name=name, email=email)
    _session["identity"] = identity
    return identity
