"""Our own dynamic scan (DAST): real HTTP requests to running services, checking
from the outside what SAST and SCA can only infer from the source.

    python security/dast.py --origin http://localhost:8080 --website http://localhost:8080 \\
        --service animals=http://127.0.0.1:8001 --service donations=http://127.0.0.1:8002 \\
        --service enquiries=http://127.0.0.1:8003 --wait-ready 120

Prints one line per finding, `target check-id message`, sorted, then a summary.
Exit codes: 0 nothing found, 1 findings, 2 the scanner itself could not run
(bad arguments, an unreadable OpenAPI file, a service that never answered).

What it checks (ids below; --list-checks prints them)
  Security headers, CORS, staff routes without and with a wrong password,
  the public form rate limit, error pages that leak internals, unexpected HTTP
  methods, odd input that might cause a 500, and the website's CSP meta tag.
  Staff routes and every path come from each service's OpenAPI file, so a new
  route is covered without editing this file.

Safe for the live site by default
  - Read only. Every request is a GET, or a write the service rejects before
    writing anything (an invalid body, no credentials). Requests that could
    create data (complete public forms with odd values) are sent only with
    --allow-state-changing, which only CI passes. Payments are never started.
  - Staff passwords. Routes are swept with NO password, which the services do
    not count as a guess. Exactly one wrong password per service is sent, from
    one place (StaffCredentials), against a budget of WRONG_CREDENTIAL_BUDGET;
    the lockout allows five. If a service already answers 429, that is
    reported once and its other staff checks are skipped.
  - The only limit it trips on purpose is the public form limit, for the
    address it runs from, until its window passes (60 s by default on the
    services). --skip-rate-limits leaves that check out.
  - --wait-ready polls /health first, and again just before each service's
    checks: an idle service scales to zero while the others are being scanned
    (found on Azure, 2026-11-28), and a cold start is not a finding. A
    staff password, if wanted, comes only from the environment
    variable DAST_STAFF_PASSWORD and is never printed.

The expected header values are written here on purpose and not imported from
the services: this is a black box test, so a regression in a service's own
table is caught, not copied.

Standard library only: the scanner must run before anything is installed.
"""

from __future__ import annotations

import argparse
import base64
import http.client
import json
import os
import re
import sys
import time
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from enum import Enum
from html.parser import HTMLParser
from pathlib import Path
from typing import ClassVar, Protocol
from urllib.parse import urlsplit

# --- Check ids. Stable: they appear in CI history and in docs/security/dast.md. --

SECURITY_HEADERS = "dast-security-headers"
CORS = "dast-cors"
STAFF_UNAUTHENTICATED = "dast-staff-no-password"
STAFF_WRONG_CREDENTIAL = "dast-staff-wrong-password"
STAFF_RIGHT_CREDENTIAL = "dast-staff-right-password"
ALREADY_RATE_LIMITED = "dast-already-rate-limited"
RATE_LIMIT = "dast-rate-limit"
ERROR_LEAK = "dast-error-leak"
UNEXPECTED_METHOD = "dast-unexpected-method"
ODD_INPUT = "dast-odd-input"
WEBSITE_CSP = "dast-website-csp"
UNREACHABLE = "dast-unreachable"

EXIT_CLEAN = 0
EXIT_FINDINGS = 1
EXIT_TOOL_ERROR = 2

# --- What the services are expected to do (the black box table) -----------------

EXPECTED_HEADERS: Mapping[str, str] = {
    "x-content-type-options": "nosniff",
    "content-security-policy": "default-src 'none'; frame-ancestors 'none'",
    "referrer-policy": "no-referrer",
    "strict-transport-security": "max-age=31536000; includeSubDomains",
}
STAFF_CACHE_CONTROL = "no-store"

# Text that only appears when a server shows its internals.
LEAK_MARKERS = ("Traceback", 'File "', ".py", "pymssql", "SQL Server", "Werkzeug", "werkzeug", "Debugger")
SERVER_VERSION = re.compile(r"\d+\.\d+")

# --- Safety limits ------------------------------------------------------------------

# Wrong staff passwords per service per run. The services lock an address out
# after five in fifteen minutes; one is enough to prove a wrong one is refused.
WRONG_CREDENTIAL_BUDGET = 1
WRONG_PASSWORD = "dast-deliberately-wrong"  # sast: ignore[py-hardcoded-secret] wrong on purpose: it must be refused
STAFF_PASSWORD_ENV = "DAST_STAFF_PASSWORD"
SCANNER_USER = "dast"

REFUSED_ORIGIN = "https://evil.example"
# The most requests sent to one form while looking for its 429.
RATE_LIMIT_PROBE_CAP = 60
# The longest wait for a Retry-After before sending once more (odd input,
# --check-recovery). The services' public form window is 60 s by default.
PATIENCE_CAP_S = 65
# How many times a patient request waits out a 429 before giving up.
PATIENT_TRIES = 3
READY_POLL_S = 2.0
DEFAULT_TIMEOUT_S = 15.0

