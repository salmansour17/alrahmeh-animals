"""Tests for security/dast.py.

Every check runs against an in-process fake service on an ephemeral localhost
port, once behaving well (no finding) and once behaving badly (the finding),
so each check is proven able to fail. Nothing leaves this machine, and nothing
sleeps: the scanner's sleep is injected, and "waiting" makes the fake's form
limit window pass.
"""

from __future__ import annotations

import json
import re
import threading
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass, field, replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

import dast

REPO = Path(__file__).resolve().parents[2]
ORIGIN = "https://site.example"
RIGHT = "the-right-one"  # the fake's staff password; a made-up test value

FAKE_OPENAPI = """\
openapi: 3.0.3
info:
  title: fake
paths:
  /health:
    get:
      summary: health
  /api/meta/schema:
    get:
      security: [{staff: []}]
      summary: staff read
  /api/enquiries:
    post:
      security: []
      summary: the public form
    get:
      security: [{staff: []}]
      summary: staff list
  /api/enquiries/{enquiry_id}:
    parameters:
      - name: enquiry_id
    get:
      summary: public item
components:
  schemas: {}
"""
REQUIRED = {"topic", "email", "subject", "message", "name"}


@dataclass
class Behaviour:
    """How the fake answers. The defaults are a well behaved service; each
    test changes one thing."""

    headers: dict[str, str] = field(default_factory=lambda: dict(dast.EXPECTED_HEADERS))
    staff_cache: str = "no-store"
    cors_echo_any: bool = False
    cors_wildcard_credentials: bool = False
    cors_vary: bool = True
    preflight_status: int = 204
    open_staff_route: str | None = None  # a staff path answering 200 with no password
    wrong_password_status: int = 401
    right_password_status: int = 200
    locked_out: bool = False
    form_limit: int | None = 3  # None: never limited
    retry_after: str = "2"
    recovers: bool = True
    staff_limited_with_form: bool = False
    health_down_with_form: bool = False
    undefined_method_status: int = 405
    crash_on_nested: bool = False
    crash_on_big_id: bool = False
    leak: str = ""
    server: str = "gunicorn"
    always_429_form: bool = False


@dataclass
class FakeState:
    behaviour: Behaviour
    form_count: int = 0
    stored: list[dict] = field(default_factory=list)
    lock: threading.Lock = field(default_factory=threading.Lock)


def _route(path: str) -> tuple[str, set[str], bool] | None:
    """(name, defined methods, staff) for a fake path."""
    if path == "/health":
        return "health", {"GET"}, False
    if path == "/api/meta/schema":
        return "meta", {"GET"}, True
    if path == "/api/enquiries":
        return "form", {"GET", "POST"}, False
    if re.fullmatch(r"/api/enquiries/[^/]+", path):
        return "item", {"GET"}, False
    return None


