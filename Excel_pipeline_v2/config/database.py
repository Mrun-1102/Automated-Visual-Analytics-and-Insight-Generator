# config/database.py
"""Database configuration and table creation"""

import os
from sqlalchemy import create_engine, text

# Database connection
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "excel_insights")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "postgres")

DATABASE_URL = f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_size=10, max_overflow=20)


def init_database():
    """Create all required tables"""
    
    with engine.begin() as conn:
        # Dataset registry
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS dataset_registry (
                dataset_id VARCHAR(255) PRIMARY KEY,
                filename VARCHAR(500),
                upload_time TIMESTAMP,
                num_sheets INTEGER,
                status VARCHAR(50)
            )
        """))
        
        # Sheet metadata
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS sheet_metadata (
                sheet_id VARCHAR(255) PRIMARY KEY,
                dataset_id VARCHAR(255) REFERENCES dataset_registry(dataset_id),
                sheet_name VARCHAR(255),
                raw_table VARCHAR(255),
                clean_table VARCHAR(255),
                row_count INTEGER,
                column_count INTEGER,
                created_at TIMESTAMP
            )
        """))
        
        # Column profiles
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS column_profiles (
                id SERIAL PRIMARY KEY,
                table_name VARCHAR(255),
                column_name VARCHAR(255),
                data_type VARCHAR(100),
                null_count INTEGER,
                unique_count INTEGER,
                min_value TEXT,
                max_value TEXT,
                mean_value FLOAT,
                std_dev FLOAT,
                created_at TIMESTAMP DEFAULT NOW()
            )
        """))
        
        # EDA results
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS eda_results (
                id SERIAL PRIMARY KEY,
                table_name VARCHAR(255),
                column_name VARCHAR(255),
                analysis_type VARCHAR(50),
                metric VARCHAR(100),
                value FLOAT,
                details JSONB,
                created_at TIMESTAMP DEFAULT NOW()
            )
        """))
        
        # Chart specifications
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS chart_specs (
                id SERIAL PRIMARY KEY,
                table_name VARCHAR(255),
                chart_type VARCHAR(100),
                columns JSONB,
                config JSONB,
                insight TEXT,
                created_at TIMESTAMP DEFAULT NOW()
            )
        """))
        
        # Insights
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS insights (
                id SERIAL PRIMARY KEY,
                table_name VARCHAR(255),
                insight_type VARCHAR(100),
                title TEXT,
                description TEXT,
                severity VARCHAR(50),
                created_at TIMESTAMP DEFAULT NOW()
            )
        """))
        
    print("✅ Database tables created successfully")


if __name__ == "__main__":
    init_database()
