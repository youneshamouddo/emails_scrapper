# LinkedIn Email Scraper 📧

A powerful, user-friendly tool to extract email addresses from LinkedIn profiles using **Selenium** automation.

## Features
-   **Desktop GUI**: Clean, easy-to-use interface built with Tkinter.
-   **Deep Scraping**: Clicks "Contact Info" to find hidden emails.
-   **Anti-Bot Handling**: Uses a real web browser (Edge) to handle login and dynamic content.
-   **Smart Filtering**: Automatically ignores image files and irrelevant data.

## Installation

1.  **Clone/Download** this repository.
2.  **Install Python Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

## Driver Setup (Required)

This tool uses Microsoft Edge. You must download the driver manually if your network blocks automatic downloads.

1.  **Check Edge Version**: Open Edge -> Settings -> About Microsoft Edge (e.g., `144.0.xxxx.xx`).
2.  **Download Driver**: Visit [Microsoft Edge WebDriver](https://developer.microsoft.com/en-us/microsoft-edge/tools/webdriver/).
3.  **Select Version**: Download the **x64** driver matching your Edge version.
4.  **Place File**: Unzip `msedgedriver.exe` and place it **inside this project folder**.

## Usage

### Option 1: GUI Mode (Recommended)
Run the application window:
```bash
python scraper_gui.py
```
1.  Click **"Launch Browser"**.
2.  **Log in to LinkedIn** manually in the Edge window that opens.
3.  Paste a profile URL (e.g., `https://www.linkedin.com/in/someone`) and click **"Scrape Email"**.

### Option 2: Command Line
```bash
python email_scraper.py
```
Follow the on-screen prompts to log in and enter URLs.

## Troubleshooting
-   **"msedgedriver.exe not found"**: Ensure the driver file is in the same folder as the script.
-   **Auth Error**: Make sure you have logged in securely in the browser window before starting the scrape.