class FakeService(BaseHTTPRequestHandler):
    state: FakeState  # set per server

    def log_message(self, *args) -> None:  # quiet
        pass

    def _answer(self, status: int, body: object = None, extra: dict[str, str] | None = None) -> None:
        b = self.state.behaviour
        payload = b"" if body is None else (body if isinstance(body, bytes) else json.dumps(body).encode())
        self.send_response_only(status)
        self.send_header("Server", b.server)
        self.send_header("Content-Length", str(len(payload)))
        for name, value in {**b.headers, **(extra or {})}.items():
            self.send_header(name, value)
        origin = self.headers.get("Origin")
        if b.cors_vary:
            self.send_header("Vary", "Origin")
        if b.cors_wildcard_credentials:
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Credentials", "true")
        elif origin and (origin == ORIGIN or b.cors_echo_any):
            self.send_header("Access-Control-Allow-Origin", origin)
        self.end_headers()
        self.wfile.write(payload)

    def _handle(self) -> None:
        b, path = self.state.behaviour, self.path.split("?")[0]
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b""
        if self.command == "OPTIONS" and "Access-Control-Request-Method" in self.headers:
            status = b.preflight_status if self.headers.get("Origin") == ORIGIN or b.cors_echo_any else 403
            return self._answer(status)
        route = _route(path)
        if route is None:
            return self._answer(404, {"error": "not_found", "detail": b.leak or "Not found."})
        name, methods, staff = route
        staff = staff or (name == "form" and self.command == "GET")
        if self.command not in methods:
            return self._answer(b.undefined_method_status, {"error": "method_not_allowed"})
        if name == "health":
            limited = b.health_down_with_form and self._form_full()
            return self._answer(503 if limited else 200, {"status": "ok"})
        if staff:
            return self._staff(path)
        if name == "item":
            item = path.rsplit("/", 1)[1]
            if b.crash_on_big_id and item == "9223372036854775808":
                return self._answer(500, b"<h1>Internal Server Error</h1>")
            return self._answer(404 if not item.isdigit() or int(item) > 5 else 200, {"id": item})
        return self._form(raw)

    def _form_full(self) -> bool:
        limit = self.state.behaviour.form_limit
        return limit is not None and self.state.form_count >= limit

    def _form(self, raw: bytes) -> None:
        b = self.state.behaviour
        with self.state.lock:
            if b.always_429_form or self._form_full():
                return self._answer(429, {"error": "rate_limited"}, {"Retry-After": b.retry_after})
            self.state.form_count += 1
        if self.headers.get("Content-Type") != dast.JSON:
            return self._answer(415, {"error": "unsupported_media_type"})
        if b.crash_on_nested and raw.startswith(b"[["):
            return self._answer(500, b"Traceback (most recent call last)")
        try:
            data = json.loads(raw)
        except (ValueError, RecursionError):
            return self._answer(400, {"error": "bad_request"})
        if not isinstance(data, dict) or not REQUIRED <= set(data):
            return self._answer(400, {"error": "bad_request"})
        self.state.stored.append(data)
        return self._answer(201, {"status": "received"})

    def _staff(self, path: str) -> None:
        b = self.state.behaviour
        extra = {"Cache-Control": b.staff_cache}
        if b.locked_out or (b.staff_limited_with_form and self._form_full()):
            return self._answer(429, {"error": "rate_limited"}, {**extra, "Retry-After": "60"})
        auth = self.headers.get("Authorization")
        if auth is None:
            status = 200 if path == b.open_staff_route else 401
        elif auth == dast.basic(RIGHT):
            status = b.right_password_status
        else:
            status = b.wrong_password_status
        return self._answer(status, {"error": "unauthorised"} if status == 401 else {"tables": []}, extra)

    do_GET = do_POST = do_PUT = do_DELETE = do_PATCH = do_TRACE = do_OPTIONS = _handle


WEBSITE_INDEX = (
    '<!doctype html><html><head><meta http-equiv="Content-Security-Policy" '
    "content=\"default-src 'self'; connect-src 'self' {api}\"><title>x</title></head><body></body></html>"
)
CONFIG = 'window.ALRAHMEH_CONFIG = {{\n  animalsUrl: "{a}",\n  donationsUrl: "",\n  enquiriesUrl: "{e}",\n}};\n'


@dataclass
class Site:
    index: str = WEBSITE_INDEX.format(api="https://a.example https://e.example")
    config: str = CONFIG.format(a="https://a.example", e="https://e.example/")
    status: int = 200
    config_status: int = 200


class FakeWebsite(BaseHTTPRequestHandler):
    site: Site

    def log_message(self, *args) -> None:
        pass

    def do_GET(self) -> None:
        body, status = (
            (self.site.config, self.site.config_status)
            if self.path == "/config.js"
            else (self.site.index, self.site.status)
        )
        payload = body.encode()
        self.send_response_only(status)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


def _serve(handler: type[BaseHTTPRequestHandler]) -> tuple[ThreadingHTTPServer, str]:
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_address[1]}"


@dataclass
class Fake:
    state: FakeState
    base: str
    slept: list[float] = field(default_factory=list)

    def sleep(self, seconds: float) -> None:
        """The scanner waiting: the form limit window passes."""
        self.slept.append(seconds)
        if self.state.behaviour.recovers:
            self.state.form_count = 0


@pytest.fixture
def fake() -> Iterator[Fake]:
    state = FakeState(Behaviour())
    handler = type("Handler", (FakeService,), {"state": state})
    server, base = _serve(handler)
    yield Fake(state, base)
    server.shutdown()


@pytest.fixture
def openapi_root(tmp_path: Path) -> Path:
    for name in ("enquiries", "other"):
        folder = tmp_path / "services" / name
        folder.mkdir(parents=True)
        (folder / "openapi.yaml").write_text(FAKE_OPENAPI, encoding="utf-8")
    return tmp_path


