#!/usr/bin/env python3
"""
Clear cache for Text Insights Pipeline
Clears both raw_db and insights_db
"""

from sqlalchemy import create_engine, text

print("🧹 Clearing text insights cache...")

# Clear raw_db
try:
    engine = create_engine("postgresql+psycopg2://postgres:postgres@localhost:5432/raw_db")
    with engine.connect() as conn:
        result = conn.execute(text("SELECT COUNT(*) FROM raw_inputs"))
        count = result.scalar()
        conn.execute(text("DELETE FROM raw_inputs"))
        conn.commit()
        print(f"✅ Deleted {count} entries from raw_db")
    engine.dispose()
except Exception as e:
    print(f"❌ raw_db error: {e}")

# Clear insights_db
try:
    engine = create_engine("postgresql+psycopg2://postgres:postgres@localhost:5432/insights_db")
    with engine.connect() as conn:
        result = conn.execute(text("SELECT COUNT(*) FROM insights"))
        count = result.scalar()
        conn.execute(text("DELETE FROM insights"))
        conn.commit()
        print(f"✅ Deleted {count} entries from insights_db")
    engine.dispose()
except Exception as e:
    print(f"❌ insights_db error: {e}")

print("\n✨ Text insights cache cleared!")
