from fastapi import APIRouter
from pydantic import BaseModel

from ..services.nlq import nlq_service

router = APIRouter(prefix="/analysis", tags=["analysis"])


class AnalysisRequest(BaseModel):
	customerId: str | None = None


@router.post("")
async def analysis(req: AnalysisRequest):
	# Reuse NLQ analysis intent to keep logic centralized
	question = "comprehensive analysis" + (f" for {req.customerId}" if req.customerId else "")
	return nlq_service.answer(question, req.customerId)
