from datetime import date
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, StrictInt


class Strict(BaseModel):
    model_config = ConfigDict(
        extra="forbid", str_strip_whitespace=True, str_max_length=500
    )


class IngestionEnvelope(Strict):
    correlation_id: str
    file_sha256: str = Field(pattern="^[0-9a-f]{64}$")
    source: Literal["Upload", "Email", "Webhook", "IMAP", "Seed"]
    filename: str


class Totals(Strict):
    subtotal: StrictInt = Field(ge=0, le=10**12)
    tax: StrictInt = Field(ge=0, le=10**12)
    total: StrictInt = Field(ge=0, le=2 * 10**12)


class Item(Strict):
    description: str
    quantity: int = Field(ge=1)
    amount: StrictInt = Field(ge=0, le=10**12)


class Fields(Strict):
    vendor_id: str = Field(min_length=1, max_length=80)
    doc_number: str = Field(min_length=1, max_length=80)
    doc_date: date
    doc_type: Literal["invoice", "purchase_order", "enquiry", "receipt"] = "invoice"
    currency: str = Field(default="INR", pattern="^[A-Z]{3}$")
    totals: Totals
    line_items: list[Item] = Field(default_factory=list, max_length=200)


class Extras(Strict):
    vendor_gstin: str | None = Field(None, pattern=r"^[0-9A-Z]{15}$")
    customer: str | None = None
    payment_terms: str | None = None
    due_date: date | None = None
    cgst: StrictInt | None = Field(None, ge=0)
    sgst: StrictInt | None = Field(None, ge=0)
    igst: StrictInt | None = Field(None, ge=0)
    warnings: list[str] = Field(default_factory=list, max_length=12)


class Extraction(Fields):
    details: Extras | None = None
    confidence: dict[str, float] = Field(max_length=20)


class ExtractedDocument(Extraction, IngestionEnvelope):
    id: str
    model_version: str
    vendor_verification: dict
    duplicate_check: dict
    validation: list[str]
    status: Literal["needs_review", "approved", "duplicate", "rejected"]
    version: int


class Decision(Strict):
    version: int
    decision: Literal["approved", "rejected"]
    reason: str = ""


class Edit(Strict):
    version: int
    fields: Fields


class Mail(Strict):
    version: int
    action: Literal["save", "dry-run", "send"]
    recipient: str = Field(pattern=r"^[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")
    subject: str = Field(min_length=1, pattern=r"^[^\r\n]+$")
    body: str = Field(min_length=1, max_length=5000)


class Vendor(Strict):
    name: str = Field(min_length=2, max_length=80)
    email: str = Field(pattern=r"^[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")
    gstin: str = Field(pattern="^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][0-9A-Z]Z[0-9A-Z]$")
    active: bool = True
    threshold: StrictInt = Field(ge=0, le=10**12)


class Rules(Strict):
    tolerance: StrictInt = Field(ge=0, le=100)
    confidence: int = Field(ge=50, le=100)
    auto: bool
    normalize: bool
