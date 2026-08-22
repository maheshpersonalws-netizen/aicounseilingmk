# AI Career Guidance & Lead Counseling Engine 🚀
**Developed by Mahesh Kumawat**  
**Internship Project for VaultofCodes**

![VaultofCodes AI Career Guidance & Lead Counseling Engine](./assets/screenshot.png)

Hey there! This is the repository for the AI-powered Career Guidance and Lead Generation Engine built for VaultofCodes. 

The main goal of this project was to build something that actually helps students figure out their next academic and career steps (with a personalized AI analysis), while helping the VaultofCodes team identify students who are interested in higher education and capture their details for counseling.

Instead of a generic chatbot, this is a web app with a structured questionnaire, an automated lead scoring/classification engine, a local database, and a direct Google Sheets sync.

---
<img width="1832" height="863" alt="Screenshot 2026-08-22 220226" src="https://github.com/user-attachments/assets/0002ba88-d03a-4d1a-8f61-2df20df6af93" />

## 🛠️ How It's Structured

Here is a quick look at where everything is:

*   `app.py`: This is the main Streamlit frontend. It runs the questionnaire wizard and houses the Counselor Portal dashboard so you can see leads in real-time.
*   `src/lead_manager.py`: Handles validating student info, determining if they are a "counseling lead", classifying them into groups (like `Online Degree Lead` or `Degree Explorer`), saving them to a local CSV backup, and pushing to Google Sheets.
*   `src/ai_engine.py`: This is where the magic happens. It coordinates the 6 stages of the Gemini API prompt pipeline.
*   `prompts/`: A folder containing 6 text files. We decoupled the prompts from the code to make them easy to tune.
    *   `profile_analysis.txt` - Evaluates the student's background, skills, and readiness.
    *   `career_paths.txt` - Recommends 3-5 paths and maps out gaps.
    *   `skills.txt` - Prioritizes what they should learn first with project suggestions.
    *   `degrees.txt` - Suggests relevant degrees (MCA, MSc, B.Tech, etc.) based on their current education.
    *   `universities.txt` - Recommends university pathways and lists factual requirements (like UGC-DEB/entrance exams).
    *   `final_report.txt` - Glues everything together into a neat, student-friendly Markdown report.
*   `samples/student_profiles.json`: A list of 8 test student profiles we used to verify the classification logic.
*   `tests/test_profiles.py`: A script to test our lead qualification code and ensure we aren't losing leads.

---

## 💻 Running It Locally

### 1. Install dependencies globally
Open your terminal (or PowerShell on Windows) in this folder and install all requirements globally:
```powershell
python -m pip install -r requirements.txt
```

### 2. Setup credentials
Create a file named `.env` in the root folder and add your Gemini API key (you can grab one from Google AI Studio) and your Google Sheets webapp URL (more on that below):
```ini
GEMINI_API_KEY=your_actual_key_here
GOOGLE_SHEET_WEBAPP_URL=your_google_sheets_webapp_url_here
GOOGLE_SHEET_NAME=AI Counseling Leads
```
*Note: If you don't want to create a `.env` file, you can also paste these keys directly into the sidebar of the web app when running it!*

### 3. Run the web application
```powershell
streamlit run app.py
```
This will launch the app and open it in your browser (typically `http://localhost:8501`).

---

## 🧪 Testing the Classification Pipeline

Before launching the app, you can test if our qualification rules are working. Run this command:
```powershell
python tests/test_profiles.py
```
This loads the 8 sample student profiles, checks if they qualify as leads, classifies them, and saves them to `leads.csv`. If you have a `GEMINI_API_KEY` set in your `.env`, it will also run a live test of the multi-stage AI generator for the first profile!

---

## 📊 Setting Up the Google Sheets Sync (Apps Script Method)

We built this to sync leads directly to a Google Sheet without having to deal with Google Cloud console, service accounts, or billing. Here is the easiest way to set it up:

1.  Create a blank **Google Sheet** on your drive.
2.  Open the sheet and go to **Extensions > Apps Script**.
3.  Delete any default code in the editor and paste this:
    ```javascript
    function doPost(e) {
      try {
        var sheet = SpreadsheetApp.getActiveSpreadsheet().getActiveSheet();
        var data = JSON.parse(e.postData.contents);
        
        // Write headers if it's a new sheet
        if (sheet.getLastRow() === 0) {
          sheet.appendRow([
            "Name", "Phone Number", "Email", "Current Education", "Current Course/Degree",
            "College", "Career Interest", "Preferred Degree Mode", "Counseling Required",
            "Preferred Specialization", "AI Recommended Career", "AI Recommended Degree",
            "Date/Time", "Lead Source", "Lead Type"
          ]);
        }
        
        // Append lead details
        sheet.appendRow([
          data.name || "", data.phone || "", data.email || "", data.current_education || "",
          data.course_degree || "", data.college_university || "", data.preferred_career_field || "",
          data.preferred_degree_mode || "", data.counseling_required || "", data.preferred_specialization || "",
          data.ai_recommended_career || "", data.ai_recommended_degree || "", data.timestamp || "",
          data.lead_source || "", data.lead_type || ""
        ]);
        
        return ContentService.createTextOutput(JSON.stringify({"status": "success"}))
          .setMimeType(ContentService.MimeType.JSON);
      } catch (error) {
        return ContentService.createTextOutput(JSON.stringify({"status": "error", "message": error.toString()}))
          .setMimeType(ContentService.MimeType.JSON);
      }
    }
    ```
4.  Click the **Save** (disk) icon.
5.  Click **Deploy > New deployment**.
6.  Click the gear icon and select **Web app**.
7.  Change settings:
    *   **Execute as**: Me
    *   **Who has access**: Anyone (this is important so our app can POST to it)
8.  Click **Deploy** (you might have to click 'Authorize Access' and select your account).
9.  Copy the **Web app URL** and paste it into the Streamlit sidebar or your `.env` file.
"# aicounseilingmk" 
