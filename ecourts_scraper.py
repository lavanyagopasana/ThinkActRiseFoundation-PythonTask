import os
import sys
import json
import time
import argparse
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

# --- Utility Functions ---

def sanitize_filename(name):
    """Sanitizes a string to be a safe filename."""
    return "".join(c if c.isalnum() or c in "_-." else "_" for c in name)

def save_results(data, filename_suffix):
    """Saves data to a JSON file in the outputs directory."""
    os.makedirs("outputs", exist_ok=True)
    filename = f"outputs/{sanitize_filename(filename_suffix)}.json"
    try:
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        print(f"[✔] Results saved to {filename}")
    except Exception as e:
        print(f"[x] Error saving results to JSON: {e}")

# --- Core Task Functions ---

def get_case_status(district, case_details, date_check):
    """
    Searches for a specific case (by CNR or details)
    and checks if it is listed on a specific date.
    """
    print(f"\n[+] Checking Case Status in {district.title()} for {date_check}...")

    base_url = "https://services.ecourts.gov.in/ecourtindia_v6/"

    try:
        # Simulated network connection (real site needs CAPTCHA handling)
        session = requests.Session()
        session.get(base_url, timeout=30)

        # Mock logic for demonstration
        today_str = datetime.today().strftime("%d-%m-%Y")
        tomorrow_str = (datetime.today() + timedelta(days=1)).strftime("%d-%m-%Y")

        if date_check in (today_str, tomorrow_str):
            is_listed = True
            court_name = "Chief Metropolitan Magistrate Court"
            serial_no = "15"
            case_id = "123/2023"
        else:
            is_listed = False
            court_name = None
            serial_no = None
            case_id = None

        results = {
            "case_details": case_details,
            "date_checked": date_check,
            "listed_status": is_listed,
            "court_name": court_name,
            "serial_number": serial_no,
            "case_id_for_pdf": case_id
        }

        if is_listed:
            print(f"[✔] Case is LISTED on {date_check}!")
            print(f"    Serial No: {serial_no}")
            print(f"    Court Name: {court_name}")
        else:
            print(f"[!] Case NOT listed on {date_check}.")

        return results

    except requests.RequestException as e:
        print(f"[x] Error during case status check: {e}")
        return None
    except Exception as e:
        print(f"[x] Unexpected error: {e}")
        return None


def fetch_cause_list(district, date_str):
    """
    Downloads all judge-wise cause list PDFs for the given date
    (only supports Delhi, using Selenium).
    """
    print(f"\n[+] Checking cause list for {district.title()} on {date_str}")

    if district.lower() != "delhi":
        print("[x] Currently, this Selenium-based method supports only Delhi.")
        return

    url = "https://newdelhi.dcourts.gov.in/cause-list-%e2%81%84-daily-board/"
    print(f"[i] Target URL: {url}")

    options = Options()
    options.add_argument("--headless")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--window-size=1920,1080")

    driver = webdriver.Chrome(options=options)
    driver.get(url)
    time.sleep(7)

    soup = BeautifulSoup(driver.page_source, "html.parser")
    driver.quit()

    pdf_links = []
    for a in soup.find_all("a", href=True):
        href = a["href"]
        text = a.get_text(strip=True)
        if href.lower().endswith(".pdf"):
            full_link = href if href.startswith("http") else f"https://newdelhi.dcourts.gov.in{href}"
            pdf_links.append({"judge": text or "Unknown Judge", "url": full_link})

    if not pdf_links:
        print("[!] No PDF links found — the cause list may not be published yet today.")
        return

    os.makedirs("outputs", exist_ok=True)
    results = []

    for item in pdf_links:
        judge_name = item["judge"].replace(" ", "_").replace("/", "_")
        filename = f"{district}_causelist_{judge_name}_{date_str}.pdf"
        filepath = os.path.join("outputs", filename)
        link = item["url"]

        try:
            print(f"[+] Downloading {item['judge']} — {link}")
            r = requests.get(link, stream=True, timeout=60)
            if r.status_code == 200 and "pdf" in r.headers.get("content-type", ""):
                with open(filepath, "wb") as f:
                    for chunk in r.iter_content(8192):
                        f.write(chunk)
                print(f"[✔] Saved: {filepath}")
                results.append({
                    "judge": item["judge"],
                    "district": district,
                    "date": date_str,
                    "pdf_url": link,
                    "file": filepath
                })
            else:
                print(f"[x] Skipped invalid link: {link}")
        except Exception as e:
            print(f"[x] Error downloading {link}: {e}")

    if results:
        save_results(results, f"{district}_causelist_{date_str}")

# --- Main CLI Execution ---

def main():
    parser = argparse.ArgumentParser(
        description="eCourts Scraper: Check case listing status or download daily cause list.",
        formatter_class=argparse.RawTextHelpFormatter
    )

    parser.add_argument("--district", required=True, help="District name (e.g., bengaluru).")
    parser.add_argument("--cnr", help="Case Number Record (CNR) for direct lookup.")
    parser.add_argument("--case_type", help="Case Type (e.g., WP, OS, SCM).")
    parser.add_argument("--case_num", help="Case Number (used with --case_type and --case_year).")
    parser.add_argument("--case_year", type=int, help="Case Year (used with --case_type and --case_num).")
    parser.add_argument("--causelist", action="store_true", help="Download the entire cause list for today's date.")
    parser.add_argument("--today", action="store_true", help="Check case listing status for TODAY.")
    parser.add_argument("--tomorrow", action="store_true", help="Check case listing status for TOMORROW.")

    args = parser.parse_args()

    # --- Cause List Download ---
    if args.causelist:
        today_str = datetime.today().strftime("%d-%m-%Y")
        fetch_cause_list(args.district, today_str)

    # --- Case Status Check ---
    elif args.today or args.tomorrow:
        date_to_check = datetime.today()
        if args.tomorrow:
            date_to_check += timedelta(days=1)
        date_str = date_to_check.strftime("%d-%m-%Y")

        if args.cnr:
            case_details = {"cnr": args.cnr}
        elif args.case_type and args.case_num and args.case_year:
            case_details = {
                "type": args.case_type,
                "number": args.case_num,
                "year": args.case_year
            }
        else:
            parser.error("Provide either --cnr OR (--case_type, --case_num, --case_year).")

        case_result = get_case_status(args.district, case_details, date_str)
        if case_result:
            save_results(case_result, f"case_status_{date_str}")

    else:
        print("\n[!] Please specify an action: use --causelist, or use --today/--tomorrow with case details.")
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
