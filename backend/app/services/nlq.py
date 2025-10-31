from __future__ import annotations

from typing import Optional, List, Dict, Any
from langchain_openai import AzureOpenAIEmbeddings, AzureChatOpenAI
from neo4j.exceptions import AuthError
import re
import json

from ..config import settings
from ..db import get_driver


class NLQService:
	def __init__(self):
		self.enabled = bool(settings.azure_openai_api_key and settings.azure_openai_endpoint)
		self.llm: Optional[AzureChatOpenAI] = None
		self.embedder: Optional[AzureOpenAIEmbeddings] = None
		if self.enabled:
			self.llm = AzureChatOpenAI(
				azure_deployment=settings.llm_deployment_name or "gpt-4o-mini",
				openai_api_version=settings.azure_openai_api_version or "2024-02-15-preview",
				azure_endpoint=settings.azure_openai_endpoint,
				api_key=settings.azure_openai_api_key,
			)
			self.embedder = AzureOpenAIEmbeddings(
				azure_endpoint=settings.embedding_endpoint or settings.azure_openai_endpoint,
				model=settings.embedding_model or "text-embedding-3-small",
				api_key=settings.azure_openai_api_key,
				api_version=settings.embedding_api_version or settings.azure_openai_api_version or "2024-02-15-preview",
			)

	def _extract_customer_id(self, question: str) -> Optional[str]:
		m = re.search(r"\bC\d{4}\b", question.upper())
		return m.group(0) if m else None

	def _detect_intent(self, question: str) -> str:
		q = question.lower()
		# Specific intents first
		if "analyze" in q or "analysis" in q or "overall" in q or "comprehensive" in q:
			return "analysis"
		if "circular" in q:
			return "circular"
		if ("rapid" in q or "velocity" in q) and ("withdrawal" in q or "withdrawals" in q or "large" in q):
			return "rapid_withdrawals"
		if "portfolio" in q and ("summary" in q or "last" in q or "30" in q or "month" in q):
			return "portfolio"
		if ("accounts" in q and ("balances" in q or "bank" in q)) or "list my accounts" in q:
			return "accounts"
		if ("names" in q or "customers" in q) and ("all" in q or "list" in q or "show" in q):
			return "customers"
		# Generic transactions last
		if "transaction" in q or "transactions" in q or "spend" in q or "expense" in q:
			return "transactions"
		return "fallback"

	def _run_cypher(self, cypher: str, params: Dict[str, Any]) -> List[Dict[str, Any]]:
		driver = get_driver()
		with driver.session() as session:
			records = session.run(cypher, params)
			return [r.data() for r in records]

	def _ensure_limit(self, cypher: str, default_limit: int = 50) -> str:
		if " limit " in cypher.lower():
			return cypher
		return f"{cypher.strip()}\nLIMIT {default_limit}"

	def _llm_to_cypher(self, question: str, customer_id: Optional[str]) -> Optional[Dict[str, Any]]:
		if not self.llm:
			return None
		schema = (
			"Nodes: Customer(customerId, name, email, riskScore, kycStatus), "
			"Account(accountId, type, balance, currency, status), "
			"Transaction(transactionId, amount, date, type, status, description), "
			"Institution(institutionId, name, country, swiftCode)\n"
			"Rels: (Customer)-[:OWNS]->(Account), (Account)-[:MAKES]->(Transaction), (Transaction)-[:TO]->(Account), (Account)-[:HELD_AT]->(Institution), (Customer)-[:LINKED_TO]->(Customer)\n"
			"IMPORTANT: Always use OPTIONAL MATCH for TO relationships as some transactions (DEPOSIT/WITHDRAWAL) may not have TO. Use toString() for dates."
		)
		instructions = (
			"You translate user questions to Cypher for Neo4j. Return ONLY valid JSON with no markdown or extra text.\n"
			"Format: {\"summary\": \"description\", \"cypher\": \"Cypher query\", \"params\": {}}\n"
			"Always include all transaction fields: transactionId AS id, toString(date) AS date, type, amount, fromAccount, toAccount"
		)
		few_shots = [
			{
				"q": "show my transactions",
				"cypher": "MATCH (c:Customer {customerId:$customerId})-[:OWNS]->(a:Account)-[:MAKES]->(t:Transaction) OPTIONAL MATCH (t)-[:TO]->(b:Account) RETURN t.transactionId AS id, toString(t.date) AS date, t.type AS type, t.amount AS amount, a.accountId AS fromAccount, b.accountId AS toAccount ORDER BY t.date DESC LIMIT 20",
				"params": {"customerId": "C0001"},
			},
			{
				"q": "find circular transactions",
				"cypher": "MATCH (a1:Account)-[:MAKES]->(t1:Transaction)-[:TO]->(a2:Account)-[:MAKES]->(t2:Transaction)-[:TO]->(a1) WHERE a1.accountId < a2.accountId RETURN a1.accountId AS fromAccount, a2.accountId AS toAccount, t1.transactionId AS id, toString(t1.date) AS date, t1.type AS type, t1.amount AS amount, t2.transactionId AS tx2, toString(t2.date) AS date2, t2.amount AS amount2 LIMIT 20",
				"params": {},
			},
			{
				"q": "detect rapid large withdrawals in last 7 days",
				"cypher": "MATCH (a:Account)-[:MAKES]->(t:Transaction) WHERE t.type = 'WITHDRAWAL' AND t.date >= date() - duration('P7D') AND t.amount > 5000 WITH a, collect(t) AS txs WHERE size(txs) >= 2 UNWIND range(0, size(txs)-2) AS i WITH a, txs[i] AS t1, txs[i+1] AS t2 WHERE duration.between(t1.date, t2.date).days <= 1 RETURN a.accountId AS fromAccount, toString(t1.date) AS date, t1.type AS type, t1.amount AS amount, toString(t2.date) AS date2, t2.amount AS amount2 ORDER BY t1.amount DESC LIMIT 50",
				"params": {},
			},
		]
		cid = customer_id or self._extract_customer_id(question)
		prompt = (
			f"{schema}\n\n{instructions}\n\nExamples:\n{json.dumps(few_shots, indent=2)}\n\n"
			f"Question: {question}\n"
			+ (f"Note: CustomerId is {cid}\n" if cid else "")
			+ "\nReturn JSON only, no other text:"
		)
		resp = self.llm.invoke(prompt)
		text = resp.content if hasattr(resp, "content") else str(resp)
		# Try to extract JSON if wrapped in markdown
		text = re.sub(r"^```json\s*", "", text)
		text = re.sub(r"^```\s*", "", text)
		text = re.sub(r"```\s*$", "", text)
		text = text.strip()
		try:
			obj = json.loads(text)
			if not isinstance(obj, dict) or "cypher" not in obj:
				return None
			cypher = obj["cypher"].strip()
			if not cypher or not cypher.upper().startswith("MATCH"):
				return None
			return {"summary": obj.get("summary", ""), "cypher": self._ensure_limit(cypher), "params": obj.get("params", {}) | ({"customerId": cid} if cid and "$customerId" in cypher else {})}
		except Exception as e:
			print(f"LLM Cypher parse error: {e}, raw: {text[:200]}")
			return None

	def _diagnostics(self, customer_id: Optional[str]) -> Dict[str, Any]:
		"""Run a set of core diagnostics and return structured JSON."""
		try:
			ctx: Dict[str, Any] = {}
			# Portfolio
			if customer_id:
				portfolio = self._run_cypher(
					"""
					MATCH (c:Customer {customerId:$customerId})-[:OWNS]->(a:Account)
					OPTIONAL MATCH (a)-[:MAKES]->(t:Transaction)
					WHERE t.date >= date() - duration('P30D')
					RETURN count(DISTINCT a) AS totalAccounts,
					       sum(a.balance) AS totalBalance,
					       count(t) AS txCount,
					       sum(CASE WHEN t.type='DEPOSIT' THEN t.amount ELSE 0 END) AS deposits,
					       sum(CASE WHEN t.type='WITHDRAWAL' THEN t.amount ELSE 0 END) AS withdrawals
					""",
					{"customerId": customer_id},
				)
				ctx["portfolio"] = portfolio[0] if portfolio else {}
			# Liquidity snapshot (top accounts)
			liquidity = self._run_cypher(
				"""
				MATCH (a:Account)
				RETURN a.accountId AS accountId, a.type AS type, a.balance AS balance
				ORDER BY a.balance DESC
				LIMIT 10
				""",
				{},
			)
			ctx["liquidityTopAccounts"] = liquidity
			# Fraud signals
			circular = self._run_cypher(
				"""
				MATCH (a1:Account)-[:MAKES]->(t1:Transaction)-[:TO]->(a2:Account)
				      -[:MAKES]->(t2:Transaction)-[:TO]->(a1)
				RETURN count(*) AS circularPatterns
				""",
				{},
			)
			rapid = self._run_cypher(
				"""
				MATCH (a:Account)-[:MAKES]->(t:Transaction)
				WHERE t.type='WITHDRAWAL' AND t.date >= date() - duration('P7D') AND t.amount > 5000
				RETURN count(t) AS recentLargeWithdrawals
				""",
				{},
			)
			ctx["fraudSignals"] = {
				"circularPatterns": circular[0]["circularPatterns"] if circular else 0,
				"recentLargeWithdrawals": rapid[0]["recentLargeWithdrawals"] if rapid else 0,
			}
			# Counterparties (top destinations by count)
			counter = self._run_cypher(
				"""
				MATCH (a1:Account)-[:MAKES]->(t:Transaction)-[:TO]->(a2:Account)
				RETURN a1.accountId AS fromAccount, a2.accountId AS toAccount, count(t) AS txCount, sum(t.amount) AS totalAmount
				ORDER BY totalAmount DESC
				LIMIT 10
				""",
				{},
			)
			ctx["counterparties"] = counter
			return ctx
		except Exception as e:
			return {"error": str(e)}

	def _synthesize_analysis(self, ctx: Dict[str, Any], customer_id: Optional[str]) -> Dict[str, Any]:
		if not self.enabled or not self.llm:
			return {"type": "text", "text": "Analysis unavailable: LLM not configured."}
		prompt = (
			"You are a financial risk and fraud analyst. Given the JSON diagnostics, write a concise executive summary,"
			" highlight key insights, and list clear, actionable recommendations. Avoid restating raw numbers; interpret them.\n"
			f"CustomerId: {customer_id or 'GLOBAL'}\n"
			"JSON Context follows:\n"
			f"{json.dumps(ctx, default=str)}\n\n"
			"Respond as JSON with keys: summary (string), sections (object with portfolio, risk, fraud, liquidity, counterparties),"
			" recommendations (array of strings), riskLevel (low|medium|high)."
		)
		resp = self.llm.invoke(prompt)
		text = resp.content if hasattr(resp, "content") else str(resp)
		# Attempt to parse JSON; if fail, return text
		try:
			obj = json.loads(text)
			return {"type": "analysis", **obj}
		except Exception:
			return {"type": "text", "text": text}

	def _query_transactions(self, customer_id: Optional[str], limit: int = 20) -> Dict[str, Any]:
		try:
			driver = get_driver()
			with driver.session() as session:
				if customer_id:
					query = (
						"""
						MATCH (c:Customer {customerId:$customerId})-[:OWNS]->(a:Account)-[:MAKES]->(t:Transaction)
						OPTIONAL MATCH (t)-[:TO]->(b:Account)
						RETURN t.transactionId AS id,
						       toString(t.date) AS date,
						       t.type AS type,
						       t.amount AS amount,
						       a.accountId AS fromAccount,
						       b.accountId AS toAccount
						ORDER BY t.date DESC
						LIMIT $limit
						"""
					)
					params = {"customerId": customer_id, "limit": limit}
				else:
					query = (
						"""
						MATCH (a:Account)-[:MAKES]->(t:Transaction)
						OPTIONAL MATCH (t)-[:TO]->(b:Account)
						RETURN t.transactionId AS id,
						       toString(t.date) AS date,
						       t.type AS type,
						       t.amount AS amount,
						       a.accountId AS fromAccount,
						       b.accountId AS toAccount
						ORDER BY t.date DESC
						LIMIT $limit
						"""
					)
					params = {"limit": limit}
				records = session.run(query, params)
				rows: List[Dict[str, Any]] = [r.data() for r in records]
			return {
				"type": "table",
				"summary": ("Recent transactions" if not customer_id else f"Recent transactions for {customer_id}"),
				"data": rows,
			}
		except AuthError:
			return {"type": "text", "text": "Neo4j authentication failed. Please check NEO4J_USER and NEO4J_PASSWORD in backend/.env"}
		except Exception as e:
			return {"type": "text", "text": f"Database error: {str(e)}. Ensure Neo4j is running and credentials are correct."}

	def _query_portfolio(self, customer_id: Optional[str]) -> Dict[str, Any]:
		if not customer_id:
			return {"type": "text", "text": "Please provide a customerId for portfolio summary."}
		try:
			driver = get_driver()
			with driver.session() as session:
				query = (
					"""
					MATCH (c:Customer {customerId:$customerId})-[:OWNS]->(a:Account)
					OPTIONAL MATCH (a)-[:MAKES]->(t:Transaction)
					WHERE t.date >= date() - duration('P30D')
					RETURN c.customerId AS customerId,
					       count(DISTINCT a) AS totalAccounts,
					       sum(a.balance) AS totalBalance,
					       count(t) AS txCount,
					       sum(CASE WHEN t.type = 'DEPOSIT' THEN t.amount ELSE 0 END) AS totalDeposits,
					       sum(CASE WHEN t.type = 'WITHDRAWAL' THEN t.amount ELSE 0 END) AS totalWithdrawals
					"""
				)
				rec = session.run(query, {"customerId": customer_id}).single()
				if not rec:
					return {"type": "text", "text": "No data found for this customer."}
				row = rec.data()
				return {
					"type": "table",
					"summary": f"Portfolio summary for {customer_id} (last 30 days)",
					"data": [
						{
							"customerId": row.get("customerId"),
							"totalAccounts": row.get("totalAccounts", 0),
							"totalBalance": float(row.get("totalBalance") or 0),
							"transactions": row.get("txCount", 0),
							"deposits": float(row.get("totalDeposits") or 0),
							"withdrawals": float(row.get("totalWithdrawals") or 0),
						},
					],
				}
		except Exception as e:
			return {"type": "text", "text": f"Database error: {str(e)}"}

	def _query_accounts(self, customer_id: Optional[str]) -> Dict[str, Any]:
		if not customer_id:
			return {"type": "text", "text": "Please provide a customerId to list accounts."}
		try:
			driver = get_driver()
			with driver.session() as session:
				records = session.run(
					"""
					MATCH (c:Customer {customerId:$customerId})-[:OWNS]->(a:Account)-[:HELD_AT]->(i:Institution)
					RETURN a.accountId AS accountId, a.type AS type, a.balance AS balance, i.name AS bank
					ORDER BY a.accountId
					""",
					{"customerId": customer_id},
				)
				rows = [r.data() for r in records]
				return {"type": "table", "summary": f"Accounts for {customer_id}", "data": rows}
		except Exception as e:
			return {"type": "text", "text": f"Database error: {str(e)}"}

	def _query_circular(self) -> Dict[str, Any]:
		try:
			driver = get_driver()
			with driver.session() as session:
				records = session.run(
					"""
					MATCH (a1:Account)-[:MAKES]->(t1:Transaction)-[:TO]->(a2:Account)
					      -[:MAKES]->(t2:Transaction)-[:TO]->(a1)
					WHERE a1.accountId < a2.accountId
					RETURN t1.transactionId AS id,
					       toString(t1.date) AS date,
					       t1.type AS type,
					       t1.amount AS amount,
					       a1.accountId AS fromAccount,
					       a2.accountId AS toAccount,
					       t2.transactionId AS returnTx,
					       toString(t2.date) AS returnDate,
					       t2.amount AS returnAmount
					ORDER BY t1.date DESC
					LIMIT 20
					"""
				)
				rows = [r.data() for r in records]
				return {"type": "table", "summary": "Circular transactions", "data": rows}
		except Exception as e:
			return {"type": "text", "text": f"Database error: {str(e)}"}

	def _query_customers(self, limit: int = 100) -> Dict[str, Any]:
		try:
			driver = get_driver()
			with driver.session() as session:
				records = session.run(
					"""
					MATCH (c:Customer)
					RETURN c.customerId AS customerId,
					       c.name AS name,
					       c.email AS email,
					       c.riskScore AS riskScore,
					       c.kycStatus AS kycStatus
					ORDER BY c.customerId
					LIMIT $limit
					""",
					{"limit": limit},
				)
				rows = [r.data() for r in records]
				return {"type": "table", "summary": f"All customers (showing {len(rows)})", "data": rows}
		except Exception as e:
			return {"type": "text", "text": f"Database error: {str(e)}"}

	def _query_rapid_withdrawals(self) -> Dict[str, Any]:
		try:
			driver = get_driver()
			with driver.session() as session:
				# First, try to find bursts (2+ withdrawals within 1 day window)
				records = session.run(
					"""
					MATCH (a:Account)-[:MAKES]->(t:Transaction)
					WHERE t.type = 'WITHDRAWAL' AND t.date >= date() - duration('P7D')
					WITH a, collect(t) AS txs
					WHERE size(txs) >= 2
					UNWIND range(0, size(txs)-2) AS i
					WITH a, txs[i] AS t1, txs[i+1] AS t2
					WHERE duration.between(t1.date, t2.date).days <= 1 AND (t1.amount > 5000 OR t2.amount > 5000)
					RETURN t1.transactionId AS id,
					       toString(t1.date) AS date,
					       t1.type AS type,
					       t1.amount AS amount,
					       a.accountId AS fromAccount,
					       NULL AS toAccount,
					       toString(t2.date) AS nextDate,
					       t2.amount AS nextAmount
					ORDER BY t1.amount DESC
					LIMIT 50
					"""
				)
				rows = [r.data() for r in records]
				if rows:
					return {"type": "table", "summary": "Rapid large withdrawals (7 days)", "data": rows}
				# Fallback: list single large withdrawals in last 7 days
				records2 = session.run(
					"""
					MATCH (a:Account)-[:MAKES]->(t:Transaction)
					WHERE t.type = 'WITHDRAWAL' AND t.date >= date() - duration('P7D') AND t.amount > 5000
					RETURN t.transactionId AS id,
					       toString(t.date) AS date,
					       t.type AS type,
					       t.amount AS amount,
					       a.accountId AS fromAccount,
					       NULL AS toAccount
					ORDER BY t.amount DESC
					LIMIT 50
					"""
				)
				rows2 = [r.data() for r in records2]
				return {"type": "table", "summary": "Large withdrawals (last 7 days)", "data": rows2}
		except Exception as e:
			return {"type": "text", "text": f"Database error: {str(e)}"}

	def answer(self, question: str, customer_id: Optional[str] = None) -> dict:
		cid = customer_id or self._extract_customer_id(question)
		
		# 1) Try rule-based intents FIRST (they're reliable)
		intent = self._detect_intent(question)
		if intent == "analysis":
			ctx = self._diagnostics(cid)
			return self._synthesize_analysis(ctx, cid)
		if intent == "transactions":
			return self._query_transactions(cid)
		if intent == "portfolio":
			return self._query_portfolio(cid)
		if intent == "accounts":
			return self._query_accounts(cid)
		if intent == "circular":
			return self._query_circular()
		if intent == "rapid_withdrawals":
			return self._query_rapid_withdrawals()
		if intent == "customers":
			return self._query_customers()

		# 2) For unknown queries, try LLM-driven NL2Cypher
		if self.enabled:
			llm_plan = self._llm_to_cypher(question, cid)
			if llm_plan and "cypher" in llm_plan:
				try:
					rows = self._run_cypher(self._ensure_limit(llm_plan["cypher"]), llm_plan.get("params", {}))
					# If results have data, return them
					if rows and len(rows) > 0 and any(rows[0].values()):
						return {"type": "table", "summary": llm_plan.get("summary", "Results"), "data": rows}
				except AuthError:
					return {"type": "text", "text": "Neo4j authentication failed. Please check NEO4J credentials."}
				except Exception as e:
					print(f"LLM Cypher execution error: {e}")

		# 3) Final fallback to conversational LLM response
		if not self.enabled or not self.llm:
			return {"type": "text", "text": "I can fetch transactions, but NLQ is not fully configured."}
		
		context = (
			"You are InvestNet, an intelligent financial assistant that helps users query their financial data.\n"
			"Available capabilities:\n"
			"- View transactions (specify customerId like C0001)\n"
			"- Portfolio summaries (last 30 days)\n"
			"- Account listings with balances and bank names\n"
			"- Fraud detection (circular transactions, rapid withdrawals)\n"
			"- Risk analysis and transaction patterns\n\n"
			"Be conversational, helpful, and ask clarifying questions when needed.\n"
			"If the user's question can be answered with data, suggest trying a specific query.\n"
			"Keep responses concise but friendly.\n\n"
		)
		
		prompt = (
			f"{context}User question: {question}\n"
			+ (f"Context: CustomerId {cid} was mentioned or can be inferred.\n" if cid else "")
			+ "\nRespond naturally and helpfully:"
		)
		
		resp = self.llm.invoke(prompt)
		text = resp.content if hasattr(resp, "content") else str(resp)
		return {"type": "text", "text": text}


nlq_service = NLQService()
