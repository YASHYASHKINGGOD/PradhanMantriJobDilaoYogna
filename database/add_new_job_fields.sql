-- Add new columns to instahyre_jobs table for better categorization
-- This script adds overview, responsibilities, and raw_job_description fields

-- Add job_overview column
ALTER TABLE instahyre_jobs 
ADD COLUMN IF NOT EXISTS job_overview TEXT;

-- Add responsibilities column
ALTER TABLE instahyre_jobs 
ADD COLUMN IF NOT EXISTS responsibilities TEXT;

-- Add raw_job_description column to store the complete unprocessed job description
ALTER TABLE instahyre_jobs 
ADD COLUMN IF NOT EXISTS raw_job_description TEXT;

-- Add comment descriptions for the new columns
COMMENT ON COLUMN instahyre_jobs.job_overview IS 'Brief overview or summary of the job position';
COMMENT ON COLUMN instahyre_jobs.responsibilities IS 'List of job responsibilities extracted from the description';
COMMENT ON COLUMN instahyre_jobs.raw_job_description IS 'Complete raw text of the job description including all sections';
