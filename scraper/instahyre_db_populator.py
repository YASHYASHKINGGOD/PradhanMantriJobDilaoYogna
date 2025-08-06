#!/usr/bin/env python3

import psycopg2
import pandas as pd
import json
import re
from datetime import datetime
import os
from typing import Dict, Any, Optional

class InstahyreDBPopulator:
    """Populate PostgreSQL database with Instahyre job data"""
    
    def __init__(self, db_config: Dict[str, str]):
        """
        Initialize database connection
        
        Args:
            db_config: Dictionary with database connection parameters
                      (host, database, user, password, port)
        """
        self.db_config = db_config
        self.conn = None
        self.cursor = None
        
    def connect(self):
        """Establish database connection"""
        try:
            self.conn = psycopg2.connect(**self.db_config)
            self.cursor = self.conn.cursor()
            print("✅ Connected to PostgreSQL database")
        except Exception as e:
            print(f"❌ Error connecting to database: {str(e)}")
            raise
    
    def disconnect(self):
        """Close database connection"""
        if self.cursor:
            self.cursor.close()
        if self.conn:
            self.conn.close()
        print("🔌 Database connection closed")
    
    def create_schema(self, schema_file: str):
        """Execute SQL schema file to create tables"""
        try:
            with open(schema_file, 'r') as f:
                schema_sql = f.read()
            
            self.cursor.execute(schema_sql)
            self.conn.commit()
            print("✅ Database schema created successfully")
        except Exception as e:
            print(f"❌ Error creating schema: {str(e)}")
            self.conn.rollback()
            raise
    
    def determine_team(self, job_title: str, job_description: str, tech_stack: str) -> str:
        """
        Determine the team category based on job title and description
        
        Args:
            job_title: Job title from the posting
            job_description: Job description text
            tech_stack: Technology stack mentioned
            
        Returns:
            Team category string
        """
        # Combine all text for analysis
        text_to_analyze = f"{job_title} {job_description} {tech_stack}".lower()
        
        # Team classification rules
        team_patterns = {
            "Product Management": [
                r"product\s+manag", r"product\s+owner", r"pm\b", r"apm\b", r"spm\b",
                r"product\s+strategy", r"product\s+lead", r"technical\s+management.*product"
            ],
            "Backend": [
                r"backend", r"back-end", r"server-side", r"api", r"microservices",
                r"java", r"python", r"node\.?js", r"golang", r"spring\s+boot",
                r"database", r"sql", r"nosql", r"system\s+design"
            ],
            "Frontend": [
                r"frontend", r"front-end", r"react", r"angular", r"vue", r"javascript",
                r"typescript", r"html", r"css", r"ui/ux", r"web\s+development"
            ],
            "Full Stack": [
                r"full.?stack", r"fullstack", r"full.?stack\s+developer",
                r"full.?stack\s+engineer"
            ],
            "Data Science": [
                r"data\s+scien", r"machine\s+learning", r"ml\s+engineer", r"ai\s+engineer",
                r"data\s+analyst", r"analytics", r"nlp", r"computer\s+vision",
                r"tensorflow", r"pytorch", r"pandas", r"numpy"
            ],
            "DevOps": [
                r"devops", r"sre", r"site\s+reliability", r"infrastructure",
                r"kubernetes", r"docker", r"aws", r"azure", r"gcp", r"ci/cd"
            ],
            "Mobile": [
                r"mobile", r"android", r"ios", r"react\s+native", r"flutter",
                r"swift", r"kotlin", r"mobile\s+app"
            ],
            "QA": [
                r"qa\s+engineer", r"test\s+engineer", r"quality\s+assurance",
                r"automation\s+test", r"selenium", r"testing"
            ],
            "Design": [
                r"ux\s+designer", r"ui\s+designer", r"product\s+designer",
                r"graphic\s+designer", r"figma", r"sketch"
            ]
        }
        
        # Check patterns in order of specificity
        for team, patterns in team_patterns.items():
            for pattern in patterns:
                if re.search(pattern, text_to_analyze):
                    return team
        
        # Default fallback based on job title structure
        if "engineer" in text_to_analyze:
            return "Engineering"
        elif "developer" in text_to_analyze:
            return "Development"
        else:
            return "Other"
    
    def insert_or_get_company(self, company_data: Dict[str, Any]) -> int:
        """
        Insert company data or get existing company ID
        
        Args:
            company_data: Dictionary with company information
            
        Returns:
            Company ID (integer)
        """
        company_name = company_data.get('company_name', '').strip()
        if not company_name:
            raise ValueError("Company name is required")
        
        # Check if company already exists
        self.cursor.execute(
            "SELECT company_id FROM companies WHERE company_name = %s",
            (company_name,)
        )
        
        result = self.cursor.fetchone()
        if result:
            return result[0]
        
        # Insert new company
        insert_sql = """
            INSERT INTO companies (
                company_name, about_company, company_size, benefits, why_work_here
            ) VALUES (
                %s, %s, %s, %s, %s
            ) RETURNING company_id
        """
        
        self.cursor.execute(insert_sql, (
            company_name,
            company_data.get('about_company', ''),
            company_data.get('company_size', ''),
            company_data.get('benefits', ''),
            company_data.get('why_work_here', '')
        ))
        
        company_id = self.cursor.fetchone()[0]
        print(f"✅ Inserted company: {company_name} (ID: {company_id})")
        return company_id
    
    def insert_job(self, job_data: Dict[str, Any], company_id: int):
        """
        Insert job data into the database
        
        Args:
            job_data: Dictionary with job information
            company_id: Foreign key to companies table
        """
        # Determine team category
        team = self.determine_team(
            job_data.get('job_title', ''),
            job_data.get('job_description', ''),
            job_data.get('tech_stack', '')
        )
        
        # Check if job already exists
        check_sql = "SELECT job_id FROM instahyre_jobs WHERE job_id = %s"
        self.cursor.execute(check_sql, (int(job_data.get('job_id', 0)),))
        existing_job = self.cursor.fetchone()
        
        if existing_job:
            print(f"⚠️ Job {job_data.get('job_id')} already exists - skipping duplicate")
            return False
        
        insert_sql = """
            INSERT INTO instahyre_jobs (
                job_id, company_id, company_name, job_title, team, location,
                experience_required, job_url, job_description, requirements, 
                interview_process, tech_stack, function_category, job_skills,
                job_overview, responsibilities, raw_job_description, full_text,
                page_number, page_position
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
            )
        """
        
        self.cursor.execute(insert_sql, (
            int(job_data.get('job_id', 0)),
            company_id,
            job_data.get('company_name', ''),
            job_data.get('job_title', ''),
            team,
            job_data.get('location', ''),
            job_data.get('experience_required', ''),
            job_data.get('job_url', ''),
            job_data.get('job_description', ''),
            job_data.get('requirements', ''),
            job_data.get('interview_process', ''),
            job_data.get('tech_stack', ''),
            job_data.get('function_category', ''),
            job_data.get('job_skills', ''),
            job_data.get('job_overview', ''),
            job_data.get('responsibilities', ''),
            job_data.get('raw_job_description', ''),
            job_data.get('full_text', ''),
            int(job_data.get('page_number', 0)) if job_data.get('page_number') else None,
            int(job_data.get('page_position', 0)) if job_data.get('page_position') else None
        ))
        
        print(f"✅ Inserted job: {job_data.get('job_title', 'Unknown')} - Team: {team}")
        return True
    
    def populate_from_csv(self, csv_file: str):
        """
        Populate database from CSV file
        
        Args:
            csv_file: Path to CSV file with job data
        """
        try:
            df = pd.read_csv(csv_file)
            print(f"📊 Loaded {len(df)} jobs from CSV")
            
            for index, row in df.iterrows():
                try:
                    # Prepare company data (only company-level fields)
                    company_data = {
                        'company_name': row.get('company_name', ''),
                        'about_company': row.get('about_company', ''),
                        'company_size': row.get('company_size', ''),
                        'benefits': row.get('benefits', ''),
                        'why_work_here': row.get('why_work_here', '')
                    }
                    
                    # Insert or get company
                    company_id = self.insert_or_get_company(company_data)
                    
                    # Prepare job data (including job-specific fields)
                    job_data = {
                        'job_id': row.get('job_id', ''),
                        'job_title': row.get('job_title', ''),
                        'location': row.get('location', ''),
                        'experience_required': row.get('experience_required', ''),
                        'job_url': row.get('job_url', ''),
                        'job_description': row.get('job_description', ''),
                        'requirements': row.get('requirements', ''),
                        'interview_process': row.get('interview_process', ''),
                        'tech_stack': row.get('tech_stack', '')
                    }
                    
                    # Insert job
                    self.insert_job(job_data, company_id)
                    
                except Exception as e:
                    print(f"⚠️ Error processing row {index}: {str(e)}")
                    continue
            
            self.conn.commit()
            print(f"✅ Successfully populated database with {len(df)} jobs")
            
        except Exception as e:
            print(f"❌ Error populating from CSV: {str(e)}")
            self.conn.rollback()
            raise
    
    def populate_from_json(self, json_file: str):
        """
        Populate database from JSON file
        
        Args:
            json_file: Path to JSON file with job data
        """
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                jobs_data = json.load(f)
            
            print(f"📊 Loaded {len(jobs_data)} jobs from JSON")
            
            inserted_count = 0
            duplicate_count = 0
            
            for job_data in jobs_data:
                try:
                    # Prepare company data (only company-level fields)
                    company_data = {
                        'company_name': job_data.get('company_name', ''),
                        'about_company': job_data.get('about_company', ''),
                        'company_size': job_data.get('company_size', ''),
                        'benefits': job_data.get('benefits', ''),
                        'why_work_here': job_data.get('why_work_here', '')
                    }
                    
                    # Insert or get company
                    company_id = self.insert_or_get_company(company_data)
                    
                    # Insert job (job_data already contains interview_process and tech_stack)
                    job_inserted = self.insert_job(job_data, company_id)
                    if job_inserted:
                        inserted_count += 1
                    else:
                        duplicate_count += 1
                    
                except Exception as e:
                    print(f"⚠️ Error processing job {job_data.get('job_id', 'unknown')}: {str(e)}")
                    continue
            
            self.conn.commit()
            print(f"✅ Successfully processed {len(jobs_data)} jobs:")
            print(f"   • {inserted_count} new jobs inserted")
            print(f"   • {duplicate_count} duplicates skipped")
            
        except Exception as e:
            print(f"❌ Error populating from JSON: {str(e)}")
            self.conn.rollback()
            raise
    
    def get_stats(self):
        """Print database statistics"""
        try:
            # Company count
            self.cursor.execute("SELECT COUNT(*) FROM companies")
            company_count = self.cursor.fetchone()[0]
            
            # Job count
            self.cursor.execute("SELECT COUNT(*) FROM instahyre_jobs")
            job_count = self.cursor.fetchone()[0]
            
            # Jobs by team
            self.cursor.execute("""
                SELECT team, COUNT(*) as count 
                FROM instahyre_jobs 
                GROUP BY team 
                ORDER BY count DESC
            """)
            team_stats = self.cursor.fetchall()
            
            print("\n📈 DATABASE STATISTICS")
            print("=" * 40)
            print(f"Companies: {company_count}")
            print(f"Jobs: {job_count}")
            print("\nJobs by Team:")
            for team, count in team_stats:
                print(f"  {team}: {count}")
            
        except Exception as e:
            print(f"❌ Error getting stats: {str(e)}")

