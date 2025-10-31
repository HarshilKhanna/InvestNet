from fastapi import APIRouter, HTTPException

from ..db import get_driver
from ..schemas import CustomerCreate, CustomerOut

router = APIRouter(prefix="/customers", tags=["customers"])


@router.post("", response_model=CustomerOut)
async def create_customer(payload: CustomerCreate):
	driver = get_driver()
	with driver.session() as session:
		result = session.run(
			"""
			MERGE (c:Customer {customerId:$customerId})
			SET c.name=$name, c.email=$email, c.riskScore=$riskScore, c.kycStatus=$kycStatus
			RETURN c.customerId AS customerId, c.name AS name, c.email AS email, c.riskScore AS riskScore, c.kycStatus AS kycStatus
			""",
			payload.model_dump(),
		)
		record = result.single()
		return CustomerOut(**record.data())


@router.get("/{customerId}", response_model=CustomerOut)
async def get_customer(customerId: str):
	driver = get_driver()
	with driver.session() as session:
		result = session.run(
			"MATCH (c:Customer {customerId:$customerId}) RETURN c.customerId AS customerId, c.name AS name, c.email AS email, c.riskScore AS riskScore, c.kycStatus AS kycStatus",
			{"customerId": customerId},
		)
		record = result.single()
		if not record:
			raise HTTPException(status_code=404, detail="Customer not found")
		return CustomerOut(**record.data())