HEALTH = "/health"
NOT_A_PAGE = "/dast-no-such-page"
SAMPLE_ID = "1"
METHODS_TO_PROBE = ("PUT", "DELETE", "PATCH", "TRACE")
REFUSED_METHOD_STATUSES = frozenset({404, 405})
JSON = "application/json"
WEBSITE_TARGET = "website"
CSP_PLACEHOLDER = "__CSP_API_ORIGINS__"
CONFIG_KEYS = ("animalsUrl", "donationsUrl", "enquiriesUrl")


# --- Results and errors ----------------------------------------------------------------


@dataclass(frozen=True, order=True)
class Finding:
    """One problem on one target. Ordered by target, check, message: the output order."""

    target: str
    check: str
    message: str

    def __str__(self) -> str:
        return f"{self.target} {self.check} {self.message}"


class ToolError(Exception):
    """The scanner cannot do its job: exit 2."""


class TransportError(Exception):
    """No HTTP answer at all (refused, timed out, TLS failure)."""


@dataclass(frozen=True)
class Response:
    status: int
    headers: Mapping[str, str]  # lower-case names; repeated headers joined with ", "
    body: bytes

    def header(self, name: str) -> str | None:
        return self.headers.get(name.lower())

    @property
    def text(self) -> str:
        return self.body.decode("utf-8", errors="replace")


# --- HTTP -------------------------------------------------------------------------------


class Transport(Protocol):
    def send(
        self, method: str, url: str, headers: Mapping[str, str], body: bytes | None, timeout: float
    ) -> Response: ...


class HttpTransport:
    """http.client, so nothing is done behind the scanner's back: no redirect
    is followed, a 4xx is an answer rather than an exception, and the path is
    sent exactly as written (odd input included)."""

    def send(self, method: str, url: str, headers: Mapping[str, str], body: bytes | None, timeout: float) -> Response:
        parts = urlsplit(url)
        connection_type = http.client.HTTPSConnection if parts.scheme == "https" else http.client.HTTPConnection
        connection = connection_type(parts.netloc, timeout=timeout)
        target = (parts.path or "/") + (f"?{parts.query}" if parts.query else "")
        try:
            connection.request(method, target, body=body, headers=dict(headers))
            answer = connection.getresponse()
            merged: dict[str, str] = {}
            for name, value in answer.getheaders():
                key = name.lower()
                merged[key] = f"{merged[key]}, {value}" if key in merged else value
            return Response(answer.status, merged, answer.read())
        except (OSError, http.client.HTTPException) as error:
            raise TransportError(f"{method} {target}: {error.__class__.__name__}: {error}") from error
        finally:
            connection.close()


class Effect(Enum):
    """What a request may do to the target's data."""

    READ = "read"
    REJECTED = "rejected before any write"
    STATE_CHANGING = "may create data"


@dataclass(frozen=True)
class Sent:
    """A request as the scanner sent it, for tests and the summary. No headers:
    a credential never lands here."""

    target: str
    method: str
    path: str
    effect: Effect
    credential: str  # "none", "wrong" or "right"
    status: int


