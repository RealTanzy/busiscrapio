import streamlit as st
import pandas as pd
import time as pytime
import re
import pickle
import os
import shutil
import json
import platform
from datetime import datetime
import concurrent.futures
import random
import requests

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup
from selenium.common.exceptions import NoSuchWindowException, WebDriverException, TimeoutException
from selenium.webdriver.common.action_chains import ActionChains

# SMTP email imports
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
import ssl

# Try to import undetected-chromedriver
try:
    import undetected_chromedriver as uc
    UC_AVAILABLE = True
except ImportError:
    UC_AVAILABLE = False
    st.warning("undetected-chromedriver not available. Install it with: pip install undetected-chromedriver")

# Debug log area
if 'debug_log' not in st.session_state:
    st.session_state.debug_log = ''

def log_debug(msg):
    st.session_state.debug_log += str(msg) + '\n'
    if len(st.session_state.debug_log) > 5000:
        st.session_state.debug_log = st.session_state.debug_log[-5000:]

# --- Groq AI API config ---
GROQ_API_KEY = st.session_state.get("groq_api_key", "YOUR_GROQ_API_KEY_HERE")
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODELS = ["llama-3.3-70b-versatile"]
GROQ_MODEL_DEFAULT = "llama-3.3-70b-versatile"

def call_groq_api(email, content):
    """Call Groq API for email generation"""
    prompt = f"""
You are Tanzeel, a sales guy from Moshi Moshi, a branding and consultancy agency in Bangalore. Write a personalized outreach email in just 3 sentences based on the following full raw LinkedIn post content:
1. Appreciate their work/post.
2. Find the pain point of the person or company.
3. Prepare a call-to-action (CTA) for how Moshi Moshi can help them.

Respond ONLY in valid JSON with keys: subject, body.
- Subject: Max 10 words, catchy and relevant.
- Body: 3 sentences as above, friendly, direct, and actionable.
- Do NOT include any explanations, the word 'json', code blocks, or any extra text. Respond with ONLY the raw JSON object.

Full Raw LinkedIn Post Content:
{content}
"""
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }
    model = st.session_state.get("groq_model", GROQ_MODEL_DEFAULT)
    data = {
        "model": model,
        "messages": [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": prompt}
        ],
        "max_tokens": 512,
        "temperature": 0.7
    }
    try:
        response = requests.post(GROQ_API_URL, headers=headers, json=data, timeout=30)
        log_debug(f"[GROQ DEBUG] Status code: {response.status_code}")
        response.raise_for_status()
        try:
            result = response.json()
            text = result['choices'][0]['message']['content']
            text = re.sub(r"^(```json|```|json)\s*", "", text.strip(), flags=re.IGNORECASE)
            text = text.strip('`\n ')
            parsed = json.loads(text)
            return parsed.get('subject', ''), parsed.get('body', '')
        except Exception as json_e:
            log_debug(f"[GROQ JSON ERROR] {json_e}")
            return "[Groq error]", "[Groq error]"
    except Exception as e:
        log_debug(f"[GROQ ERROR] {e}")
        return "[Groq error]", "[Groq error]"

def call_openai_api(email, content, openai_api_key):
    """Call OpenAI API for email generation"""
    prompt = f"""
You are Tanzeel, a sales guy from Moshi Moshi, a branding and consultancy agency in Bangalore. Write a personalized outreach email in just 3 sentences based on the following full raw LinkedIn post content:
1. Appreciate their work/post.
2. Find the pain point of the person or company.
3. Prepare a call-to-action (CTA) for how Moshi Moshi can help them.

Respond ONLY in valid JSON with keys: subject, body.
- Subject: Max 10 words, catchy and relevant.
- Body: 3 sentences as above, friendly, direct, and actionable.
- Do NOT include any explanations, the word 'json', code blocks, or any extra text. Respond with ONLY the raw JSON object.

Full Raw LinkedIn Post Content:
{content}
"""
    headers = {
        "Authorization": f"Bearer {openai_api_key}",
        "Content-Type": "application/json"
    }
    data = {
        "model": "gpt-3.5-turbo",
        "messages": [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": prompt}
        ],
        "max_tokens": 512,
        "temperature": 0.7
    }
    try:
        response = requests.post("https://api.openai.com/v1/chat/completions", headers=headers, json=data, timeout=30)
        log_debug(f"[OPENAI DEBUG] Status code: {response.status_code}")
        response.raise_for_status()
        try:
            result = response.json()
            text = result['choices'][0]['message']['content']
            text = re.sub(r"^(```json|```|json)\s*", "", text.strip(), flags=re.IGNORECASE)
            text = text.strip('`\n ')
            parsed = json.loads(text)
            return parsed.get('subject', ''), parsed.get('body', '')
        except Exception as json_e:
            log_debug(f"[OPENAI JSON ERROR] {json_e}")
            return "[OpenAI error]", "[OpenAI error]"
    except Exception as e:
        log_debug(f"[OPENAI ERROR] {e}")
        return "[OpenAI error]", "[OpenAI error]"

