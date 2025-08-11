#!/bin/bash

# Production-ready setup script for LinkedIn Scraper
# Supports multiple environments: local development, staging, and production

set -e  # Exit on any error

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Detect environment
ENVIRONMENT=${ENVIRONMENT:-"development"}
PORT=${PORT:-8501}
HOST=${HOST:-"localhost"}

print_info "Setting up LinkedIn Scraper for environment: $ENVIRONMENT"

# Check if running as root (production servers)
if [ "$EUID" -eq 0 ]; then
    print_warning "Running as root. Consider using a non-root user for security."
    SUDO_CMD=""
else
    SUDO_CMD="sudo"
fi

# Function to detect OS
detect_os() {
    if [[ "$OSTYPE" == "linux-gnu"* ]]; then
        echo "linux"
    elif [[ "$OSTYPE" == "darwin"* ]]; then
        echo "macos"
    elif [[ "$OSTYPE" == "cygwin" ]] || [[ "$OSTYPE" == "msys" ]] || [[ "$OSTYPE" == "win32" ]]; then
        echo "windows"
    else
        echo "unknown"
    fi
}

OS=$(detect_os)
print_info "Detected OS: $OS"

# Install system dependencies based on OS
install_system_dependencies() {
    print_info "Installing system dependencies..."
    
    case $OS in
        "linux")
            # Update package list
            $SUDO_CMD apt-get update -y
            
            # Install essential packages
            $SUDO_CMD apt-get install -y \
                python3 \
                python3-pip \
                python3-venv \
                python3-dev \
                wget \
                curl \
                unzip \
                xvfb \
                chromium-browser \
                chromium-chromedriver \
                fonts-liberation \
                libasound2 \
                libatk-bridge2.0-0 \
                libdrm2 \
                libxcomposite1 \
                libxdamage1 \
                libxrandr2 \
                libgbm1 \
                libxss1 \
                libnss3
            ;;
        "macos")
            # Check for Homebrew
            if ! command -v brew >/dev/null 2>&1; then
                print_error "Homebrew not found. Please install Homebrew first:"
                print_info "Visit: https://brew.sh/"
                exit 1
            fi
            
            # Install Python and Chrome
            brew update
            brew install python@3.11 || true
            brew install --cask google-chrome || true
            
            # Fix SSL certificate issues on macOS
            print_info "Fixing SSL certificate issues..."
            brew install ca-certificates || true
            
            # Update SSL certificates for Python
            if [ -f "/Applications/Python 3.11/Install Certificates.command" ]; then
                /Applications/Python\ 3.11/Install\ Certificates.command || true
            elif [ -f "/Applications/Python 3.13/Install Certificates.command" ]; then
                /Applications/Python\ 3.13/Install\ Certificates.command || true
            fi
            ;;
        *)
            print_warning "Unsupported OS for automatic dependency installation"
            ;;
    esac
}

# Check Python version
check_python() {
    print_info "Checking Python installation..."
    
    if command -v python3 >/dev/null 2>&1; then
        PYTHON_VERSION=$(python3 --version 2>&1 | cut -d' ' -f2)
        print_success "Python $PYTHON_VERSION found"
        PYTHON_CMD="python3"
    elif command -v python >/dev/null 2>&1; then
        PYTHON_VERSION=$(python --version 2>&1 | cut -d' ' -f2)
        if [[ $PYTHON_VERSION == 3.* ]]; then
            print_success "Python $PYTHON_VERSION found"
            PYTHON_CMD="python"
        else
            print_error "Python 3.x required, found Python $PYTHON_VERSION"
            exit 1
        fi
    else
        print_error "Python not found. Please install Python 3.8 or higher"
        exit 1
    fi
}

# Create virtual environment
setup_virtual_environment() {
    print_info "Setting up virtual environment..."
    
    if [ ! -d ".venv" ]; then
        $PYTHON_CMD -m venv .venv
        print_success "Virtual environment created"
    else
        print_info "Virtual environment already exists"
    fi
    
    # Activate virtual environment
    source .venv/bin/activate
    
    # Upgrade pip and setuptools
    print_info "Upgrading pip and setuptools..."
    .venv/bin/python -m pip install --upgrade pip setuptools wheel
}

