from fastapi import APIRouter, HTTPException

from ..db import get_driver
from ..schemas import TransactionCreate, TransactionOut

router = APIRouter(prefix="/transactions", tags=["transactions"])


@router.post("", response_model=TransactionOut)
async def create_transaction(payload: TransactionCreate):
	driver = get_driver()
	with driver.session() as session:
		# Ensure accounts exist, create transaction and relationships
		result = session.run(
			"""
			MERGE (t:Transaction {transactionId:$transactionId})
			SET t.amount=$amount, t.date=date($date), t.type=$type, t.status=$status
			WITH t
			MATCH (a1:Account {accountId:$fromA}), (a2:Account {accountId:$toA})
			MERGE (a1)-[:MAKES]->(t)-[:TO]->(a2)
			RETURN t.transactionId AS transactionId, t.amount AS amount, toString(t.date) AS date, t.type AS type, t.status AS status
			""",
			{
				"transactionId": payload.transactionId,
				"amount": payload.amount,
				"date": payload.date,
				"type": payload.type,
				"status": payload.status,
				"fromA": payload.fromAccountId,
				"toA": payload.toAccountId,
			},
		)
		record = result.single()
		if not record:
			raise HTTPException(status_code=400, detail="Failed to create transaction (check accounts)")
		return TransactionOut(**record.data())