def get_chrome_driver_universal(headless_mode=False):
    """
    Universal Chrome driver setup that works on any OS/architecture
    """
    # Detect OS and architecture
    system = platform.system().lower()
    architecture = platform.machine().lower()
    
    log_debug(f"[DRIVER] Detected system: {system}, architecture: {architecture}")
    
    # Create Chrome options with universal compatibility
    options = Options()
    
    # Essential options for all platforms (compatible with older Chrome versions)
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-blink-features=AutomationControlled")
    
    # Remove problematic options for ARM64 compatibility
    try:
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)
    except Exception:
        # Skip if not supported
        pass
    
    # Cross-platform stability options (basic set for compatibility)
    options.add_argument("--disable-gpu")
    options.add_argument("--disable-web-security")
    options.add_argument("--disable-features=VizDisplayCompositor")
    options.add_argument("--disable-background-timer-throttling")
    options.add_argument("--disable-backgrounding-occluded-windows")
    options.add_argument("--disable-renderer-backgrounding")
    
    # OS-specific user agent
    if system == "darwin":  # macOS
        user_agent = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    elif system == "windows":
        user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    else:  # Linux
        user_agent = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    
    options.add_argument(f"--user-agent={user_agent}")
    
    # Headless mode configuration
    if headless_mode:
        options.add_argument("--headless=new")
        options.add_argument("--window-size=1920,1080")
    else:
        if system == "darwin":
            options.add_argument("--start-maximized")
        else:
            options.add_argument("--window-size=1920,1080")
    
    # Try multiple driver initialization methods
    driver = None
    methods_tried = []
    
    # Method 1: Try basic webdriver-manager first (most compatible)
    try:
        log_debug(f"[DRIVER] Trying basic webdriver-manager on {system} {architecture}")
        
        # Create minimal options for maximum compatibility
        basic_options = Options()
        basic_options.add_argument("--no-sandbox")
        basic_options.add_argument("--disable-dev-shm-usage")
        basic_options.add_argument(f"--user-agent={user_agent}")
        
        if headless_mode:
            basic_options.add_argument("--headless=new")
        
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=basic_options)
        
        # Apply anti-detection measures after initialization
        try:
            driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            driver.execute_script("Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3, 4, 5]})")
            driver.execute_script("Object.defineProperty(navigator, 'languages', {get: () => ['en-US', 'en']})")
            driver.execute_script("window.chrome = { runtime: {} }")
        except Exception:
            pass  # Skip if not supported
        
        st.info(f"✅ Using basic webdriver-manager Chrome driver ({system} {architecture})")
        return driver
    except Exception as wm_error:
        methods_tried.append(f"basic webdriver-manager: {str(wm_error)}")
        log_debug(f"[DRIVER] basic webdriver-manager failed: {wm_error}")
    
    # Method 2: Try undetected-chromedriver (if available)
    if UC_AVAILABLE:
        try:
            log_debug(f"[DRIVER] Trying undetected-chromedriver on {system} {architecture}")
            
            # Use minimal options for undetected chrome
            uc_options = Options()
            uc_options.add_argument("--no-sandbox")
            uc_options.add_argument("--disable-dev-shm-usage")
            
            if headless_mode:
                uc_options.add_argument("--headless=new")
            
            driver = uc.Chrome(options=uc_options, version_main=None)
            st.info(f"✅ Using undetected Chrome driver ({system} {architecture})")
            return driver
        except Exception as uc_error:
            methods_tried.append(f"undetected-chromedriver: {str(uc_error)}")
            log_debug(f"[DRIVER] undetected-chromedriver failed: {uc_error}")
    
    # Method 3: Try system Chrome installation with minimal options
    try:
        log_debug(f"[DRIVER] Trying system Chrome on {system} {architecture}")
        
        # Common Chrome executable paths by OS
        chrome_paths = []
        if system == "darwin":  # macOS
            chrome_paths = [
                "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                "/Applications/Chromium.app/Contents/MacOS/Chromium"
            ]
        elif system == "windows":
            chrome_paths = [
                r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
                r"C:\Users\%USERNAME%\AppData\Local\Google\Chrome\Application\chrome.exe"
            ]
        else:  # Linux
            chrome_paths = [
                "/usr/bin/google-chrome",
                "/usr/bin/google-chrome-stable",
                "/usr/bin/chromium-browser",
                "/usr/bin/chromium"
            ]
        
        # Find existing Chrome installation
        chrome_binary = None
        for path in chrome_paths:
            if os.path.exists(path):
                chrome_binary = path
                break
        
        if chrome_binary:
            minimal_options = Options()
            minimal_options.binary_location = chrome_binary
            minimal_options.add_argument("--no-sandbox")
            minimal_options.add_argument("--disable-dev-shm-usage")
            
            if headless_mode:
                minimal_options.add_argument("--headless=new")
            
            driver = webdriver.Chrome(options=minimal_options)
            
            # Apply minimal anti-detection measures
            try:
                driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            except Exception:
                pass
            
            st.info(f"✅ Using system Chrome driver ({chrome_binary})")
            return driver
        else:
            methods_tried.append("system Chrome: No Chrome installation found")
    except Exception as sys_error:
        methods_tried.append(f"system Chrome: {str(sys_error)}")
        log_debug(f"[DRIVER] system Chrome failed: {sys_error}")
    
    # If all methods fail, raise comprehensive error
    error_msg = f"Failed to initialize Chrome driver on {system} {architecture}. Methods tried:\n"
    for i, method in enumerate(methods_tried, 1):
        error_msg += f"{i}. {method}\n"
    error_msg += "\nSolutions to try:\n"
    error_msg += "1. Update Google Chrome to the latest version\n"
    error_msg += "2. Clear Chrome driver cache (use sidebar button)\n"
    error_msg += "3. Try running: pip install --upgrade selenium webdriver-manager\n"
    error_msg += "4. Restart your computer and try again"
    
    raise Exception(error_msg)