def _run(
    fake: Fake,
    checks: tuple[type[dast.Check], ...] | None = None,
    *,
    password: str | None = None,
    allow: bool = False,
    **option_changes,
) -> tuple[list[dast.Finding], dast.Client]:
    client = dast.Client(dast.HttpTransport(), timeout=5, allow_state_changing=allow, sleep=fake.sleep)
    service = dast.ServiceSpec("enquiries", fake.base, dast.parse_openapi(FAKE_OPENAPI))
    options = replace(dast.Options(ORIGIN, allow_state_changing=allow), **option_changes)
    selected = dast.SERVICE_CHECKS if checks is None else tuple(c() for c in checks)
    findings = dast.scan([service], None, options, client, dast.StaffCredentials(client, password), selected)
    return findings, client


def _ids(findings: list[dast.Finding]) -> Counter[str]:
    return Counter(f.check for f in findings)


# --- A well behaved service: nothing to report ---------------------------------------


def test_a_well_behaved_service_has_no_findings(fake: Fake) -> None:
    findings, client = _run(fake, password=RIGHT, check_recovery=True)
    assert findings == []
    assert Counter(s.credential for s in client.sent)["wrong"] == 1


# --- Security headers --------------------------------------------------------------------


def test_headers_missing_nosniff_is_reported(fake: Fake) -> None:
    del fake.state.behaviour.headers["x-content-type-options"]
    findings, _ = _run(fake, (dast.SecurityHeaders,))
    assert _ids(findings)[dast.SECURITY_HEADERS] == 4  # 200, 404, 405 and the staff 401


def test_headers_wrong_csp_is_reported(fake: Fake) -> None:
    fake.state.behaviour.headers["content-security-policy"] = "default-src *"
    assert _ids(_run(fake, (dast.SecurityHeaders,))[0])[dast.SECURITY_HEADERS] == 4


def test_staff_answer_without_no_store_is_reported(fake: Fake) -> None:
    fake.state.behaviour.staff_cache = "max-age=60"
    findings, _ = _run(fake, (dast.SecurityHeaders,))
    assert [f.message for f in findings] == ["staff answer (401): Cache-Control lacks no-store"]


# --- CORS ---------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "change, expected",
    [
        ({"cors_echo_any": True}, "allowed with Access-Control-Allow-Origin 'https://evil.example'"),
        ({"cors_wildcard_credentials": True}, "wildcard origin together with credentials"),
        ({"cors_vary": False}, "no Vary: Origin"),
        ({"preflight_status": 403}, "preflight from the website origin answered 403"),
    ],
)
def test_cors_problems_are_reported(fake: Fake, change: dict, expected: str) -> None:
    fake.state.behaviour = replace(fake.state.behaviour, **change)
    findings, _ = _run(fake, (dast.Cors,))
    assert any(expected in f.message for f in findings), findings
    assert {f.check for f in findings} == {dast.CORS}


def test_cors_good_service_is_quiet(fake: Fake) -> None:
    assert _run(fake, (dast.Cors,))[0] == []


# --- Staff routes ------------------------------------------------------------------------


def test_staff_route_open_without_password_is_reported(fake: Fake) -> None:
    fake.state.behaviour.open_staff_route = "/api/meta/schema"
    findings, client = _run(fake, (dast.StaffNoPassword,))
    assert [f.message for f in findings] == ["GET /api/meta/schema answered 200 with no password"]
    assert all(s.credential == "none" for s in client.sent)
    assert {s.path for s in client.sent} == {"/api/meta/schema", "/api/enquiries"}  # every staff route


def test_wrong_password_accepted_is_reported(fake: Fake) -> None:
    fake.state.behaviour.wrong_password_status = 200
    findings, _ = _run(fake, (dast.StaffWrongPassword,))
    assert _ids(findings) == {dast.STAFF_WRONG_CREDENTIAL: 1}


def test_right_password_refused_is_reported(fake: Fake) -> None:
    fake.state.behaviour.right_password_status = 401
    findings, _ = _run(fake, (dast.StaffRightPassword,), password=RIGHT)
    assert _ids(findings) == {dast.STAFF_RIGHT_CREDENTIAL: 1}


def test_right_password_without_no_store_is_reported(fake: Fake) -> None:
    fake.state.behaviour.staff_cache = "public"
    assert _ids(_run(fake, (dast.StaffRightPassword,), password=RIGHT)[0]) == {dast.STAFF_RIGHT_CREDENTIAL: 1}


def test_no_password_in_the_environment_sends_no_right_password(fake: Fake) -> None:
    findings, client = _run(fake, (dast.StaffRightPassword,))
    assert findings == [] and client.sent == []


