const express = require('express');
const { spawn } = require('child_process');
const cors = require('cors');
const helmet = require('helmet');
const rateLimit = require('express-rate-limit');
const { v4: uuidv4 } = require('uuid');
const fs = require('fs').promises;
const path = require('path');

const app = express();
const PORT = process.env.PORT || 3000;

// In-memory storage for job status (in production, use Redis or database)
const scrapingJobs = new Map();

// Middleware
app.use(helmet());
app.use(cors());
app.use(express.json());

// Rate limiting
const limiter = rateLimit({
    windowMs: 15 * 60 * 1000, // 15 minutes
    max: 10, // Limit each IP to 10 requests per windowMs
    message: 'Too many scraping requests, please try again later.'
});

app.use('/api/scrape', limiter);

// Helper function to execute Python scraper
function runScraper(jobId, startPage = 1, endPage = 5, jobsPerPage = 20) {
    return new Promise((resolve, reject) => {
        const pythonPath = 'python3';
        const scraperPath = path.join(__dirname, '..', 'playwright_instahyre_scraper.py');
        
        // Create a simple Python wrapper script for the API
        const wrapperScript = `
import asyncio
import sys
import json
from datetime import datetime
sys.path.append('${path.dirname(scraperPath)}')
from playwright_instahyre_scraper import PlaywrightInstahyreScraperAsync

async def main():
    try:
        scraper = PlaywrightInstahyreScraperAsync()
        results = await scraper.scrape_pages_efficiently_async(
            start_page=${startPage},
            end_page=${endPage},
            jobs_per_page=${jobsPerPage}
        )
        
        # Return results as JSON
        result = {
            "status": "completed",
            "timestamp": datetime.now().isoformat(),
            "pages_scraped": ${endPage - startPage + 1},
            "jobs_found": len(results) if results else 0,
            "results": results or []
        }
        print(json.dumps(result))
        
    except Exception as e:
        error_result = {
            "status": "error",
            "timestamp": datetime.now().isoformat(),
            "error": str(e)
        }
        print(json.dumps(error_result))

if __name__ == "__main__":
    asyncio.run(main())
`;

        // Write wrapper script temporarily
        const tempScript = path.join(__dirname, `temp_scraper_${jobId}.py`);
        
        fs.writeFile(tempScript, wrapperScript)
            .then(() => {
                const process = spawn(pythonPath, [tempScript]);
                let stdout = '';
                let stderr = '';

                process.stdout.on('data', (data) => {
                    stdout += data.toString();
                });

                process.stderr.on('data', (data) => {
                    stderr += data.toString();
                });

                process.on('close', (code) => {
                    // Clean up temp file
                    fs.unlink(tempScript).catch(console.error);
                    
                    if (code === 0) {
                        try {
                            const result = JSON.parse(stdout);
                            resolve(result);
                        } catch (e) {
                            resolve({
                                status: 'completed',
                                timestamp: new Date().toISOString(),
                                output: stdout,
                                error: stderr
                            });
                        }
                    } else {
                        reject({
                            status: 'error',
                            timestamp: new Date().toISOString(),
                            code,
                            error: stderr,
                            output: stdout
                        });
                    }
                });

                process.on('error', (err) => {
                    fs.unlink(tempScript).catch(console.error);
                    reject({
                        status: 'error',
                        timestamp: new Date().toISOString(),
                        error: err.message
                    });
                });
            })
            .catch(reject);
    });
}

// API Routes

// Health check
app.get('/api/health', (req, res) => {
    res.json({ 
        status: 'healthy', 
        timestamp: new Date().toISOString(),
        service: 'Instahyre Scraper API'
    });
});

