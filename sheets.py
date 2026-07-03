"""
Google Sheets writer for the voice bot.

Setup (one-time):
1. Go to console.cloud.google.com -> create/select a project
2. Enable "Google Sheets API"
3. Create a Service Account -> generate a JSON key -> save as service_account.json in this folder
4. Create a Google Sheet named exactly what's in GOOGLE_SHEET_NAME (.env)
5. Share that sheet with the service account's email (found inside service_account.json,
   looks like xxxx@xxxx.iam.gserviceaccount.com) with Editor access
6. Add header row to the sheet: timestamp | name | email | phone | notes
"""

import os
import datetime
import gspread
from google.oauth2.service_account import Credentials

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]


def get_sheet():
    creds_file = os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE", "service_account.json")
    sheet_name = os.getenv("GOOGLE_SHEET_NAME", "VoiceBot Leads")

    creds = Credentials.from_service_account_file(creds_file, scopes=SCOPES)
    client = gspread.authorize(creds)
    return client.open(sheet_name).sheet1


def save_customer_details(name: str, email: str = "", phone: str = "", notes: str = "") -> dict:
    """
    Appends a row to the connected Google Sheet.
    Returns a dict so the calling agent code can confirm success/failure.
    """
    try:
        sheet = get_sheet()
        timestamp = datetime.datetime.now().isoformat(timespec="seconds")
        sheet.append_row([timestamp, name, email, phone, notes])
        return {"success": True}
    except Exception as e:
        return {"success": False, "error": str(e)}