def test_an_address_already_locked_out_is_reported_once_and_staff_checks_stop(fake: Fake) -> None:
    fake.state.behaviour.locked_out = True
    findings, client = _run(
        fake, (dast.StaffNoPassword, dast.StaffWrongPassword, dast.StaffRightPassword), password=RIGHT
    )
    assert _ids(findings) == {dast.ALREADY_RATE_LIMITED: 1}
    assert len(client.sent) == 1 and client.sent[0].credential == "none"


def test_lockout_seen_on_the_wrong_password_is_reported_once(fake: Fake) -> None:
    fake.state.behaviour.wrong_password_status = 429
    findings, _ = _run(fake, (dast.StaffWrongPassword, dast.StaffRightPassword), password=RIGHT)
    assert _ids(findings) == {dast.ALREADY_RATE_LIMITED: 1}


def test_lockout_seen_on_the_right_password_is_reported(fake: Fake) -> None:
    fake.state.behaviour.right_password_status = 429
    assert _ids(_run(fake, (dast.StaffRightPassword,), password=RIGHT)[0]) == {dast.ALREADY_RATE_LIMITED: 1}


# --- The wrong-password budget --------------------------------------------------------


def test_the_budget_allows_exactly_one_wrong_password_per_service(fake: Fake) -> None:
    client = dast.Client(dast.HttpTransport(), sleep=fake.sleep)
    credentials = dast.StaffCredentials(client, None)
    credentials.send_wrong("enquiries", fake.base, "/api/meta/schema")
    with pytest.raises(dast.ToolError, match="budget of 1 already spent"):
        credentials.send_wrong("enquiries", fake.base, "/api/meta/schema")
    credentials.send_wrong("other", fake.base, "/api/meta/schema")  # another service has its own
    assert credentials.wrong_sent == {"enquiries": 1, "other": 1}


def test_a_full_run_sends_exactly_one_wrong_password_per_service(fake: Fake, openapi_root: Path) -> None:
    client = dast.Client(dast.HttpTransport(), sleep=fake.sleep)
    services = dast.load_services([("enquiries", fake.base), ("other", fake.base)], openapi_root)
    dast.scan(services, None, dast.Options(ORIGIN, check_recovery=True), client, dast.StaffCredentials(client, RIGHT))
    wrong = Counter(s.target for s in client.sent if s.credential == "wrong")
    assert wrong == {"enquiries": 1, "other": 1}
    # Every other staff request carried no password at all, or the right one.
    staff_paths = {"/api/meta/schema", "/api/enquiries"}
    others = [s for s in client.sent if s.path in staff_paths and s.method == "GET" and s.credential != "wrong"]
    assert {s.credential for s in others} == {"none", "right"}


def test_checks_cannot_send_credentials_through_the_client(fake: Fake) -> None:
    client = dast.Client(dast.HttpTransport())
    with pytest.raises(dast.ToolError, match="only through StaffCredentials"):
        client.send("enquiries", fake.base, "GET", "/api/meta/schema", headers={"authorization": "Basic eDp5"})


def test_right_password_needs_the_environment_variable(fake: Fake) -> None:
    with pytest.raises(dast.ToolError, match=dast.STAFF_PASSWORD_ENV):
        dast.StaffCredentials(dast.Client(dast.HttpTransport()), "").send_right("x", fake.base, "/")


# --- Read only by default ------------------------------------------------------------


def test_read_only_by_default_stores_nothing(fake: Fake) -> None:
    _, client = _run(fake)
    assert fake.state.stored == []
    assert dast.Effect.STATE_CHANGING not in {s.effect for s in client.sent}


def test_complete_forms_are_sent_only_when_allowed(fake: Fake) -> None:
    findings, client = _run(fake, (dast.OddInput,), allow=True)
    assert findings == []
    assert len(fake.state.stored) == len(dast.ODD_STRINGS)
    answered = [s for s in client.sent if s.effect is dast.Effect.STATE_CHANGING and s.status != 429]
    assert len(answered) == len(dast.ODD_STRINGS)  # a 429 is waited out and sent again


def test_the_client_refuses_a_state_changing_request_by_default(fake: Fake) -> None:
    client = dast.Client(dast.HttpTransport())
    with pytest.raises(dast.ToolError, match="--allow-state-changing"):
        client.send("enquiries", fake.base, "POST", "/api/enquiries", effect=dast.Effect.STATE_CHANGING)
    assert client.sent == []


