from pydantic import BaseModel, Field
from typing import Optional, Literal


class CustomerCreate(BaseModel):
	customerId: str
	name: str
	email: str
	riskScore: Optional[float] = Field(default=None)
	kycStatus: Optional[str] = Field(default="PENDING")


class CustomerOut(BaseModel):
	customerId: str
	name: str
	email: str
	riskScore: Optional[float]
	kycStatus: Optional[str]


class AccountCreate(BaseModel):
	accountId: str
	type: Literal["checking", "savings", "investment", "credit"]
	balance: float
	currency: str = "USD"
	status: str = "ACTIVE"
	customerId: Optional[str] = None


class AccountOut(BaseModel):
	accountId: str
	type: str
	balance: float
	currency: str
	status: str


class TransactionCreate(BaseModel):
	transactionId: str
	amount: float
	date: str  # ISO date
	type: Literal["debit", "credit"]
	status: str = "POSTED"
	fromAccountId: str
	toAccountId: str


class TransactionOut(BaseModel):
	transactionId: str
	amount: float
	date: str
	type: str
	status: str


class InstitutionCreate(BaseModel):
	institutionId: str
	name: str
	country: Optional[str] = None
	swiftCode: Optional[str] = None


class InstitutionOut(BaseModel):
	institutionId: str
	name: str
	country: Optional[str]
	swiftCode: Optional[str]