# Install Python dependencies
install_python_dependencies() {
    print_info "Installing Python dependencies..."
    
    # Make sure we're in virtual environment
    if [[ "$VIRTUAL_ENV" == "" ]]; then
        source .venv/bin/activate
    fi
    
    # Install requirements
    if [ -f "requirements.txt" ]; then
        pip install -r requirements.txt
    else
        print_error "requirements.txt not found"
        exit 1
    fi
    
    # Install additional production dependencies
    print_info "Installing additional dependencies..."
    pip install selenium webdriver-manager gunicorn
    
    # Install undetected-chromedriver with architecture fix for macOS
    if [ "$OS" = "macos" ]; then
        print_info "Installing undetected-chromedriver for macOS..."
        
        # Clear any existing undetected_chromedriver cache (more comprehensive)
        print_info "Clearing all Chrome driver cache and binaries..."
        rm -rf ~/Library/Application\ Support/undetected_chromedriver/ 2>/dev/null || true
        rm -rf ~/.cache/selenium/ 2>/dev/null || true
        rm -rf ~/.wdm/ 2>/dev/null || true
        rm -rf /tmp/chromedriver* 2>/dev/null || true
        
        # Remove any cached chromedriver binaries
        find ~ -name "*chromedriver*" -type f -path "*/Library/*" -delete 2>/dev/null || true
        find ~ -name "*chromedriver*" -type f -path "*/.cache/*" -delete 2>/dev/null || true
        
        # Force complete removal and reinstall
        pip uninstall -y undetected-chromedriver 2>/dev/null || true
        pip uninstall -y selenium 2>/dev/null || true
        pip uninstall -y webdriver-manager 2>/dev/null || true
        
        # Clear pip cache
        pip cache purge 2>/dev/null || true
        
        # Reinstall everything with no cache
        pip install --no-cache-dir --force-reinstall selenium
        pip install --no-cache-dir --force-reinstall webdriver-manager
        pip install --no-cache-dir --force-reinstall undetected-chromedriver
        
        print_info "Installing SSL certificate support..."
        pip install --upgrade certifi
        pip install --upgrade urllib3
        pip install --upgrade requests[security]
    else
        pip install undetected-chromedriver
    fi
    
    print_success "Python dependencies installed"
}

# Setup Chrome/Chromium for different environments
setup_chrome() {
    print_info "Setting up Chrome/Chromium..."
    
    case $OS in
        "linux")
            # For production servers, ensure Chrome is accessible
            if [ "$ENVIRONMENT" = "production" ]; then
                # Create symlink for chrome if needed
                if [ ! -f "/usr/bin/google-chrome" ] && [ -f "/usr/bin/chromium-browser" ]; then
                    $SUDO_CMD ln -sf /usr/bin/chromium-browser /usr/bin/google-chrome
                fi
            fi
            ;;
        "macos")
            # Fix Chrome driver architecture issues on macOS
            print_info "Fixing Chrome driver architecture issues for macOS..."
            
            # Detect architecture
            ARCH=$(uname -m)
            print_info "Detected architecture: $ARCH"
            
            # Clear ALL Chrome driver cache locations
            print_info "Clearing all Chrome driver cache..."
            rm -rf ~/Library/Application\ Support/undetected_chromedriver/ 2>/dev/null || true
            rm -rf ~/.cache/selenium/ 2>/dev/null || true
            rm -rf ~/.cache/chromedriver/ 2>/dev/null || true
            rm -rf ~/.wdm/ 2>/dev/null || true
            rm -rf /tmp/chromedriver* 2>/dev/null || true
            
            # Force remove any existing chromedriver binaries in common locations
            find ~/Library -name "*chromedriver*" -type f -delete 2>/dev/null || true
            find ~/.cache -name "*chromedriver*" -type f -delete 2>/dev/null || true
            find /tmp -name "*chromedriver*" -type f -delete 2>/dev/null || true
            
            # Ensure Chrome is installed
            if ! command -v "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" >/dev/null 2>&1; then
                print_warning "Google Chrome not found. Installing via Homebrew..."
                brew install --cask google-chrome || true
            fi
            
            # Get Chrome version to download matching driver
            if [ -f "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" ]; then
                CHROME_VERSION=$(/Applications/Google\ Chrome.app/Contents/MacOS/Google\ Chrome --version | cut -d' ' -f3 | cut -d'.' -f1-3)
                print_info "Chrome version detected: $CHROME_VERSION"
            fi
            
            print_success "Chrome setup completed for macOS"
            ;;
    esac
}

# Create necessary directories
create_directories() {
    print_info "Creating necessary directories..."
    mkdir -p logs
    mkdir -p data
    mkdir -p temp
    print_success "Directories created"
}

# Fix SSL certificate issues
fix_ssl_certificates() {
    if [ "$OS" = "macos" ]; then
        print_info "Fixing SSL certificate issues for macOS..."
        
        # Install certificates to the Python installation
        if command -v python3 >/dev/null 2>&1; then
            PYTHON_PATH=$(python3 -c "import ssl; print(ssl.get_default_verify_paths().cafile)")
            if [ ! -f "$PYTHON_PATH" ]; then
                print_info "Installing SSL certificates..."
                
                # Try to run the Install Certificates command
                for version in "3.13" "3.12" "3.11" "3.10" "3.9"; do
                    if [ -f "/Applications/Python ${version}/Install Certificates.command" ]; then
                        print_info "Running Install Certificates for Python ${version}..."
                        bash "/Applications/Python ${version}/Install Certificates.command" || true
                        break
                    fi
                done
                
                # Alternative: manually update certificates
                if [ -d ".venv" ]; then
                    source .venv/bin/activate
                    python3 -m pip install --upgrade certifi
                    
                    # Set SSL certificate path
                    CERT_PATH=$(python3 -m certifi)
                    if [ -f "$CERT_PATH" ]; then
                        export SSL_CERT_FILE="$CERT_PATH"
                        export REQUESTS_CA_BUNDLE="$CERT_PATH"
                        print_success "SSL certificates configured"
                    fi
                fi
            fi
        fi
    fi
}

