from fastapi import APIRouter
from pydantic import BaseModel

from ..services.nlq import nlq_service

router = APIRouter(prefix="/query", tags=["nlq"])


class NLQRequest(BaseModel):
	query: str
	customerId: str | None = None


@router.post("")
async def query(req: NLQRequest):
	return nlq_service.answer(req.query, req.customerId)