# --- Unexpected methods -------------------------------------------------------------------


def test_an_undefined_method_that_answers_is_reported(fake: Fake) -> None:
    fake.state.behaviour.undefined_method_status = 200
    findings, client = _run(fake, (dast.UnexpectedMethods,))
    assert findings and _ids(findings) == {dast.UNEXPECTED_METHOD: len(findings)}
    assert "TRACE /health answered 200, expected 404 or 405" in {f.message for f in findings}
    assert all(s.credential == "none" for s in client.sent)


def test_defined_methods_are_not_probed(fake: Fake) -> None:
    _, client = _run(fake, (dast.UnexpectedMethods,))
    assert ("POST", "/api/enquiries") not in {(s.method, s.path) for s in client.sent}
    assert ("PUT", "/api/enquiries") in {(s.method, s.path) for s in client.sent}


# --- Odd input -----------------------------------------------------------------------------


def test_a_crash_on_deeply_nested_json_is_reported(fake: Fake) -> None:
    fake.state.behaviour.crash_on_nested = True
    findings, _ = _run(fake, (dast.OddInput,))
    assert [f.message for f in findings] == [
        "POST /api/enquiries with application/json body of 10000 bytes answered 500"
    ]


def test_a_crash_on_a_huge_id_is_reported(fake: Fake) -> None:
    fake.state.behaviour.crash_on_big_id = True
    findings, _ = _run(fake, (dast.OddInput,))
    assert [f.message for f in findings] == ["GET /api/enquiries/{enquiry_id} with 9223372036854775808 answered 500"]


def test_a_form_that_stays_limited_is_reported_as_not_checked(fake: Fake) -> None:
    fake.state.behaviour.always_429_form = True
    findings, _ = _run(fake, (dast.OddInput,))
    assert findings and all("not checked: still 429" in f.message for f in findings)
    assert len(fake.slept) == dast.PATIENT_TRIES * len(findings)


def test_a_deliberate_503_is_not_a_crash() -> None:
    designed = dast.Response(503, {}, b'{"error": "payments_unavailable"}')
    assert dast._deliberate_unavailable(designed)
    assert not dast._deliberate_unavailable(dast.Response(503, {}, b"<html>busy</html>"))
    assert not dast._deliberate_unavailable(dast.Response(503, {}, b"[1]"))
    assert not dast._deliberate_unavailable(dast.Response(500, {}, b'{"error": "x"}'))


def test_long_odd_values_are_shortened_in_the_message(fake: Fake) -> None:
    target = dast.Target("enquiries", fake.base, dast.parse_openapi(FAKE_OPENAPI))
    op = dast.Operation("GET", "/x", staff=False)
    dast.OddInput()._judge(target, dast.Response(500, {}, b""), op, "A" * 100)
    assert target.findings[0].message.endswith("... answered 500")


# --- Rate limits -----------------------------------------------------------------------------


def test_a_form_that_is_never_limited_is_reported(fake: Fake) -> None:
    fake.state.behaviour.form_limit = None
    findings, client = _run(fake, (dast.RateLimit,))
    assert [f.message for f in findings] == [f"POST /api/enquiries: no 429 after {dast.RATE_LIMIT_PROBE_CAP} requests"]
    assert len(client.sent) == dast.RATE_LIMIT_PROBE_CAP


def test_a_retry_after_that_is_not_whole_seconds_is_reported(fake: Fake) -> None:
    fake.state.behaviour.retry_after = "soon"
    findings, _ = _run(fake, (dast.RateLimit,))
    assert ["429 has Retry-After 'soon', expected whole seconds >= 1"] == [f.message for f in findings]


def test_staff_routes_limited_with_the_form_are_reported(fake: Fake) -> None:
    fake.state.behaviour.staff_limited_with_form = True
    findings, _ = _run(fake, (dast.RateLimit,))
    assert [f.message for f in findings] == ["with the form limited, GET /api/meta/schema answered 429, expected 401"]


def test_health_down_with_the_form_limited_is_reported(fake: Fake) -> None:
    fake.state.behaviour.health_down_with_form = True
    assert [f.message for f in _run(fake, (dast.RateLimit,))[0]] == ["with the form limited, /health answered 503"]


