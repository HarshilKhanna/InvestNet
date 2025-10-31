from fastapi import FastAPI

from .db import test_connection, close_driver
from .routers import customers, accounts, transactions, institutions, query as nlq, analysis

app = FastAPI(title="InvestNet API", version="0.1.0")

app.include_router(customers.router)
app.include_router(accounts.router)
app.include_router(transactions.router)
app.include_router(institutions.router)
app.include_router(nlq.router)
app.include_router(analysis.router)


@app.get("/")
async def root():
	return {"message": "InvestNet API is running"}


@app.get("/health")
async def health():
	ok = False
	try:
		ok = test_connection()
	except Exception:
		ok = False
	return {"status": "ok" if ok else "degraded"}


@app.on_event("shutdown")
async def shutdown_event():
	close_driver()
