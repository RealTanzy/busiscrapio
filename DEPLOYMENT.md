# Production Deployment Guide

## Quick Start

### Local Development
```bash
./setup.sh
./setup.sh --run
```

### Production Server (Linux)
```bash
# Set environment
export ENVIRONMENT=production

# Install with system dependencies
./setup.sh --install-deps

# Run in production mode
./setup.sh --run-production
```

### Docker Deployment
```bash
# Build and run with Docker Compose
docker-compose up -d

# Or build manually
docker build -t linkedin-scraper .
docker run -p 8501:8501 -v $(pwd)/.env:/app/.env linkedin-scraper
```

## Environment Variables

Create a `.env` file with the following variables:

```env
# Environment Configuration
ENVIRONMENT=production
PORT=8501
HOST=0.0.0.0

# Chrome Configuration
CHROME_HEADLESS=true
CHROME_NO_SANDBOX=true
CHROME_DISABLE_DEV_SHM_USAGE=true

# Logging
LOG_LEVEL=INFO
LOG_FILE=logs/app.log

# LinkedIn Configuration
LINKEDIN_EMAIL=your_email@example.com
LINKEDIN_PASSWORD=your_password

# Email Configuration
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your_email@gmail.com
SMTP_PASSWORD=your_app_password
```

## Production Server Requirements

### System Requirements
- Ubuntu 20.04+ or CentOS 8+
- Python 3.8+
- Chrome/Chromium browser
- 2GB+ RAM
- 10GB+ disk space

### Security Considerations
1. Use environment variables for sensitive data
2. Run behind a reverse proxy (nginx/Apache)
3. Enable HTTPS/SSL
4. Use a firewall to restrict access
5. Regular security updates

### Performance Optimization
1. Use a process manager (systemd, supervisor)
2. Set up log rotation
3. Monitor resource usage
4. Implement rate limiting

## Systemd Service (Linux Production)

Create `/etc/systemd/system/linkedin-scraper.service`:

```ini
[Unit]
Description=LinkedIn Scraper Application
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/opt/linkedin-scraper
Environment=PATH=/opt/linkedin-scraper/.venv/bin
ExecStart=/opt/linkedin-scraper/.venv/bin/streamlit run app.py --server.port 8501 --server.address 0.0.0.0 --server.headless true
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl enable linkedin-scraper
sudo systemctl start linkedin-scraper
```

## Nginx Reverse Proxy

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://localhost:8501;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_cache_bypass $http_upgrade;
    }
}
```

## Monitoring and Logs

### Log Files
- Application logs: `logs/app.log`
- Error logs: `logs/error.log`
- Access logs: Available through reverse proxy

### Health Check
- Endpoint: `http://localhost:8501/_stcore/health`
- Docker health check included

### Monitoring Tools
- Use tools like Prometheus + Grafana
- Monitor CPU, memory, and disk usage
- Set up alerts for failures

## Troubleshooting

### Common Issues

1. **Chrome not found**
   ```bash
   # Install Chrome on Ubuntu
   wget -q -O - https://dl.google.com/linux/linux_signing_key.pub | sudo apt-key add -
   echo "deb [arch=amd64] http://dl.google.com/linux/chrome/deb/ stable main" | sudo tee /etc/apt/sources.list.d/google-chrome.list
   sudo apt-get update
   sudo apt-get install google-chrome-stable
   ```

2. **Permission denied**
   ```bash
   chmod +x setup.sh
   ```

3. **Port already in use**
   ```bash
   # Change port in .env file
   PORT=8502
   ```

4. **Memory issues**
   - Increase system memory
   - Add swap space
   - Optimize Chrome options

## Support

For issues and support:
1. Check logs in `logs/` directory
2. Verify environment configuration
3. Test with minimal setup first
4. Check system resources
