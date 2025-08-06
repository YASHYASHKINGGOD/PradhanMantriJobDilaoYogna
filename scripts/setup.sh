#!/bin/bash

# Pradhan Mantri Job Dilao Yogna - Setup Script
# This script sets up the complete environment for the job scraper

set -e  # Exit on any error

echo "🇮🇳 Setting up Pradhan Mantri Job Dilao Yogna..."
echo "================================================="

# Check prerequisites
echo "📋 Checking prerequisites..."

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is required but not installed"
    exit 1
fi
echo "✅ Python 3 found: $(python3 --version)"

# Check Node.js
if ! command -v node &> /dev/null; then
    echo "❌ Node.js is required but not installed"
    exit 1
fi
echo "✅ Node.js found: $(node --version)"

# Check PostgreSQL
if ! command -v psql &> /dev/null; then
    echo "❌ PostgreSQL is required but not installed"
    exit 1
fi
echo "✅ PostgreSQL found: $(psql --version)"

# Install Python dependencies
echo ""
echo "🐍 Installing Python dependencies..."
pip3 install -r requirements.txt

# Install Playwright browsers
echo ""
echo "🎭 Installing Playwright browsers..."
python3 -m playwright install chromium
python3 -m playwright install-deps

# Install Node.js dependencies
echo ""
echo "📦 Installing Node.js dependencies..."
cd api
npm install
cd ..

# Setup database
echo ""
echo "🗄️ Setting up PostgreSQL database..."

# Create database if it doesn't exist
if ! psql -lqt | cut -d \| -f 1 | grep -qw instahyre_jobs; then
    echo "Creating database 'instahyre_jobs'..."
    createdb instahyre_jobs
else
    echo "Database 'instahyre_jobs' already exists"
fi

# Apply database schemas
echo "Applying database schemas..."
psql -d instahyre_jobs -f database/instahyre_database_schema_safe.sql
psql -d instahyre_jobs -f database/add_new_job_fields.sql
psql -d instahyre_jobs -f database/add_complete_instahyre_columns.sql

echo ""
echo "✅ Database setup completed successfully!"

# Verify setup
echo ""
echo "🔍 Verifying setup..."

# Test database connection
if psql -d instahyre_jobs -c "SELECT 1" &> /dev/null; then
    echo "✅ Database connection: OK"
else
    echo "❌ Database connection: FAILED"
    exit 1
fi

# Test Python imports
if python3 -c "from playwright.async_api import async_playwright; print('Playwright import: OK')" &> /dev/null; then
    echo "✅ Python dependencies: OK"
else
    echo "❌ Python dependencies: FAILED"
    exit 1
fi

# Test Node.js
if cd api && node -e "console.log('✅ Node.js dependencies: OK')" &> /dev/null; then
    echo "✅ Node.js dependencies: OK"
    cd ..
else
    echo "❌ Node.js dependencies: FAILED"
    exit 1
fi

echo ""
echo "🎉 Setup completed successfully!"
echo ""
echo "🚀 Quick Start:"
echo "   API Service:       cd api && npm run dev"
echo "   Direct Scraper:    cd scraper && python3 playwright_instahyre_scraper.py"
echo "   API Documentation: http://localhost:3000/api/docs"
echo ""
echo "📖 For complete documentation, see: docs/INSTAHYRE_SCRAPER_HANDOVER.md"
echo ""
echo "🙏 Happy job scraping! Made with ❤️ for the Indian job market"