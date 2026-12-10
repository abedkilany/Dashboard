"""Leaf, driver-neutral normalized catalog request and metadata contracts."""

from __future__ import annotations

import base64
import binascii
from enum import StrEnum
from hashlib import sha256
import json

from pydantic import BaseModel, ConfigDict, Field


class CatalogRequest(BaseModel):
    """Select a catalog scope; both selectors omitted requests broad enumeration."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    schema_name: str | None = Field(default=None, min_length=1, max_length=128)
    object_name: str | None = Field(default=None, min_length=1, max_length=128)


class CatalogObjectType(StrEnum):
    """Catalog kinds enumerated by the bounded adapters.

    PostgreSQL includes tables/partitioned tables, views, materialized views,
    foreign tables and sequences. SQL Server includes tables, views, external
    tables, sequences and synonyms. Sequences/synonyms are represented as
    ``unsupported``. Routine types, indexes, constraints and internal catalog
    objects are outside this enumerated surface; absence is relative to it.
    """

    TABLE = "table"
    VIEW = "view"
    MATERIALIZED_VIEW = "materialized_view"
    FOREIGN_TABLE = "foreign_table"
    UNSUPPORTED = "unsupported"


class CatalogField(BaseModel):
    """Normalized field metadata with a scoped, non-authoritative mapping handle."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    name: str = Field(min_length=1, max_length=128)
    native_type: str = Field(min_length=1, max_length=256)
    nullable: bool
    field_id: str = Field(pattern=r"^fld1_[a-f0-9]{64}$")


class CatalogObject(BaseModel):
    """Value-free normalized object summary."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    schema_name: str = Field(min_length=1, max_length=128)
    object_name: str = Field(min_length=1, max_length=128)
    object_type: CatalogObjectType
    row_query_supported: bool
    object_id: str = Field(pattern=r"^cat2_[a-f0-9]{64}$")
    fingerprint: str = Field(pattern=r"^fp2_[a-f0-9]{64}$")
    fields: tuple[CatalogField, ...] = ()


def catalog_identity(*, schema_name: str, object_name: str, object_type: str,
                     fields: tuple[tuple[str, str, bool], ...] = ()) -> tuple[str, str]:
    """Build versioned stable object identity and schema fingerprint.

    Fingerprints include each ordered field's name, native type and nullability.
    """
    material = json.dumps(
        ["catalog-v2", schema_name, object_name, object_type],
        ensure_ascii=False, separators=(",", ":"),
    ).encode("utf-8")
    digest = sha256(material).hexdigest()
    field_material = json.dumps(
        ["fields-v2", list(fields)], ensure_ascii=False, separators=(",", ":"),
    ).encode("utf-8")
    fingerprint = sha256(material + b"\0" + field_material).hexdigest()
    return f"cat2_{digest}", f"fp2_{fingerprint}"


def field_identity(*, tenant_id: str, source_id: str, source_revision: int,
                   object_id: str, name: str) -> str:
    material = json.dumps(
        ["field-v1", tenant_id, source_id, source_revision, object_id, name],
        ensure_ascii=False, separators=(",", ":"),
    ).encode("utf-8")
    return "fld1_" + sha256(material).hexdigest()


def encode_catalog_token(*, offset: int, context: tuple[object, ...]) -> str:
    canonical = json.dumps(list(context), separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    context_digest = sha256(canonical).hexdigest()
    payload = json.dumps(["catalog-page-v1", offset, context_digest], separators=(",", ":")).encode()
    return "c1." + base64.urlsafe_b64encode(payload).decode().rstrip("=")


def decode_catalog_token(token: str | None, *, max_rows: int, context: tuple[object, ...]) -> int:
    if token is None:
        return 0
    try:
        if not token.startswith("c1.") or len(token) > 2048:
            raise ValueError
        encoded = token[3:]
        payload = base64.b64decode(encoded + "=" * (-len(encoded) % 4), altchars=b"-_", validate=True)
        version, offset, bound_digest = json.loads(payload)
        canonical = json.dumps(list(context), separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        if version != "catalog-page-v1" or type(offset) is not int or bound_digest != sha256(canonical).hexdigest():
            raise ValueError
        if offset < 0 or offset >= max_rows:
            raise ValueError
        return offset
    except (ValueError, TypeError, json.JSONDecodeError, binascii.Error):
        raise ValueError("invalid catalog page token") from None
