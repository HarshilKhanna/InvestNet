from fastapi import APIRouter, HTTPException

from ..db import get_driver
from ..schemas import AccountCreate, AccountOut

router = APIRouter(prefix="/accounts", tags=["accounts"])


@router.post("", response_model=AccountOut)
async def create_account(payload: AccountCreate):
	driver = get_driver()
	with driver.session() as session:
		result = session.run(
			"""
			MERGE (a:Account {accountId:$accountId})
			SET a.type=$type, a.balance=$balance, a.currency=$currency, a.status=$status
			RETURN a.accountId AS accountId, a.type AS type, a.balance AS balance, a.currency AS currency, a.status AS status
			""",
			payload.model_dump(),
		)
		record = result.single()
		if payload.customerId:
			session.run(
				"MATCH (c:Customer {customerId:$cid}),(a:Account {accountId:$aid}) MERGE (c)-[:OWNS]->(a)",
				{"cid": payload.customerId, "aid": payload.accountId},
			)
		return AccountOut(**record.data())


@router.get("/{accountId}", response_model=AccountOut)
async def get_account(accountId: str):
	driver = get_driver()
	with driver.session() as session:
		result = session.run(
			"MATCH (a:Account {accountId:$accountId}) RETURN a.accountId AS accountId, a.type AS type, a.balance AS balance, a.currency AS currency, a.status AS status",
			{"accountId": accountId},
		)
		record = result.single()
		if not record:
			raise HTTPException(status_code=404, detail="Account not found")
		return AccountOut(**record.data())
