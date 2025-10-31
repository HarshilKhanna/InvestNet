from neo4j import GraphDatabase
import random
from datetime import datetime, timedelta

from app.config import settings


def run_query(session, query: str, params: dict | None = None):
	return session.run(query, params or {})


def create_constraints(session):
	run_query(session, "CREATE CONSTRAINT customer_id IF NOT EXISTS FOR (c:Customer) REQUIRE c.customerId IS UNIQUE")
	run_query(session, "CREATE CONSTRAINT account_id IF NOT EXISTS FOR (a:Account) REQUIRE a.accountId IS UNIQUE")
	run_query(session, "CREATE CONSTRAINT transaction_id IF NOT EXISTS FOR (t:Transaction) REQUIRE t.transactionId IS UNIQUE")
	run_query(session, "CREATE CONSTRAINT institution_id IF NOT EXISTS FOR (i:Institution) REQUIRE i.institutionId IS UNIQUE")


def seed_data(session, num_customers=10, accounts_per_customer=(1, 3), transactions_per_account=(5, 15)):
	# Customers
	for i in range(num_customers):
		cid = f"C{i:04d}"
		risk = round(random.random(), 2)
		run_query(
			session,
			"MERGE (c:Customer {customerId: $cid}) SET c.name=$name, c.email=$email, c.riskScore=$risk, c.kycStatus=$kyc",
			{"cid": cid, "name": f"Customer {i}", "email": f"c{i}@example.com", "risk": risk, "kyc": "VERIFIED"},
		)
		# Accounts
		n_accounts = random.randint(*accounts_per_customer)
		for j in range(n_accounts):
			aid = f"A{i:04d}{j:02d}"
			balance = round(random.uniform(100, 10000), 2)
			run_query(
				session,
				"MERGE (a:Account {accountId: $aid}) SET a.type=$type, a.balance=$bal, a.currency='USD', a.status='ACTIVE'",
				{"aid": aid, "type": random.choice(["checking", "savings"]), "bal": balance},
			)
			run_query(session, "MATCH (c:Customer {customerId:$cid}),(a:Account {accountId:$aid}) MERGE (c)-[:OWNS]->(a)", {"cid": cid, "aid": aid})
			# Transactions
			n_tx = random.randint(*transactions_per_account)
			for k in range(n_tx):
				# self-transfer or random other account
				to_index = random.randint(0, n_accounts - 1)
				to_aid = f"A{i:04d}{to_index:02d}"
				tid = f"T{i:04d}{j:02d}{k:03d}"
				amount = round(random.uniform(5, 2000), 2)
				date = (datetime.utcnow() - timedelta(days=random.randint(0, 60))).date().isoformat()
				run_query(
					session,
					"MERGE (t:Transaction {transactionId:$tid}) SET t.amount=$amount, t.date=date($date), t.type=$type, t.status='POSTED'",
					{"tid": tid, "amount": amount, "date": date, "type": random.choice(["debit", "credit"])},
				)
				run_query(
					session,
					"MATCH (a1:Account {accountId:$from}),(a2:Account {accountId:$to}),(t:Transaction {transactionId:$tid}) MERGE (a1)-[:MAKES]->(t)-[:TO]->(a2)",
					{"from": aid, "to": to_aid, "tid": tid},
				)


def print_stats(session):
	for label in ["Customer", "Account", "Transaction", "Institution"]:
		result = run_query(session, f"MATCH (n:{label}) RETURN count(n) AS c")
		print(f"{label}: {result.single()['c']}")


def main():
	driver = GraphDatabase.driver(settings.neo4j_uri, auth=(settings.neo4j_user, settings.neo4j_password))
	with driver.session() as session:
		create_constraints(session)
		seed_data(session)
		print("Database seeded. Stats:")
		print_stats(session)
	driver.close()


if __name__ == "__main__":
	main()
