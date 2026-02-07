#!/usr/bin/env python3
"""
Quick Cache Clear - No confirmations, just clears everything
Use: python quick_clear_cache.py
"""

from sqlalchemy import create_engine, text
from neo4j import GraphDatabase

POSTGRES_URL = "postgresql+psycopg2://postgres:postgres@localhost:5432/insights_db"
MEMGRAPH_URI = "bolt://localhost:7687"

print("🧹 Clearing all caches...")

# Clear PostgreSQL
try:
    engine = create_engine(POSTGRES_URL)
    with engine.connect() as conn:
        result = conn.execute(text("SELECT COUNT(*) FROM code_cache"))
        count = result.scalar()
        conn.execute(text("DELETE FROM code_cache"))
        conn.commit()
        print(f"✅ Deleted {count} PostgreSQL cache entries")
    engine.dispose()
except Exception as e:
    print(f"❌ PostgreSQL error: {e}")

# Clear Memgraph
try:
    driver = GraphDatabase.driver(MEMGRAPH_URI, auth=("memgraph", "memgraph"), encrypted=False)
    with driver.session() as session:
        result = session.run("MATCH (n) RETURN count(n) AS count")
        count = result.single()["count"]
        session.run("MATCH (n) DETACH DELETE n")
        print(f"✅ Deleted {count} Memgraph nodes")
    driver.close()
except Exception as e:
    print(f"❌ Memgraph error: {e}")

print("\n✨ Cache cleared! You can now analyze repositories fresh.")
