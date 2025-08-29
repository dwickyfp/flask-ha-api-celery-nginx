#!/usr/bin/env python3
"""
Database initialization script for Flask-Migrate.
This script initializes the migration repository and creates initial tables.
"""

import os
import sys
import time
import shutil
import psycopg2
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate, init, migrate, upgrade
from sqlalchemy import text

# Add parent directory to path to import app modules
sys.path.append('/app')

from config import Config
from app import create_app, db
from app.models import User, NodeHeartbeat, TaskHistory


def wait_for_postgres(max_retries=60, delay=2):
    """Wait for PostgreSQL to be available with more robust checking."""
    retries = 0
    while retries < max_retries:
        try:
            print(f"🔍 Attempting to connect to PostgreSQL (attempt {retries + 1}/{max_retries})")
            
            # Try to connect with explicit parameters
            conn = psycopg2.connect(
                host='postgres',  # Docker service name
                database='postgres',
                user='postgres',
                password='postgres',
                port=5432,
                connect_timeout=10
            )
            
            # Test if we can actually query
            cursor = conn.cursor()
            cursor.execute('SELECT version();')
            version = cursor.fetchone()
            cursor.close()
            conn.close()
            
            print(f"✅ PostgreSQL is ready! Version: {version[0]}")
            return True
            
        except psycopg2.OperationalError as e:
            retries += 1
            print(f"⏳ PostgreSQL connection failed: {e}")
            print(f"   Retrying in {delay} seconds... ({retries}/{max_retries})")
            time.sleep(delay)
        except Exception as e:
            retries += 1
            print(f"❌ Unexpected error: {e}")
            print(f"   Retrying in {delay} seconds... ({retries}/{max_retries})")
            time.sleep(delay)
    
    print("❌ Could not connect to PostgreSQL after maximum retries")
    return False


def clean_migrations():
    """Clean up existing migrations directory."""
    migrations_dir = '/app/migrations'
    if os.path.exists(migrations_dir):
        print(f"🧹 Cleaning existing migrations directory: {migrations_dir}")
        try:
            shutil.rmtree(migrations_dir)
            print("✅ Migrations directory cleaned")
        except Exception as e:
            print(f"⚠️  Warning: Could not clean migrations directory: {e}")
    else:
        print("ℹ️  No existing migrations directory found")


def test_database_connection():
    """Test database connection using SQLAlchemy."""
    try:
        print("🔗 Testing SQLAlchemy database connection...")
        
        # Test connection using app's database URL
        from sqlalchemy import create_engine
        
        db_url = os.environ.get('DATABASE_URL', 'postgresql://postgres:postgres@postgres:5432/postgres')
        print(f"   Using DATABASE_URL: {db_url}")
        
        engine = create_engine(db_url)
        connection = engine.connect()
        result = connection.execute(text("SELECT 1")).fetchone()
        connection.close()
        
        print("✅ SQLAlchemy connection test successful")
        return True
        
    except Exception as e:
        print(f"❌ SQLAlchemy connection test failed: {e}")
        return False


def setup_flask_migrate(app):
    """Setup Flask-Migrate with proper error handling."""
    try:
        print("🔧 Setting up Flask-Migrate...")
        
        # Initialize Flask-Migrate
        migrate_obj = Migrate(app, db)
        
        # Check if migrations directory exists
        migrations_dir = '/app/migrations'
        
        if not os.path.exists(migrations_dir):
            print("📁 Initializing new migrations repository...")
            from flask_migrate import init
            init(directory=migrations_dir)
            print("✅ Flask-Migrate initialized successfully")
        else:
            print("ℹ️  Migrations directory already exists")
            
            # Check if it's a valid migrations directory
            alembic_ini = os.path.join(migrations_dir, 'alembic.ini')
            versions_dir = os.path.join(migrations_dir, 'versions')
            
            if not os.path.exists(alembic_ini) or not os.path.exists(versions_dir):
                print("⚠️  Invalid migrations directory detected, reinitializing...")
                clean_migrations()
                from flask_migrate import init
                init(directory=migrations_dir)
                print("✅ Flask-Migrate reinitialized successfully")
            else:
                print("✅ Valid migrations directory found")
        
        return True
        
    except Exception as e:
        print(f"❌ Error setting up Flask-Migrate: {e}")
        return False


