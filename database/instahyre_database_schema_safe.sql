-- Instahyre Jobs Database Schema (SAFE VERSION - No DROP statements)
-- PostgreSQL implementation with companies and jobs tables

-- Companies table to store company-level information
CREATE TABLE IF NOT EXISTS companies (
    company_id SERIAL PRIMARY KEY,
    company_name VARCHAR(255) NOT NULL UNIQUE,
    about_company TEXT,
    company_size VARCHAR(100),
    benefits TEXT,
    why_work_here TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Jobs table to store job-specific information
CREATE TABLE IF NOT EXISTS instahyre_jobs (
    job_id INTEGER PRIMARY KEY,
    company_id INTEGER REFERENCES companies(company_id),
    company_name VARCHAR(255) NOT NULL, -- Denormalized for easier queries
    job_title VARCHAR(255) NOT NULL,
    team VARCHAR(100) NOT NULL, -- Product Management, Backend, Frontend, etc.
    location VARCHAR(100),
    experience_required VARCHAR(50),
    job_url TEXT UNIQUE,
    job_description TEXT,
    requirements TEXT,
    interview_process TEXT,
    tech_stack TEXT,
    function_category TEXT, -- Software Engineering → Backend Development
    job_skills TEXT, -- Skills from job description
    scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for better query performance
CREATE INDEX IF NOT EXISTS idx_companies_name ON companies(company_name);
CREATE INDEX IF NOT EXISTS idx_jobs_company_id ON instahyre_jobs(company_id);
CREATE INDEX IF NOT EXISTS idx_jobs_team ON instahyre_jobs(team);
CREATE INDEX IF NOT EXISTS idx_jobs_location ON instahyre_jobs(location);
CREATE INDEX IF NOT EXISTS idx_jobs_experience ON instahyre_jobs(experience_required);

-- Create a function to automatically update the updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Drop triggers if they exist (to avoid errors on re-creation)
DROP TRIGGER IF EXISTS update_companies_updated_at ON companies;
DROP TRIGGER IF EXISTS update_jobs_updated_at ON instahyre_jobs;

-- Create triggers to automatically update updated_at timestamp
CREATE TRIGGER update_companies_updated_at 
    BEFORE UPDATE ON companies 
    FOR EACH ROW 
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_jobs_updated_at 
    BEFORE UPDATE ON instahyre_jobs 
    FOR EACH ROW 
    EXECUTE FUNCTION update_updated_at_column();

-- Add comments for documentation
COMMENT ON TABLE companies IS 'Stores company-level information from Instahyre';
COMMENT ON TABLE instahyre_jobs IS 'Stores individual job postings with team categorization';
COMMENT ON COLUMN instahyre_jobs.team IS 'Job category: Product Management, Backend, Frontend, Data Science, etc.';
COMMENT ON COLUMN instahyre_jobs.job_id IS 'Original Instahyre job ID from the job URL';
