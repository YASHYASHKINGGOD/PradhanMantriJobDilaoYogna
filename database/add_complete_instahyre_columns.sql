-- Complete column update for Instahyre database to match all scraped data fields
-- This script adds all missing columns from the scraper output

-- Add missing columns to instahyre_jobs table
ALTER TABLE instahyre_jobs 
ADD COLUMN IF NOT EXISTS full_text TEXT,
ADD COLUMN IF NOT EXISTS page_number INTEGER,
ADD COLUMN IF NOT EXISTS page_position INTEGER;

-- Add missing columns to companies table (if needed)
ALTER TABLE companies
ADD COLUMN IF NOT EXISTS interview_process TEXT;

-- Move interview_process from jobs to companies if needed (optional)
-- UPDATE companies c
-- SET interview_process = j.interview_process
-- FROM instahyre_jobs j
-- WHERE c.company_id = j.company_id
-- AND j.interview_process IS NOT NULL AND j.interview_process != '';

-- Add comments for documentation
COMMENT ON COLUMN instahyre_jobs.full_text IS 'Complete raw HTML/text content from the job posting page';
COMMENT ON COLUMN instahyre_jobs.page_number IS 'Page number where the job was found during scraping';
COMMENT ON COLUMN instahyre_jobs.page_position IS 'Position of the job on the page (1-20)';

-- Create additional indexes for the new columns if needed
CREATE INDEX IF NOT EXISTS idx_jobs_page_number ON instahyre_jobs(page_number);
CREATE INDEX IF NOT EXISTS idx_jobs_page_position ON instahyre_jobs(page_position);

-- View current table structure
SELECT 
    column_name,
    data_type,
    character_maximum_length,
    is_nullable
FROM 
    information_schema.columns
WHERE 
    table_name = 'instahyre_jobs'
ORDER BY 
    ordinal_position;