def test_a_limit_that_never_recovers_is_reported(fake: Fake) -> None:
    fake.state.behaviour.recovers = False
    findings, _ = _run(fake, (dast.RateLimit,), check_recovery=True)
    assert [f.message for f in findings] == ["still 429 after waiting the Retry-After of 2 s"]
    assert fake.slept == [2]


def test_skip_rate_limits_leaves_the_check_out(fake: Fake) -> None:
    _, client = _run(fake, (dast.RateLimit,), skip_rate_limits=True)
    assert client.sent == []


def test_a_service_without_a_known_form_is_not_probed(fake: Fake) -> None:
    client = dast.Client(dast.HttpTransport(), sleep=fake.sleep)
    target = dast.Target("other", fake.base, dast.parse_openapi(FAKE_OPENAPI))
    dast.RateLimit().run(dast.Context(client, dast.StaffCredentials(client, None), dast.Options(ORIGIN)), target)
    assert client.sent == []


# --- Error pages ---------------------------------------------------------------------------------


def test_a_traceback_in_an_error_page_is_reported(fake: Fake) -> None:
    fake.state.behaviour.leak = 'Traceback: File "app.py", line 3'
    findings, _ = _run(fake, (dast.ErrorLeak,))
    # 'Traceback' and '.py'. 'File "' is not there: JSON escapes the quote.
    assert _ids(findings) == {dast.ERROR_LEAK: 2}
    assert all("first: GET /dast-no-such-page (404)" in f.message for f in findings)


def test_a_server_version_is_reported(fake: Fake) -> None:
    fake.state.behaviour.server = "gunicorn/23.0.0"
    findings, _ = _run(fake, (dast.ErrorLeak,))
    assert len(findings) == 1 and "'Server version'" in findings[0].message


# --- The website ----------------------------------------------------------------------------------


@pytest.fixture
def site() -> Iterator[tuple[Site, str]]:
    state = Site()
    server, base = _serve(type("Website", (FakeWebsite,), {"site": state}))
    yield state, base
    server.shutdown()


def _website(base: str) -> list[dast.Finding]:
    return dast.check_website(dast.Client(dast.HttpTransport()), base)


def test_a_good_website_is_quiet(site: tuple[Site, str]) -> None:
    assert _website(site[1]) == []


@pytest.mark.parametrize(
    "change, expected",
    [
        ({"index": WEBSITE_INDEX.format(api="__CSP_API_ORIGINS__")}, "still holds the placeholder"),
        ({"index": "<html><head><title>x</title></head></html>"}, "first element in <head> is <title>"),
        ({"index": "<html><body></body></html>"}, "first element in <head> is nothing"),
        ({"index": WEBSITE_INDEX.format(api="https://a.example")}, "does not allow https://e.example"),
        ({"config": "window.ALRAHMEH_CONFIG = {};"}, "config.js has no animalsUrl"),
        ({"status": 500}, "/ answered 500"),
        ({"config_status": 404}, "/config.js answered 404"),
    ],
)
def test_website_problems_are_reported(site: tuple[Site, str], change: dict, expected: str) -> None:
    state, base = site
    for name, value in change.items():
        setattr(state, name, value)
    findings = _website(base)
    assert findings and all(f.check == dast.WEBSITE_CSP for f in findings)
    assert any(expected in f.message for f in findings), findings


# --- OpenAPI ----------------------------------------------------------------------------------------


def _staff_lines(text: str) -> int:
    return sum(1 for line in text.splitlines() if line.strip() == "security: [{staff: []}]")


@pytest.mark.parametrize("service", ["animals", "donations", "enquiries"])
def test_every_staff_mark_in_the_real_openapi_files_is_found(service: str) -> None:
    text = (REPO / "services" / service / "openapi.yaml").read_text(encoding="utf-8")
    api = dast.parse_openapi(text)
    assert len(api.staff) == _staff_lines(text) > 0
    operations = sum(1 for line in text.splitlines() if re.match(r"^    (get|post|put|patch|delete):\s*$", line))
    assert len(api.operations) == operations


def test_the_animals_service_has_eleven_staff_routes() -> None:
    api = dast.parse_openapi((REPO / "services/animals/openapi.yaml").read_text(encoding="utf-8"))
    assert len(api.staff) == 11


def test_the_known_forms_are_public_posts_in_the_real_files() -> None:
    services = dast.load_services([(name, "http://x") for name in dast.FORMS], REPO)
    for service in services:
        op = service.api.find("POST", dast.FORMS[service.name].path)
        assert op is not None and not op.staff


