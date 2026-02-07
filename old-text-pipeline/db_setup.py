# db_setup.py
import os
import psycopg2
import urllib.parse

RAW_DB = os.getenv('RAW_DB_NAME', 'raw_db')
INSIGHTS_DB = os.getenv('INSIGHTS_DB_NAME', 'insights_db')
DB_ADMIN_URL = os.getenv('DB_ADMIN_URL', 'postgresql://postgres:postgres@localhost:5432/postgres')

CREATE_RAW_SQL = '''
CREATE TABLE IF NOT EXISTS raw_inputs (
    id SERIAL PRIMARY KEY,
    text TEXT NOT NULL,
    paragraph_hash VARCHAR(64) NOT NULL UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
'''

CREATE_INSIGHTS_SQL = '''
CREATE TABLE IF NOT EXISTS insights (
    id SERIAL PRIMARY KEY,
    paragraph_hash VARCHAR(64) NOT NULL UNIQUE,
    result JSONB NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
'''

def ensure_db_exists(dbname):
    parsed = urllib.parse.urlparse(DB_ADMIN_URL)
    user = parsed.username
    pw = parsed.password

    conn = psycopg2.connect(
        dbname="postgres",
        user=user,
        password=pw,
        host=parsed.hostname,
        port=parsed.port
    )
    conn.autocommit = True
    cur = conn.cursor()

    cur.execute("SELECT 1 FROM pg_database WHERE datname=%s", (dbname,))
    exists = cur.fetchone()

    if not exists:
        cur.execute(f"CREATE DATABASE {dbname}")

    cur.close()
    conn.close()


if __name__ == '__main__':
    # Create databases
    ensure_db_exists(RAW_DB)
    ensure_db_exists(INSIGHTS_DB)
    print("Databases ensured. Now creating tables...")

    # Create tables inside each DB
    for db, create_sql in [(RAW_DB, CREATE_RAW_SQL), (INSIGHTS_DB, CREATE_INSIGHTS_SQL)]:
        conn = psycopg2.connect(
            dbname=db,
            user="postgres",
            password="postgres",
            host="localhost"
        )
        cur = conn.cursor()
        cur.execute(create_sql)
        conn.commit()
        cur.close()
        conn.close()

    print("Tables created in both DBs.")