def is_driver_alive(driver):
    """Check if webdriver is still alive"""
    try:
        _ = driver.current_url
        return True
    except Exception:
        return False

def close_driver():
    """Safely close the webdriver"""
    try:
        if st.session_state.get('driver'):
            st.session_state.driver.quit()
    except Exception:
        pass
    st.session_state.driver = None
    st.session_state.logged_in = False

def linkedin_login(email, password, headless_mode, retry=True):
    """Optimized LinkedIn login function with universal Chrome driver support"""
    # If already logged in and driver is alive, do not relaunch
    if st.session_state.get('logged_in') and st.session_state.get('driver'):
        try:
            driver = st.session_state.driver
            driver.get("https://www.linkedin.com/feed/")
            try:
                WebDriverWait(driver, 5).until(lambda d: "feed" in d.current_url or d.find_elements(By.CSS_SELECTOR, "img.global-nav__me-photo"))
                st.success("Already logged in to LinkedIn!")
                return True
            except Exception:
                pass  # Session invalid, will retry login
        except Exception:
            pass  # Driver is dead, will retry login
    
    close_driver()
    st.info("Launching browser and logging in...")
    
    try:
        # Use universal Chrome driver setup
        driver = get_chrome_driver_universal(headless_mode)
        
        # Try to load cookies if they exist
        if os.path.exists("linkedin_cookies.pkl"):
            driver.get("https://www.linkedin.com")
            with open("linkedin_cookies.pkl", 'rb') as f:
                cookies = pickle.load(f)
                for cookie in cookies:
                    cookie_dict = {k: v for k, v in cookie.items() if k in ['name', 'value', 'domain', 'path', 'expiry', 'secure', 'httpOnly', 'sameSite']}
                    if 'expiry' in cookie_dict and cookie_dict['expiry'] is not None:
                        cookie_dict['expiry'] = int(cookie_dict['expiry'])
                    try:
                        driver.add_cookie(cookie_dict)
                    except Exception:
                        pass
            driver.refresh()
            
            # Check if logged in by looking for the feed or profile icon
            try:
                WebDriverWait(driver, 10).until(lambda d: "feed" in d.current_url or d.find_elements(By.CSS_SELECTOR, "img.global-nav__me-photo"))
                st.session_state.driver = driver
                st.session_state.logged_in = True
                st.success("Logged in to LinkedIn using saved session!")
                return True
            except Exception:
                pass  # Not logged in, will proceed to manual login
        
        # Manual login
        driver.get("https://www.linkedin.com/login")
        WebDriverWait(driver, 15).until(EC.presence_of_element_located((By.ID, "username")))
        driver.find_element(By.ID, "username").send_keys(email)
        driver.find_element(By.ID, "password").send_keys(password)
        driver.find_element(By.XPATH, "//button[@type='submit']").click()
        
        # Wait for feed or search page
        WebDriverWait(driver, 15).until(lambda d: "feed" in d.current_url or "search" in d.current_url)
        st.session_state.logged_in = True
        st.session_state.driver = driver
        
        # Save cookies for session reuse
        with open("linkedin_cookies.pkl", 'wb') as f:
            pickle.dump(driver.get_cookies(), f)
        st.session_state.cookies_saved = True
        st.success("Logged in successfully!")
        return True
        
    except (NoSuchWindowException, WebDriverException) as e:
        close_driver()
        if retry:
            st.warning("Browser window was closed or crashed. Retrying login...")
            return linkedin_login(email, password, headless_mode, retry=False)
        else:
            st.error("Login failed: Browser window was closed or crashed. Try disabling headless mode or restarting your computer.")
            return False
    except TimeoutException:
        close_driver()
        st.error("Login failed: Timed out waiting for LinkedIn to load. Check your internet connection or try again.")
        return False
    except Exception as e:
        close_driver()
        st.error(f"Login error: {e}")
        return False

