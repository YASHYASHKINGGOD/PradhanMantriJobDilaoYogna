# 📡 API Documentation

Complete reference for the Pradhan Mantri Job Dilao Yogna REST API.

## Base URL
```
Development: http://localhost:3000
Production:  https://your-domain.com
```

## Authentication
Currently, no authentication is required. Rate limiting applies:
- **Limit:** 10 requests per 15 minutes per IP
- **Scope:** `/api/scrape/*` endpoints only

## Content Type
All requests and responses use `application/json` unless specified otherwise.

---

## 🚀 Core Endpoints

### 1. Start Scraping Job

**Endpoint:** `POST /api/scrape/start`

**Description:** Initiates a new scraping job to extract Product Manager jobs from Instahyre.

**Request Body:**
```json
{
  "startPage": 1,
  "endPage": 5,
  "jobsPerPage": 20
}
```

**Parameters:**
- `startPage` (number, optional): Starting page number (default: 1, minimum: 1)
- `endPage` (number, optional): Ending page number (default: 5, must be >= startPage)
- `jobsPerPage` (number, optional): Jobs to scrape per page (default: 20, maximum: 50)

**Response:**
```json
{
  "jobId": "550e8400-e29b-41d4-a716-446655440000",
  "status": "started",
  "message": "Scraping job started successfully",
  "parameters": {
    "startPage": 1,
    "endPage": 5,
    "jobsPerPage": 20
  },
  "statusUrl": "/api/scrape/status/550e8400-e29b-41d4-a716-446655440000",
  "timestamp": "2025-01-06T10:30:00.000Z"
}
```

**Status Codes:**
- `200 OK`: Job started successfully
- `400 Bad Request`: Invalid parameters
- `429 Too Many Requests`: Rate limit exceeded

---

### 2. Check Job Status

**Endpoint:** `GET /api/scrape/status/:jobId`

**Description:** Check the current status of a scraping job.

**Parameters:**
- `jobId` (string): UUID of the scraping job

**Response (In Progress):**
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "started",
  "startPage": 1,
  "endPage": 5,
  "jobsPerPage": 20,
  "createdAt": "2025-01-06T10:30:00.000Z",
  "updatedAt": "2025-01-06T10:30:00.000Z"
}
```

**Response (Completed):**
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "completed",
  "startPage": 1,
  "endPage": 5,
  "jobsPerPage": 20,
  "createdAt": "2025-01-06T10:30:00.000Z",
  "updatedAt": "2025-01-06T10:35:00.000Z",
  "completedAt": "2025-01-06T10:35:00.000Z",
  "result": {
    "status": "completed",
    "timestamp": "2025-01-06T10:35:00.000Z",
    "pages_scraped": 5,
    "jobs_found": 87
  }
}
```

**Status Codes:**
- `200 OK`: Job status retrieved successfully  
- `404 Not Found`: Job ID not found

---

### 3. Get Job Results

**Endpoint:** `GET /api/scrape/results/:jobId`

**Description:** Retrieve the results of a completed scraping job.

**Parameters:**
- `jobId` (string): UUID of the scraping job

**Response:**
```json
{
  "jobId": "550e8400-e29b-41d4-a716-446655440000",
  "results": {
    "status": "completed",
    "timestamp": "2025-01-06T10:35:00.000Z",
    "pages_scraped": 5,
    "jobs_found": 87,
    "results": [
      {
        "job_url": "https://www.instahyre.com/job/378883-sr-product-manager-b2b-ai-at-gobblecube-gurgaon/",
        "job_title": "Sr. Product Manager - B2B & AI",
        "company_name": "GobbleCube",
        "location": "Gurgaon",
        "experience": "5-8 Years",
        "requirements": "5-8 years of experience as a Product Manager...",
        "tech_stack": ["Python", "AI", "Machine Learning"],
        "scraped_at": "2025-01-06T10:33:00.000Z"
      }
      // ... more jobs
    ]
  },
  "metadata": {
    "startPage": 1,
    "endPage": 5,
    "jobsPerPage": 20,
    "createdAt": "2025-01-06T10:30:00.000Z",
    "completedAt": "2025-01-06T10:35:00.000Z"
  }
}
```

**Status Codes:**
- `200 OK`: Results retrieved successfully
- `400 Bad Request`: Job not completed yet
- `404 Not Found`: Job ID not found

---

### 4. List All Jobs

**Endpoint:** `GET /api/scrape/jobs`

**Description:** Get a list of all scraping jobs with their current status.

**Response:**
```json
{
  "total": 3,
  "jobs": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "status": "completed",
      "startPage": 1,
      "endPage": 5,
      "jobsPerPage": 20,
      "createdAt": "2025-01-06T10:30:00.000Z",
      "updatedAt": "2025-01-06T10:35:00.000Z",
      "completedAt": "2025-01-06T10:35:00.000Z"
    },
    {
      "id": "550e8400-e29b-41d4-a716-446655440001",
      "status": "started",
      "startPage": 6,
      "endPage": 10,
      "jobsPerPage": 20,
      "createdAt": "2025-01-06T11:00:00.000Z",
      "updatedAt": "2025-01-06T11:00:00.000Z",
      "completedAt": null
    }
  ]
}
```

**Status Codes:**
- `200 OK`: Job list retrieved successfully

---

### 5. Delete Job

**Endpoint:** `DELETE /api/scrape/jobs/:jobId`