class Client:
    """The only way checks send requests (StaffCredentials aside).

    Refuses a state-changing request unless --allow-state-changing was given,
    and refuses any Authorization header: staff credentials go through
    StaffCredentials, which counts them. Keeps every answer of 400 or more for
    the error-leak check.
    """

    def __init__(
        self,
        transport: Transport,
        *,
        timeout: float = DEFAULT_TIMEOUT_S,
        allow_state_changing: bool = False,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._transport = transport
        self._timeout = timeout
        self.allow_state_changing = allow_state_changing
        self.sleep = sleep
        self.sent: list[Sent] = []
        self.errors: dict[str, list[tuple[str, Response]]] = {}

    def send(
        self,
        target: str,
        base: str,
        method: str,
        path: str,
        *,
        effect: Effect = Effect.READ,
        headers: Mapping[str, str] | None = None,
        body: bytes | None = None,
        patient: bool = False,
    ) -> Response:
        if any(name.lower() == "authorization" for name in headers or {}):
            raise ToolError("credentials are sent only through StaffCredentials")
        response = self._send(target, base, method, path, effect, headers or {}, body, credential="none")
        for _ in range(PATIENT_TRIES if patient else 0):
            if response.status != 429:
                break
            self.sleep(min(retry_after(response) or PATIENCE_CAP_S, PATIENCE_CAP_S))
            response = self._send(target, base, method, path, effect, headers or {}, body, credential="none")
        return response

    def _send(
        self,
        target: str,
        base: str,
        method: str,
        path: str,
        effect: Effect,
        headers: Mapping[str, str],
        body: bytes | None,
        *,
        credential: str,
    ) -> Response:
        if effect is Effect.STATE_CHANGING and not self.allow_state_changing:
            raise ToolError(f"{method} {path} may create data: needs --allow-state-changing")
        response = self._transport.send(method, base + path, headers, body, self._timeout)
        self.sent.append(Sent(target, method, path, effect, credential, response.status))
        if response.status >= 400:
            self.errors.setdefault(target, []).append((f"{method} {path}", response))
        return response


def basic(password: str) -> str:
    token = base64.b64encode(f"{SCANNER_USER}:{password}".encode()).decode("ascii")
    return f"Basic {token}"


class StaffCredentials:
    """The one place that sends a staff password, so the wrong-password budget
    is enforced here and nowhere else. Going over it is a bug in the scanner,
    so it stops the run (exit 2) rather than risk locking anyone out."""

    def __init__(self, client: Client, password: str | None, budget: int = WRONG_CREDENTIAL_BUDGET) -> None:
        self._client = client
        self._password = password or None
        self._budget = budget
        self.wrong_sent: Counter[str] = Counter()

    @property
    def has_password(self) -> bool:
        return self._password is not None

    def send_wrong(self, target: str, base: str, path: str) -> Response:
        if self.wrong_sent[target] >= self._budget:
            raise ToolError(f"{target}: wrong-password budget of {self._budget} already spent")
        self.wrong_sent[target] += 1
        return self._client._send(
            target, base, "GET", path, Effect.READ, {"Authorization": basic(WRONG_PASSWORD)}, None, credential="wrong"
        )

    def send_right(self, target: str, base: str, path: str) -> Response:
        if self._password is None:
            raise ToolError(f"{STAFF_PASSWORD_ENV} is not set")
        return self._client._send(
            target, base, "GET", path, Effect.READ, {"Authorization": basic(self._password)}, None, credential="right"
        )


def retry_after(response: Response) -> int | None:
    """Retry-After as whole seconds, or None if missing or not an integer."""
    value = (response.header("Retry-After") or "").strip()
    return int(value) if value.isascii() and value.isdigit() else None


# --- The routes, from OpenAPI -------------------------------------------------------------

_PATH = re.compile(r"^  (/\S*):\s*$")
_METHOD = re.compile(r"^    (get|put|post|delete|patch|options|head|trace):\s*$")
_SECURITY = re.compile(r"^      security:\s*(.*?)\s*$")
_STAFF_SECURITY = "[{staff: []}]"
_PUBLIC_SECURITY = "[]"


@dataclass(frozen=True)
class Operation:
    method: str  # upper case
    path: str  # as in OpenAPI, e.g. /api/animals/{animal_id}
    staff: bool

    @property
    def concrete(self) -> str:
        return concrete(self.path)


def concrete(path: str) -> str:
    return re.sub(r"\{[^}]+\}", SAMPLE_ID, path)


@dataclass(frozen=True)
class Api:
    operations: tuple[Operation, ...]

    @property
    def paths(self) -> tuple[str, ...]:
        return tuple(dict.fromkeys(op.path for op in self.operations))

    def methods(self, path: str) -> frozenset[str]:
        return frozenset(op.method for op in self.operations if op.path == path)

    @property
    def staff(self) -> tuple[Operation, ...]:
        return tuple(op for op in self.operations if op.staff)

    def find(self, method: str, path: str) -> Operation | None:
        return next((op for op in self.operations if op.method == method and op.path == path), None)


def parse_openapi(text: str) -> Api:
    """The paths, methods and staff marks of an OpenAPI file in this project's
    layout (two spaces per level, `security: [{staff: []}]` in flow style).

    No YAML parser in the standard library, so this reads the lines it needs
    and refuses anything it does not understand (a tool error, never a
    silently shorter route list). tests/test_dast.py checks the result against
    the real files.
    """
    operations: list[Operation] = []
    in_paths = False
    path = method = None
    staff = False

    def close() -> None:
        if path and method:
            operations.append(Operation(method.upper(), path, staff))

    for number, line in enumerate(text.splitlines(), start=1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if not line.startswith(" "):
            close()
            path = method = None
            in_paths = line.rstrip() == "paths:"
            continue
        if not in_paths:
            continue
        if line.startswith("  ") and not line.startswith("   "):
            close()
            match = _PATH.match(line)
            if not match:
                raise ToolError(f"OpenAPI line {number}: expected a path, got {line.strip()!r}")
            path, method, staff = match.group(1), None, False
        elif line.startswith("    ") and not line.startswith("     "):
            close()
            match = _METHOD.match(line)
            method = match.group(1) if match else None  # `parameters:` at path level is not an operation
            staff = False
        elif method and (match := _SECURITY.match(line)):
            value = match.group(1)
            if value not in (_STAFF_SECURITY, _PUBLIC_SECURITY):
                raise ToolError(f"OpenAPI line {number}: unsupported security form {value!r}")
            staff = value == _STAFF_SECURITY
    close()
    if not operations:
        raise ToolError("OpenAPI file has no operations under paths:")
    return Api(tuple(operations))


# --- The public forms (the rate-limited endpoints) --------------------------------------


@dataclass(frozen=True)
class Form:
    """A public form: where it is, the field odd values go in, a body missing a
    required field (rejected before any write: read only), and a complete body
    (stored: only with --allow-state-changing; None if it must never be sent,
    like a checkout that would start a payment)."""

    path: str
    odd_field: str
    incomplete: Mapping[str, object]
    complete: Mapping[str, object] | None


SCANNER_EMAIL = "dast-scan@example.org"
FORMS: Mapping[str, Form] = {
    "animals": Form(
        "/api/animals/{animal_id}/requests",
        "name",
        {"kind": "adoption"},
        {"kind": "adoption", "email": SCANNER_EMAIL, "message": "Sent by the DAST scanner."},
    ),
    "donations": Form("/api/donations/checkout", "donor_name", {"purpose": "general"}, None),
    "enquiries": Form(
        "/api/enquiries",
        "name",
        {"topic": "question", "subject": "DAST", "message": "Sent by the DAST scanner."},
        {"topic": "question", "email": SCANNER_EMAIL, "subject": "DAST", "message": "Sent by the DAST scanner."},
    ),
}

# --- Odd input -------------------------------------------------------------------------

# Path ids, already percent-encoded where needed.
ODD_IDS = (
    "-1",
    "0",
    "2147483648",  # beyond 32 bit
    "9223372036854775808",  # beyond 64 bit
    "99999999999999999999999999",
    "abc",
    "1.5",
    "1e3",
    "%00",
    "..%2F..%2Fetc%2Fpasswd",
    "1%27%20OR%20%271%27%3D%271",
    "%D9%85%D8%B1%D8%AD%D8%A8%D8%A7",  # Arabic, right to left
    "A" * 3000,
)
ODD_QUERIES = (
    "status=%00",
    "status=available&status=adopted",  # duplicate parameter
    "ids=" + ",".join(str(n) for n in range(1, 501)),  # beyond the names endpoint's 200
    "ids=abc,-1,99999999999999999999,1%27--",
    "ids=1&ids=2",
)
# An emoji, Arabic (right to left), and U+202E, the right-to-left override.
# Built from code points: a literal override in source would reorder how
# this file itself is displayed.
EMOJI_ARABIC_RTL = (0x1F600, 0x20, 0x645, 0x631, 0x62D, 0x628, 0x627, 0x20, 0x202E)
ODD_STRINGS = (
    "x" * 10_000,
    "".join(map(chr, EMOJI_ARABIC_RTL)) + "RTL",
    "a\x00b",
    "'; DROP TABLE animals; --",
    "../../etc/passwd",
    "%s%s%n{0}",
)
# (content type, body): every one is invalid, so it is rejected before any write.
ODD_BODIES: tuple[tuple[str, bytes], ...] = (
    ("text/plain", b"not json"),
    (JSON, b""),
    (JSON, b"[]"),
    (JSON, b"null"),
    (JSON, b'{"a":'),
    (JSON, b"[" * 5000 + b"]" * 5000),  # deeply nested
    (JSON, b'{"a":' * 2000 + b"1" + b"}" * 2000),
    (JSON, b"1" + b"0" * 400),  # a huge number
)


def as_json(value: object) -> bytes:
    return json.dumps(value).encode("utf-8")


# --- Checks ------------------------------------------------------------------------------


@dataclass(frozen=True)
class Options:
    origin: str
    allow_state_changing: bool = False
    skip_rate_limits: bool = False
    check_recovery: bool = False
    # --wait-ready: how long to wait for each service to wake before its
    # checks; 0 does not wait.
    ready_s: float = 0.0


@dataclass
class Target:
    """One service during the run."""

    name: str
    base: str
    api: Api
    locked_out: bool = False
    findings: list[Finding] = field(default_factory=list)

    def report(self, check: str, message: str) -> None:
        self.findings.append(Finding(self.name, check, message))

    @property
    def form(self) -> Form | None:
        return FORMS.get(self.name)


@dataclass
class Context:
    client: Client
    credentials: StaffCredentials
    options: Options

    def get(self, target: Target, path: str, **kwargs) -> Response:
        return self.client.send(target.name, target.base, "GET", path, **kwargs)


def _is_5xx(status: int) -> bool:
    return status >= 500


def _first_staff_get(api: Api) -> Operation | None:
    return next((op for op in api.staff if op.method == "GET"), None)


def _lockout(ctx: Context, target: Target, response: Response) -> bool:
    """True, and reported once, if this staff answer says the address is
    already locked out."""
    if response.status != 429:
        return False
    if not target.locked_out:
        target.locked_out = True
        target.report(ALREADY_RATE_LIMITED, "already rate limited from this address; staff checks skipped, rerun later")
    return True


class Check:
    id: ClassVar[str]
    summary: ClassVar[str]

    def enabled(self, options: Options) -> bool:
        return True

    def run(self, ctx: Context, target: Target) -> None:
        raise NotImplementedError


class SecurityHeaders(Check):
    id = SECURITY_HEADERS
    summary = "nosniff, the API CSP, Referrer-Policy and HSTS on 200, 404, 405 and staff 401; no-store on staff"

    def run(self, ctx: Context, target: Target) -> None:
        samples = [
            ("200", ctx.get(target, HEALTH)),
            ("404", ctx.get(target, NOT_A_PAGE)),
            ("405", ctx.client.send(target.name, target.base, "DELETE", HEALTH, effect=Effect.REJECTED)),
        ]
        staff = _first_staff_get(target.api)
        if staff:
            samples.append(("staff", ctx.get(target, staff.concrete)))
        for label, response in samples:
            for name, expected in EXPECTED_HEADERS.items():
                actual = response.header(name)
                if actual != expected:
                    target.report(
                        self.id, f"{label} answer ({response.status}): {name} is {actual!r}, expected {expected!r}"
                    )
            if label == "staff" and STAFF_CACHE_CONTROL not in (response.header("Cache-Control") or ""):
                target.report(self.id, f"staff answer ({response.status}): Cache-Control lacks {STAFF_CACHE_CONTROL}")


class Cors(Check):
    id = CORS
    summary = "the website origin is allowed (preflight too), others are not echoed, no wildcard, Vary: Origin"

    def run(self, ctx: Context, target: Target) -> None:
        allowed, form = ctx.options.origin, target.form
        preflight_path = concrete(form.path) if form else HEALTH
        preflight = {"Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type"}
        for origin in (allowed, REFUSED_ORIGIN):
            simple = ctx.get(target, HEALTH, headers={"Origin": origin})
            asked = ctx.client.send(
                target.name, target.base, "OPTIONS", preflight_path, headers={"Origin": origin, **preflight}
            )
            for label, response in (("GET", simple), ("preflight", asked)):
                self._judge(target, label, origin, allowed, response)

    def _judge(self, target: Target, label: str, origin: str, allowed: str, response: Response) -> None:
        echoed = response.header("Access-Control-Allow-Origin")
        if echoed == "*" and (response.header("Access-Control-Allow-Credentials") or "").lower() == "true":
            target.report(self.id, f"{label}: wildcard origin together with credentials")
        if "origin" not in (response.header("Vary") or "").lower():
            target.report(self.id, f"{label} from {origin}: no Vary: Origin")
        if origin == allowed:
            if echoed != allowed:
                target.report(self.id, f"{label} from the website origin: Access-Control-Allow-Origin is {echoed!r}")
            if label == "preflight" and not 200 <= response.status < 300:
                target.report(self.id, f"preflight from the website origin answered {response.status}")
        elif echoed in (origin, "*"):
            target.report(self.id, f"{label} from {origin}: allowed with Access-Control-Allow-Origin {echoed!r}")


class StaffNoPassword(Check):
    id = STAFF_UNAUTHENTICATED
    summary = "every staff route (from OpenAPI) answers 401 with no password; never 2xx, never 5xx"

    def run(self, ctx: Context, target: Target) -> None:
        for op in target.api.staff:
            body = None if op.method == "GET" else b"{}"
            headers = None if body is None else {"Content-Type": JSON}
            effect = Effect.READ if op.method == "GET" else Effect.REJECTED
            response = ctx.client.send(
                target.name, target.base, op.method, op.concrete, effect=effect, headers=headers, body=body
            )
            if _lockout(ctx, target, response):
                return
            if response.status != 401:
                target.report(self.id, f"{op.method} {op.path} answered {response.status} with no password")


class StaffWrongPassword(Check):
    id = STAFF_WRONG_CREDENTIAL
    summary = f"one wrong password per service (budget {WRONG_CREDENTIAL_BUDGET}) answers 401"

    def run(self, ctx: Context, target: Target) -> None:
        op = _first_staff_get(target.api)
        if target.locked_out or op is None:
            return
        response = ctx.credentials.send_wrong(target.name, target.base, op.concrete)
        if not _lockout(ctx, target, response) and response.status != 401:
            target.report(self.id, f"GET {op.path} answered {response.status} to a wrong password")


class StaffRightPassword(Check):
    id = STAFF_RIGHT_CREDENTIAL
    summary = f"with {STAFF_PASSWORD_ENV} set: one staff GET answers 200, marked no-store"

    def run(self, ctx: Context, target: Target) -> None:
        op = _first_staff_get(target.api)
        if not ctx.credentials.has_password or target.locked_out or op is None:
            return
        response = ctx.credentials.send_right(target.name, target.base, op.concrete)
        if _lockout(ctx, target, response):
            return
        if response.status != 200:
            target.report(self.id, f"GET {op.path} answered {response.status} to the right password")
        if STAFF_CACHE_CONTROL not in (response.header("Cache-Control") or ""):
            target.report(self.id, f"GET {op.path}: Cache-Control lacks {STAFF_CACHE_CONTROL}")


class UnexpectedMethods(Check):
    id = UNEXPECTED_METHOD
    summary = "PUT, DELETE, PATCH and TRACE where OpenAPI defines none answer 404 or 405, unauthenticated"

    def run(self, ctx: Context, target: Target) -> None:
        for path in target.api.paths:
            for method in METHODS_TO_PROBE:
                if method in target.api.methods(path):
                    continue
                response = ctx.client.send(target.name, target.base, method, concrete(path), effect=Effect.REJECTED)
                if response.status not in REFUSED_METHOD_STATUSES:
                    target.report(self.id, f"{method} {path} answered {response.status}, expected 404 or 405")


class OddInput(Check):
    id = ODD_INPUT
    summary = "odd ids, queries, strings and bodies never cause a 500 (complete forms only when allowed)"

    def run(self, ctx: Context, target: Target) -> None:
        api = target.api
        for op in api.operations:
            if op.method != "GET":
                continue
            if "{" in op.path:
                for odd in ODD_IDS:
                    self._judge(target, ctx.get(target, re.sub(r"\{[^}]+\}", odd, op.path, count=1)), op, odd)
            for query in ODD_QUERIES:
                self._judge(target, ctx.get(target, f"{op.concrete}?{query}"), op, query)
        for op in api.operations:
            if op.method == "POST" and not op.staff:
                self._bodies(ctx, target, op)
        form = target.form
        if form and api.find("POST", form.path):
            self._strings(ctx, target, form)

    def _bodies(self, ctx: Context, target: Target, op: Operation) -> None:
        for content_type, body in ODD_BODIES:
            response = ctx.client.send(
                target.name,
                target.base,
                "POST",
                op.concrete,
                effect=Effect.REJECTED,
                headers={"Content-Type": content_type},
                body=body,
                patient=True,
            )
            self._judge(target, response, op, f"{content_type} body of {len(body)} bytes")

    def _strings(self, ctx: Context, target: Target, form: Form) -> None:
        op = Operation("POST", form.path, staff=False)
        for odd in ODD_STRINGS:
            shapes = [(form.incomplete, Effect.REJECTED)]
            if form.complete is not None and ctx.options.allow_state_changing:
                shapes.append((form.complete, Effect.STATE_CHANGING))
            for shape, effect in shapes:
                response = ctx.client.send(
                    target.name,
                    target.base,
                    "POST",
                    op.concrete,
                    effect=effect,
                    headers={"Content-Type": JSON},
                    body=as_json({**shape, form.odd_field: odd}),
                    patient=True,
                )
                self._judge(target, response, op, f"{form.odd_field}={odd[:20]!r} ({effect.value})")

    def _judge(self, target: Target, response: Response, op: Operation, what: str) -> None:
        shown = what if len(what) <= 60 else f"{what[:57]}..."
        if _is_5xx(response.status) and not _deliberate_unavailable(response):
            target.report(self.id, f"{op.method} {op.path} with {shown} answered {response.status}")
        elif response.status == 429:
            # Not a fault, but the input was never checked: say so.
            target.report(self.id, f"{op.method} {op.path} with {shown} not checked: still 429 after waiting")


def _deliberate_unavailable(response: Response) -> bool:
    """A 503 with the services' JSON error shape is a designed refusal (card
    payments switched off, staff endpoints disabled), not a crash."""
    if response.status != 503:
        return False
    try:
        body = json.loads(response.body)
    except ValueError:
        return False
    return isinstance(body, dict) and isinstance(body.get("error"), str)


class RateLimit(Check):
    id = RATE_LIMIT
    summary = "the public form answers 429 with an integer Retry-After; staff 401 and /health are unaffected"

    def enabled(self, options: Options) -> bool:
        return not options.skip_rate_limits

    def run(self, ctx: Context, target: Target) -> None:
        form = target.form
        if form is None or target.api.find("POST", form.path) is None:
            return
        refused = None
        for _ in range(RATE_LIMIT_PROBE_CAP):
            response = ctx.client.send(
                target.name,
                target.base,
                "POST",
                concrete(form.path),
                effect=Effect.REJECTED,
                headers={"Content-Type": JSON},
                body=b"{}",
            )
            if response.status == 429:
                refused = response
                break
        if refused is None:
            target.report(self.id, f"POST {form.path}: no 429 after {RATE_LIMIT_PROBE_CAP} requests")
            return
        wait = retry_after(refused)
        if wait is None or wait < 1:
            target.report(
                self.id, f"429 has Retry-After {refused.header('Retry-After')!r}, expected whole seconds >= 1"
            )
        staff = _first_staff_get(target.api)
        if staff and not target.locked_out:
            answer = ctx.get(target, staff.concrete)
            if answer.status != 401:
                target.report(
                    self.id, f"with the form limited, GET {staff.path} answered {answer.status}, expected 401"
                )
        health = ctx.get(target, HEALTH)
        if health.status != 200:
            target.report(self.id, f"with the form limited, {HEALTH} answered {health.status}")
        if ctx.options.check_recovery:
            ctx.client.sleep(min(wait or PATIENCE_CAP_S, PATIENCE_CAP_S))
            again = ctx.client.send(
                target.name,
                target.base,
                "POST",
                concrete(form.path),
                effect=Effect.REJECTED,
                headers={"Content-Type": JSON},
                body=b"{}",
            )
            if again.status == 429:
                target.report(self.id, f"still 429 after waiting the Retry-After of {wait} s")


class ErrorLeak(Check):
    """Runs last for a service: it reads every error answer of the run."""

    id = ERROR_LEAK
    summary = "404, 405, bad JSON and every other error answer show no internals; Server shows no version"

    def run(self, ctx: Context, target: Target) -> None:
        ctx.get(target, NOT_A_PAGE)
        ctx.client.send(target.name, target.base, "DELETE", HEALTH, effect=Effect.REJECTED)
        form = target.form
        if form and target.api.find("POST", form.path):
            ctx.client.send(
                target.name,
                target.base,
                "POST",
                concrete(form.path),
                effect=Effect.REJECTED,
                headers={"Content-Type": JSON},
                body=b'{"broken": ',
                patient=True,
            )
        seen: Counter[str] = Counter()
        first: dict[str, str] = {}
        for request, response in ctx.client.errors.get(target.name, []):
            for marker in LEAK_MARKERS:
                if marker in response.text:
                    seen[marker] += 1
                    first.setdefault(marker, f"{request} ({response.status})")
            server = response.header("Server") or ""
            if SERVER_VERSION.search(server):
                seen["Server version"] += 1
                first.setdefault("Server version", f"{request}: Server: {server}")
        for marker, count in seen.items():
            target.report(self.id, f"{marker!r} in {count} error answer(s), first: {first[marker]}")


# Order matters: staff before the rate limit (it probes staff again), the rate
# limit after odd input (which waits out the form limit), the leak check last.
SERVICE_CHECKS: tuple[Check, ...] = (
    SecurityHeaders(),
    Cors(),
    StaffNoPassword(),
    StaffWrongPassword(),
    StaffRightPassword(),
    UnexpectedMethods(),
    OddInput(),
    RateLimit(),
    ErrorLeak(),
)


# --- The website -------------------------------------------------------------------------


class _HeadReader(HTMLParser):
    """Finds the first element inside <head>."""

    def __init__(self) -> None:
        super().__init__()
        self.in_head = False
        self.first: tuple[str, dict[str, str | None]] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "head":
            self.in_head = True
        elif self.in_head and self.first is None:
            self.first = (tag, {name.lower(): value for name, value in attrs})


def csp_directive(policy: str, name: str) -> list[str]:
    for directive in policy.split(";"):
        parts = directive.split()
        if parts and parts[0] == name:
            return parts[1:]
    return []


def config_origins(config_js: str) -> tuple[list[str], list[str]]:
    """(origins named in config.js, keys missing from it). Empty means this
    same site and needs no CSP entry."""
    origins, missing = [], []
    for key in CONFIG_KEYS:
        match = re.search(rf'{key}:\s*"([^"]*)"', config_js)
        if match is None:
            missing.append(key)
        elif match.group(1):
            parts = urlsplit(match.group(1))
            origins.append(f"{parts.scheme}://{parts.netloc}")
    return origins, missing


def check_website(client: Client, base: str) -> list[Finding]:
    def report(message: str) -> Finding:
        return Finding(WEBSITE_TARGET, WEBSITE_CSP, message)

    page = client.send(WEBSITE_TARGET, base, "GET", "/")
    if page.status != 200:
        return [report(f"/ answered {page.status}")]
    if CSP_PLACEHOLDER in page.text:
        return [report(f"index.html still holds the placeholder {CSP_PLACEHOLDER}")]
    reader = _HeadReader()
    reader.feed(page.text)
    first = reader.first
    if first is None or first[0] != "meta" or (first[1].get("http-equiv") or "").lower() != "content-security-policy":
        shown = f"<{first[0]}>" if first else "nothing"
        return [report(f"the first element in <head> is {shown}, not the Content-Security-Policy meta")]
    policy = first[1].get("content") or ""
    config = client.send(WEBSITE_TARGET, base, "GET", "/config.js")
    if config.status != 200:
        return [report(f"/config.js answered {config.status}")]
    origins, missing = config_origins(config.text)
    findings = [report(f"config.js has no {key}") for key in missing]
    allowed = csp_directive(policy, "connect-src")
    findings += [
        report(f"connect-src does not allow {origin}, which config.js uses")
        for origin in origins
        if origin not in allowed
    ]
    return findings


# --- Running ---------------------------------------------------------------------------------


@dataclass(frozen=True)
class ServiceSpec:
    name: str
    base: str
    api: Api


def wait_ready(
    client: Client,
    services: Sequence[ServiceSpec],
    seconds: float,
    clock: Callable[[], float] = time.monotonic,
) -> None:
    """Poll each /health until it answers 200, so a cold start is never a
    finding. A service still not ready by the deadline is a tool error."""
    deadline = clock() + seconds
    for service in services:
        while True:
            try:
                if client.send(service.name, service.base, "GET", HEALTH).status == 200:
                    break
                state = "not ready"
            except TransportError as error:
                state = str(error)
            if clock() >= deadline:
                raise ToolError(f"{service.name}: {HEALTH} not ready after {seconds:g} s ({state})")
            client.sleep(READY_POLL_S)


def scan(
    services: Sequence[ServiceSpec],
    website: str | None,
    options: Options,
    client: Client,
    credentials: StaffCredentials,
    checks: Sequence[Check] = SERVICE_CHECKS,
    clock: Callable[[], float] = time.monotonic,
) -> list[Finding]:
    """One pass over the targets, every enabled check on each. A service that
    stops answering mid-check is a finding, never a silent pass.

    Each service is woken just before its own checks, not only at the start:
    on Azure a service with no traffic scales to zero after five minutes,
    which is less than the time the scan spends on the services before it.
    One that does not wake in time is a finding, and the scan goes on to the
    next."""
    ctx = Context(client, credentials, options)
    findings: list[Finding] = []
    for service in services:
        target = Target(service.name, service.base, service.api)
        if options.ready_s > 0:
            try:
                wait_ready(client, [service], options.ready_s, clock)
            except ToolError as error:
                target.report(UNREACHABLE, f"{error}; its checks were skipped")
                findings += target.findings
                continue
        for check in checks:
            if not check.enabled(options):
                continue
            try:
                check.run(ctx, target)
            except TransportError as error:
                target.report(UNREACHABLE, f"{check.id}: {error}")
        findings += target.findings
    if website:
        try:
            findings += check_website(client, website)
        except TransportError as error:
            findings.append(Finding(WEBSITE_TARGET, UNREACHABLE, f"{WEBSITE_CSP}: {error}"))
    return sorted(set(findings))


def parse_service(value: str) -> tuple[str, str]:
    name, sep, url = value.partition("=")
    if not sep or not name:
        raise argparse.ArgumentTypeError(f"expected NAME=URL, got {value!r}")
    return name, base_url(url)


def base_url(value: str) -> str:
    parts = urlsplit(value)
    if parts.scheme not in ("http", "https") or not parts.netloc or parts.query or parts.fragment:
        raise argparse.ArgumentTypeError(f"expected an http(s) address, got {value!r}")
    return value.rstrip("/")


def load_services(pairs: Sequence[tuple[str, str]], openapi_root: Path) -> list[ServiceSpec]:
    specs = []
    for name, url in pairs:
        path = openapi_root / "services" / name / "openapi.yaml"
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as error:
            raise ToolError(f"{name}: cannot read {path}: {error}") from error
        api = parse_openapi(text)
        form = FORMS.get(name)
        if form and (api.find("POST", form.path) is None or api.find("POST", form.path).staff):
            raise ToolError(f"{name}: public form POST {form.path} is not a public operation in {path}")
        specs.append(ServiceSpec(name, url, api))
    return specs


def describe_checks() -> str:
    lines = [f"{check.id:30} {check.summary}" for check in SERVICE_CHECKS]
    lines.append(f"{WEBSITE_CSP:30} the CSP meta is first in <head>, filled in, and allows every config.js origin")
    lines.append(f"{ALREADY_RATE_LIMITED:30} notice: this address is already locked out of staff routes")
    lines.append(f"{UNREACHABLE:30} a target stopped answering during a check")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Dynamic security scan of the running services (read only by default)."
    )
    parser.add_argument("--service", action="append", type=parse_service, default=[], metavar="NAME=URL")
    parser.add_argument("--website", type=base_url, help="the website's address, for its CSP meta check")
    parser.add_argument("--origin", help="the website origin the services must allow (CORS)")
    parser.add_argument("--openapi-root", type=Path, default=Path("."), help="repository root (default: .)")
    parser.add_argument("--allow-state-changing", action="store_true", help="also send requests that may store data")
    parser.add_argument("--skip-rate-limits", action="store_true", help="do not trip the public form limit")
    parser.add_argument("--check-recovery", action="store_true", help="wait out Retry-After and check the form again")
    parser.add_argument("--wait-ready", type=float, default=0.0, metavar="SECONDS", help="poll /health first")
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT_S, metavar="SECONDS")
    parser.add_argument("--list-checks", action="store_true")
    return parser