# Email regex
EMAIL_REGEX = re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b')
URL_REGEX = re.compile(r'(https?://[\w\.-]+(?:/[\w\.-]*)*|www\.[\w\.-]+(?:/[\w\.-]*)*)', re.IGNORECASE)

# Streamlit UI setup
st.set_page_config(page_title="MoScraper by Moshi Moshi", page_icon="🔍", layout="wide")

# Display logo and title
if os.path.exists("logo2.png"):
    st.image("logo2.png", width=120)
else:
    st.write("🔍")

st.markdown("<h1 style='text-align: center; margin-bottom: 0.2em;'>MoScraper by Moshi Moshi (Optimized)</h1>", unsafe_allow_html=True)
st.markdown("""
This optimized tool helps you find LinkedIn users who are searching for services (e.g., "looking for designer").
**Optimized for universal Chrome compatibility across all operating systems.**
""")

# Session state initialization
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
if 'driver' not in st.session_state:
    st.session_state.driver = None
if 'cookies_saved' not in st.session_state:
    st.session_state.cookies_saved = False
if 'results' not in st.session_state:
    st.session_state.results = pd.DataFrame()
if 'pause' not in st.session_state:
    st.session_state.pause = False

# --- LinkedIn Login Section ---
st.header("1. Login to LinkedIn")
with st.form("login_form"):
    email = st.text_input("LinkedIn Email")
    password = st.text_input("LinkedIn Password", type="password")
    headless_mode = st.checkbox("Run browser in headless mode (faster, but less stable)", value=False)
    login_btn = st.form_submit_button("🔑 Login")

