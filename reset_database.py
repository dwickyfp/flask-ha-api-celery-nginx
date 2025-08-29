#!/usr/bin/env python3
"""
Database reset script to handle migration issues.
This script completely resets the database and migrations.
"""

import os
import sys
import shutil
import psycopg2
from sqlalchemy import create_engine, text

# Add parent directory to path
sys.path.append('/app')

def reset_migrations():
    """Remove migrations directory completely."""
    migrations_dir = '/app/migrations'
    if os.path.exists(migrations_dir):
        print(f"🧹 Removing migrations directory: {migrations_dir}")
        try:
            shutil.rmtree(migrations_dir)
            print("✅ Migrations directory removed")
            return True
        except Exception as e:
            print(f"❌ Failed to remove migrations directory: {e}")
            return False
    else:
        print("ℹ️  No migrations directory found")
        return True

def connect_to_postgres():
    """Connect to PostgreSQL database."""
    try:
        print("🔍 Connecting to PostgreSQL...")
        conn = psycopg2.connect(
            host='postgres',
            database='postgres',
            user='postgres',
            password='postgres',
            port=5432,
            connect_timeout=10
        )
        print("✅ Connected to PostgreSQL")
        return conn
    except Exception as e:
        print(f"❌ Failed to connect to PostgreSQL: {e}")
        return None

def drop_all_tables(conn):
    """Drop all tables in the database."""
    try:
        print("🗑️  Dropping all tables...")
        cursor = conn.cursor()
        
        # Get all table names
        cursor.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public'
        """)
        tables = cursor.fetchall()
        
        if not tables:
            print("ℹ️  No tables found to drop")
            cursor.close()
            return True
        
        # Drop all tables with CASCADE
        table_names = [table[0] for table in tables]
        print(f"📋 Found tables: {', '.join(table_names)}")
        
        for table_name in table_names:
            cursor.execute(f"DROP TABLE IF EXISTS {table_name} CASCADE")
            print(f"   ✅ Dropped table: {table_name}")
        
        conn.commit()
        cursor.close()
        print("✅ All tables dropped successfully")
        return True
        
    except Exception as e:
        print(f"❌ Failed to drop tables: {e}")
        try:
            conn.rollback()
        except:
            pass
        return False

def reset_database():
    """Reset the entire database."""
    print("🚀 Starting database reset...")
    
    # Step 1: Reset migrations
    if not reset_migrations():
        print("❌ Failed to reset migrations. Exiting...")
        sys.exit(1)
    
    # Step 2: Connect to database
    conn = connect_to_postgres()
    if not conn:
        print("❌ Could not connect to database. Exiting...")
        sys.exit(1)
    
    # Step 3: Drop all tables
    if not drop_all_tables(conn):
        print("❌ Failed to drop tables. Exiting...")
        conn.close()
        sys.exit(1)
    
    # Step 4: Close connection
    conn.close()
    print("✅ Database connection closed")
    
    print("\n🎉 Database reset completed successfully!")
    print("\n📋 What was done:")
    print("   ✅ Migrations directory removed")
    print("   ✅ All database tables dropped")
    print("   ✅ Database is now clean")
    print("\n🚀 Next steps:")
    print("   1. Run: docker-compose up db_init")
    print("   2. Or run: python init_db.py")
    print("   3. This will create fresh migrations and tables")

if __name__ == '__main__':
    reset_database()
