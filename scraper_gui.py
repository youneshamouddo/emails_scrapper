import tkinter as tk
from tkinter import messagebox, scrolledtext, ttk, filedialog
import threading
import csv
import datetime
import os
import time
from email_scraper import LinkedInScraper

class ScraperGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("LinkedIn Email Scraper (Safe Batch Mode)")
        self.root.geometry("800x600")
        
        # Scraper Instance
        self.scraper = LinkedInScraper()
        self.is_browser_open = False
        self.queue = []
        self.is_batch_running = False

        # --- Style ---
        style = ttk.Style()
        style.configure("TButton", padding=6)
        style.configure("TLabel", padding=6, font=("Helvetica", 10))

        # --- Top Section: Browser Control ---
        control_frame = ttk.LabelFrame(root, text="1. Browser Control", padding=10)
        control_frame.pack(fill="x", padx=10, pady=5)
        
        self.btn_launch = ttk.Button(control_frame, text="Launch Browser", command=self.launch_browser)
        self.btn_launch.pack(side="left", padx=5)
        
        self.lbl_status = ttk.Label(control_frame, text="Status: Browser Not Started", foreground="red")
        self.lbl_status.pack(side="left", padx=10)

        # --- Middle Section: Harvesting & Queue ---
        harvest_frame = ttk.LabelFrame(root, text="2. Batch Queue", padding=10)
        harvest_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        # Left: Queue List
        queue_container = ttk.Frame(harvest_frame)
        queue_container.pack(side="left", fill="both", expand=True)
        
        self.lst_queue = tk.Listbox(queue_container, height=10)
        self.lst_queue.pack(side="left", fill="both", expand=True)
        scrollbar = ttk.Scrollbar(queue_container, orient="vertical", command=self.lst_queue.yview)
        scrollbar.pack(side="right", fill="y")
        self.lst_queue.config(yscrollcommand=scrollbar.set)
        
        # Right: Buttons
        btn_container = ttk.Frame(harvest_frame)
        btn_container.pack(side="right", fill="y", padx=10)
        
        ttk.Label(btn_container, text="Harvest:").pack(anchor="w")
        self.btn_harvest = ttk.Button(btn_container, text="Fetch from Search", command=self.harvest_from_search)
        self.btn_harvest.pack(fill="x", pady=2)
        self.btn_harvest["state"] = "disabled"
        
        ttk.Label(btn_container, text="Action:").pack(anchor="w", pady=(10,0))
        self.btn_start_batch = ttk.Button(btn_container, text="Start Batch", command=self.start_batch_thread)
        self.btn_start_batch.pack(fill="x", pady=2)
        self.btn_start_batch["state"] = "disabled"

        self.btn_clear = ttk.Button(btn_container, text="Clear Queue", command=self.clear_queue)
        self.btn_clear.pack(fill="x", pady=2)

        # --- Middle Section 2: Quick Tools (Google Dork) ---
        tools_frame = ttk.LabelFrame(root, text="3. Quick Tools (Google Dork)", padding=10)
        tools_frame.pack(fill="x", padx=10, pady=5)
        
        ttk.Label(tools_frame, text="Use for Google Search Results (site:linkedin.com ...):").pack(side="left")
        self.btn_dork_batch = ttk.Button(tools_frame, text="Start Dork Batch", command=self.start_dork_batch)
        self.btn_dork_batch.pack(side="right", padx=5)
        self.btn_dork_batch["state"] = "disabled"

        # --- Bottom Section: Logs ---
        result_frame = ttk.LabelFrame(root, text="4. Logs & Results", padding=10)
        result_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        self.txt_logs = scrolledtext.ScrolledText(result_frame, height=8, state='disabled')
        self.txt_logs.pack(fill="both", expand=True)

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def log(self, message):
        """Adds a message to the log window."""
        self.txt_logs.config(state='normal')
        self.txt_logs.insert(tk.END, message + "\n")
        self.txt_logs.see(tk.END)
        self.txt_logs.config(state='disabled')

    def launch_browser(self):
        self.btn_launch["state"] = "disabled"
        self.log("[*] Launching Browser... Please wait.")
        thread = threading.Thread(target=self._launch_browser_thread)
        thread.daemon = True
        thread.start()

    def _launch_browser_thread(self):
        try:
            self.scraper.setup_driver()
            self.scraper.login()
            self.root.after(0, self._browser_ready)
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Error", f"Could not launch browser:\n{e}"))
            self.root.after(0, self._reset_launch_btn)

    def _browser_ready(self):
        self.is_browser_open = True
        self.lbl_status.config(text="Status: Ready (Please Log In)", foreground="green")
        self.btn_harvest["state"] = "normal"
        self.btn_dork_batch["state"] = "normal"
        self.btn_launch["state"] = "disabled"
        self.log("[!] Browser Launched.")
        self.log("[!] IMPORTANT: Log in manually. Then perform a search.")

    def _reset_launch_btn(self):
        self.btn_launch["state"] = "normal"
        self.lbl_status.config(text="Status: Error launching", foreground="red")

    def start_dork_batch(self):
        self.log("[*] Starting Dork Batch Mode...")
        self.is_batch_running = True
        self.btn_dork_batch["state"] = "disabled"
        
        thread = threading.Thread(target=self._dork_batch_loop)
        thread.daemon = True
        thread.start()

    def _dork_batch_loop(self):
        # Create CSV file with timestamp
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        csv_filename = f"dork_results_{timestamp}.csv"
        
        self.log(f"[*] Saving results to: {csv_filename}")
        
        with open(csv_filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(["Email"])

            page_num = 1
            while self.is_batch_running:
                self.root.after(0, lambda p=page_num: self.lbl_status.config(text=f"Status: Scraping Page {p}..."))
                
                # 1. Scrape Current Page
                try:
                    emails = self.scraper.scrape_emails_from_current_page()
                    
                    if emails:
                        for email in emails:
                            writer.writerow([email])
                            self.root.after(0, lambda e=email: self.log(f"[+] {e}"))
                    else:
                        self.root.after(0, lambda: self.log(f"[-] No emails on Page {page_num}"))
                        
                    f.flush()
                except Exception as e:
                    self.root.after(0, lambda e=e: self.log(f"[!] Scrape Error: {e}"))

                # 2. Go to Next Page
                self.root.after(0, lambda: self.log("[*] Trying to go to Next Page..."))
                if not self.scraper.go_to_next_page():
                    # NEXT PAGE FAILED -> Ask User (Manual Captcha)
                    self.root.after(0, lambda: self.log("[!] 'Next' button not found or clicked."))
                    
                    # We need to pause and ask user. 
                    # Since we are in a thread, we use a shared variable to wait for UI response.
                    user_response = [None]
                    
                    def ask_to_continue():
                        res = messagebox.askyesno(
                            "Batch Paused", 
                            "Could not find 'Next' button (End of results or Captcha?).\n\n1. Please solve Captcha or resize window manually.\n2. Click YES to Try Scrape Again/Continue.\n3. Click NO to Stop.",
                            parent=self.root
                        )
                        user_response[0] = res

                    self.root.after(0, ask_to_continue)
                    
                    # Wait for user input
                    while user_response[0] is None:
                        time.sleep(1)
                        if not self.is_batch_running: break
                    
                    if user_response[0] is False:
                        break # User said STOP
                    
                    # User said YES -> Loop continues (tries to scrape next page loaded manually)
                    self.root.after(0, lambda: self.log("[*] Resuming Batch..."))

                # 3. Random Sleep (Safety)
                if self.is_batch_running:
                    self.root.after(0, lambda: self.log("[*] Sleeping for safety..."))
                    self.scraper.random_sleep(min_seconds=5, max_seconds=10)
                    page_num += 1

        self.is_batch_running = False
        self.root.after(0, lambda: self.log(f"[!] Dork Batch Finished. Saved to {csv_filename}"))
        self.root.after(0, lambda: self.lbl_status.config(text="Status: Batch Done", foreground="blue"))
        self.root.after(0, lambda: self.message_box_finished(csv_filename))
        self.root.after(0, lambda: self.btn_dork_batch.config(state="normal"))

    def harvest_from_search(self):
        """Pulls links from the open search page."""
        self.log("[*] Harvesting links from current page...")
        links = self.scraper.harvest_links_from_search()
        
        if not links:
            messagebox.showinfo("Harvest", "No profile links found on this page.\nMake sure you are on a Search Results page.")
            return

        count = 0
        for link in links:
            if link not in self.queue:
                self.queue.append(link)
                self.lst_queue.insert(tk.END, link)
                count += 1
        
        self.log(f"[+] Added {count} new links to Queue.")
        self.lbl_status.config(text=f"Status: Queue has {len(self.queue)} profiles")
        
        if len(self.queue) > 0:
            self.btn_start_batch["state"] = "normal"

    def clear_queue(self):
        self.queue = []
        self.lst_queue.delete(0, tk.END)
        self.log("[-] Queue cleared.")
        self.btn_start_batch["state"] = "disabled"

    def start_batch_thread(self):
        if not self.queue:
            return
        
        self.is_batch_running = True
        self.btn_start_batch["state"] = "disabled"
        self.btn_harvest["state"] = "disabled"
        
        thread = threading.Thread(target=self._batch_process)
        thread.daemon = True
        thread.start()

    def _batch_process(self):
        # Create CSV file with timestamp
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        csv_filename = f"results_{timestamp}.csv"
        
        with open(csv_filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(["Profile URL", "Email"])

            total = len(self.queue)
            for i, url in enumerate(self.queue):
                if not self.is_batch_running: 
                    break

                self.root.after(0, lambda idx=i: self.lbl_status.config(text=f"Status: Scraping {idx+1}/{total}..."))
                self.root.after(0, lambda u=url: self.lst_queue.selection_set(self.queue.index(u)))
                
                # Scrape
                try:
                    emails = self.scraper.scrape_profile(url)
                    if emails:
                        for email in emails:
                            writer.writerow([url, email])
                            self.root.after(0, lambda e=email, u=url: self.log(f"[+] {u} -> {e}"))
                    else:
                        writer.writerow([url, "No Email Found"])
                except Exception as e:
                     self.root.after(0, lambda e=e: self.log(f"[!] Error: {e}"))
                
                # Flush CSV to save data immediately
                f.flush()

                # Safety Delay (don't wait after the last one)
                if i < total - 1:
                    sleep_time = 15 # Default safe time
                    self.root.after(0, lambda: self.log(f"[*] Sleeping for safety... ({sleep_time}s)"))
                    self.scraper.random_sleep(min_seconds=10, max_seconds=20)
        
        self.is_batch_running = False
        self.root.after(0, lambda: self.log(f"[!] Batch Finished. Saved to {csv_filename}"))
        self.root.after(0, lambda: self.lbl_status.config(text="Status: Batch Done", foreground="blue"))
        self.root.after(0, lambda: self.message_box_finished(csv_filename))
        self.root.after(0, lambda: self.btn_start_batch.config(state="normal"))
        self.root.after(0, lambda: self.btn_harvest.config(state="normal"))

    def message_box_finished(self, filename):
        messagebox.showinfo("Batch Complete", f"Finished processing queue.\nResults saved to:\n{filename}")

    def on_close(self):
        if self.is_browser_open:
            if messagebox.askokcancel("Quit", "Close browser and exit?"):
                self.scraper.close()
                self.root.destroy()
        else:
            self.root.destroy()

if __name__ == "__main__":
    try:
        root = tk.Tk()
        app = ScraperGUI(root)
        root.mainloop()
    except Exception as e:
        # Fallback logging if GUI fails to start
        with open("gui_error.log", "w") as f:
            f.write(str(e))
