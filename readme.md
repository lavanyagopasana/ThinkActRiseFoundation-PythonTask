# eCourts Scraper 🏛️
**Intern Project — ThinkArise Foundation**

A Python automation script to check case listings and fetch cause lists from the [eCourts](https://services.ecourts.gov.in/ecourtindia_v6/) portal.

## 🚀 Features
- Input case details via command line (CNR or case number)
- Check if a case is listed today or tomorrow
- Display serial number and court name if listed
- Save all results as JSON in `/outputs/`

## ⚙️ Usage
```bash
python eCourts_scraper.py --district bengaluru --cnr MH123456789012345 --today