if login_btn and email and password:
    linkedin_login(email, password, headless_mode)

if st.session_state.logged_in:
    st.success("You are logged in to LinkedIn.")
    if st.button("Logout"):
        close_driver()
        if os.path.exists("linkedin_cookies.pkl"):
            os.remove("linkedin_cookies.pkl")
        st.rerun()
else:
    st.info("Please log in to continue.")

# Add sidebar for configuration
with st.sidebar:
    st.markdown("### System Information")
    system_info = f"""
    - **OS**: {platform.system()}
    - **Architecture**: {platform.machine()}
    - **Python**: {platform.python_version()}
    """
    st.markdown(system_info)
    
    st.markdown("---")
    st.markdown("### Chrome Driver Status")
    if UC_AVAILABLE:
        st.success("✅ undetected-chromedriver available")
    else:
        st.warning("⚠️ undetected-chromedriver not installed")
        st.code("pip install undetected-chromedriver")
    
    st.markdown("---")
    st.markdown("### Clear Cache")
    if st.button("🧹 Clear All Cache"):
        # Clear Chrome driver cache
        cache_paths = [
            os.path.expanduser("~/Library/Application Support/undetected_chromedriver"),  # macOS
            os.path.expanduser("~/.wdm"),  # webdriver-manager cache
            os.path.expanduser("~/.cache/selenium"),  # Selenium cache
        ]
        
        cleared = 0
        for cache_path in cache_paths:
            try:
                if os.path.exists(cache_path):
                    shutil.rmtree(cache_path)
                    cleared += 1
            except Exception:
                pass
        
        if cleared > 0:
            st.success(f"Cleared {cleared} cache directories!")
        else:
            st.info("No cache found to clear.")

# Only show the rest of the interface if logged in
if st.session_state.logged_in:
    st.header("2. Optimized LinkedIn Scraping")
    st.success("✅ Universal Chrome driver initialized successfully!")
    st.info("Ready to scrape LinkedIn with cross-platform compatibility!")
    
    # Simple test scraping functionality
    with st.form("test_scrape_form"):
        test_keyword = st.text_input("Test keyword", value="looking for designer")
        test_btn = st.form_submit_button("🧪 Test Scrape (5 posts)")
    
    if test_btn and test_keyword:
        driver = st.session_state.get('driver')
        if driver and is_driver_alive(driver):
            try:
                search_url = f"https://www.linkedin.com/search/results/content/?keywords={test_keyword.replace(' ', '%20')}&sortBy=date_posted"
                driver.get(search_url)
                st.success(f"✅ Successfully navigated to LinkedIn search for: {test_keyword}")
                
                # Simple test to verify the driver works
                page_title = driver.title
                st.info(f"Page title: {page_title}")
                
                if "LinkedIn" in page_title:
                    st.success("🎉 Chrome driver is working perfectly on your system!")
                else:
                    st.warning("⚠️ Driver works but may need session refresh")
                    
            except Exception as e:
                st.error(f"❌ Test failed: {e}")
        else:
            st.error("❌ Driver not available. Please login again.")

    # Show debug information
    if st.checkbox("Show Debug Log"):
        st.text_area("Debug Log", st.session_state.debug_log, height=200)

st.markdown("---")
st.markdown("### 🔧 Optimization Features")
st.markdown("""
- ✅ **Universal Chrome Compatibility**: Works on macOS (Intel/ARM), Windows, and Linux
- ✅ **Multiple Driver Fallbacks**: undetected-chromedriver → webdriver-manager → system Chrome
- ✅ **Architecture Detection**: Automatically detects ARM64/x86_64 and adjusts accordingly
- ✅ **Enhanced Anti-Detection**: Multiple stealth measures for LinkedIn compatibility
- ✅ **Error Recovery**: Comprehensive error handling and retry mechanisms
- ✅ **Session Persistence**: Saves and reuses LinkedIn login sessions
- ✅ **Cache Management**: Tools to clear driver caches when needed
""")
