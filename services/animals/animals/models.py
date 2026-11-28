"""Entities, enums and input parsing for the animal intake and adoption domain.

Every status and record type is an Enum defined here, so no other module in the
project spells one as a bare string. The Enum values are the exact strings the
schema's CHECK constraints allow, which is what lets the repository store
`status.value` and read it back with `PlacementStatus(row["status"])`.

Input validation also lives here, in the `from_payload` constructors, so there
is exactly one place that decides what a valid request looks like. Routes pass
the raw JSON through untouched; they never check a field themselves.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from typing import Any

NAME_MAX = 80
SPECIES_MAX = 40
BREED_MAX = 80
NOTES_MAX = 2000
DESCRIPTION_MAX = 500
REASON_MAX = 500
APPLICANT_NAME_MAX = 120
EMAIL_MAX = 254  # the longest address the email standards allow
MESSAGE_MAX = 2000
# One offline entry can cover many adoptions (the years before the site), but
# not an absurd number typed by mistake.
MAX_OFFLINE_ADOPTIONS = 10_000
NOTE_MAX = 500
COLOUR_MAX = 40
PERSONALITY_MAX = 60
ABOUT_MAX = 1000
GRAMS_PER_KG = 1000
MAX_WEIGHT_GRAMS = 150 * GRAMS_PER_KG  # no dog or cat in a rescue weighs more
# Weight arrives as a string of kilograms ("12.5"), checked character by
# character before it is converted, the same way as money: ASCII digits only,
# at most three decimal places (grams).
_WEIGHT_KG = re.compile(r"[0-9]{1,3}(\.[0-9]{1,3})?")
MONTHS_PER_YEAR = 12

# The adoption form has a field people never see. Bots fill in every field
# they find, so a value here marks the request as spam (see is_honeypot).
HONEYPOT_FIELD = "website"


class PlacementStatus(StrEnum):
    """Where an animal is in the placement lifecycle. The legal moves between
    these are in service.ALLOWED_TRANSITIONS, not here."""

    AVAILABLE = "available"
    FOSTERING = "fostering"
    PENDING = "pending"
    ADOPTED = "adopted"


class MedicalRecordType(StrEnum):
    VACCINATION = "vaccination"
    TREATMENT = "treatment"
    CHECKUP = "checkup"


class RequestKind(StrEnum):
    """What a member of the public is asking for. Values match the CHECK
    constraint on placement_requests.kind."""

    ADOPTION = "adoption"
    FOSTER = "foster"


class RequestOutcome(StrEnum):
    """Where a request stands. Values match placement_requests.outcome."""

    OPEN = "open"
    APPROVED = "approved"
    DECLINED = "declined"


class ValidationError(ValueError):
    """A request body or query parameter that cannot become a domain object."""


@dataclass(frozen=True)
class Animal:
    id: int
    name: str
    species: str
    breed: str | None
    intake_date: date
    status: PlacementStatus
    notes: str | None


@dataclass(frozen=True)
class NewAnimal:
    """An animal being admitted: everything except what the database assigns."""

    name: str
    species: str
    breed: str | None
    intake_date: date
    notes: str | None

    @classmethod
    def from_payload(cls, payload: Any, today: date) -> NewAnimal:
        fields = _fields(
            payload,
            required={"name", "species", "intake_date"},
            optional={"breed", "notes"},
        )
        return cls(
            name=_text(fields, "name", NAME_MAX),
            species=_text(fields, "species", SPECIES_MAX),
            breed=_optional_text(fields, "breed", BREED_MAX),
            intake_date=_past_date(fields, "intake_date", today),
            notes=_optional_text(fields, "notes", NOTES_MAX),
        )


@dataclass(frozen=True)
class MedicalRecord:
    id: int
    animal_id: int
    record_type: MedicalRecordType
    description: str
    occurred_on: date


@dataclass(frozen=True)
class NewMedicalRecord:
    record_type: MedicalRecordType
    description: str
    occurred_on: date

    @classmethod
    def from_payload(cls, payload: Any, today: date) -> NewMedicalRecord:
        fields = _fields(
            payload,
            required={"record_type", "description", "occurred_on"},
            optional=set(),
        )
        return cls(
            record_type=_enum(fields, "record_type", MedicalRecordType),
            description=_text(fields, "description", DESCRIPTION_MAX),
            occurred_on=_past_date(fields, "occurred_on", today),
        )


@dataclass(frozen=True)
class TransitionRequest:
    """A request to move an animal to a new placement status."""

    to: PlacementStatus
    reason: str | None

    @classmethod
    def from_payload(cls, payload: Any) -> TransitionRequest:
        fields = _fields(payload, required={"to"}, optional={"reason"})
        return cls(
            to=_enum(fields, "to", PlacementStatus),
            reason=_optional_text(fields, "reason", REASON_MAX),
        )


@dataclass(frozen=True)
class StatusChange:
    """One row of an animal's placement history."""

    from_status: PlacementStatus
    to_status: PlacementStatus
    reason: str | None
    changed_at: str


