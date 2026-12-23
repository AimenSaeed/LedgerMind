"""Pydantic schemas matching the LedgerMind Shared Data Contract (ROLE-GUIDES.md)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

FileType = Literal["pdf", "png", "jpg", "jpeg"]
ExtractionMethod = Literal["pymupdf", "tesseract", "hybrid"]
TransactionType = Literal["debit", "credit"]
ReconciliationStatus = Literal[
    "matched",
    "amount_mismatch",
    "missing_transaction",
    "duplicate_record",
    "unmatched_invoice",
]


class PaymentInformation(BaseModel):
    method: str | None = None
    status: str | None = None
    reference: str | None = None


class ConfidenceScores(BaseModel):
    invoice_number: float = Field(default=0.0, ge=0.0, le=1.0)
    invoice_date: float = Field(default=0.0, ge=0.0, le=1.0)
    supplier_name: float = Field(default=0.0, ge=0.0, le=1.0)
    total_amount: float = Field(default=0.0, ge=0.0, le=1.0)
    tax_amount: float = Field(default=0.0, ge=0.0, le=1.0)
    payment_information: float = Field(default=0.0, ge=0.0, le=1.0)
    overall: float = Field(default=0.0, ge=0.0, le=1.0)


class InvoiceBase(BaseModel):
    source_filename: str
    file_type: FileType
    extraction_method: ExtractionMethod
    invoice_number: str | None = None
    invoice_date: str | None = None
    supplier_name: str | None = None
    currency: str | None = "PKR"
    total_amount: float | None = None
    tax_amount: float | None = None
    payment_information: PaymentInformation = Field(default_factory=PaymentInformation)
    confidence: ConfidenceScores = Field(default_factory=ConfidenceScores)
    needs_review: bool = True
    warnings: list[str] = Field(default_factory=list)


class InvoiceRecord(InvoiceBase):
    id: int
    category: str | None = None
    created_at: str


class InvoiceUpdate(BaseModel):
    invoice_number: str | None = None
    invoice_date: str | None = None
    supplier_name: str | None = None
    currency: str | None = None
    total_amount: float | None = None
    tax_amount: float | None = None
    payment_information: PaymentInformation | None = None
    category: str | None = None
    needs_review: bool | None = None


class TransactionRecord(BaseModel):
    id: int
    transaction_id: str
    transaction_date: str
    description: str
    amount: float
    type: TransactionType
    category: str
    created_at: str


class ReconciliationResult(BaseModel):
    id: int
    invoice_id: int | None = None
    invoice_number: str | None = None
    source_filename: str | None = None
    transaction_id: str | None = None
    status: ReconciliationStatus
    message: str
    needs_manual_review: bool
    amount_difference: float | None = None
    created_at: str


class DashboardSummary(BaseModel):
    total_income: float
    total_expenses: float
    net_balance: float
    invoice_count: int
    transaction_count: int
    needs_review_invoices: int
    discrepancy_count: int
    status_counts: dict[str, int]
    category_breakdown: dict[str, float]