@pytest.mark.parametrize(
    "text, error",
    [
        ("paths:\n  /x:\n    get:\n      security:\n        - staff: []\n", "unsupported security form"),
        ("paths:\n  x:\n", "expected a path"),
        ("openapi: 3.0.3\n", "no operations"),
    ],
)
def test_openapi_that_cannot_be_read_is_a_tool_error(text: str, error: str) -> None:
    with pytest.raises(dast.ToolError, match=error):
        dast.parse_openapi(text)


def test_a_form_that_is_not_public_is_a_tool_error(tmp_path: Path) -> None:
    folder = tmp_path / "services" / "enquiries"
    folder.mkdir(parents=True)
    (folder / "openapi.yaml").write_text(
        FAKE_OPENAPI.replace("      security: []\n", "      security: [{staff: []}]\n")
    )
    with pytest.raises(dast.ToolError, match="is not a public operation"):
        dast.load_services([("enquiries", "http://x")], tmp_path)


def test_a_missing_openapi_file_is_a_tool_error(tmp_path: Path) -> None:
    with pytest.raises(dast.ToolError, match="cannot read"):
        dast.load_services([("nothing", "http://x")], tmp_path)


# --- Transport, readiness, exit codes -------------------------------------------------------------


class Scripted:
    """A transport that answers from a list: a Response, or an exception to raise."""

    def __init__(self, answers: list) -> None:
        self.answers = answers

    def send(self, method, url, headers, body, timeout) -> dast.Response:
        answer = self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]
        if isinstance(answer, Exception):
            raise answer
        return answer


OK = dast.Response(200, {}, b"{}")


def test_wait_ready_polls_until_health_answers() -> None:
    clock = iter(range(100))
    client = dast.Client(
        Scripted([dast.TransportError("refused"), dast.Response(503, {}, b""), OK]), sleep=lambda s: None
    )
    dast.wait_ready(client, [dast.ServiceSpec("a", "http://a", None)], 30, clock=lambda: next(clock))
    assert [s.status for s in client.sent] == [503, 200]


class OneGet(dast.Check):
    """A check that only asks for /health: one request per service."""

    id = "test-one-get"
    summary = "test"

    def run(self, ctx: dast.Context, target: dast.Target) -> None:
        ctx.get(target, dast.HEALTH)


ASLEEP = dast.TransportError("GET /health: TimeoutError: The read operation timed out")
TWO = [dast.ServiceSpec("a", "http://a", None), dast.ServiceSpec("b", "http://b", None)]


def _scan_two(answers: list, ready_s: float) -> list[dast.Finding]:
    clock = iter(range(1000))
    client = dast.Client(Scripted(answers), sleep=lambda s: None)
    options = dast.Options(ORIGIN, ready_s=ready_s)
    credentials = dast.StaffCredentials(client, None)
    return dast.scan(TWO, None, options, client, credentials, (OneGet(),), clock=lambda: next(clock))


def test_each_service_is_woken_just_before_its_checks() -> None:
    # a: ready, checked. b fell asleep meanwhile: two timeouts, then awake.
    assert _scan_two([OK, OK, ASLEEP, ASLEEP, OK, OK], ready_s=30) == []


def test_without_waiting_a_service_that_fell_asleep_is_reported() -> None:
    # What the first Azure run showed: b timed out on its first check.
    findings = _scan_two([OK, ASLEEP, OK], ready_s=0)
    assert [(f.target, f.check) for f in findings] == [("b", dast.UNREACHABLE)]


def test_a_service_that_never_wakes_is_skipped_and_the_scan_goes_on() -> None:
    findings = _scan_two([OK, OK, ASLEEP], ready_s=3)
    assert [f.target for f in findings] == ["b"]
    assert "not ready after 3 s" in findings[0].message and "its checks were skipped" in findings[0].message


def test_wait_ready_gives_up_with_a_tool_error() -> None:
    clock = iter(range(100))
    client = dast.Client(Scripted([dast.TransportError("refused")]), sleep=lambda s: None)
    with pytest.raises(dast.ToolError, match="not ready after 3 s"):
        dast.wait_ready(client, [dast.ServiceSpec("a", "http://a", None)], 3, clock=lambda: next(clock))