@dataclass(frozen=True)
class PlacementRequest:
    """A request to adopt or foster one animal. The applicant fields are
    personal data: staff-only, never logged, never in public JSON."""

    id: int
    animal_id: int
    kind: RequestKind
    applicant_name: str
    applicant_email: str
    message: str | None
    outcome: RequestOutcome
    submitted_at: str


@dataclass(frozen=True)
class NewPlacementRequest:
    kind: RequestKind
    applicant_name: str
    applicant_email: str
    message: str | None

    @classmethod
    def from_payload(cls, payload: Any) -> NewPlacementRequest:
        fields = _fields(
            payload,
            required={"kind", "name", "email"},
            optional={"message", HONEYPOT_FIELD},
        )
        return cls(
            kind=_enum(fields, "kind", RequestKind),
            applicant_name=_text(fields, "name", APPLICANT_NAME_MAX),
            applicant_email=_email(fields, "email"),
            message=_optional_text(fields, "message", MESSAGE_MAX),
        )


@dataclass(frozen=True)
class Decision:
    """A staff decision on a request: approve it or decline it."""

    outcome: RequestOutcome
    reason: str | None

    @classmethod
    def from_payload(cls, payload: Any) -> Decision:
        fields = _fields(payload, required={"outcome"}, optional={"reason"})
        outcome = _enum(fields, "outcome", RequestOutcome)
        if outcome is RequestOutcome.OPEN:
            raise ValidationError("outcome must be approved or declined")
        return cls(outcome=outcome, reason=_optional_text(fields, "reason", REASON_MAX))


@dataclass(frozen=True)
class StatusMove:
    """An animal status change that must happen together with something else
    (a request decision), in the same transaction."""

    animal_id: int
    expected: PlacementStatus
    new: PlacementStatus
    reason: str | None


@dataclass(frozen=True)
class OfflineAdoption:
    """Adoptions arranged in person and recorded by staff as a dated count."""

    id: int
    animal_count: int
    adopted_on: date
    note: str | None


@dataclass(frozen=True)
class NewOfflineAdoption:
    animal_count: int
    adopted_on: date
    note: str | None

    @classmethod
    def from_payload(cls, payload: Any, today: date) -> NewOfflineAdoption:
        fields = _fields(payload, required={"animal_count", "adopted_on"}, optional={"note"})
        count = fields["animal_count"]
        # bool is a subclass of int in Python, so True would otherwise pass as 1.
        if isinstance(count, bool) or not isinstance(count, int) or not 1 <= count <= MAX_OFFLINE_ADOPTIONS:
            raise ValidationError(f"animal_count must be a whole number from 1 to {MAX_OFFLINE_ADOPTIONS}")
        return cls(
            animal_count=count,
            adopted_on=_past_date(fields, "adopted_on", today),
            note=_optional_text(fields, "note", NOTE_MAX),
        )


@dataclass(frozen=True)
class AnimalProfile:
    """The public "about me" details. Every field is optional."""

    born_on: date | None = None
    colour: str | None = None
    personality: str | None = None
    weight_grams: int | None = None
    about: str | None = None

    @classmethod
    def from_payload(cls, payload: Any, today: date) -> AnimalProfile:
        """A whole new profile: a field left out is cleared, not kept."""
        fields = _fields(
            payload,
            required=set(),
            optional={"born_on", "colour", "personality", "weight_kg", "about"},
        )
        born = fields.get("born_on")
        return cls(
            born_on=None if born in (None, "") else _past_date(fields, "born_on", today),
            colour=_optional_text(fields, "colour", COLOUR_MAX),
            personality=_optional_text(fields, "personality", PERSONALITY_MAX),
            weight_grams=_weight_grams(fields.get("weight_kg")),
            about=_optional_text(fields, "about", ABOUT_MAX),
        )


def age_text(born_on: date | None, today: date) -> str | None:
    """How old an animal is, in the words a visitor would use."""
    if born_on is None:
        return None
    months = (today.year - born_on.year) * MONTHS_PER_YEAR + today.month - born_on.month
    if today.day < born_on.day:
        months -= 1
    if months < 1:
        return "under a month"
    if months < MONTHS_PER_YEAR:
        return f"{months} month{'s' if months != 1 else ''}"
    years = months // MONTHS_PER_YEAR
    return f"{years} year{'s' if years != 1 else ''}"


def weight_text(weight_grams: int | None) -> str | None:
    """12500 -> "12.5 kg", with integer arithmetic only."""
    if weight_grams is None:
        return None
    kilos, grams = divmod(weight_grams, GRAMS_PER_KG)
    decimals = f"{grams:03d}".rstrip("0")
    return f"{kilos}.{decimals} kg" if decimals else f"{kilos} kg"


def _weight_grams(raw: Any) -> int | None:
    if raw in (None, ""):
        return None
    if not isinstance(raw, str) or not _WEIGHT_KG.fullmatch(raw):
        raise ValidationError('weight_kg must be a number of kilograms as a string, e.g. "12.5"')
    whole, _, fraction = raw.partition(".")
    grams = int(whole) * GRAMS_PER_KG + int(fraction.ljust(3, "0") or "0")
    if not 0 < grams <= MAX_WEIGHT_GRAMS:
        raise ValidationError(f"weight_kg must be more than 0 and at most {MAX_WEIGHT_GRAMS // GRAMS_PER_KG}")
    return grams


