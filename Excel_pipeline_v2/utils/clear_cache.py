# utils/clear_cache.py
"""Utility to clear all caches and reset database"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))

from sqlalchemy import text
from config.database import engine
import shutil


def clear_streamlit_cache():
    """Clear Streamlit cache directory"""
    cache_dir = Path.home() / '.streamlit' / 'cache'
    if cache_dir.exists():
        shutil.rmtree(cache_dir)
        print("✅ Streamlit cache cleared")
    else:
        print("ℹ️  No Streamlit cache found")


def clear_database():
    """Clear all data from database tables"""
    with engine.begin() as conn:
        # Drop all tables
        conn.execute(text("DROP TABLE IF EXISTS insights CASCADE"))
        conn.execute(text("DROP TABLE IF EXISTS chart_specs CASCADE"))
        conn.execute(text("DROP TABLE IF EXISTS eda_results CASCADE"))
        conn.execute(text("DROP TABLE IF EXISTS column_profiles CASCADE"))
        conn.execute(text("DROP TABLE IF EXISTS sheet_metadata CASCADE"))
        conn.execute(text("DROP TABLE IF EXISTS dataset_registry CASCADE"))
        
        # Drop all raw/clean tables
        result = conn.execute(text("""
            SELECT tablename FROM pg_tables 
            WHERE schemaname = 'public' 
            AND (tablename LIKE 'raw_%' OR tablename LIKE 'clean_%')
        """))
        
        for row in result:
            table_name = row[0]
            conn.execute(text(f'DROP TABLE IF EXISTS "{table_name}" CASCADE'))
            print(f"   Dropped table: {table_name}")
    
    print("✅ Database cleared")


def recreate_tables():
    """Recreate all database tables"""
    from config.database import init_database
    init_database()
    print("✅ Database tables recreated")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Clear caches and reset database")
    parser.add_argument('--cache', action='store_true', help='Clear Streamlit cache')
    parser.add_argument('--db', action='store_true', help='Clear database')
    parser.add_argument('--all', action='store_true', help='Clear everything')
    
    args = parser.parse_args()
    
    if args.all or (not args.cache and not args.db):
        print("\n🧹 Clearing all caches and database...")
        clear_streamlit_cache()
        clear_database()
        recreate_tables()
    else:
        if args.cache:
            clear_streamlit_cache()
        if args.db:
            clear_database()
            recreate_tables()
    
    print("\n✨ Done!")
