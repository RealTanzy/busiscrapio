# Mo Scraper - Production-Ready LinkedIn Lead Generator

A professional LinkedIn scraping and email outreach application built for Moshi Moshi agency.

## 🚀 Features

- **LinkedIn Authentication**: Secure login with session persistence
- **Intelligent Scraping**: Two modes - Posts/Keywords and Email leads
- **AI-Powered Email Generation**: Integration with Groq and OpenAI APIs
- **SMTP Email Sending**: Direct Gmail integration for bulk outreach
- **CSV Processing**: Upload and process existing lead data
- **Production-Ready**: Modular architecture with proper error handling

## 📁 Project Structure

```
Mo Scraper/
├── app_production.py          # Main production application
├── app.py                     # Original monolithic version
├── config.py                  # Configuration management
├── requirements.txt           # Python dependencies
├── setup.sh                   # Installation script
├── .env.example              # Environment variables template
├── README.md                 # This file
├── utils/                    # Utility modules
│   ├── __init__.py
│   ├── logger.py             # Logging utilities
│   ├── email_sender.py       # SMTP email functionality
│   └── ai_client.py          # AI API clients
└── ui/                       # UI components
    ├── __init__.py
    └── components.py         # Streamlit UI components
```

## 🛠️ Installation

### Prerequisites

- Python 3.9+
- Chrome browser
- Gmail account with App Password enabled

### Quick Setup

1. **Clone and navigate to the project:**
   ```bash
   cd "Mo scraper"
   ```

2. **Run the setup script:**
   ```bash
   chmod +x setup.sh
   ./setup.sh
   ```

3. **Manual installation (alternative):**
   ```bash
   pip install -r requirements.txt
   pip install undetected-chromedriver selenium
   ```

### Environment Configuration

1. **Copy the environment template:**
   ```bash
   cp .env.example .env
   ```

2. **Edit `.env` with your credentials:**
   - Add your Groq/OpenAI API keys
   - Configure Gmail SMTP credentials
   - Set other preferences

## 🚀 Usage

### Running the Application

**Production Version (Recommended):**
```bash
streamlit run app_production.py
```

**Original Version:**
```bash
streamlit run app.py
```

### Configuration Steps

1. **API Setup:**
   - Get Groq API key from [console.groq.com](https://console.groq.com/keys)
   - Or get OpenAI API key from [platform.openai.com](https://platform.openai.com/api-keys)

2. **Gmail SMTP Setup:**
   - Enable 2-Factor Authentication on Gmail
   - Generate App Password in Google Account settings
   - Use App Password (not regular password) in the application

3. **LinkedIn Authentication:**
   - Use your regular LinkedIn credentials
   - Complete any security challenges manually

## 🔌 Chrome Extension

1. **Start the Python backend** (FastAPI server):
   ```bash
   uvicorn fastapi_app:app --reload --host 0.0.0.0 --port 8000
   ```
2. **Load the extension in Chrome**:
   - Open `chrome://extensions` in Chrome.
   - Enable **Developer mode**.
   - Click **Load unpacked** and select the `chrome_extension` folder in the project root.
3. **Use the extension**:
   - Click the Busigrow Scraper icon in the toolbar.
   - Click **Scrape Page** to send the current page HTML to your backend.
   - The popup will display the scrape status and result.

Icons (`icon16.png`, `icon48.png`, `icon128.png`) can be added later to the `chrome_extension` folder.

## 📧 Email Features

### Supported Workflows

1. **LinkedIn Scraping → AI Generation → Email Sending**
2. **CSV Upload → AI Generation → Email Sending**
3. **Direct CSV Email Sending** (pre-written content)

### CSV Format Requirements

**For AI Generation:**
```csv
email,content,name
john@example.com,"LinkedIn post content here",John Doe
```

**For Direct Sending:**
```csv
email,subject,body,name
john@example.com,"Hello John","Hi John, let's connect!",John Doe
```

## 🔧 Production Features

### Modular Architecture

- **Configuration Management**: Centralized config with environment variables
- **Logging System**: Comprehensive logging with UI integration
- **Error Handling**: Robust error handling and recovery
- **Email Utilities**: Separate SMTP module with validation
- **AI Clients**: Modular AI API integration
- **UI Components**: Reusable Streamlit components

### Security Features

- **Credential Management**: Secure storage in session state
- **API Key Validation**: Built-in API testing
- **Rate Limiting**: Configurable delays to prevent blocking
- **Error Logging**: Detailed error tracking and debugging

### Performance Optimizations

- **Session Persistence**: LinkedIn cookie management
- **Parallel Processing**: Multi-browser support
- **Progress Tracking**: Real-time progress indicators
- **Memory Management**: Efficient data handling

## 🐛 Troubleshooting

### Common Issues

1. **ChromeDriver Issues:**
   ```bash
   # Clear cache and restart
   rm -rf ~/Library/Application\ Support/undetected_chromedriver
   ```

2. **LinkedIn Login Problems:**
   - Try logging out and back in
   - Complete security challenges manually
   - Check for IP blocking

3. **SMTP Authentication:**
   - Ensure 2FA is enabled on Gmail
   - Use App Password, not regular password
   - Check Gmail security settings

4. **API Errors:**
   - Verify API key validity
   - Check rate limits
   - Monitor API usage

### Debug Mode

Enable debug mode in the sidebar to see detailed logs and troubleshoot issues.

## 📊 Monitoring

The application includes comprehensive logging:

- **Debug Logs**: Detailed operation tracking
- **Error Logs**: Error tracking and stack traces
- **Email Results**: Delivery status and metrics
- **API Usage**: Request/response monitoring

## 🔒 Compliance

- **LinkedIn ToS**: Use responsibly and comply with LinkedIn's Terms of Service
- **Email Regulations**: Follow CAN-SPAM and GDPR guidelines
- **Rate Limiting**: Built-in delays to respect platform limits
- **Data Privacy**: Secure handling of personal data

## 🆕 Version 2.0.0 Features

- **Modular Architecture**: Clean separation of concerns
- **Production-Ready**: Enhanced error handling and logging
- **Improved UI**: Better user experience and feedback
- **Advanced Configuration**: Environment-based settings
- **Enhanced Security**: Better credential management
- **Performance Optimizations**: Faster and more reliable

## 📞 Support

For issues or questions:

1. Check the debug logs in the application
2. Review this README for troubleshooting steps
3. Contact the Moshi Moshi development team

---

**Built with ❤️ for Moshi Moshi Agency**
# moscraper
# moscraper
# moscrapper
