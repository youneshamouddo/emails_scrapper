import time
import re
import os
import logging
import traceback
from selenium import webdriver
from selenium.webdriver.edge.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup

# Setup logging
logging.basicConfig(
    filename='scraper_debug.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

class LinkedInScraper:
    def __init__(self):
        self.driver = None

    def setup_driver(self):
        """Initializes the Selenium WebDriver (Edge)."""
        try:
            options = webdriver.EdgeOptions()
            options.add_argument("--start-maximized")
            options.add_argument("--log-level=3") # Suppress Selenium/Browser logs
            options.add_argument("--silent") # Suppress Selenium/Browser logs
            
            options.add_experimental_option("excludeSwitches", ["enable-automation", "enable-logging"])
            options.add_experimental_option('useAutomationExtension', False)

            driver_path = os.path.join(os.getcwd(), "msedgedriver.exe")
            if not os.path.exists(driver_path):
                msg = f"msedgedriver.exe not found at: {driver_path}"
                logging.error(msg)
                raise FileNotFoundError("msedgedriver.exe not found. Please download it.")

            # Suppress driver logs
            service = Service(executable_path=driver_path, log_output=os.devnull)
            self.driver = webdriver.Edge(service=service, options=options)
            
            # Remove navigator.webdriver flag
            self.driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
                "source": """
                    Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                    })
                """
            })
            return self.driver
        except Exception as e:
            logging.error(f"Error setting up driver: {e}")
            logging.error(traceback.format_exc())
            raise e

    def login(self):
        """Navigates to login page."""
        if not self.driver:
            raise Exception("Driver not started")
        
        print("[*] Navigating to LinkedIn Login page...")
        try:
            self.driver.get("https://www.linkedin.com/login")
        except Exception as e:
            logging.error(f"Error during login navigation: {e}")
            raise e

    def random_sleep(self, min_seconds=5, max_seconds=15):
        """Sleeps for a random amount of time to mimic human behavior."""
        import random
        sleep_time = random.uniform(min_seconds, max_seconds)
        logging.info(f"Sleeping for {sleep_time:.2f} seconds...")
        time.sleep(sleep_time)

    def harvest_links_from_search(self):
        """Extracts profile URLs from the current search results page."""
        if not self.driver:
            raise Exception("Driver not started")
        
        logging.info("Harvesting links from search page...")
        links = set()
        
        try:
            # Scroll down to load all results
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(3)
            
            # Use a broad XPath to find ANY link containing '/in/'
            # This is much more robust than relying on specific container classes
            anchors = self.driver.find_elements(By.XPATH, "//a[contains(@href, '/in/')]")
            
            for a in anchors:
                href = a.get_attribute('href')
                if href:
                    # Clean URL (remove query params)
                    clean_url = href.split("?")[0]
                    
                    # Basic validation to ensure it's a profile
                    # Profile URLs: https://www.linkedin.com/in/username-123/
                    # We filter out short ones or unrelated ones if needed
                    if clean_url.count('/') >= 4 and "linkedin.com/in/" in clean_url:
                        links.add(clean_url)
            
            logging.info(f"Harvested {len(links)} unique links.")
            return list(links)
        except Exception as e:
            logging.error(f"Error harvesting links: {e}")
            logging.error(traceback.format_exc())
            return []

    def _filter_emails(self, raw_emails):
        """Helper to filter out images (e.g. name@2x.png)"""
        valid_emails = set()
        invalid_exts = ('.png', '.jpg', '.jpeg', '.gif', '.svg', '.webp', '.bmp')
        for email in raw_emails:
            if not email.lower().endswith(invalid_exts):
                valid_emails.add(email)
        return valid_emails

    def scrape_emails_from_current_page(self):
        """Scrapes all visible emails from the current open page."""
        if not self.driver:
            raise Exception("Driver not started")
        
        # Robustness: Check if window is still open
        try:
            _ = self.driver.current_url
        except:
            # Window might be closed or focus lost. Try switching to the last active tab.
            try:
                if self.driver.window_handles:
                    self.driver.switch_to.window(self.driver.window_handles[-1])
            except Exception as e:
                logging.error(f"Could not switch to active window: {e}")
                raise Exception("Browser window seems closed or disconnected.")

        logging.info("Scraping current page for emails...")
        try:
            page_source = self.driver.page_source
        except Exception as e:
            logging.error(f"Error getting page source: {e}")
            raise Exception("Could not read page source. Try refreshing the page.")

        raw_emails = re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', page_source)
        
        valid_emails = self._filter_emails(raw_emails)
        
        # Filter out the Search Query itself (e.g. if user searches 'site:linkedin.com "email@gmail.com"')
        try:
            search_input = self.driver.find_element(By.NAME, "q") # Works for Google & Bing
            search_value = search_input.get_attribute("value")
            if search_value:
                # Remove any email found in the search query from the results
                # We do a loose check: if the email string matches/is contained in the query
                for email in list(valid_emails):
                    if email.lower() in search_value.lower():
                        logging.info(f"Ignoring email (found in search query): {email}")
                        valid_emails.remove(email)
        except:
            pass # Search input not found or other issue, ignore
            
        logging.info(f"Found {len(valid_emails)} emails on current page.")
        return valid_emails

    def go_to_next_page(self):
        """Attempts to find and click the 'Next' button (Google/Bing)."""
        if not self.driver:
            return False
            
        try:
            # Google "Next" (id=pnnext)
            next_btns = self.driver.find_elements(By.ID, "pnnext")
            
            # Bing "Next" (class=sb_pagN)
            if not next_btns:
                next_btns = self.driver.find_elements(By.CLASS_NAME, "sb_pagN")
            
            # Fallback: Link text "Next" or "Suivant" (for localized Google)
            if not next_btns:
                 next_btns = self.driver.find_elements(By.XPATH, "//a[contains(text(), 'Next') or contains(text(), 'Suivant')]")

            if next_btns:
                logging.info("Found Next button. Clicking...")
                next_btns[0].click()
                time.sleep(3) # Wait for page load
                return True
            
            logging.info("Next button not found.")
            return False
        except Exception as e:
            logging.error(f"Error clicking Next: {e}")
            return False

    def scrape_profile(self, profile_url):
        """Scrapes email from a LinkedIn profile."""
        if not self.driver:
            raise Exception("Driver not started")

        logging.info(f"Scraping profile: {profile_url}")
        print(f"[*] Navigating to profile: {profile_url}")
        
        try:
            self.driver.get(profile_url)
            time.sleep(3) # Wait for page load
            
            if "authwall" in self.driver.current_url or "login" in self.driver.current_url:
                logging.warning("Redirected to authwall/login")
                return None # Signal need to check login

            emails = set()
            
            # 1. Page text
            page_source = self.driver.page_source
            raw_page_emails = re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', page_source)
            emails.update(self._filter_emails(raw_page_emails))
            
            # 2. Contact info modal
            try:
                # print("[*] Attempting to open 'Contact info' modal...") # Reduce console spam
                contact_info_btn = WebDriverWait(self.driver, 5).until(
                    EC.element_to_be_clickable((By.ID, "top-card-text-details-contact-info")) 
                )
                contact_info_btn.click()
                time.sleep(2)
                
                modal = self.driver.find_element(By.CSS_SELECTOR, "div.artdeco-modal[role='dialog']")
                modal_html = modal.get_attribute('innerHTML')
                
                raw_modal_emails = re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', modal_html)
                if raw_modal_emails:
                    filtered_modal = self._filter_emails(raw_modal_emails)
                    emails.update(filtered_modal)
                    
                close_btn = modal.find_element(By.CSS_SELECTOR, "button[aria-label='Dismiss']")
                close_btn.click()
            except Exception as e:
                pass # Contact info not found is common
            
            return emails
        except Exception as e:
            logging.error(f"Error scraping profile {profile_url}: {e}")
            logging.error(traceback.format_exc())
            return set()

    def close(self):
        if self.driver:
            try:
                self.driver.quit()
            except:
                pass
            self.driver = None

