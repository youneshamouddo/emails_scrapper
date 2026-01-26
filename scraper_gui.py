import tkinter as tk
from tkinter import messagebox, scrolledtext, ttk
import threading
from email_scraper import LinkedInScraper

class ScraperGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("LinkedIn Email Scraper")
        self.root.geometry("600x500")
        
        # Scraper Instance
        self.scraper = LinkedInScraper()
        self.is_browser_open = False

        # --- Style ---
        style = ttk.Style()
        style.configure("TButton", padding=6, relief="flat", background="#0073b1")
        style.configure("TLabel", padding=6, font=("Helvetica", 10))

        # --- Top Section: Browser Control ---
        control_frame = ttk.LabelFrame(root, text="Browser Control", padding=10)
        control_frame.pack(fill="x", padx=10, pady=5)
        
        self.btn_launch = ttk.Button(control_frame, text="1. Launch Browser", command=self.launch_browser)
        self.btn_launch.pack(side="left", padx=5)
        
        self.lbl_status = ttk.Label(control_frame, text="Status: Browser Not Started", foreground="red")
        self.lbl_status.pack(side="left", padx=10)

        # --- Middle Section: Mining ---
        input_frame = ttk.LabelFrame(root, text="Scraping", padding=10)
        input_frame.pack(fill="x", padx=10, pady=5)
        
        ttk.Label(input_frame, text="Profile URL:").pack(anchor="w")
        self.entry_url = ttk.Entry(input_frame, width=50)
        self.entry_url.pack(fill="x", pady=5)
        
        self.btn_scrape = ttk.Button(input_frame, text="2. Scrape Email", command=self.start_scraping_thread)
        self.btn_scrape.pack(anchor="e", pady=5)
        self.btn_scrape["state"] = "disabled" # Disabled until browser starts

        # --- Bottom Section: Logs/Results ---
        result_frame = ttk.LabelFrame(root, text="Results & Logs", padding=10)
        result_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        self.txt_logs = scrolledtext.ScrolledText(result_frame, height=10, state='disabled')
        self.txt_logs.pack(fill="both", expand=True)

        # Handle Close
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def log(self, message):
        """Adds a message to the log window."""
        self.txt_logs.config(state='normal')
        self.txt_logs.insert(tk.END, message + "\n")
        self.txt_logs.see(tk.END)
        self.txt_logs.config(state='disabled')

    def launch_browser(self):
        """Starts the browser in a separate thread so GUI doesn't freeze."""
        self.btn_launch["state"] = "disabled"
        self.log("[*] Launching Browser... Please wait.")
        
        thread = threading.Thread(target=self._launch_browser_thread)
        thread.daemon = True
        thread.start()

    def _launch_browser_thread(self):
        try:
            self.scraper.setup_driver()
            self.scraper.login()
            
            # Update GUI from main thread
            self.root.after(0, self._browser_ready)
            
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Error", f"Could not launch browser:\n{e}"))
            self.root.after(0, self._reset_launch_btn)

    def _browser_ready(self):
        self.is_browser_open = True
        self.lbl_status.config(text="Status: Ready (Please Log In)", foreground="green")
        self.btn_scrape["state"] = "normal"
        self.btn_launch["state"] = "disabled"
        self.log("[!] Browser Launched.")
        self.log("[!] IMPORTANT: Log in to LinkedIn in the unexpected browser window manually.")

    def _reset_launch_btn(self):
        self.btn_launch["state"] = "normal"
        self.lbl_status.config(text="Status: Error launching", foreground="red")

    def start_scraping_thread(self):
        url = self.entry_url.get().strip()
        if not url:
            messagebox.showwarning("Input Error", "Please enter a URL")
            return
        
        self.btn_scrape["state"] = "disabled"
        self.log(f"[*] Scraping: {url}...")
        
        thread = threading.Thread(target=self._scrape_thread, args=(url,))
        thread.daemon = True
        thread.start()

    def _scrape_thread(self, url):
        try:
            emails = self.scraper.scrape_profile(url)
            self.root.after(0, lambda: self._show_results(url, emails))
        except Exception as e:
             self.root.after(0, lambda: self.log(f"[!] Error: {e}"))
        finally:
             self.root.after(0, lambda: self.btn_scrape.config(state="normal"))

    def _show_results(self, url, emails):
        if emails is None:
            self.log(f"[-] Auth Error for {url}. Did you log in?")
            messagebox.showwarning("Auth Error", "It looks like you aren't logged in. Please check the browser.")
        elif emails:
            self.log(f"[+] FOUND EMAILS for {url}:")
            for email in emails:
                self.log(f"   > {email}")
        else:
            self.log(f"[-] No emails found for {url}.")
        self.log("-" * 30)

    def on_close(self):
        if self.is_browser_open:
            if messagebox.askokcancel("Quit", "Close browser and exit?"):
                self.scraper.close()
                self.root.destroy()
        else:
            self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = ScraperGUI(root)
    root.mainloop()
