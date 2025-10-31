from fastapi import APIRouter, HTTPException

from ..db import get_driver
from ..schemas import InstitutionCreate, InstitutionOut

router = APIRouter(prefix="/institutions", tags=["institutions"])


@router.post("", response_model=InstitutionOut)
async def create_institution(payload: InstitutionCreate):
	driver = get_driver()
	with driver.session() as session:
		result = session.run(
			"""
			MERGE (i:Institution {institutionId:$institutionId})
			SET i.name=$name, i.country=$country, i.swiftCode=$swiftCode
			RETURN i.institutionId AS institutionId, i.name AS name, i.country AS country, i.swiftCode AS swiftCode
			""",
			payload.model_dump(),
		)
		record = result.single()
		return InstitutionOut(**record.data())


@router.get("/{institutionId}", response_model=InstitutionOut)
async def get_institution(institutionId: str):
	driver = get_driver()
	with driver.session() as session:
		result = session.run(
			"MATCH (i:Institution {institutionId:$institutionId}) RETURN i.institutionId AS institutionId, i.name AS name, i.country AS country, i.swiftCode AS swiftCode",
			{"institutionId": institutionId},
		)
		record = result.single()
		if not record:
			raise HTTPException(status_code=404, detail="Institution not found")
		return InstitutionOut(**record.data())
