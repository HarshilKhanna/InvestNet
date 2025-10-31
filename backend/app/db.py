from __future__ import annotations

from typing import Optional
from neo4j import GraphDatabase, Driver

from .config import settings


_driver: Optional[Driver] = None


def get_driver() -> Driver:
	global _driver
	if _driver is None:
		_driver = GraphDatabase.driver(
			settings.neo4j_uri,
			auth=(settings.neo4j_user, settings.neo4j_password),
		)
	return _driver


def close_driver() -> None:
	global _driver
	if _driver is not None:
		_driver.close()
		_driver = None


def test_connection() -> bool:
	driver = get_driver()
	with driver.session() as session:
		result = session.run("RETURN 1 AS one")
		return result.single()["one"] == 1
