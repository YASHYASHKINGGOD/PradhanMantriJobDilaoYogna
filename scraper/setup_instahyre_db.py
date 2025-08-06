#!/usr/bin/env python3

"""
Setup script for Instahyre Jobs PostgreSQL database
This script helps create the database and test the connection
"""

import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
import sys

def create_database(admin_config, db_name):
    """Create the instahyre_jobs database if it doesn't exist"""
    try:
        # Connect to PostgreSQL server (not specific database)
        conn = psycopg2.connect(**admin_config)
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cursor = conn.cursor()
        
        # Check if database exists
        cursor.execute("SELECT 1 FROM pg_database WHERE datname = %s", (db_name,))
        exists = cursor.fetchone()
        
        if not exists:
            cursor.execute(f"CREATE DATABASE {db_name}")
            print(f"✅ Created database: {db_name}")
        else:
            print(f"✅ Database {db_name} already exists")
        
        cursor.close()
        conn.close()
        return True
        
    except Exception as e:
        print(f"❌ Error creating database: {str(e)}")
        return False

def test_connection(db_config):
    """Test connection to the database"""
    try:
        conn = psycopg2.connect(**db_config)
        cursor = conn.cursor()
        
        # Test query
        cursor.execute("SELECT version();")
        version = cursor.fetchone()[0]
        print(f"✅ Database connection successful")
        print(f"📊 PostgreSQL version: {version}")
        
        cursor.close()
        conn.close()
        return True
        
    except Exception as e:
        print(f"❌ Database connection failed: {str(e)}")
        return False

def install_requirements():
    """Install required Python packages"""
    import subprocess
    
    packages = [
        'psycopg2-binary',
        'pandas'
    ]
    
    for package in packages:
        try:
            subprocess.check_call([sys.executable, '-m', 'pip', 'install', package])
            print(f"✅ Installed {package}")
        except subprocess.CalledProcessError:
            print(f"⚠️ Failed to install {package}")

def main():
    """Main setup function"""
    print("🚀 INSTAHYRE DATABASE SETUP")
    print("=" * 40)
    
    # Configuration
    admin_config = {
        'host': 'localhost',
        'user': 'postgres',        # Default PostgreSQL superuser
        'password': 'password',    # Update this with your password
        'port': 5432
    }
    
    db_name = 'instahyre_jobs'
    
    db_config = {
        **admin_config,
        'database': db_name
    }
    
    print("1. Installing required packages...")
    install_requirements()
    
    print("\n2. Creating database...")
    if not create_database(admin_config, db_name):
        print("❌ Failed to create database. Please check your PostgreSQL configuration.")
        return
    
    print("\n3. Testing database connection...")
    if not test_connection(db_config):
        print("❌ Failed to connect to database.")
        return
    
    print("\n✅ Setup completed successfully!")
    print(f"\n📝 Next steps:")
    print(f"1. Update database credentials in instahyre_db_populator.py if needed")
    print(f"2. Run: python instahyre_db_populator.py")
    print(f"3. Check your data with SQL queries")
    print(f"\n🔗 Database connection details:")
    print(f"   Host: {db_config['host']}")
    print(f"   Database: {db_config['database']}")
    print(f"   User: {db_config['user']}")
    print(f"   Port: {db_config['port']}")

if __name__ == "__main__":
    main()