def main(
    argv: Sequence[str] | None = None,
    transport: Transport | None = None,
    sleep: Callable[[float], None] = time.sleep,
    environ: Mapping[str, str] = os.environ,
) -> int:
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exit_:
        return EXIT_CLEAN if exit_.code == 0 else EXIT_TOOL_ERROR
    if args.list_checks:
        print(describe_checks())
        return EXIT_CLEAN
    try:
        if not args.service and not args.website:
            raise ToolError("nothing to scan: give --service NAME=URL and/or --website URL")
        if args.service and not args.origin:
            raise ToolError("--origin is required with --service (the website origin for the CORS check)")
        names = [name for name, _ in args.service]
        if len(set(names)) != len(names):
            raise ToolError("each service may be given once")
        services = load_services(args.service, args.openapi_root)
        client = Client(
            transport or HttpTransport(),
            timeout=args.timeout,
            allow_state_changing=args.allow_state_changing,
            sleep=sleep,
        )
        credentials = StaffCredentials(client, environ.get(STAFF_PASSWORD_ENV))
        options = Options(
            args.origin or "",
            args.allow_state_changing,
            args.skip_rate_limits,
            args.check_recovery,
            ready_s=args.wait_ready,
        )
        wait_ready(client, services, args.wait_ready)
        findings = scan(services, args.website, options, client, credentials)
    except ToolError as error:
        print(f"dast: error: {error}", file=sys.stderr)
        return EXIT_TOOL_ERROR
    for finding in findings:
        print(finding)
    mode = "state-changing allowed" if args.allow_state_changing else "read only"
    print(f"dast: {len(findings)} finding(s), {len(client.sent)} request(s), {mode}")
    return EXIT_FINDINGS if findings else EXIT_CLEAN


if __name__ == "__main__":
    sys.exit(main())
