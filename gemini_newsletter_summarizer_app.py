import streamlit as st
import pandas as pd
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv
import anthropic
from google import genai  # New 2026 SDK
import re

# --- UI INITIALIZATION ---
st.set_page_config(page_title="Biomedical AI Intel", layout="wide")
st.title("🔬 Biomedical AI Intelligence System")

# Load API Keys
load_dotenv()
anthropic_key = os.getenv("ANTHROPIC_API_KEY")
google_key = os.getenv("GOOGLE_API_KEY")

# Initialize Clients
client_anthropic = anthropic.Anthropic(api_key=anthropic_key)
client_google = genai.Client(api_key=google_key)

# --- SCRAPING & MERGING HELPERS ---

def get_headers():
    return {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}

def parse_date_from_text(text):
    date_pattern = r'([A-Z][a-z]{2,8}\s\d{1,2},\s\d{4})'
    match = re.search(date_pattern, text)
    if match:
        for fmt in ("%b %d, %Y", "%B %d, %Y"):
            try: return datetime.strptime(match.group(1), fmt).date()
            except: continue
    return None

def get_actual_batch_issues(start_date, end_date):
    found_map = {} 
    url = "https://www.deeplearning.ai/the-batch/"
    try:
        res = requests.get(url, headers=get_headers(), timeout=15)
        soup = BeautifulSoup(res.text, 'html.parser')
        for link in soup.find_all('a', href=True):
            href = link['href']
            if '/the-batch/' in href and not href.endswith('/the-batch/'):
                full_url = "https://www.deeplearning.ai" + href if href.startswith('/') else href
                parent = link.find_parent(['div', 'article', 'li'])
                if parent:
                    dt = parse_date_from_text(parent.get_text())
                    if dt and start_date <= dt <= end_date:
                        date_key = dt.strftime("%Y-%m-%d")
                        if date_key not in found_map:
                            found_map[date_key] = {"name": "The Batch", "date": dt, "url": full_url, "snippets": [parent.get_text(strip=True)]}
                        else:
                            found_map[date_key]["snippets"].append(parent.get_text(strip=True))
    except: pass
    return list(found_map.values())

def get_doctor_penguin_issues(start_date, end_date):
    issues = []
    api_url = "https://doctorpenguin.substack.com/api/v1/archive?sort=new&limit=25"
    try:
        res = requests.get(api_url, headers=get_headers(), timeout=15)
        if res.status_code == 200:
            for post in res.json():
                dt = datetime.strptime(post['post_date'].split('T')[0], '%Y-%m-%d').date()
                if start_date <= dt <= end_date:
                    issues.append({"name": "Doctor Penguin", "date": dt, "url": post['canonical_url'], "snippet": post.get('description', '')})
    except: pass
    return list(issues)

def get_newsletter_text(url):
    try:
        res = requests.get(url, headers=get_headers(), timeout=15)
        soup = BeautifulSoup(res.text, 'html.parser')
        for element in soup(["script", "style", "nav", "footer", "header"]):
            element.decompose()
        main_content = soup.find(['main', 'article', 'div'], class_=re.compile(r'content|body|newsletter|text'))
        p_tags = main_content.find_all('p') if main_content else soup.find_all('p')
        text = ' '.join([p.get_text() for p in p_tags if len(p.get_text().split()) > 5]).strip()
        if len(text) < 300:
            text = ' '.join(soup.stripped_strings)
        return text
    except: return None

def generate_summary(text, source, model_id):
    if not text or len(text) < 200: return "Extraction failed: Content too short."
    
    prompt = (
        f"Summarize the {source} content in 75 words exactly. "
        "Start immediately with facts. Focus on clinical breakthroughs."
    )

    try:
        if "gemini" in model_id:
            response = client_google.models.generate_content(model=model_id, contents=f"{prompt}\n\nCONTENT:\n{text}")
            return response.text
        else:
            message = client_anthropic.messages.create(
                model=model_id,
                max_tokens=450,
                system="You are a professional editor focused on precision.",
                messages=[{"role": "user", "content": f"{prompt}\n\nCONTENT:\n{text}"}]
            )
            return message.content[0].text
    except Exception as e: return f"API Error ({model_id}): {e}"