# --- Legacy CLI Support ---
def main():
    scraper = LinkedInScraper()
    try:
        print("[*] Starting Scraper...")
        scraper.setup_driver()
        scraper.login()
        
        print("\n[!] IMPORTANT: Please log in to LinkedIn in the opened browser window.")
        print("    Once you are logged in, press ENTER here to continue.")
        input("    [Press Enter to continue after login] >> ")
        
        while True:
            try:
                target_url = input("\n[?] Enter LinkedIn Profile URL to scrape (or 'q' to quit): ").strip()
                if target_url.lower() == 'q':
                    break
                
                if not target_url.startswith("http"):
                    print("[!] Invalid URL. Please include http/https.")
                    continue

                print("[*] Scraping...")
                emails = scraper.scrape_profile(target_url)
                
                if emails is None:
                     print("[!] Redirected to Login/Authwall. Please check the browser.")
                elif emails:
                    print(f"\n[SUCCESS] Extracted Emails for {target_url}:")
                    for email in emails:
                        print(f"  - {email}")
                else:
                    print(f"\n[FAIL] No emails found for {target_url}.")
                    
                print("-" * 50)
            except KeyboardInterrupt:
                break
            except Exception as inner_e:
                print(f"[!] Error processing URL: {inner_e}")

    except KeyboardInterrupt:
        print("\n[!] Script interrupted by user.")
    except Exception as e:
        print(f"\n[!] Unexpected Error: {e}")
        logging.critical(f"Main crash: {e}")
        logging.critical(traceback.format_exc())
    finally:
        print("[*] Closing browser...")
        scraper.close()

if __name__ == "__main__":
    main()