def is_honeypot(payload: Any) -> bool:
    """True if the hidden form field was filled in, which only bots do.

    Checked before any validation, so a bot gets the same answer whether or
    not the rest of what it sent was valid, and learns nothing."""
    return isinstance(payload, Mapping) and bool(payload.get(HONEYPOT_FIELD))


def parse_outcome(raw: str | None) -> RequestOutcome | None:
    """Parse an optional ?status= filter for the staff request list."""
    if raw is None:
        return None
    return _enum({"status": raw}, "status", RequestOutcome)


# GET /api/animals/names answers at most this many ids at once: the largest
# page of the staff donation list (donations service, MAX_PAGE_SIZE) cannot
# name more distinct animals than it has rows.
MAX_NAME_IDS = 200
# The largest BIGINT, the type of every id column.
_MAX_ID = 2**63 - 1


def parse_id_list(raw: str | None) -> tuple[int, ...]:
    """Parse ?ids=1,3,5 into distinct positive ids, in the order given.

    ASCII digits only, so a minus sign, a decimal point or an Arabic-Indic
    digit is refused rather than converted. Empty items, an empty list and
    more than MAX_NAME_IDS distinct ids are refused too: the caller asked for
    something, and a clear 400 beats a silent guess."""
    if raw is None or not raw.strip():
        raise ValidationError("ids must list at least one animal id, e.g. ids=1,3,5")
    ids: dict[int, None] = {}
    for item in raw.split(","):
        item = item.strip()
        if not item.isascii() or not item.isdigit() or not 1 <= int(item) <= _MAX_ID:
            raise ValidationError("ids must be positive whole numbers separated by commas, e.g. ids=1,3,5")
        ids[int(item)] = None
    if len(ids) > MAX_NAME_IDS:
        raise ValidationError(f"ids can list at most {MAX_NAME_IDS} different animals")
    return tuple(ids)


def parse_status(raw: str | None) -> PlacementStatus | None:
    """Parse an optional ?status= filter. None means no filter."""
    if raw is None:
        return None
    return _enum({"status": raw}, "status", PlacementStatus)


# --- field helpers -----------------------------------------------------------
# Small and private: each checks one kind of field and raises ValidationError
# naming the field, so an error message always says what to fix.


def _fields(payload: Any, required: set[str], optional: set[str]) -> Mapping[str, Any]:
    if not isinstance(payload, Mapping):
        raise ValidationError("request body must be a JSON object")
    unknown = sorted(set(payload) - required - optional)
    if unknown:
        raise ValidationError(f"unknown field(s): {', '.join(unknown)}")
    missing = sorted(required - set(payload))
    if missing:
        raise ValidationError(f"missing field(s): {', '.join(missing)}")
    return payload


# The database driver (pymssql) writes parameters into the SQL text itself,
# and a null character ends that text early: SQL Server then sees an unclosed
# quotation mark and the request fails with a 500. No name or message needs
# one, so it is refused like any other bad input (found by security/dast.py).
def _text(fields: Mapping[str, Any], name: str, max_length: int) -> str:
    value = fields[name]
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{name} must be a non-empty string")
    if "\x00" in value:
        raise ValidationError(f"{name} must not contain a null character")
    value = value.strip()
    if len(value) > max_length:
        raise ValidationError(f"{name} must be at most {max_length} characters")
    return value


def _optional_text(fields: Mapping[str, Any], name: str, max_length: int) -> str | None:
    if fields.get(name) in (None, ""):
        return None
    return _text(fields, name, max_length)


def _email(fields: Mapping[str, Any], name: str) -> str:
    """A basic shape check, not a full standards parser: one @, something on
    both sides, a dot in the domain, no spaces. Whether the address really
    exists is only ever known when staff reply to it. The message never repeats
    the value, because it is personal data."""
    value = _text(fields, name, EMAIL_MAX)
    local, at, domain = value.rpartition("@")
    if (
        not at
        or not local
        or "@" in local
        or any(ch.isspace() for ch in value)
        or "." not in domain
        or domain.startswith(".")
        or domain.endswith(".")
    ):
        raise ValidationError(f"{name} must look like name@example.org")
    return value


def _past_date(fields: Mapping[str, Any], name: str, today: date) -> date:
    value = fields[name]
    if not isinstance(value, str):
        raise ValidationError(f"{name} must be an ISO date string, e.g. 2026-09-29")
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        raise ValidationError(f"{name} must be an ISO date, e.g. 2026-09-29") from None
    if parsed > today:
        raise ValidationError(f"{name} cannot be in the future")
    return parsed


def _enum(fields: Mapping[str, Any], name: str, enum_type: type[StrEnum]) -> Any:
    try:
        return enum_type(fields[name])
    except ValueError:
        allowed = ", ".join(member.value for member in enum_type)
        raise ValidationError(f"{name} must be one of: {allowed}") from None