# --- SIDEBAR ---
with st.sidebar:
    st.header("1. System Health")
    if st.button("🚀 Run Health Check"):
        try:
            client_anthropic.models.list()
            st.success("Anthropic API: Connected")
        except Exception as e: st.error(f"Anthropic Failed: {e}")
        try:
            client_google.models.get(model='gemini-2.5-flash-lite')
            st.success("Google Gemini API: Connected")
        except Exception as e: st.error(f"Google Gemini Failed: {e}")

    st.divider()
    st.header("2. Settings")
    
    # Hardcoded "Big Two"
    model_map = {
        "Gemini 2.5 Flash-Lite": "gemini-2.5-flash-lite",
        "Claude Haiku 4.5": "claude-haiku-4-5"
    }
    model_choice_label = st.selectbox("Model Choice", list(model_map.keys()))
    model_choice = model_map[model_choice_label]
    
    sources_selected = st.multiselect("Sources", ["TLDR AI", "The Batch", "Doctor Penguin"], default=["TLDR AI", "The Batch", "Doctor Penguin"])
    date_range = st.date_input("Date Range", [datetime(2026, 1, 8), datetime.now()])
    
    st.divider()
    st.header("3. Manual Link Input")
    manual_url = st.text_input("Paste a specific URL")
    manual_name = st.text_input("Newsletter Name", "Custom Source")

# --- MAIN LOGIC ---
if st.button("Generate Reports", type="primary"):
    if len(date_range) < 2:
        st.error("Please select a valid date range.")
    else:
        start_d, end_d = date_range
        all_issues = []
        headers = ["Newsletter name", "Date", "Weblink to newsletter", "Summary", "Model name"]
        report_rows = ["\t".join(headers)]
        
        with st.status("Gathering latest AI news...", expanded=True) as status:
            if "TLDR AI" in sources_selected:
                curr = start_d
                while curr <= end_d:
                    if curr.weekday() < 5:
                        all_issues.append({"name": "TLDR AI", "date": curr, "url": f"https://tldr.tech/ai/{curr.strftime('%Y-%m-%d')}"})
                    curr += timedelta(days=1)
            if "The Batch" in sources_selected:
                all_issues.extend(get_actual_batch_issues(start_d, end_d))
            if "Doctor Penguin" in sources_selected:
                all_issues.extend(get_doctor_penguin_issues(start_d, end_d))
            if manual_url:
                all_issues.append({"name": manual_name, "date": datetime.now().date(), "url": manual_url})
            status.update(label="Scanning complete!", state="complete")

        if not all_issues:
            st.warning("No issues found.")
        else:
            for item in sorted(all_issues, key=lambda x: x['date'], reverse=True):
                with st.container(border=True):
                    st.subheader(f"{item['name']} — {item['date']}")
                    main_text = get_newsletter_text(item['url'])
                    combined_content = " ".join(item.get('snippets', [])) + " " + (main_text if main_text else "")
                    summary = generate_summary(combined_content, item['name'], model_choice)
                    st.markdown(f"**Summary:** {summary}")
                    st.caption(f"Word Count: {len(summary.split())} | [Source]({item['url']})")
                    row_data = [item['name'], str(item['date']), item['url'], summary.replace("\n", " ").replace("\t", " "), model_choice]
                    report_rows.append("\t".join(row_data))
            
            final_report = "\n".join(report_rows)
            st.divider()
            st.download_button(label="📥 Download Tab-Delimited Table (.txt)", data=final_report, file_name=f"AI_Report_{datetime.now().strftime('%Y%m%d')}.txt", mime="text/plain")