#!/bin/bash

# Pradhan Mantri Job Dilao Yogna - Production Deployment Script
# Deploys the application to production environment

set -e

echo "🚀 Deploying Pradhan Mantri Job Dilao Yogna to Production"
echo "========================================================"

# Configuration
APP_NAME="instahyre-api"
APP_DIR="/opt/pradhan-mantri-job-dilao-yogna"
USER="deploy"
DOMAIN="${DOMAIN:-your-domain.com}"

# Check if running as root
if [[ $EUID -eq 0 ]]; then
   echo "🔐 Running as root - setting up production environment"
   
   # Update system
   echo "📦 Updating system packages..."
   apt update && apt upgrade -y
   
   # Install prerequisites
   echo "🔧 Installing prerequisites..."
   apt install -y curl wget git nginx postgresql postgresql-contrib python3 python3-pip
   
   # Install Node.js 18
   curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
   apt install -y nodejs
   
   # Install PM2
   npm install -g pm2
   
   # Create deploy user
   if ! id "$USER" &>/dev/null; then
       echo "👤 Creating deploy user..."
       adduser --disabled-password --gecos "" $USER
       usermod -aG sudo $USER
   fi
   
   # Create app directory
   mkdir -p $APP_DIR
   chown $USER:$USER $APP_DIR
   
   echo "✅ System setup complete. Please run this script as user '$USER' to continue deployment."
   echo "   sudo -u $USER $0"
   exit 0
fi

# Application deployment (non-root)
echo "📥 Cloning/updating application..."

if [ ! -d "$APP_DIR" ]; then
    git clone https://github.com/YourUsername/PradhanMantriJobDilaoYogna.git $APP_DIR
else
    cd $APP_DIR
    git pull origin main
fi

cd $APP_DIR

# Install dependencies
echo "📦 Installing dependencies..."
pip3 install -r requirements.txt
python3 -m playwright install chromium

cd api
npm install --production
cd ..

# Setup database
echo "🗄️ Setting up database..."
sudo -u postgres createdb instahyre_jobs || true
sudo -u postgres psql -d instahyre_jobs -f database/instahyre_database_schema_safe.sql
sudo -u postgres psql -d instahyre_jobs -f database/add_new_job_fields.sql
sudo -u postgres psql -d instahyre_jobs -f database/add_complete_instahyre_columns.sql

# Configure environment
echo "⚙️ Configuring environment..."
cd api
cp .env.example .env

# Update .env for production
cat > .env << EOF
NODE_ENV=production
PORT=3000
PYTHON_PATH=/usr/bin/python3
RATE_LIMIT_WINDOW_MS=900000
RATE_LIMIT_MAX_REQUESTS=10
DEFAULT_START_PAGE=1
DEFAULT_END_PAGE=10
DEFAULT_JOBS_PER_PAGE=20
MAX_JOBS_PER_PAGE=50
EOF

# Start with PM2
echo "🚀 Starting application with PM2..."
pm2 stop $APP_NAME || true
pm2 delete $APP_NAME || true
pm2 start server.js --name $APP_NAME
pm2 save

# Configure PM2 to start on boot
pm2 startup || true

# Configure Nginx
echo "🌐 Configuring Nginx..."
sudo tee /etc/nginx/sites-available/$APP_NAME > /dev/null << EOF
server {
    listen 80;
    server_name $DOMAIN;

    location / {
        proxy_pass http://localhost:3000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade \$http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        proxy_cache_bypass \$http_upgrade;
        proxy_read_timeout 300s;
        proxy_connect_timeout 75s;
    }
}
EOF

# Enable site
sudo ln -sf /etc/nginx/sites-available/$APP_NAME /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx

# Setup SSL with Let's Encrypt
echo "🔒 Setting up SSL certificate..."
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d $DOMAIN --non-interactive --agree-tos --email admin@$DOMAIN || true

# Setup monitoring cron job
echo "📊 Setting up monitoring..."
crontab -l 2>/dev/null | grep -v "health-check" > temp_cron || true
echo "*/5 * * * * curl -f http://localhost:3000/api/health >/dev/null 2>&1 || pm2 restart $APP_NAME" >> temp_cron
crontab temp_cron
rm temp_cron

# Setup backup cron job
echo "💾 Setting up database backups..."
mkdir -p ~/backups
crontab -l 2>/dev/null | grep -v "pg_dump" > temp_cron || true
echo "0 2 * * * pg_dump instahyre_jobs | gzip > ~/backups/instahyre_backup_\$(date +\\%Y\\%m\\%d_\\%H\\%M\\%S).sql.gz" >> temp_cron
echo "0 3 * * * find ~/backups -name '*.gz' -mtime +30 -delete" >> temp_cron
crontab temp_cron
rm temp_cron

echo ""
echo "🎉 Deployment completed successfully!"
echo ""
echo "📊 Service Status:"
pm2 status
echo ""
echo "🌐 Your API is available at:"
echo "   HTTP:  http://$DOMAIN/api/docs"
echo "   HTTPS: https://$DOMAIN/api/docs"
echo ""
echo "📖 Useful commands:"
echo "   pm2 status              # Check application status"
echo "   pm2 logs $APP_NAME      # View logs"
echo "   pm2 restart $APP_NAME   # Restart application"
echo "   sudo nginx -t           # Test Nginx configuration"
echo "   sudo systemctl status nginx  # Check Nginx status"
echo ""
echo "🎯 Next steps:"
echo "   1. Update DNS records to point to this server"
echo "   2. Test the API endpoints"
echo "   3. Setup monitoring and alerting"
echo "   4. Configure regular scraping schedules"