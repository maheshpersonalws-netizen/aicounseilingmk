import os
import re
from google import genai
from google.genai import errors
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

PROMPTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "prompts")

def load_prompt_template(filename: str) -> str:
    """
    Loads a prompt template text file from the prompts directory.
    """
    filepath = os.path.join(PROMPTS_DIR, filename)
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Prompt template {filename} not found at {filepath}")
    with open(filepath, "r", encoding="utf-8") as f:
        return f.read()

def parse_tag(text: str, tag_name: str, default: str = "N/A") -> str:
    """
    Helper to parse custom tags or brackets, e.g. [PRIMARY_CAREER: ...] or <tag>...</tag>
    """
    pattern = rf"\[{tag_name}:\s*([^\]]+)\]"
    match = re.search(pattern, text, re.IGNORECASE)
    if match:
        return match.group(1).strip()
    
    # Fallback search for XML style tags
    pattern_xml = rf"<{tag_name}>(.*?)</{tag_name}>"
    match_xml = re.search(pattern_xml, text, re.IGNORECASE | re.DOTALL)
    if match_xml:
        return match_xml.group(1).strip()
        
    return default

def run_career_guidance_chain(profile: dict, dynamic_api_key: str = None) -> dict:
    """
    Runs the multi-stage AI Prompt architecture to generate a comprehensive career report.
    Returns a dictionary containing outputs of each stage and the final report.
    """
    # 1. Determine API key
    api_key = dynamic_api_key or os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("Gemini API Key is missing. Please provide it in the .env file or sidebar.")

    # 2. Initialize Gemini Client
    try:
        client = genai.Client(api_key=api_key)
    except Exception as e:
        raise RuntimeError(f"Failed to initialize Gemini Client: {e}")

    # Use the recommended Gemini model
    model_name = "gemini-3.6-flash"

    # Stage 1: Profile Analysis
    profile_analysis_template = load_prompt_template("profile_analysis.txt")
    p1_prompt = profile_analysis_template.format(
        name=profile.get("name", "Student"),
        email=profile.get("email", ""),
        phone=profile.get("phone", ""),
        current_education=profile.get("current_education", ""),
        course_degree=profile.get("course_degree", ""),
        college_university=profile.get("college_university", ""),
        current_year_semester=profile.get("current_year_semester", ""),
        skills=profile.get("skills", ""),
        interests=profile.get("interests", ""),
        career_goals=profile.get("career_goals", ""),
        preferred_career_field=profile.get("preferred_career_field", ""),
        current_experience=profile.get("current_experience", "")
    )
    
    try:
        r1 = client.models.generate_content(model=model_name, contents=p1_prompt)
        profile_analysis = r1.text
    except errors.APIError as e:
        raise RuntimeError(f"Gemini API Error in Stage 1 (Profile Analysis): {e}")

    # Stage 2: Career Path Recommendation
    career_paths_template = load_prompt_template("career_paths.txt")
    p2_prompt = career_paths_template.format(
        current_education=profile.get("current_education", ""),
        course_degree=profile.get("course_degree", ""),
        skills=profile.get("skills", ""),
        interests=profile.get("interests", ""),
        career_goals=profile.get("career_goals", ""),
        preferred_career_field=profile.get("preferred_career_field", ""),
        current_experience=profile.get("current_experience", ""),
        profile_analysis=profile_analysis
    )
    
    try:
        r2 = client.models.generate_content(model=model_name, contents=p2_prompt)
        career_paths = r2.text
    except errors.APIError as e:
        raise RuntimeError(f"Gemini API Error in Stage 2 (Career Paths): {e}")

    # Stage 3: Skill Recommendation
    skills_template = load_prompt_template("skills.txt")
    p3_prompt = skills_template.format(
        skills=profile.get("skills", ""),
        interests=profile.get("interests", ""),
        career_goals=profile.get("career_goals", ""),
        career_paths=career_paths
    )
    
    try:
        r3 = client.models.generate_content(model=model_name, contents=p3_prompt)
        skills_rec = r3.text
    except errors.APIError as e:
        raise RuntimeError(f"Gemini API Error in Stage 3 (Skills): {e}")

    # Stage 4: Degree Recommendation
    degrees_template = load_prompt_template("degrees.txt")
    p4_prompt = degrees_template.format(
        current_education=profile.get("current_education", ""),
        course_degree=profile.get("course_degree", ""),
        college_university=profile.get("college_university", ""),
        career_goals=profile.get("career_goals", ""),
        preferred_degree_mode=profile.get("preferred_degree_mode", "Not Sure Yet"),
        counseling_required=profile.get("counseling_required", ""),
        career_paths=career_paths
    )
    
    try:
        r4 = client.models.generate_content(model=model_name, contents=p4_prompt)
        recommended_degrees = r4.text
    except errors.APIError as e:
        raise RuntimeError(f"Gemini API Error in Stage 4 (Degrees): {e}")

    # Stage 5: University Recommendation
    universities_template = load_prompt_template("universities.txt")
    p5_prompt = universities_template.format(
        current_education=profile.get("current_education", ""),
        course_degree=profile.get("course_degree", ""),
        college_university=profile.get("college_university", ""),
        preferred_location=profile.get("preferred_location", "N/A"),
        preferred_degree_mode=profile.get("preferred_degree_mode", "Not Sure Yet"),
        budget_preferences=profile.get("budget_preferences", "N/A"),
        recommended_degrees=recommended_degrees
    )
    
    try:
        r5 = client.models.generate_content(model=model_name, contents=p5_prompt)
        recommended_universities = r5.text
    except errors.APIError as e:
        raise RuntimeError(f"Gemini API Error in Stage 5 (Universities): {e}")

    # Stage 6: Final Career Report Synthesizer
    final_report_template = load_prompt_template("final_report.txt")
    p6_prompt = final_report_template.format(
        name=profile.get("name", "Student"),
        current_education=profile.get("current_education", ""),
        course_degree=profile.get("course_degree", ""),
        college_university=profile.get("college_university", ""),
        profile_analysis=profile_analysis,
        career_paths=career_paths,
        skills=skills_rec,
        recommended_degrees=recommended_degrees,
        recommended_universities=recommended_universities
    )
    
    try:
        r6 = client.models.generate_content(model=model_name, contents=p6_prompt)
        final_report = r6.text
    except errors.APIError as e:
        raise RuntimeError(f"Gemini API Error in Stage 6 (Final Report): {e}")

    # Extract primary recommendations for leads metadata
    primary_career = parse_tag(career_paths, "PRIMARY_CAREER", profile.get("preferred_career_field", "N/A"))
    primary_degree = parse_tag(recommended_degrees, "PRIMARY_DEGREE", "N/A")

    # Clean primary recommendations if they still contain markdown formatting
    primary_career = re.sub(r'[*#_`]', '', primary_career).strip()
    primary_degree = re.sub(r'[*#_`]', '', primary_degree).strip()

    return {
        "profile_analysis": profile_analysis,
        "career_paths": career_paths,
        "skills_rec": skills_rec,
        "recommended_degrees": recommended_degrees,
        "recommended_universities": recommended_universities,
        "final_report": final_report,
        "primary_career": primary_career,
        "primary_degree": primary_degree
    }
