from typing import Literal
from pydantic import BaseModel, Field, field_validator


class ExpenseItem(BaseModel):
    category: Literal["fuel", "parking", "spare_parts", "meals", "other"] = Field(
        description="Expense category"
    )
    amount: float | None = Field(
        default=None,
        description="Numeric amount spent. MUST be None if missing, blurry, or ambiguous. Never guess."
    )
    currency: str = Field(
        default="EGP",
        description="Currency code (default EGP)"
    )
    description: str = Field(
        description="Short description of what was purchased (e.g., 'Benzine 92', 'Screwdriver set')"
    )
    vendor: str | None = Field(
        default=None,
        description="Store or station name if visible/mentioned"
    )
    expense_date: str | None = Field(
        default=None,
        description="Date from receipt in YYYY-MM-DD format if visible/mentioned"
    )

    @field_validator("amount")
    @classmethod
    def check_positive_amount(cls, value: float | None) -> float | None:
        if value is not None and value <= 0:
            raise ValueError("Amount must be greater than zero.")
        return value

    @field_validator("description")
    @classmethod
    def check_not_empty(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Description cannot be empty.")
        return value.strip()


class ExpenseExtractionResult(BaseModel):
    expenses: list[ExpenseItem] = Field(
        default_factory=list,
        description="All clearly identified expenses from the message and/or receipt image."
    )
    needs_clarification: bool = Field(
        description="True if ANY amount is missing, unreadable, or ambiguous, or if no expense was found."
    )
    assistant_reply: str = Field(
        description=(
            "Short, clear message to the technician (reply in Arabic if they wrote Arabic, otherwise English). "
            "If needs_clarification is True, ask clearly for the missing/unclear amount(s) and do NOT pretend it was saved."
        )
    )