def test_a_service_that_stops_answering_mid_run_is_a_finding() -> None:
    client = dast.Client(Scripted([dast.TransportError("GET /health: timed out")]))
    service = dast.ServiceSpec("enquiries", "http://a", dast.parse_openapi(FAKE_OPENAPI))
    findings = dast.scan([service], "http://w", dast.Options(ORIGIN), client, dast.StaffCredentials(client, None))
    assert {f.check for f in findings} == {dast.UNREACHABLE}
    assert {f.target for f in findings} == {"enquiries", dast.WEBSITE_TARGET}


def test_the_http_transport_reports_a_refused_connection() -> None:
    server, base = _serve(FakeWebsite)
    server.shutdown()
    server.server_close()
    with pytest.raises(dast.TransportError, match="GET /"):
        dast.HttpTransport().send("GET", base + "/", {}, None, 2)


def test_retry_after_reads_whole_seconds_only() -> None:
    assert dast.retry_after(dast.Response(429, {"retry-after": " 7 "}, b"")) == 7
    assert dast.retry_after(dast.Response(429, {"retry-after": "1.5"}, b"")) is None
    assert dast.retry_after(dast.Response(429, {}, b"")) is None


def test_findings_are_sorted_and_printed_as_target_check_message() -> None:
    a = dast.Finding("b", "x", "m")
    b = dast.Finding("a", "y", "m")
    assert sorted([a, b]) == [b, a] and str(b) == "a y m"


def _main(fake: Fake, root: Path, *extra: str, environ: dict | None = None) -> int:
    argv = ["--origin", ORIGIN, "--service", f"enquiries={fake.base}", "--openapi-root", str(root), *extra]
    return dast.main(argv, sleep=fake.sleep, environ=environ or {})


def test_main_exits_0_when_clean(fake: Fake, openapi_root: Path, capsys) -> None:
    assert _main(fake, openapi_root, environ={dast.STAFF_PASSWORD_ENV: RIGHT}) == dast.EXIT_CLEAN
    out = capsys.readouterr().out
    assert out.startswith("dast: 0 finding(s)") and "read only" in out
    assert RIGHT not in out


def test_main_exits_1_with_findings(fake: Fake, openapi_root: Path, capsys) -> None:
    fake.state.behaviour.undefined_method_status = 200
    assert _main(fake, openapi_root, "--allow-state-changing") == dast.EXIT_FINDINGS
    lines = capsys.readouterr().out.splitlines()
    assert lines[0].startswith("enquiries dast-unexpected-method ") and "state-changing allowed" in lines[-1]
    assert lines[:-1] == sorted(lines[:-1])


@pytest.mark.parametrize(
    "argv, message",
    [
        ([], "nothing to scan"),
        (["--service", "enquiries=http://127.0.0.1:9"], "--origin is required"),
        (["--origin", ORIGIN, "--service", "a=http://x", "--service", "a=http://y"], "once"),
        (["--origin", ORIGIN, "--service", "nothing=http://x"], "cannot read"),
    ],
)
def test_main_exits_2_on_tool_errors(argv: list[str], message: str, capsys) -> None:
    assert dast.main(argv, environ={}) == dast.EXIT_TOOL_ERROR
    assert message in capsys.readouterr().err


def test_main_exits_2_when_a_service_never_answers(openapi_root: Path, capsys) -> None:
    server, base = _serve(FakeWebsite)
    server.shutdown()
    server.server_close()
    argv = ["--origin", ORIGIN, "--service", f"enquiries={base}", "--openapi-root", str(openapi_root)]
    assert dast.main(argv, environ={}) == dast.EXIT_TOOL_ERROR
    assert "not ready after 0 s" in capsys.readouterr().err


@pytest.mark.parametrize("bad", ["enquiries", "=http://x", "a=ftp://x", "a=http://x?q=1"])
def test_bad_arguments_exit_2(bad: str) -> None:
    assert dast.main(["--origin", ORIGIN, "--service", bad], environ={}) == dast.EXIT_TOOL_ERROR


def test_list_checks_and_help_exit_0(capsys) -> None:
    assert dast.main(["--list-checks"]) == dast.EXIT_CLEAN
    listed = capsys.readouterr().out
    assert all(check.id in listed for check in dast.SERVICE_CHECKS)
    assert dast.main(["--help"]) == dast.EXIT_CLEAN


def test_a_website_only_run(site: tuple[Site, str], capsys) -> None:
    assert dast.main(["--website", site[1]], environ={}) == dast.EXIT_CLEAN


def test_the_password_is_read_only_from_the_environment() -> None:
    options = {action.dest for action in dast.build_parser()._actions}
    assert not any("password" in name for name in options)
