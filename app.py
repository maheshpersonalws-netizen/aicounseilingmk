import os
import pandas as pd
import streamlit as st
from datetime import datetime
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Import our custom modules
from src.lead_manager import process_lead, FIELDNAMES, CSV_FILE_PATH, qualify_lead, classify_lead
from src.ai_engine import run_career_guidance_chain


# --- Page Configuration ---
st.set_page_config(
    page_title="AI Career Guidance & Counselor Lead Engine",
    page_icon="◆",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Theme Toggle & Design System ---
if "theme" not in st.session_state:
    st.session_state.theme = "light"

def toggle_theme():
    st.session_state.theme = "dark" if st.session_state.theme == "light" else "light"

IS_DARK = st.session_state.theme == "dark"

# Dynamic CSS styling based on dark/light mode
# Note: Streamlit custom styles
BG_COLOR = "#09090b" if IS_DARK else "#ffffff"
BG_SUBTLE = "#0c0c0f" if IS_DARK else "#f9fafb"
CARD_COLOR = "#0c0c0f" if IS_DARK else "#ffffff"
BORDER_COLOR = "#1e1e24" if IS_DARK else "#e4e4e7"
TEXT_COLOR = "#fafafa" if IS_DARK else "#09090b"
TEXT_MUTED = "#a1a1aa" if IS_DARK else "#71717a"
ACCENT_COLOR = "#2563eb"

CSS = f"""
<style>
    /* Global modifications */
    html, body, [data-testid="stAppViewContainer"], [data-testid="stApp"], .main, .block-container, section[data-testid="stMain"] {{
        background-color: {BG_COLOR} !important;
        color: {TEXT_COLOR} !important;
        font-family: 'DM Sans', -apple-system, sans-serif !important;
    }}
    
    .block-container {{
        padding: 1.5rem 2rem 2rem !important;
        max-width: 1360px !important;
    }}

    /* Card styling */
    .styled-card {{
        background: {CARD_COLOR};
        border: 1px solid {BORDER_COLOR};
        border-radius: 10px;
        padding: 1.5rem;
        margin-bottom: 1rem;
        box-shadow: 0 1px 3px rgba(0,0,0,0.04);
    }}

    .card-title {{
        font-size: 1.1rem;
        font-weight: 600;
        margin-bottom: 0.5rem;
        color: {TEXT_COLOR};
    }}

    .card-desc {{
        font-size: 0.85rem;
        color: {TEXT_MUTED};
        margin-bottom: 1rem;
    }}

    /* Metric cards */
    .metric-grid {{
        display: flex;
        gap: 1rem;
        margin-bottom: 1.5rem;
    }}
    .metric-card {{
        flex: 1;
        background: {CARD_COLOR};
        border: 1px solid {BORDER_COLOR};
        border-radius: 10px;
        padding: 1rem 1.25rem;
        box-shadow: 0 1px 2px rgba(0,0,0,0.03);
    }}
    .metric-label {{
        font-size: 0.78rem;
        color: {TEXT_MUTED};
        font-weight: 500;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }}
    .metric-value {{
        font-size: 1.6rem;
        font-weight: 700;
        color: {TEXT_COLOR};
        margin-top: 2px;
    }}
    .metric-sub {{
        font-size: 0.72rem;
        color: #10b981;
        margin-top: 4px;
        font-weight: 500;
    }}

    /* Data table */
    .data-table {{
        width: 100%;
        border-collapse: separate;
        border-spacing: 0;
        font-size: 0.82rem;
        margin-top: 1rem;
    }}
    .data-table th {{
        text-align: left;
        padding: 0.75rem 1rem;
        color: {TEXT_MUTED};
        font-weight: 600;
        font-size: 0.75rem;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        border-bottom: 1px solid {BORDER_COLOR};
        background-color: {BG_SUBTLE};
    }}
    .data-table td {{
        padding: 0.75rem 1rem;
        color: {TEXT_COLOR};
        border-bottom: 1px solid {BORDER_COLOR};
    }}
    .data-table tr:hover td {{
        background-color: {BG_SUBTLE};
    }}

    /* Badge classes */
    .badge {{
        display: inline-block;
        padding: 2px 8px;
        border-radius: 6px;
        font-size: 0.72rem;
        font-weight: 500;
        text-align: center;
    }}
    .badge-online {{ color: #3b82f6; background: rgba(59, 130, 246, 0.1); }}
    .badge-offline {{ color: #10b981; background: rgba(16, 185, 129, 0.1); }}
    .badge-counseling {{ color: #8b5cf6; background: rgba(139, 92, 246, 0.1); }}
    .badge-explorer {{ color: #f59e0b; background: rgba(245, 158, 11, 0.1); }}
    .badge-guidance {{ color: #6b7280; background: rgba(107, 114, 128, 0.1); }}
    .badge-undecided {{ color: #ec4899; background: rgba(236, 72, 153, 0.1); }}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

# --- Sidebar Configuration ---
with st.sidebar:
    st.markdown("### ⚙️ Engine Configurations")
    
    # 1. API Key Input
    # Load default from env, but let user override
    env_api_key = os.getenv("GEMINI_API_KEY", "")
    api_key_input = st.text_input(
        "Gemini API Key",
        value=env_api_key,
        type="password",
        help="Required for career analysis reports. Get one from Google AI Studio."
    )
    
    # 2. Google Sheets Configuration
    env_sheet_url = os.getenv("GOOGLE_SHEET_WEBAPP_URL", "")
    sheet_url_input = st.text_input(
        "Google Sheets Web App URL",
        value=env_sheet_url,
        help="HTTP POST endpoint of Google Apps Script Web App for lead storage."
    )
    
    env_sheet_name = os.getenv("GOOGLE_SHEET_NAME", "AI Counseling Leads")
    sheet_name_input = st.text_input("Google Sheet Name", value=env_sheet_name)
    
    # Expose configs as env vars dynamically
    if api_key_input:
        os.environ["GEMINI_API_KEY"] = api_key_input
    if sheet_url_input:
        os.environ["GOOGLE_SHEET_WEBAPP_URL"] = sheet_url_input
    if sheet_name_input:
        os.environ["GOOGLE_SHEET_NAME"] = sheet_name_input
        
    st.markdown("---")
    # Brand logo and display settings
    st.markdown("### 🎨 Display Preferences")
    theme_label = "☀️ Light Mode" if IS_DARK else "🌙 Dark Mode"
    st.button(theme_label, on_click=toggle_theme, use_container_width=True)
    
    st.markdown("---")
    st.markdown(
        """
        <div style="font-size: 0.75rem; color: #71717a; text-align: center;">
            <b>VaultofCodes</b> Lead Engine v1.0<br>
            Developed by Mahesh Kumawat<br>
            Powered by Gemini 3.6 Flash
        </div>
        """,
        unsafe_allow_html=True
    )

# --- Main App Interface Header ---
head_left, head_right = st.columns([10, 2])
with head_left:
    st.markdown(
        """
        <div style="display: flex; align-items: center; gap: 10px;">
            <span style="font-size: 2.2rem; color: #2563eb;">◆</span>
            <h1 style="margin: 0; font-size: 2rem; font-weight: 700;">VaultofCodes AI Lead & Career Engine</h1>
        </div>
        <p style="margin: 0.2rem 0 1.5rem 2.8rem; font-size: 0.9rem; color: #71717a;">
            Personalized Career Counseling & Degree Recommendations for Students
        </p>
        """,
        unsafe_allow_html=True
    )

# Navigation tabs
tab1, tab2 = st.tabs(["🚀 Career Assessment", "📊 Lead Management Portal"])

# --- TAB 1: CAREER ASSESSMENT ---
with tab1:
    st.markdown(
        """
        <div class="styled-card">
            <div class="card-title">Discover Your Perfect Career & Degree Path</div>
            <div class="card-desc">Answer a few simple questions about your studies, interest areas, and expectations. Our AI will build a personalized short-term and long-term action plan.</div>
        </div>
        """,
        unsafe_allow_html=True
    )
    
    # Questionnaire form layout
    with st.form("assessment_form"):
        # Section 1: Contact details
        st.subheader("1. Tell us about yourself")
        c1, c2, c3 = st.columns(3)
        with c1:
            name_in = st.text_input("Full Name *", placeholder="Enter your full name")
        with c2:
            email_in = st.text_input("Email Address *", placeholder="student@example.com")
        with c3:
            phone_in = st.text_input("Phone / WhatsApp Number *", placeholder="+91 XXXXX XXXXX")

        # Section 2: Education Details
        st.subheader("2. Your Academic Background")
        c4, c5, c6, c7 = st.columns(4)
        with c4:
            edu_level = st.selectbox(
                "Current Education Level *",
                ["High School (10th/12th)", "Diploma", "Undergraduate Degree", "Postgraduate Degree", "Other"]
            )
        with c5:
            course_deg = st.text_input("Current Course / Specialization *", placeholder="e.g. BCA, Class 12 Science, B.Com")
        with c6:
            college = st.text_input("College / University / School *", placeholder="Name of your institution")
        with c7:
            year_sem = st.selectbox(
                "Current Year / Semester *",
                ["1st Year", "2nd Year", "3rd Year", "4th Year", "Final Semester", "Completed / Graduate", "Other"]
            )

        # Section 3: Skills, Goals & Experience
        st.subheader("3. Skills, Interests & Career Goals")
        c8, c9 = st.columns(2)
        with c8:
            skills_in = st.text_area("Your current skills (comma separated) *", placeholder="e.g. Python, Communication, HTML, MS Excel")
            interests_in = st.text_area("Your core interest areas (comma separated) *", placeholder="e.g. Web design, Data science, Marketing, Financial analysis")
        with c9:
            career_goals_in = st.text_area("What are your long-term career goals? *", placeholder="e.g. I want to work as a Software Engineer in a global tech company and eventually lead a development team.")
            experience_in = st.selectbox(
                "Your current work experience level *",
                ["Fresher / No experience", "Internship experience", "1-2 years experience", "3+ years experience"]
            )

        # Section 4: Higher Education Preferences
        st.subheader("4. Higher Education & Counseling Preference")
        c10, c11 = st.columns(2)
        with c10:
            preferred_degree_field = st.text_input(
                "Preferred Career Field of Interest *",
                placeholder="e.g. Full Stack Development, Data Science, Digital Marketing"
            )
            degree_mode = st.selectbox(
                "How are you planning to pursue your next degree or higher education? *",
                [
                    "Online Degree",
                    "Offline/Regular Degree",
                    "Hybrid",
                    "Distance Learning",
                    "Not Sure Yet"
                ]
            )
        with c11:
            counseling_req = st.selectbox(
                "Would you like help choosing the right degree, university, or specialization? *",
                [
                    "Yes, I want counseling",
                    "Yes, I want more information",
                    "Maybe, I'm exploring options",
                    "No, I just want career guidance"
                ]
            )
            
        # Conditional Higher Education fields
        # Note: In Streamlit forms, direct conditional layout update requires form submission or columns.
        # To make it truly conditional, we show them as optional or let them be processed.
        # Since it's a form, we'll display them with a notice.
        st.write("---")
        st.markdown("**🎓 Higher Education Preferences (Optional - Fill if you are planning study/counseling)**")
        c12, c13, c14 = st.columns(3)
        with c12:
            pref_location = st.text_input("Preferred Study Location", placeholder="e.g. Bangalore, USA, Remote")
        with c13:
            budget_pref = st.selectbox(
                "Budget/Preference for Higher Education",
                [
                    "Under INR 1 Lakh total",
                    "INR 1 - 2 Lakhs total",
                    "INR 2 - 4 Lakhs total",
                    "INR 4 - 8 Lakhs total",
                    "Above INR 8 Lakhs / Study Abroad",
                    "Not Applicable"
                ]
            )
        with c14:
            pref_specialization = st.text_input("Preferred Specialization interest", placeholder="e.g. AI/ML, Finance, HR")

        st.markdown("<p style='font-size:0.75rem; color:#ef4444;'>* Required fields must be filled to generate a valid report.</p>", unsafe_allow_html=True)
        
        # Submit Button
        submit_btn = st.form_submit_button("Generate Personalized AI Career Guidance Report 🚀")
        
    # Process Form Submission
    if submit_btn:
        # Check required fields
        if not (name_in and email_in and phone_in and course_deg and college and skills_in and interests_in and career_goals_in and preferred_degree_field):
            st.error("⚠️ Please fill in all the required fields (*).")
        elif not api_key_input:
            st.error("🔑 Please set your Gemini API Key in the sidebar configuration to run the AI Career guidance engine.")
        else:
            # Package student profile data
            student_profile = {
                "name": name_in.strip(),
                "email": email_in.strip(),
                "phone": phone_in.strip(),
                "current_education": edu_level,
                "course_degree": course_deg.strip(),
                "college_university": college.strip(),
                "current_year_semester": year_sem,
                "skills": skills_in.strip(),
                "interests": interests_in.strip(),
                "career_goals": career_goals_in.strip(),
                "preferred_career_field": preferred_degree_field.strip(),
                "current_experience": experience_in,
                "preferred_degree_mode": degree_mode,
                "counseling_required": counseling_req,
                "preferred_location": pref_location.strip() if pref_location else "N/A",
                "budget_preferences": budget_pref,
                "preferred_specialization": pref_specialization.strip() if pref_specialization else "N/A"
            }
            
            # Run the multi-stage AI prompt chain with visual progress tracking
            st.info("🔄 Running multi-stage AI Prompt architecture. Please wait...")
            
            analysis_container = st.container()
            with analysis_container:
                # Sequence progress updates
                prog_bar = st.progress(0)
                status_text = st.empty()
                
                try:
                    # Stage 1: Profile Analysis
                    status_text.text("🤖 Step 1/6: Performing initial student profile analysis...")
                    prog_bar.progress(15)
                    # (The actual orchestrator runs the full chain, so we run it and show updates)
                    
                    # Run full chain
                    ai_results = run_career_guidance_chain(student_profile, dynamic_api_key=api_key_input)
                    
                    prog_bar.progress(100)
                    status_text.success("✅ AI Career Report generated successfully!")
                    
                    # 2. Process Lead Capture
                    st.write("---")
                    lead_res = process_lead(
                        student_profile, 
                        ai_career=ai_results.get("primary_career", "N/A"), 
                        ai_degree=ai_results.get("primary_degree", "N/A")
                    )
                    
                    # Visual lead capture notification
                    if lead_res["qualified"]:
                        st.success(
                            f"✨ **Lead Qualified!** Classified as **{lead_res['lead_type']}**. "
                            f"Lead data synced locally and sent to sheets database. Sync Status: {lead_res['sync_status']}."
                        )
                    else:
                        st.info(
                            f"ℹ️ Classified as **{lead_res['lead_type']}** (Career Guidance Only). "
                            f"Details logged locally for statistics."
                        )
                    
                    # 3. Render Final Career Report in UI
                    st.write("---")
                    st.subheader("📋 Your Personalized AI Career Report")
                    st.markdown(ai_results["final_report"])
                    
                    # Download option
                    st.download_button(
                        label="Download Career Report as Markdown File 📥",
                        data=ai_results["final_report"],
                        file_name=f"{student_profile['name'].replace(' ', '_')}_Career_Report.md",
                        mime="text/markdown"
                    )
                    
                except Exception as e:
                    prog_bar.progress(0)
                    status_text.empty()
                    st.error(f"❌ An error occurred during AI analysis: {e}")

# --- TAB 2: LEAD MANAGEMENT PORTAL (COUNSELORS ONLY) ---
with tab2:
    st.html(
        """
        <div class="styled-card">
            <div class="card-title">VaultofCodes Counselor Portal & Dashboard</div>
            <div class="card-desc">Monitor captured student leads, review qualifications, track counseling intentions, and export data.</div>
        </div>
        """
    )
    
    # Load and process local CSV data
    if not os.path.exists(CSV_FILE_PATH) or os.stat(CSV_FILE_PATH).st_size == 0:
        st.info("📂 No student leads have been captured yet. Complete a career assessment to populate the database.")
    else:
        try:
            df = pd.read_csv(CSV_FILE_PATH)
            
            # --- KPI Indicators ---
            total_leads = len(df)
            
            # Calculate qualified leads based on the qualification logic
            # (Email list is qualified if lead type is not Career Guidance Only)
            qualified_df = df[df["Lead Type"] != "Career Guidance Only"]
            qualified_leads = len(qualified_df)
            conversion_rate = (qualified_leads / total_leads * 100) if total_leads > 0 else 0
            
            kpi1, kpi2, kpi3 = st.columns(3)
            with kpi1:
                st.html(
                    f"""
                    <div class="metric-card">
                        <div class="metric-label">Total Submissions</div>
                        <div class="metric-value">{total_leads}</div>
                    </div>
                    """
                )
            with kpi2:
                st.html(
                    f"""
                    <div class="metric-card">
                        <div class="metric-label">Qualified Counseling Leads</div>
                        <div class="metric-value">{qualified_leads}</div>
                    </div>
                    """
                )
            with kpi3:
                st.html(
                    f"""
                    <div class="metric-card">
                        <div class="metric-label">Lead Qualification Rate</div>
                        <div class="metric-value">{conversion_rate:.1f}%</div>
                        <div class="metric-sub">Targeting Higher Education</div>
                    </div>
                    """
                )
            
            # --- Filters ---
            st.markdown("### 🔍 Lead Search & Filters")
            cf1, cf2, cf3 = st.columns(3)
            with cf1:
                search_query = st.text_input("Search student by Name or Email", placeholder="Search...")
            with cf2:
                type_filter = st.multiselect(
                    "Filter by Lead Type",
                    options=list(df["Lead Type"].dropna().unique()),
                    default=list(df["Lead Type"].dropna().unique())
                )
            with cf3:
                mode_filter = st.multiselect(
                    "Filter by Preferred Degree Mode",
                    options=list(df["Preferred Degree Mode"].dropna().unique()),
                    default=list(df["Preferred Degree Mode"].dropna().unique())
                )
                
            # Apply Filters
            filtered_df = df.copy()
            if search_query:
                filtered_df = filtered_df[
                    filtered_df["Name"].str.contains(search_query, case=False, na=False) |
                    filtered_df["Email"].str.contains(search_query, case=False, na=False)
                ]
            if type_filter:
                filtered_df = filtered_df[filtered_df["Lead Type"].isin(type_filter)]
            if mode_filter:
                filtered_df = filtered_df[filtered_df["Preferred Degree Mode"].isin(mode_filter)]
                
            st.write(f"Showing {len(filtered_df)} of {len(df)} captured student leads.")
            
            # --- Display Data Table ---
            # Helper to style lead type badge in html table
            def make_badge(lead_type):
                lt = str(lead_type).strip().lower()
                if "online" in lt:
                    return f'<span class="badge badge-online">{lead_type}</span>'
                elif "offline" in lt or "regular" in lt:
                    return f'<span class="badge badge-offline">{lead_type}</span>'
                elif "counseling" in lt or "interested" in lt:
                    return f'<span class="badge badge-counseling">{lead_type}</span>'
                elif "explorer" in lt:
                    return f'<span class="badge badge-explorer">{lead_type}</span>'
                elif "undecided" in lt:
                    return f'<span class="badge badge-undecided">{lead_type}</span>'
                else:
                    return f'<span class="badge badge-guidance">{lead_type}</span>'

            # Constructing customized HTML Table
            rows_html = ""
            for idx, r in filtered_df.iterrows():
                badge_html = make_badge(r.get("Lead Type", "Guidance"))
                rows_html += f"""
                <tr>
                    <td><b>{r.get('Name')}</b><br><small style="color:{TEXT_MUTED}">{r.get('Email')}</small></td>
                    <td>{r.get('Phone Number')}</td>
                    <td>{r.get('Current Education')}<br><small style="color:{TEXT_MUTED}">{r.get('Current Course/Degree')}</small></td>
                    <td>{r.get('Preferred Degree Mode')}</td>
                    <td>{badge_html}</td>
                    <td>{r.get('AI Recommended Career', 'N/A')}</td>
                    <td>{r.get('Date/Time')}</td>
                </tr>
                """
                
            table_html = f"""
            <table class="data-table">
                <thead>
                    <tr>
                        <th>Student Name & Email</th>
                        <th>Phone Number</th>
                        <th>Current Academics</th>
                        <th>Preferred Mode</th>
                        <th>Classification</th>
                        <th>AI Recommendation</th>
                        <th>Submission Date</th>
                    </tr>
                </thead>
                <tbody>
                    {rows_html if rows_html else '<tr><td colspan="7" style="text-align:center;">No records found matching filters.</td></tr>'}
                </tbody>
            </table>
            """
            
            st.html(table_html)
            
            # --- Export Lead Database ---
            st.write("")
            csv_data = filtered_df.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="Export Filtered Leads as CSV 📥",
                data=csv_data,
                file_name=f"counseling_leads_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv",
                use_container_width=False
            )
            
        except Exception as e:
            st.error(f"Error loading lead data: {e}")
            
    # Help guide on Google Sheets Apps Script Setup
    st.write("---")
    with st.expander("ℹ️ Google Sheets Apps Script Integration Guide"):
        st.markdown(
            """
            To sync captured qualified leads with a Google Sheet instantly:
            
            1. Create a new **Google Sheet** (e.g. titled "AI Counseling Leads").
            2. In the Google Sheet menu, go to **Extensions > Apps Script**.
            3. Delete any default code and paste the following Google Apps Script code:
            
            ```javascript
            function doPost(e) {
              try {
                var sheet = SpreadsheetApp.getActiveSpreadsheet().getActiveSheet();
                var data = JSON.parse(e.postData.contents);
                
                // Add header row if sheet is empty
                if (sheet.getLastRow() === 0) {
                  sheet.appendRow([
                    "Name", "Phone Number", "Email", "Current Education", "Current Course/Degree",
                    "College", "Career Interest", "Preferred Degree Mode", "Counseling Required",
                    "Preferred Specialization", "AI Recommended Career", "AI Recommended Degree",
                    "Date/Time", "Lead Source", "Lead Type"
                  ]);
                }
                
                // Append lead data
                sheet.appendRow([
                  data.name || "",
                  data.phone || "",
                  data.email || "",
                  data.current_education || "",
                  data.course_degree || "",
                  data.college_university || "",
                  data.preferred_career_field || "",
                  data.preferred_degree_mode || "",
                  data.counseling_required || "",
                  data.preferred_specialization || "",
                  data.ai_recommended_career || "",
                  data.ai_recommended_degree || "",
                  data.timestamp || "",
                  data.lead_source || "",
                  data.lead_type || ""
                ]);
                
                return ContentService.createTextOutput(JSON.stringify({"status": "success"}))
                  .setMimeType(ContentService.MimeType.JSON);
              } catch (error) {
                return ContentService.createTextOutput(JSON.stringify({"status": "error", "message": error.toString()}))
                  .setMimeType(ContentService.MimeType.JSON);
              }
            }
            ```
            
            4. Click the **Save** icon.
            5. Click **Deploy > New deployment**.
            6. Select type: **Web app**.
            7. Set configurations:
               - **Execute as:** Me (your email)
               - **Who has access:** Anyone
            8. Click **Deploy**, authorize permissions, and copy the **Web app URL**.
            9. Paste this copied URL in the **Google Sheets Web App URL** input in the sidebar of this app.
            
            Qualified counseling leads will now be synced in real-time to your Google Sheet!
            """
        )
