#!/usr/bin/env python3
"""
Test script to validate database migration fixes.
"""

import os
import sys
import psycopg2
from sqlalchemy import create_engine, text

# Add parent directory to path
sys.path.append('/app')

def test_database_connection():
    """Test basic database connectivity."""
    try:
        print("🔍 Testing database connection...")
        
        # Test psycopg2 connection
        conn = psycopg2.connect(
            host='postgres',
            database='postgres',
            user='postgres',
            password='postgres',
            port=5432,
            connect_timeout=10
        )
        
        cursor = conn.cursor()
        cursor.execute('SELECT version();')
        version = cursor.fetchone()
        cursor.close()
        conn.close()
        
        print(f"✅ PostgreSQL connection successful: {version[0][:50]}...")
        return True
        
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        return False

def test_sqlalchemy_connection():
    """Test SQLAlchemy connection."""
    try:
        print("🔍 Testing SQLAlchemy connection...")
        
        db_url = os.environ.get('DATABASE_URL', 'postgresql://postgres:postgres@postgres:5432/postgres')
        engine = create_engine(db_url)
        
        with engine.connect() as connection:
            result = connection.execute(text("SELECT 1")).scalar()
            print("✅ SQLAlchemy connection successful")
            return True
            
    except Exception as e:
        print(f"❌ SQLAlchemy connection failed: {e}")
        return False

def check_migrations_directory():
    """Check migrations directory status."""
    migrations_dir = '/app/migrations'
    
    if not os.path.exists(migrations_dir):
        print("ℹ️  Migrations directory doesn't exist - will be created")
        return True
    
    # Check for required files
    alembic_ini = os.path.join(migrations_dir, 'alembic.ini')
    versions_dir = os.path.join(migrations_dir, 'versions')
    
    if os.path.exists(alembic_ini) and os.path.exists(versions_dir):
        print("✅ Migrations directory is valid")
        
        # Count migration files
        version_files = [f for f in os.listdir(versions_dir) if f.endswith('.py') and f != '__init__.py']
        print(f"📊 Migration files found: {len(version_files)}")
        
        return True
    else:
        print("⚠️  Migrations directory exists but is invalid")
        return False

def check_database_tables():
    """Check what tables exist in the database."""
    try:
        print("🔍 Checking database tables...")
        
        db_url = os.environ.get('DATABASE_URL', 'postgresql://postgres:postgres@postgres:5432/postgres')
        engine = create_engine(db_url)
        
        with engine.connect() as connection:
            result = connection.execute(text("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public'
                ORDER BY table_name
            """)).fetchall()
            
            if result:
                table_names = [row[0] for row in result]
                print(f"✅ Found {len(table_names)} tables: {', '.join(table_names)}")
            else:
                print("ℹ️  No tables found in database")
            
            return True
            
    except Exception as e:
        print(f"❌ Failed to check database tables: {e}")
        return False

def main():
    """Run all validation tests."""
    print("🚀 Starting database migration validation...")
    print(f"📍 DATABASE_URL: {os.environ.get('DATABASE_URL', 'Not set')}")
    print(f"📁 Current directory: {os.getcwd()}")
    
    tests = [
        ("Database Connection", test_database_connection),
        ("SQLAlchemy Connection", test_sqlalchemy_connection),
        ("Migrations Directory", check_migrations_directory),
        ("Database Tables", check_database_tables),
    ]
    
    results = []
    for test_name, test_func in tests:
        print(f"\n{'='*50}")
        print(f"🧪 Running: {test_name}")
        print('-' * 50)
        
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ Test failed with exception: {e}")
            results.append((test_name, False))
    
    print(f"\n{'='*50}")
    print("📋 VALIDATION SUMMARY")
    print('=' * 50)
    
    all_passed = True
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} {test_name}")
        if not result:
            all_passed = False
    
    print('-' * 50)
    if all_passed:
        print("🎉 All validation tests passed!")
        print("💡 Database appears to be ready for migrations")
    else:
        print("⚠️  Some validation tests failed")
        print("💡 Consider running migration fixes")
    
    return all_passed

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
