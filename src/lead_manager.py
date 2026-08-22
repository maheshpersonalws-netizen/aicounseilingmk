import os
import csv
import json
from datetime import datetime
import requests

# Local CSV database file
CSV_FILE_PATH = "leads.csv"

# Fields in the CSV and Google Sheet
FIELDNAMES = [
    "Name",
    "Phone Number",
    "Email",
    "Current Education",
    "Current Course/Degree",
    "College",
    "Career Interest",
    "Preferred Degree Mode",
    "Counseling Required",
    "Preferred Specialization",
    "AI Recommended Career",
    "AI Recommended Degree",
    "Date/Time",
    "Lead Source",
    "Lead Type"
]

def qualify_lead(profile: dict) -> bool:
    """
    Qualifies a lead based on higher education plans and counseling needs.
    """
    degree_mode = profile.get("preferred_degree_mode", "").strip()
    counseling_required = profile.get("counseling_required", "").strip()

    # Lead qualification rules
    is_online_distance = degree_mode in ["Online Degree", "Distance Learning"]
    wants_counseling_info = counseling_required in ["Yes, I want counseling", "Yes, I want more information"]

    return is_online_distance or wants_counseling_info

def classify_lead(profile: dict) -> str:
    """
    Classifies the lead type based on student responses.
    """
    degree_mode = profile.get("preferred_degree_mode", "").strip()
    counseling_required = profile.get("counseling_required", "").strip()
    is_qualified = qualify_lead(profile)

    if not is_qualified:
        if counseling_required == "No, I just want career guidance":
            return "Career Guidance Only"
        else:
            return "Degree Explorer"

    # For qualified leads, classify further
    if degree_mode == "Online Degree":
        return "Online Degree Lead"
    elif degree_mode == "Distance Learning":
        return "Online Degree Lead"  # Or Distance Degree Lead
    elif degree_mode == "Offline/Regular Degree":
        return "Offline Degree Lead"
    elif degree_mode == "Hybrid":
        return "Hybrid Degree Lead"
    elif counseling_required == "Yes, I want counseling":
        return "Counseling Interested"
    elif degree_mode == "Not Sure Yet":
        return "Undecided"
    
    return "Degree Explorer"