def main():
    """Main function to populate database"""
    
    # Database configuration - Update these values for your setup
    db_config = {
        'host': 'localhost',
        'database': 'instahyre_jobs',  # Create this database first
        'user': 'yash',                # Your PostgreSQL username
        'password': '',                # Your PostgreSQL password (empty for local)
        'port': 5432
    }
    
    # File paths
    schema_file = 'instahyre_database_schema_safe.sql'
    
    # Initialize populator
    populator = InstahyreDBPopulator(db_config)
    
    try:
        # Connect to database
        populator.connect()
        
        # Create schema
        if os.path.exists(schema_file):
            populator.create_schema(schema_file)
        
        # Find and populate from the most recent data files
        # Priority 1: Playwright PM jobs files
        json_files = [f for f in os.listdir('.') if f.startswith('playwright_pm_jobs_') and f.endswith('.json')]
        csv_files = [f for f in os.listdir('.') if f.startswith('playwright_pm_jobs_') and f.endswith('.csv')]
        
        # Priority 2: Pages files
        if not json_files and not csv_files:
            csv_files = [f for f in os.listdir('.') if f.startswith('instahyre_job_details_pages_') and f.endswith('.csv')]
            json_files = [f for f in os.listdir('.') if f.startswith('instahyre_job_details_pages_') and f.endswith('.json')]
        
        # Priority 3: Fixed files
        if not csv_files and not json_files:
            csv_files = [f for f in os.listdir('.') if f.startswith('instahyre_job_details_fixed_') and f.endswith('.csv')]
            json_files = [f for f in os.listdir('.') if f.startswith('instahyre_job_details_fixed_') and f.endswith('.json')]
        
        if json_files:
            # Use most recent JSON file
            json_file = sorted(json_files)[-1]
            print(f"📁 Using JSON file: {json_file}")
            populator.populate_from_json(json_file)
        elif csv_files:
            # Use most recent CSV file
            csv_file = sorted(csv_files)[-1]
            print(f"📁 Using CSV file: {csv_file}")
            populator.populate_from_csv(csv_file)
        else:
            print("❌ No data files found. Please run the scraper first.")
            return
        
        # Show statistics
        populator.get_stats()
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")
    finally:
        populator.disconnect()

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        # Use specific file from command line
        db_config = {
            'host': 'localhost',
            'database': 'instahyre_jobs',
            'user': 'yash',
            'password': '',
            'port': 5432
        }
        populator = InstahyreDBPopulator(db_config)
        try:
            populator.connect()
            if os.path.exists('instahyre_database_schema_safe.sql'):
                populator.create_schema('instahyre_database_schema_safe.sql')
            populator.populate_from_json(sys.argv[1])
            populator.get_stats()
        finally:
            populator.disconnect()
    else:
        main()