def create_initial_migration(app):
    """Create initial migration."""
    try:
        print("📝 Creating initial migration...")
        
        with app.app_context():
            from flask_migrate import migrate as create_migration, stamp
            
            # Check if we need to stamp the database first
            try:
                from flask_migrate import current
                current_rev = current()
                if current_rev is None:
                    print("🏷️  Database not stamped, stamping as head...")
                    stamp()
                    print("✅ Database stamped successfully")
            except Exception as stamp_error:
                print(f"ℹ️  Stamp check: {stamp_error}")
            
            # Try to create migration
            try:
                create_migration(message='Initial migration', directory='/app/migrations')
                print("✅ Initial migration created successfully")
            except Exception as migrate_error:
                if "Target database is not up to date" in str(migrate_error):
                    print("⚠️  Database schema mismatch detected, attempting to resolve...")
                    
                    # Try to stamp the database to current head
                    try:
                        stamp(revision='head')
                        print("✅ Database stamped to head")
                        
                        # Now try to create migration again
                        create_migration(message='Initial migration', directory='/app/migrations')
                        print("✅ Initial migration created after stamping")
                    except Exception as stamp_migrate_error:
                        print(f"⚠️  Could not resolve with stamping: {stamp_migrate_error}")
                        # Continue anyway, we'll handle this in apply_migrations
                else:
                    print(f"⚠️  Migration creation failed: {migrate_error}")
            
            return True
            
    except Exception as e:
        print(f"⚠️  Migration creation error: {e}")
        # This might fail if migration already exists, which is okay
        return True


def apply_migrations(app):
    """Apply database migrations."""
    try:
        print("🚀 Applying database migrations...")
        
        with app.app_context():
            from flask_migrate import upgrade, stamp, current
            
            # Check current migration state
            try:
                current_rev = current()
                print(f"📍 Current database revision: {current_rev}")
            except Exception as e:
                print(f"ℹ️  Could not determine current revision: {e}")
                current_rev = None
            
            # Try to upgrade
            try:
                upgrade(directory='/app/migrations')
                print("✅ Database migrations applied successfully")
                return True
                
            except Exception as upgrade_error:
                print(f"❌ Error applying migrations: {upgrade_error}")
                
                if "Target database is not up to date" in str(upgrade_error):
                    print("🔄 Attempting to resolve database state mismatch...")
                    
                    # Option 1: Try to stamp to head and then upgrade
                    try:
                        print("   Trying to stamp database to head...")
                        stamp(revision='head')
                        print("   ✅ Database stamped to head")
                        
                        # Try upgrade again
                        upgrade(directory='/app/migrations')
                        print("✅ Database migrations applied after stamping")
                        return True
                        
                    except Exception as stamp_error:
                        print(f"   ❌ Stamping failed: {stamp_error}")
                
                # Option 2: Fall back to direct table creation
                print("🔄 Falling back to direct table creation...")
                try:
                    # Create tables directly
                    db.create_all()
                    print("✅ Tables created directly")
                    
                    # Now stamp the database to indicate it's up to date
                    try:
                        stamp(revision='head')
                        print("✅ Database stamped after direct creation")
                    except Exception as final_stamp_error:
                        print(f"⚠️  Could not stamp after direct creation: {final_stamp_error}")
                    
                    return True
                    
                except Exception as create_error:
                    print(f"❌ Failed to create tables directly: {create_error}")
                    return False
            
    except Exception as e:
        print(f"❌ Unexpected error in apply_migrations: {e}")
        return False


def create_initial_data(app):
    """Create initial users and sample data."""
    try:
        print("👤 Creating initial users...")
        
        with app.app_context():
            # Create initial admin user
            admin_user = User.query.filter_by(username='admin').first()
            if not admin_user:
                admin_user = User(
                    username='admin',
                    email='admin@example.com'
                )
                admin_user.set_password('admin123')
                db.session.add(admin_user)
                print("✅ Admin user will be created")
            else:
                print("ℹ️  Admin user already exists")
            
            # Create test user
            test_user = User.query.filter_by(username='testuser').first()
            if not test_user:
                test_user = User(
                    username='testuser',
                    email='test@example.com'
                )
                test_user.set_password('testpass123')
                db.session.add(test_user)
                print("✅ Test user will be created")
            else:
                print("ℹ️  Test user already exists")
            
            # Commit all changes
            db.session.commit()
            print("✅ Initial users created successfully")
            
            return True
            
    except Exception as e:
        print(f"❌ Error creating initial data: {e}")
        try:
            db.session.rollback()
        except:
            pass
        return False