# Set environment variables for production
setup_environment() {
    print_info "Setting up environment configuration..."
    
    # Create .env file if it doesn't exist
    if [ ! -f ".env" ]; then
        if [ -f ".env.example" ]; then
            cp .env.example .env
            print_warning "Created .env from .env.example. Please update with your actual values."
        else
            # Get SSL certificate path for macOS
            SSL_CERT_PATH=""
            if [ "$OS" = "macos" ] && [ -d ".venv" ]; then
                source .venv/bin/activate
                SSL_CERT_PATH=$(python3 -m certifi 2>/dev/null || echo "")
            fi
            
            cat > .env << EOF
# Environment Configuration
ENVIRONMENT=$ENVIRONMENT
PORT=$PORT
HOST=$HOST

# Chrome Configuration
CHROME_HEADLESS=true
CHROME_NO_SANDBOX=true
CHROME_DISABLE_DEV_SHM_USAGE=true

# SSL Configuration (for macOS)
SSL_CERT_FILE=$SSL_CERT_PATH
REQUESTS_CA_BUNDLE=$SSL_CERT_PATH

# Logging
LOG_LEVEL=INFO
LOG_FILE=logs/app.log

# LinkedIn Configuration (update these)
LINKEDIN_EMAIL=your_email@example.com
LINKEDIN_PASSWORD=your_password

# Email Configuration (update these)
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your_email@gmail.com
SMTP_PASSWORD=your_app_password
EOF
            print_warning "Created .env file. Please update with your actual values."
        fi
    fi
}

# Main installation process
main() {
    print_info "Starting LinkedIn Scraper setup..."
    
    # Install system dependencies if not in development
    if [ "$ENVIRONMENT" != "development" ] || [ "$1" = "--install-deps" ]; then
        install_system_dependencies
    fi
    
    check_python
    setup_virtual_environment
    install_python_dependencies
    fix_ssl_certificates
    setup_chrome
    create_directories
    setup_environment
    
    print_success "Setup completed successfully!"
    
    # Display next steps
    echo ""
    print_info "Next steps:"
    echo "1. Update the .env file with your actual configuration"
    echo "2. Activate the virtual environment: source .venv/bin/activate"
    
    if [ "$ENVIRONMENT" = "production" ]; then
        echo "3. For production, run: gunicorn -w 1 -b 0.0.0.0:$PORT --timeout 0 app:app"
        echo "   Or use: ./setup.sh --run-production"
    else
        echo "3. Run the application: streamlit run app.py"
        echo "   Or use: ./setup.sh --run"
    fi
    echo ""
}

# Function to open browser
open_browser() {
    local url="http://$HOST:$PORT"
    print_info "Opening browser at $url..."
    
    # Wait a moment for the server to start
    sleep 3
    
    case $OS in
        "macos")
            open "$url"
            ;;
        "linux")
            if command -v xdg-open >/dev/null 2>&1; then
                xdg-open "$url"
            elif command -v firefox >/dev/null 2>&1; then
                firefox "$url" &
            elif command -v google-chrome >/dev/null 2>&1; then
                google-chrome "$url" &
            fi
            ;;
        "windows")
            start "$url"
            ;;
    esac
}

# Handle command line arguments
case "$1" in
    "--run")
        if [ -f ".venv/bin/activate" ]; then
            source .venv/bin/activate
        fi
        
        # Export SSL certificate paths from .env file if they exist
        if [ -f ".env" ]; then
            export $(grep -v '^#' .env | grep 'SSL_CERT_FILE\|REQUESTS_CA_BUNDLE' | xargs)
        fi
        
        if [ -f "app.py" ]; then
            print_info "Starting Streamlit application..."
            
            # Open browser in background after a delay
            open_browser &
            
            streamlit run app.py --server.port $PORT --server.address $HOST
        else
            print_error "app.py not found"
            exit 1
        fi
        ;;
    "--run-production")
        if [ -f ".venv/bin/activate" ]; then
            source .venv/bin/activate
        fi
        
        # Export SSL certificate paths from .env file if they exist
        if [ -f ".env" ]; then
            export $(grep -v '^#' .env | grep 'SSL_CERT_FILE\|REQUESTS_CA_BUNDLE' | xargs)
        fi
        
        if [ -f "app.py" ]; then
            print_info "Starting production server..."
            
            # Open browser in background after a delay for production too
            open_browser &
            
            # For Streamlit in production
            streamlit run app.py --server.port $PORT --server.address 0.0.0.0 --server.headless true
        else
            print_error "app.py not found"
            exit 1
        fi
        ;;
    "--install-deps")
        main --install-deps
        ;;
    *)
        main
        ;;
esac