def save_to_local_csv(lead_data: dict) -> bool:
    """
    Saves or updates lead data in a local CSV file.
    Handles duplicate leads by overwriting previous entries with the same email.
    """
    email = lead_data.get("Email", "").strip().lower()
    if not email:
        return False

    temp_leads = []
    updated = False
    
    # Read existing leads if CSV exists
    if os.path.exists(CSV_FILE_PATH):
        try:
            with open(CSV_FILE_PATH, mode='r', newline='', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    # If duplicate found, overwrite it with the new lead data
                    if row.get("Email", "").strip().lower() == email:
                        temp_leads.append(lead_data)
                        updated = True
                    else:
                        temp_leads.append(row)
        except Exception as e:
            print(f"Error reading local CSV: {e}")

    # If it wasn't an update, just append to list
    if not updated:
        temp_leads.append(lead_data)

    # Write all leads back
    try:
        with open(CSV_FILE_PATH, mode='w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
            writer.writeheader()
            for lead in temp_leads:
                # Ensure only defined fields are written
                clean_lead = {k: lead.get(k, "") for k in FIELDNAMES}
                writer.writerow(clean_lead)
        return True
    except Exception as e:
        print(f"Error writing to local CSV: {e}")
        return False

def sync_to_google_sheet_webapp(lead_data: dict, webapp_url: str) -> bool:
    """
    Sends lead data to a Google Apps Script Web App URL via HTTP POST.
    """
    payload = {
        "name": lead_data.get("Name"),
        "phone": lead_data.get("Phone Number"),
        "email": lead_data.get("Email"),
        "current_education": lead_data.get("Current Education"),
        "course_degree": lead_data.get("Current Course/Degree"),
        "college_university": lead_data.get("College"),
        "preferred_career_field": lead_data.get("Career Interest"),
        "preferred_degree_mode": lead_data.get("Preferred Degree Mode"),
        "counseling_required": lead_data.get("Counseling Required"),
        "preferred_specialization": lead_data.get("Preferred Specialization"),
        "ai_recommended_career": lead_data.get("AI Recommended Career"),
        "ai_recommended_degree": lead_data.get("AI Recommended Degree"),
        "timestamp": lead_data.get("Date/Time"),
        "lead_source": lead_data.get("Lead Source"),
        "lead_type": lead_data.get("Lead Type")
    }
    
    try:
        response = requests.post(webapp_url, json=payload, timeout=10)
        if response.status_code == 200:
            result = response.json()
            return result.get("status") == "success"
    except Exception as e:
        print(f"Error syncing to Google Apps Script: {e}")
    return False

def sync_to_google_sheet_gspread(lead_data: dict, credentials_path: str, sheet_name: str) -> bool:
    """
    Syncs lead data using gspread Service Account authentication.
    """
    try:
        import gspread
        from google.oauth2.service_account import Credentials
        
        scopes = [
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive"
        ]
        
        creds = Credentials.from_service_account_file(credentials_path, scopes=scopes)
        client = gspread.authorize(creds)
        
        # Open sheet or create it if shared correctly
        sheet = client.open(sheet_name).sheet1
        
        # Check for headers
        headers = sheet.row_values(1)
        if not headers:
            sheet.append_row(FIELDNAMES)
            
        row_to_append = [lead_data.get(field, "") for field in FIELDNAMES]
        
        # Deduplication search in sheet (by Email in column 3)
        emails = sheet.col_values(3)
        email_to_find = lead_data.get("Email", "").strip().lower()
        
        found_row_idx = -1
        for idx, val in enumerate(emails):
            if val.strip().lower() == email_to_find:
                found_row_idx = idx + 1 # 1-indexed
                break
                
        if found_row_idx > 0:
            # Update existing row
            # gspread cell range update or cell update
            for col_idx, field in enumerate(FIELDNAMES):
                sheet.update_cell(found_row_idx, col_idx + 1, lead_data.get(field, ""))
        else:
            # Append new row
            sheet.append_row(row_to_append)
            
        return True
    except Exception as e:
        print(f"Error syncing with gspread: {e}")
        return False

def process_lead(profile: dict, ai_career: str = "", ai_degree: str = "") -> dict:
    """
    Validates, qualifies, classifies, and saves the student lead.
    """
    # 1. Basic validation
    name = profile.get("name", "").strip()
    email = profile.get("email", "").strip()
    phone = profile.get("phone", "").strip()

    if not name or not email or not phone:
        return {
            "status": "ignored",
            "reason": "Missing Name, Email, or Phone",
            "qualified": False,
            "lead_type": "Incomplete"
        }

    # 2. Qualify and Classify
    is_qualified = qualify_lead(profile)
    lead_type = classify_lead(profile)

    # 3. Construct lead record
    lead_data = {
        "Name": name,
        "Phone Number": phone,
        "Email": email,
        "Current Education": profile.get("current_education", ""),
        "Current Course/Degree": profile.get("course_degree", ""),
        "College": profile.get("college_university", ""),
        "Career Interest": profile.get("preferred_career_field", ""),
        "Preferred Degree Mode": profile.get("preferred_degree_mode", ""),
        "Counseling Required": profile.get("counseling_required", ""),
        "Preferred Specialization": profile.get("preferred_specialization", "N/A"),
        "AI Recommended Career": ai_career,
        "AI Recommended Degree": ai_degree,
        "Date/Time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "Lead Source": "AI Career Counseling Web App",
        "Lead Type": lead_type
    }

    # Save locally as audit/fallback
    saved_local = save_to_local_csv(lead_data)

    sync_status = "Not Qualified"
    sheet_synced = False

    # Sync to sheets if qualified
    if is_qualified:
        # Check for Google Apps Script Web App URL first
        webapp_url = os.getenv("GOOGLE_SHEET_WEBAPP_URL")
        gspread_creds = os.getenv("GOOGLE_SHEETS_JSON_KEY_PATH")
        sheet_name = os.getenv("GOOGLE_SHEET_NAME", "AI Counseling Leads")

        if webapp_url:
            sheet_synced = sync_to_google_sheet_webapp(lead_data, webapp_url)
            sync_status = "Synced (Web App API)" if sheet_synced else "Sync Failed (Web App API)"
        elif gspread_creds and os.path.exists(gspread_creds):
            sheet_synced = sync_to_google_sheet_gspread(lead_data, gspread_creds, sheet_name)
            sync_status = "Synced (gspread API)" if sheet_synced else "Sync Failed (gspread API)"
        else:
            sync_status = "No Sheet Credentials Configured"

    return {
        "status": "success",
        "qualified": is_qualified,
        "lead_type": lead_type,
        "saved_local": saved_local,
        "sheet_synced": sheet_synced,
        "sync_status": sync_status,
        "lead_data": lead_data
    }
