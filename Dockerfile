FROM node:18-alpine

# Install Python and system dependencies
RUN apk add --no-cache python3 py3-pip postgresql-client

# Install Playwright dependencies
RUN apk add --no-cache \
    chromium \
    nss \
    freetype \
    freetype-dev \
    harfbuzz \
    ca-certificates \
    ttf-freefont

# Set working directory
WORKDIR /app

# Copy package files
COPY package.json requirements.txt ./
COPY api/package.json ./api/

# Install Node.js dependencies
RUN cd api && npm install --production

# Install Python dependencies
RUN pip3 install -r requirements.txt

# Install Playwright (use existing Chromium)
RUN python3 -m playwright install-deps
ENV PLAYWRIGHT_BROWSERS_PATH=/usr/bin/chromium-browser

# Copy application code
COPY . .

# Create non-root user
RUN adduser -D -s /bin/sh appuser
USER appuser

# Expose port
EXPOSE 3000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD node -e "require('http').get('http://localhost:3000/api/health', (res) => { process.exit(res.statusCode === 200 ? 0 : 1) }).on('error', () => process.exit(1))"

# Start command
CMD ["npm", "start"]