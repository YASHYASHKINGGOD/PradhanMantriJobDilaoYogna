# Instahyre Scraper API

A Node.js REST API that triggers the Instahyre Product Manager Jobs Scraper and provides real-time status updates and results.

## Features

- 🚀 Trigger scraping jobs via API calls
- 📊 Real-time job status tracking
- 📋 Get scraping results in JSON format
- ⏱️ Background job execution
- 🛡️ Rate limiting and security headers
- 📖 Auto-generated API documentation

## Quick Start

### 1. Installation

```bash
cd instahyre-api
npm install
```

### 2. Setup Environment

```bash
cp .env.example .env
# Edit .env with your settings if needed
```

### 3. Start the API Server

```bash
# Development mode (with auto-restart)
npm run dev

# Production mode
npm start
```

The API will be available at `http://localhost:3000`

## API Endpoints

### 📖 Documentation
- `GET /api/docs` - Complete API documentation with examples

### 🏥 Health Check
- `GET /api/health` - Check if the API is running

### 🔄 Scraping Operations

#### Start Scraping Job
```bash
POST /api/scrape/start
```

**Request Body:**
```json
{
  "startPage": 1,
  "endPage": 5,
  "jobsPerPage": 20
}
```

**Response:**
```json
{
  "jobId": "uuid-here",
  "status": "started",
  "message": "Scraping job started successfully",
  "parameters": {
    "startPage": 1,
    "endPage": 5,
    "jobsPerPage": 20
  },
  "statusUrl": "/api/scrape/status/uuid-here",
  "timestamp": "2025-01-06T10:30:00.000Z"
}
```

#### Check Job Status
```bash
GET /api/scrape/status/:jobId
```

**Response:**
```json
{
  "id": "uuid-here",
  "status": "completed",
  "startPage": 1,
  "endPage": 5,
  "jobsPerPage": 20,
  "createdAt": "2025-01-06T10:30:00.000Z",
  "updatedAt": "2025-01-06T10:35:00.000Z",
  "completedAt": "2025-01-06T10:35:00.000Z",
  "result": { /* scraping results */ }
}
```

#### Get Job Results
```bash
GET /api/scrape/results/:jobId
```

#### List All Jobs
```bash
GET /api/scrape/jobs
```

#### Delete Job
```bash
DELETE /api/scrape/jobs/:jobId
```

## Usage Examples

### Using cURL

#### Start a scraping job:
```bash
curl -X POST http://localhost:3000/api/scrape/start \\
  -H "Content-Type: application/json" \\
  -d '{"startPage": 1, "endPage": 3, "jobsPerPage": 20}'
```

#### Check status:
```bash
curl http://localhost:3000/api/scrape/status/your-job-id-here
```

#### Get results:
```bash
curl http://localhost:3000/api/scrape/results/your-job-id-here
```

### Using JavaScript/Fetch

```javascript
// Start scraping
const response = await fetch('http://localhost:3000/api/scrape/start', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
  },
  body: JSON.stringify({
    startPage: 1,
    endPage: 5,
    jobsPerPage: 20
  })
});

const job = await response.json();
console.log('Job started:', job.jobId);

// Check status
const statusResponse = await fetch(`http://localhost:3000/api/scrape/status/${job.jobId}`);
const status = await statusResponse.json();
console.log('Job status:', status.status);

// Get results (when completed)
if (status.status === 'completed') {
  const resultsResponse = await fetch(`http://localhost:3000/api/scrape/results/${job.jobId}`);
  const results = await resultsResponse.json();
  console.log('Jobs found:', results.results.length);
}
```

## Job Status Values

- `started` - Job has been initiated
- `completed` - Job finished successfully
- `error` - Job encountered an error

## Parameters

### Scraping Parameters
- `startPage` (number): Starting page number (default: 1, minimum: 1)
- `endPage` (number): Ending page number (default: 5, must be >= startPage)
- `jobsPerPage` (number): Jobs to scrape per page (default: 20, max: 50)

## Rate Limiting

- **Limit:** 10 requests per 15 minutes per IP
- **Scope:** Applied only to `/api/scrape/*` endpoints
- **Response:** 429 status code when limit exceeded

## Error Handling

The API returns appropriate HTTP status codes:

- `200` - Success
- `400` - Bad Request (invalid parameters)
- `404` - Resource not found
- `429` - Too Many Requests (rate limit exceeded)
- `500` - Internal Server Error

## Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   API Client    │───▶│   Node.js API    │───▶│  Python Scraper │
│                 │    │                  │    │                 │
│  - HTTP Request │    │  - Job Queue     │    │  - Playwright   │
│  - Get Results  │    │  - Status Track  │    │  - Data Extract │
└─────────────────┘    │  - Result Store  │    │  - DB Save      │
                       └──────────────────┘    └─────────────────┘
```

## Development

### Project Structure
```
instahyre-api/
├── server.js          # Main API server
├── package.json       # Dependencies
├── .env.example       # Environment variables template
└── README.md         # This file
```

### Prerequisites
- Node.js 18+
- Python 3.x with required packages
- Playwright browsers installed
- PostgreSQL database running

### Testing

Access the API documentation at `http://localhost:3000/api/docs` for interactive testing.

## Production Deployment

1. **Install dependencies:**
   ```bash
   npm install --production
   ```

2. **Set environment variables:**
   ```bash
   export NODE_ENV=production
   export PORT=3000
   ```

3. **Start with PM2 (recommended):**
   ```bash
   npm install -g pm2
   pm2 start server.js --name instahyre-api
   ```

## Monitoring

- **Health Check:** `GET /api/health`
- **Job Listing:** `GET /api/scrape/jobs`
- **Logs:** Check console output or PM2 logs

## Security Features

- ✅ Helmet.js security headers
- ✅ CORS enabled
- ✅ Rate limiting
- ✅ Input validation
- ✅ Error handling

## Support

For issues or questions:
1. Check the API documentation at `/api/docs`
2. Review server logs
3. Verify Python scraper dependencies
4. Check PostgreSQL database connectivity

---

**Note:** This API runs the actual Python scraper in the background and saves data to the PostgreSQL database as configured in the original scraper setup.