**Description:** Delete a scraping job and its associated data from memory.

**Parameters:**
- `jobId` (string): UUID of the scraping job

**Response:**
```json
{
  "message": "Job deleted successfully",
  "jobId": "550e8400-e29b-41d4-a716-446655440000",
  "timestamp": "2025-01-06T12:00:00.000Z"
}
```

**Status Codes:**
- `200 OK`: Job deleted successfully
- `404 Not Found`: Job ID not found

---

## 🔧 Utility Endpoints

### Health Check

**Endpoint:** `GET /api/health`

**Description:** Check if the API service is running and healthy.

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2025-01-06T10:30:00.000Z",
  "service": "Instahyre Scraper API"
}
```

### API Documentation

**Endpoint:** `GET /api/docs`

**Description:** Get interactive API documentation with examples.

**Response:**
```json
{
  "service": "Instahyre Scraper API",
  "version": "1.0.0",
  "endpoints": {
    "GET /api/health": "Health check",
    "POST /api/scrape/start": "Start a new scraping job",
    // ... complete endpoint list
  },
  "examples": {
    "Start scraping": {
      "method": "POST",
      "url": "/api/scrape/start",
      "body": {
        "startPage": 1,
        "endPage": 3,
        "jobsPerPage": 20
      }
    }
  }
}
```

---

## 📊 Job Status Values

- `started`: Job has been initiated and is running
- `completed`: Job finished successfully with results
- `error`: Job encountered an error during execution

---

## 🚨 Error Handling

All error responses follow this format:

```json
{
  "error": "Error description",
  "details": "Additional error information",
  "timestamp": "2025-01-06T10:30:00.000Z"
}
```

### Common HTTP Status Codes

- `200 OK`: Request successful
- `400 Bad Request`: Invalid request parameters
- `404 Not Found`: Resource not found
- `429 Too Many Requests`: Rate limit exceeded
- `500 Internal Server Error`: Server error occurred

---

## 📝 Usage Examples

### cURL Examples

**Start a scraping job:**
```bash
curl -X POST http://localhost:3000/api/scrape/start \
  -H "Content-Type: application/json" \
  -d '{"startPage": 1, "endPage": 3, "jobsPerPage": 20}'
```

**Check job status:**
```bash
curl http://localhost:3000/api/scrape/status/your-job-id-here
```

**Get results:**
```bash
curl http://localhost:3000/api/scrape/results/your-job-id-here
```

### JavaScript/Fetch Examples

```javascript
// Start scraping
const startResponse = await fetch('http://localhost:3000/api/scrape/start', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ startPage: 1, endPage: 5, jobsPerPage: 20 })
});
const job = await startResponse.json();

// Poll for completion
let status;
do {
  await new Promise(resolve => setTimeout(resolve, 5000)); // Wait 5 seconds
  const statusResponse = await fetch(`http://localhost:3000/api/scrape/status/${job.jobId}`);
  status = await statusResponse.json();
} while (status.status === 'started');

// Get results
if (status.status === 'completed') {
  const resultsResponse = await fetch(`http://localhost:3000/api/scrape/results/${job.jobId}`);
  const results = await resultsResponse.json();
  console.log(`Found ${results.results.jobs_found} jobs!`);
}
```

### Python/Requests Examples

```python
import requests
import time

# Start scraping
response = requests.post('http://localhost:3000/api/scrape/start', json={
    'startPage': 1,
    'endPage': 5,
    'jobsPerPage': 20
})
job = response.json()

# Wait for completion
while True:
    status_response = requests.get(f"http://localhost:3000/api/scrape/status/{job['jobId']}")
    status = status_response.json()
    
    if status['status'] == 'completed':
        break
    elif status['status'] == 'error':
        print(f"Job failed: {status}")
        break
    
    time.sleep(10)  # Wait 10 seconds

# Get results
results_response = requests.get(f"http://localhost:3000/api/scrape/results/{job['jobId']}")
results = results_response.json()
print(f"Found {results['results']['jobs_found']} jobs!")
```

---

## 🔒 Rate Limiting

The API implements rate limiting to ensure fair usage and prevent abuse:

- **Window:** 15 minutes (900,000 ms)
- **Limit:** 10 requests per window per IP address  
- **Scope:** Only `/api/scrape/*` endpoints are rate limited
- **Headers:** Rate limit information is included in response headers

**Rate Limit Headers:**
```
X-RateLimit-Limit: 10
X-RateLimit-Remaining: 7
X-RateLimit-Reset: 1641481200
```

When rate limit is exceeded:
```json
{
  "error": "Too many scraping requests, please try again later.",
  "retryAfter": 900
}
```

---

## 🎯 Best Practices

### 1. Polling for Results
- Use reasonable polling intervals (5-10 seconds)
- Implement exponential backoff for failed requests
- Set maximum polling duration to avoid infinite loops

### 2. Error Handling
- Always check response status codes
- Implement retry logic for transient errors
- Handle rate limiting gracefully

### 3. Resource Management
- Delete completed jobs when no longer needed
- Monitor job list size in long-running applications
- Use appropriate page ranges to avoid overwhelming the system

### 4. Performance
- Batch multiple page ranges instead of single pages
- Use reasonable `jobsPerPage` values (10-30)
- Consider the time required for larger page ranges

---

For more detailed information, see the [Complete Handover Documentation](INSTAHYRE_SCRAPER_HANDOVER.md).