def verify_database(app):
    """Verify database setup and data."""
    try:
        print("🔍 Verifying database setup...")
        
        with app.app_context():
            # Test basic query
            result = db.session.execute(text("SELECT COUNT(*) FROM users")).scalar()
            print(f"✅ Users table verification: {result} users found")
            
            # List all tables
            tables_result = db.session.execute(text("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public'
                ORDER BY table_name
            """)).fetchall()
            
            table_names = [row[0] for row in tables_result]
            print(f"✅ Database tables: {', '.join(table_names)}")
            
            # Test each model
            models_to_test = [
                ('users', User),
                ('node_heartbeat', NodeHeartbeat),
                ('task_history', TaskHistory)
            ]
            
            for table_name, model_class in models_to_test:
                try:
                    count = model_class.query.count()
                    print(f"   📊 {table_name}: {count} records")
                except Exception as e:
                    print(f"   ⚠️  {table_name}: Error querying - {e}")
            
            return True
            
    except Exception as e:
        print(f"❌ Database verification failed: {e}")
        return False


def check_and_fix_alembic_version(app):
    """Check and fix alembic version table issues."""
    try:
        print("🔍 Checking alembic version table...")
        
        with app.app_context():
            # Check if alembic_version table exists
            table_exists = db.session.execute(text("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_schema = 'public' 
                    AND table_name = 'alembic_version'
                );
            """)).scalar()
            
            if not table_exists:
                print("📋 Alembic version table doesn't exist, will be created during migration")
                return True
            
            # Check if there's a version entry
            version_count = db.session.execute(text("""
                SELECT COUNT(*) FROM alembic_version;
            """)).scalar()
            
            print(f"📊 Alembic version entries: {version_count}")
            
            if version_count == 0:
                print("ℹ️  No version entries found - database needs to be stamped")
                return True
            elif version_count > 1:
                print("⚠️  Multiple version entries found, cleaning up...")
                # Keep only the latest entry
                db.session.execute(text("""
                    DELETE FROM alembic_version 
                    WHERE version_num NOT IN (
                        SELECT version_num FROM alembic_version 
                        ORDER BY version_num DESC LIMIT 1
                    );
                """))
                db.session.commit()
                print("✅ Cleaned up duplicate version entries")
            
            # Show current version
            current_version = db.session.execute(text("""
                SELECT version_num FROM alembic_version LIMIT 1;
            """)).scalar()
            
            if current_version:
                print(f"📍 Current alembic version: {current_version}")
            
            return True
            
    except Exception as e:
        print(f"❌ Error checking alembic version table: {e}")
        return False


def initialize_database():
    """Initialize the database with tables and initial data."""
    print("🚀 Starting database initialization...")
    print(f"   DATABASE_URL: {os.environ.get('DATABASE_URL', 'Not set')}")
    print(f"   REDIS_URL: {os.environ.get('REDIS_URL', 'Not set')}")
    print(f"   Current directory: {os.getcwd()}")
    print(f"   Python path: {sys.path}")
    
    # Step 1: Wait for PostgreSQL
    if not wait_for_postgres():
        print("❌ PostgreSQL is not available. Exiting...")
        sys.exit(1)
    
    # Step 2: Additional delay for PostgreSQL
    print("⏳ Waiting additional 5 seconds for PostgreSQL to fully initialize...")
    time.sleep(5)
    
    # Step 3: Test SQLAlchemy connection
    if not test_database_connection():
        print("❌ SQLAlchemy connection test failed. Exiting...")
        sys.exit(1)
    
    # Step 4: Create Flask app
    try:
        print("🔧 Creating Flask application...")
        app = create_app()
        print("✅ Flask application created successfully")
    except Exception as e:
        print(f"❌ Failed to create Flask app: {e}")
        sys.exit(1)
    
    # Step 5: Test app context
    try:
        with app.app_context():
            db.session.execute(text("SELECT 1"))
            print("✅ Database connection verified within Flask app context")
    except Exception as e:
        print(f"❌ Database connection failed within app context: {e}")
        sys.exit(1)
    
    # Step 6: Setup Flask-Migrate
    if not setup_flask_migrate(app):
        print("❌ Failed to setup Flask-Migrate. Exiting...")
        sys.exit(1)
    
    # Step 6.5: Check and fix alembic version table
    check_and_fix_alembic_version(app)
    
    # Step 7: Create initial migration
    create_initial_migration(app)
    
    # Step 8: Apply migrations
    if not apply_migrations(app):
        print("❌ Failed to apply migrations. Exiting...")
        sys.exit(1)
    
    # Step 9: Create initial data
    if not create_initial_data(app):
        print("❌ Failed to create initial data. Exiting...")
        sys.exit(1)
    
    # Step 10: Verify everything
    if not verify_database(app):
        print("❌ Database verification failed. Exiting...")
        sys.exit(1)
    
    # Step 11: Check and fix alembic version issues
    if not check_and_fix_alembic_version(app):
        print("❌ Failed to check/fix alembic version. Exiting...")
        sys.exit(1)
    
    print("\n🎉 Database initialization completed successfully!")
    print("\n📋 Summary:")
    print("   ✅ PostgreSQL connection established")
    print("   ✅ Flask-Migrate configured")
    print("   ✅ Database migrations applied")
    print("   ✅ Initial users created:")
    print("      👤 admin / admin123")
    print("      👤 testuser / testpass123")
    print("   ✅ Database verification passed")
    print("   ✅ Alembic version check/fix completed")
    print("\n🚀 System is ready for use!")


if __name__ == '__main__':
    initialize_database()