// Start scraping job
app.post('/api/scrape/start', async (req, res) => {
    try {
        const { startPage = 1, endPage = 5, jobsPerPage = 20 } = req.body;
        
        // Validate parameters
        if (startPage < 1 || endPage < startPage || jobsPerPage < 1 || jobsPerPage > 50) {
            return res.status(400).json({
                error: 'Invalid parameters',
                details: 'startPage >= 1, endPage >= startPage, 1 <= jobsPerPage <= 50'
            });
        }

        const jobId = uuidv4();
        
        // Initialize job status
        scrapingJobs.set(jobId, {
            id: jobId,
            status: 'started',
            startPage,
            endPage,
            jobsPerPage,
            createdAt: new Date().toISOString(),
            updatedAt: new Date().toISOString()
        });

        // Start scraping in background
        runScraper(jobId, startPage, endPage, jobsPerPage)
            .then(result => {
                scrapingJobs.set(jobId, {
                    ...scrapingJobs.get(jobId),
                    status: result.status,
                    updatedAt: new Date().toISOString(),
                    result: result,
                    completedAt: new Date().toISOString()
                });
            })
            .catch(error => {
                scrapingJobs.set(jobId, {
                    ...scrapingJobs.get(jobId),
                    status: 'error',
                    updatedAt: new Date().toISOString(),
                    error: error,
                    completedAt: new Date().toISOString()
                });
            });

        res.json({
            jobId,
            status: 'started',
            message: 'Scraping job started successfully',
            parameters: { startPage, endPage, jobsPerPage },
            statusUrl: `/api/scrape/status/${jobId}`,
            timestamp: new Date().toISOString()
        });

    } catch (error) {
        res.status(500).json({
            error: 'Failed to start scraping job',
            details: error.message,
            timestamp: new Date().toISOString()
        });
    }
});

// Check job status
app.get('/api/scrape/status/:jobId', (req, res) => {
    const { jobId } = req.params;
    const job = scrapingJobs.get(jobId);

    if (!job) {
        return res.status(404).json({
            error: 'Job not found',
            jobId,
            timestamp: new Date().toISOString()
        });
    }

    res.json(job);
});

// Get job results
app.get('/api/scrape/results/:jobId', (req, res) => {
    const { jobId } = req.params;
    const job = scrapingJobs.get(jobId);

    if (!job) {
        return res.status(404).json({
            error: 'Job not found',
            jobId,
            timestamp: new Date().toISOString()
        });
    }

    if (job.status !== 'completed') {
        return res.status(400).json({
            error: 'Job not completed yet',
            currentStatus: job.status,
            jobId,
            timestamp: new Date().toISOString()
        });
    }

    res.json({
        jobId,
        results: job.result,
        metadata: {
            startPage: job.startPage,
            endPage: job.endPage,
            jobsPerPage: job.jobsPerPage,
            createdAt: job.createdAt,
            completedAt: job.completedAt
        }
    });
});

// List all jobs
app.get('/api/scrape/jobs', (req, res) => {
    const jobs = Array.from(scrapingJobs.values()).map(job => ({
        id: job.id,
        status: job.status,
        startPage: job.startPage,
        endPage: job.endPage,
        jobsPerPage: job.jobsPerPage,
        createdAt: job.createdAt,
        updatedAt: job.updatedAt,
        completedAt: job.completedAt || null
    }));

    res.json({
        total: jobs.length,
        jobs: jobs.sort((a, b) => new Date(b.createdAt) - new Date(a.createdAt))
    });
});

// Delete job
app.delete('/api/scrape/jobs/:jobId', (req, res) => {
    const { jobId } = req.params;
    
    if (scrapingJobs.has(jobId)) {
        scrapingJobs.delete(jobId);
        res.json({
            message: 'Job deleted successfully',
            jobId,
            timestamp: new Date().toISOString()
        });
    } else {
        res.status(404).json({
            error: 'Job not found',
            jobId,
            timestamp: new Date().toISOString()
        });
    }
});

// API Documentation
app.get('/api/docs', (req, res) => {
    res.json({
        service: 'Instahyre Scraper API',
        version: '1.0.0',
        endpoints: {
            'GET /api/health': 'Health check',
            'POST /api/scrape/start': 'Start a new scraping job',
            'GET /api/scrape/status/:jobId': 'Check job status',
            'GET /api/scrape/results/:jobId': 'Get job results',
            'GET /api/scrape/jobs': 'List all jobs',
            'DELETE /api/scrape/jobs/:jobId': 'Delete a job',
            'GET /api/docs': 'This documentation'
        },
        parameters: {
            'POST /api/scrape/start': {
                startPage: 'number (default: 1)',
                endPage: 'number (default: 5)', 
                jobsPerPage: 'number (default: 20, max: 50)'
            }
        },
        examples: {
            'Start scraping': {
                method: 'POST',
                url: '/api/scrape/start',
                body: {
                    startPage: 1,
                    endPage: 3,
                    jobsPerPage: 20
                }
            }
        }
    });
});

// Start server
app.listen(PORT, () => {
    console.log(`🚀 Instahyre Scraper API running on port ${PORT}`);
    console.log(`📖 API Documentation: http://localhost:${PORT}/api/docs`);
    console.log(`❤️  Health Check: http://localhost:${PORT}/api/health`);
});

module.exports = app;