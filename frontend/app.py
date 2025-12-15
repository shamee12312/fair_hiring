"""
Fair Hiring Network - Streamlit Frontend

A multi-page Streamlit application for the Fair Hiring Network,
providing interfaces for developers, employers, and audit viewing.
"""

import streamlit as st
import requests
import json
from datetime import datetime
from typing import Any, Optional

# ─────────────────────────────────────────────────────────────────────────────
# Configuration
# ─────────────────────────────────────────────────────────────────────────────

API_BASE_URL = "http://localhost:8000"

st.set_page_config(
    page_title="Fair Hiring Network",
    page_icon="🤝",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────────────────────────────────────
# Custom CSS
# ─────────────────────────────────────────────────────────────────────────────

st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1E88E5;
        text-align: center;
        margin-bottom: 1rem;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #666;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 10px;
        text-align: center;
    }
    .status-pass {
        color: #28a745;
        font-weight: bold;
    }
    .status-warn {
        color: #ffc107;
        font-weight: bold;
    }
    .status-fail {
        color: #dc3545;
        font-weight: bold;
    }
    .credential-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 1.5rem;
        border-radius: 15px;
        margin: 1rem 0;
    }
    .job-card {
        background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
        color: white;
        padding: 1.5rem;
        border-radius: 15px;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# API Helper Functions
# ─────────────────────────────────────────────────────────────────────────────

def api_request(method: str, endpoint: str, data: Optional[dict] = None) -> tuple[bool, Any]:
    """Make an API request and return (success, response_data)."""
    try:
        url = f"{API_BASE_URL}{endpoint}"
        if method == "GET":
            response = requests.get(url, params=data, timeout=30)
        elif method == "POST":
            response = requests.post(url, json=data, timeout=30)
        else:
            return False, f"Unsupported method: {method}"
        
        if response.status_code == 200:
            return True, response.json()
        else:
            return False, f"Error {response.status_code}: {response.text}"
    except requests.exceptions.ConnectionError:
        return False, "Cannot connect to API. Make sure the backend is running on http://localhost:8000"
    except Exception as e:
        return False, str(e)


def check_api_health() -> bool:
    """Check if the API is healthy."""
    success, _ = api_request("GET", "/health")
    return success


# ─────────────────────────────────────────────────────────────────────────────
# Sidebar Navigation
# ─────────────────────────────────────────────────────────────────────────────

st.sidebar.markdown("# 🤝 Fair Hiring Network")
st.sidebar.markdown("---")

page = st.sidebar.radio(
    "Navigate to:",
    ["🏠 Home", "🧑‍💻 Developer Portal", "🏢 Employer Dashboard", "📋 Audit Log", "🎮 Run Demo"],
    index=0,
)

st.sidebar.markdown("---")

# API Status indicator
if check_api_health():
    st.sidebar.success("✅ API Connected")
else:
    st.sidebar.error("❌ API Disconnected")

st.sidebar.markdown("---")
st.sidebar.markdown("### About")
st.sidebar.markdown("""
Fair Hiring Network uses AI agents 
and verifiable credentials to create 
transparent, bias-free hiring processes.
""")

# ─────────────────────────────────────────────────────────────────────────────
# Home Page
# ─────────────────────────────────────────────────────────────────────────────

if page == "🏠 Home":
    st.markdown('<p class="main-header">🤝 Fair Hiring Network</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Transparent, Bias-Free Hiring with AI Agents & Verifiable Credentials</p>', unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("### 🧑‍💻 For Developers")
        st.markdown("""
        - Submit your skills in plain English
        - Get verifiable credentials
        - Match with relevant jobs
        - Privacy-preserving verification
        """)
    
    with col2:
        st.markdown("### 🏢 For Employers")
        st.markdown("""
        - Post job openings
        - AI-powered candidate matching
        - Automatic bias detection
        - Fair hiring reports
        """)
    
    with col3:
        st.markdown("### 🔍 Transparency")
        st.markdown("""
        - Append-only audit logs
        - Bias metrics & reports
        - Verifiable matching process
        - Decentralized identity (DIDs)
        """)
    
    st.markdown("---")
    
    # Quick Stats
    st.markdown("### 📊 System Overview")
    
    col1, col2, col3, col4 = st.columns(4)
    
    success, health = api_request("GET", "/health")
    if success:
        with col1:
            st.metric("API Status", "🟢 Online")
        with col2:
            st.metric("Version", health.get("version", "N/A"))
    
    success, audit = api_request("GET", "/audit/summary")
    if success:
        with col3:
            st.metric("Audit Events", audit.get("total_events", 0))
        with col4:
            event_types = audit.get("events_by_type", {})
            jobs_posted = event_types.get("job_posted", 0)
            st.metric("Jobs Posted", jobs_posted)
    
    st.markdown("---")
    
    # Features
    st.markdown("### ✨ Key Features")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("""
        **🔐 Verifiable Credentials**
        - Skills are verified by trusted agents
        - Cryptographic signatures ensure authenticity
        - Privacy-preserving verification
        
        **🤖 Multi-Agent System**
        - Developer, Employer, and Verifier agents
        - Secure MQTT messaging
        - DID-based identity
        """)
    
    with col2:
        st.markdown("""
        **⚖️ Bias Detection**
        - Disparate Impact Analysis
        - 4/5ths Rule compliance
        - Transparent fairness reports
        
        **📝 Audit Trail**
        - Append-only event log
        - Hash chain integrity
        - Ready for blockchain integration
        """)

# ─────────────────────────────────────────────────────────────────────────────
# Developer Portal
# ─────────────────────────────────────────────────────────────────────────────

elif page == "🧑‍💻 Developer Portal":
    st.markdown("## 🧑‍💻 Developer Portal")
    st.markdown("Submit your skills and get verified credentials")
    
    tab1, tab2 = st.tabs(["📝 Submit Skills", "📜 My Credentials"])
    
    with tab1:
        st.markdown("### Tell us about your skills")
        st.markdown("*Write in plain English - our AI will extract your skills automatically*")
        
        skills_text = st.text_area(
            "Describe your skills and experience:",
            height=150,
            placeholder="""Example:
I'm a senior Python developer with 8 years of experience. 
Expert in FastAPI, Django, PostgreSQL, and Docker.
I've led teams and worked on distributed systems.
Previously worked as a Backend Developer and Software Engineer."""
        )
        
        developer_name = st.text_input("Your name (optional):", placeholder="John Doe")
        
        if st.button("🚀 Submit & Get Credential", type="primary"):
            if not skills_text.strip():
                st.error("Please describe your skills first!")
            else:
                with st.spinner("Processing your skills..."):
                    success, result = api_request("POST", "/developer/skills", {
                        "free_text": skills_text,
                        "developer_name": developer_name if developer_name else None
                    })
                
                if success:
                    st.success("✅ Skills submitted and credential issued!")
                    
                    # Show extracted profile
                    st.markdown("### 📋 Extracted Profile")
                    profile = result.get("profile", {})
                    
                    col1, col2 = st.columns(2)
                    with col1:
                        st.markdown("**Skills:**")
                        skills = profile.get("skills", [])
                        for skill in skills:
                            st.markdown(f"- {skill}")
                    
                    with col2:
                        if profile.get("years_experience"):
                            st.metric("Years Experience", profile["years_experience"])
                        if profile.get("primary_role"):
                            st.markdown(f"**Primary Role:** {profile['primary_role']}")
                    
                    # Show credential
                    if result.get("credential"):
                        st.markdown("### 🎫 Your Verifiable Credential")
                        cred = result["credential"]
                        
                        st.markdown(f"""
                        <div class="credential-card">
                            <h3>✅ Verified Skill Credential</h3>
                            <p><strong>Credential ID:</strong> {cred.get('credential_id', 'N/A')[:20]}...</p>
                            <p><strong>Subject:</strong> {cred.get('subject_did', 'N/A')[:30]}...</p>
                            <p><strong>Issuer:</strong> {cred.get('issuer_did', 'N/A')[:30]}...</p>
                            <p><strong>Issued:</strong> {cred.get('issued_at', 'N/A')[:19]}</p>
                            <p><strong>Verified:</strong> {'✅ Yes' if cred.get('verified') else '❌ No'}</p>
                        </div>
                        """, unsafe_allow_html=True)
                        
                        with st.expander("View Full Credential JSON"):
                            st.json(cred)
                else:
                    st.error(f"Failed to submit skills: {result}")
    
    with tab2:
        st.markdown("### Your Credentials")
        
        if st.button("🔄 Refresh Credentials"):
            success, result = api_request("GET", "/developer/matches")
            if success:
                credentials = result.get("credentials", [])
                if credentials:
                    for cred in credentials:
                        st.json(cred)
                else:
                    st.info("No credentials found. Submit your skills first!")
            else:
                st.error(f"Failed to fetch credentials: {result}")
        else:
            st.info("Click 'Refresh Credentials' to view your credentials")

# ─────────────────────────────────────────────────────────────────────────────
# Employer Dashboard
# ─────────────────────────────────────────────────────────────────────────────

elif page == "🏢 Employer Dashboard":
    st.markdown("## 🏢 Employer Dashboard")
    st.markdown("Post jobs and find the best candidates fairly")
    
    tab1, tab2, tab3 = st.tabs(["📝 Post Job", "📋 My Jobs", "🔍 Find Matches"])
    
    with tab1:
        st.markdown("### Create a New Job Posting")
        
        col1, col2 = st.columns(2)
        
        with col1:
            job_title = st.text_input("Job Title:", placeholder="Senior Backend Developer")
            job_description = st.text_area(
                "Job Description:",
                height=100,
                placeholder="We're looking for an experienced developer to join our team..."
            )
            location = st.text_input("Location (optional):", placeholder="Remote / New York, NY")
        
        with col2:
            required_skills = st.text_input(
                "Required Skills (comma-separated):",
                placeholder="Python, FastAPI, PostgreSQL, Docker"
            )
            min_experience = st.number_input("Minimum Years Experience:", min_value=0, max_value=30, value=3)
            preferred_roles = st.text_input(
                "Preferred Roles (comma-separated):",
                placeholder="Backend Developer, Software Engineer"
            )
            salary_range = st.text_input("Salary Range (optional):", placeholder="$120,000 - $180,000")
        
        if st.button("📢 Post Job", type="primary"):
            if not job_title or not job_description or not required_skills:
                st.error("Please fill in the required fields: Title, Description, and Required Skills")
            else:
                skills_list = [s.strip() for s in required_skills.split(",") if s.strip()]
                roles_list = [r.strip() for r in preferred_roles.split(",") if r.strip()] if preferred_roles else None
                
                with st.spinner("Posting job..."):
                    success, result = api_request("POST", "/employer/job", {
                        "title": job_title,
                        "description": job_description,
                        "required_skills": skills_list,
                        "minimum_years_experience": min_experience,
                        "preferred_roles": roles_list,
                        "location": location if location else None,
                        "salary_range": salary_range if salary_range else None,
                    })
                
                if success:
                    st.success(f"✅ Job posted successfully!")
                    
                    job = result.get("job", {})
                    st.markdown(f"""
                    <div class="job-card">
                        <h3>📋 {job.get('title', 'N/A')}</h3>
                        <p><strong>Job ID:</strong> {result.get('job_id', 'N/A')}</p>
                        <p><strong>Status:</strong> {result.get('status', 'N/A')}</p>
                        <p><strong>Required Skills:</strong> {', '.join(job.get('criteria', {}).get('required_skills', []))}</p>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    # Store job_id in session state
                    if "posted_jobs" not in st.session_state:
                        st.session_state.posted_jobs = []
                    st.session_state.posted_jobs.append(result.get("job_id"))
                else:
                    st.error(f"Failed to post job: {result}")
    
    with tab2:
        st.markdown("### Your Job Postings")
        
        if st.button("🔄 Refresh Jobs"):
            success, result = api_request("GET", "/employer/jobs")
            if success:
                if result:
                    for job in result:
                        with st.expander(f"📋 {job.get('title', 'N/A')} ({job.get('job_id', 'N/A')})"):
                            col1, col2 = st.columns(2)
                            with col1:
                                st.markdown(f"**Status:** {job.get('status', 'N/A')}")
                                st.markdown(f"**Location:** {job.get('location', 'Remote')}")
                            with col2:
                                st.markdown(f"**Created:** {job.get('created_at', 'N/A')[:19]}")
                                criteria = job.get("criteria", {})
                                st.markdown(f"**Min Experience:** {criteria.get('minimum_years_experience', 'Any')} years")
                            st.markdown(f"**Description:** {job.get('description', 'N/A')}")
                            st.markdown(f"**Required Skills:** {', '.join(criteria.get('required_skills', []))}")
                else:
                    st.info("No jobs posted yet. Create your first job posting!")
            else:
                st.error(f"Failed to fetch jobs: {result}")
        else:
            st.info("Click 'Refresh Jobs' to view your job postings")
    
    with tab3:
        st.markdown("### Find Matching Candidates")
        
        job_id = st.text_input("Enter Job ID:", placeholder="job_abc123...")
        
        if st.button("🔍 Find Matches", type="primary"):
            if not job_id:
                st.error("Please enter a Job ID")
            else:
                with st.spinner("Running matching algorithm and bias detection..."):
                    success, result = api_request("GET", f"/employer/matches/{job_id}")
                
                if success:
                    matching_result = result.get("matching_result", {})
                    bias_report = result.get("bias_report", {})
                    
                    # Bias Report Summary
                    st.markdown("### ⚖️ Fairness Analysis")
                    
                    status = bias_report.get("status", "UNKNOWN")
                    status_class = f"status-{status.lower()}"
                    
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.markdown(f"**Fairness Status:** <span class='{status_class}'>{status}</span>", unsafe_allow_html=True)
                    with col2:
                        metrics = bias_report.get("metrics", {})
                        di = metrics.get("disparate_impact_ratio")
                        st.metric("Disparate Impact Ratio", f"{di:.3f}" if di else "N/A")
                    with col3:
                        four_fifths = metrics.get("four_fifths_rule_satisfied")
                        st.metric("4/5ths Rule", "✅ Satisfied" if four_fifths else "❌ Not Satisfied" if four_fifths is False else "N/A")
                    
                    st.markdown(f"**Explanation:** {bias_report.get('explanation', 'N/A')}")
                    
                    with st.expander("View Selection Rates by Group"):
                        selection_rates = metrics.get("selection_rate_by_group", {})
                        if selection_rates:
                            for group, rate in selection_rates.items():
                                st.progress(rate, text=f"{group}: {rate:.1%}")
                        else:
                            st.info("No group data available")
                    
                    # Candidate Matches
                    st.markdown("### 👥 Matched Candidates")
                    
                    candidates = matching_result.get("candidates", [])
                    if candidates:
                        for i, candidate in enumerate(candidates, 1):
                            score = candidate.get("score", 0)
                            score_color = "🟢" if score >= 0.7 else "🟡" if score >= 0.4 else "🔴"
                            
                            with st.expander(f"{score_color} Rank #{i} - Score: {score:.2f}"):
                                st.markdown(f"**Developer DID:** `{candidate.get('developer_did', 'N/A')}`")
                                st.markdown(f"**Reasoning:** {candidate.get('reasoning', 'N/A')}")
                                
                                cred = candidate.get("credential", {})
                                if cred:
                                    claims = cred.get("claims", {})
                                    st.markdown(f"**Skills:** {', '.join(claims.get('skills', []))}")
                                    st.markdown(f"**Experience:** {claims.get('years_experience', 'N/A')} years")
                    else:
                        st.info("No candidates matched for this job yet")
                else:
                    st.error(f"Failed to get matches: {result}")

# ─────────────────────────────────────────────────────────────────────────────
# Audit Log
# ─────────────────────────────────────────────────────────────────────────────

elif page == "📋 Audit Log":
    st.markdown("## 📋 Audit Log")
    st.markdown("Transparent, tamper-evident record of all system events")
    
    tab1, tab2, tab3 = st.tabs(["📜 Events", "📊 Summary", "🔐 Verify Integrity"])
    
    with tab1:
        st.markdown("### Event Log")
        
        col1, col2 = st.columns([2, 1])
        with col1:
            event_type_filter = st.selectbox(
                "Filter by Event Type:",
                ["All", "credential_request", "credential_issued", "job_posted", 
                 "matching_performed", "bias_report_generated", "agent_registered"]
            )
        with col2:
            limit = st.number_input("Max Events:", min_value=10, max_value=500, value=50)
        
        if st.button("🔄 Load Events"):
            params = {"limit": limit}
            if event_type_filter != "All":
                params["event_type"] = event_type_filter
            
            success, result = api_request("GET", "/audit/events", params)
            if success:
                events = result.get("events", [])
                total = result.get("total_count", 0)
                
                st.markdown(f"**Showing {len(events)} of {total} events**")
                
                for event in events:
                    event_type = event.get("event_type", "unknown")
                    icon = {
                        "credential_request": "📨",
                        "credential_issued": "🎫",
                        "job_posted": "📢",
                        "matching_performed": "🔍",
                        "bias_report_generated": "⚖️",
                        "agent_registered": "🤖",
                    }.get(event_type, "📌")
                    
                    timestamp = event.get("timestamp", "")[:19]
                    actor = event.get("actor_did", "unknown")[:30]
                    
                    with st.expander(f"{icon} {event_type} - {timestamp}"):
                        st.markdown(f"**Event ID:** `{event.get('event_id', 'N/A')}`")
                        st.markdown(f"**Actor DID:** `{actor}...`")
                        st.markdown(f"**Timestamp:** {timestamp}")
                        
                        if event.get("previous_event_hash"):
                            st.markdown(f"**Previous Hash:** `{event['previous_event_hash'][:16]}...`")
                        
                        st.markdown("**Payload:**")
                        st.json(event.get("payload", {}))
            else:
                st.error(f"Failed to load events: {result}")
    
    with tab2:
        st.markdown("### Audit Summary")
        
        if st.button("📊 Load Summary"):
            success, result = api_request("GET", "/audit/summary")
            if success:
                col1, col2 = st.columns(2)
                
                with col1:
                    st.metric("Total Events", result.get("total_events", 0))
                    
                    first_event = result.get("first_event_time")
                    if first_event:
                        st.markdown(f"**First Event:** {first_event[:19]}")
                    
                    last_event = result.get("last_event_time")
                    if last_event:
                        st.markdown(f"**Last Event:** {last_event[:19]}")
                
                with col2:
                    st.markdown("**Events by Type:**")
                    events_by_type = result.get("events_by_type", {})
                    for event_type, count in events_by_type.items():
                        st.markdown(f"- {event_type}: **{count}**")
                
                st.markdown("---")
                st.markdown("**Unique Actors:**")
                actors = result.get("unique_actors", [])
                for actor in actors[:10]:
                    st.code(actor)
            else:
                st.error(f"Failed to load summary: {result}")
    
    with tab3:
        st.markdown("### Verify Chain Integrity")
        st.markdown("Check that the audit log hasn't been tampered with")
        
        if st.button("🔐 Verify Integrity", type="primary"):
            with st.spinner("Verifying hash chain..."):
                success, result = api_request("GET", "/audit/verify")
            
            if success:
                is_valid = result.get("is_valid", False)
                error = result.get("error")
                
                if is_valid:
                    st.success("✅ Audit log integrity verified! No tampering detected.")
                    st.balloons()
                else:
                    st.error(f"❌ Integrity check failed: {error}")
            else:
                st.error(f"Failed to verify integrity: {result}")

# ─────────────────────────────────────────────────────────────────────────────
# Run Demo
# ─────────────────────────────────────────────────────────────────────────────

elif page == "🎮 Run Demo":
    st.markdown("## 🎮 Run Demo")
    st.markdown("Execute the full Fair Hiring Network demo flow")
    
    st.markdown("""
    ### What the demo does:
    
    1. **Creates 3 Developer Profiles** with different skills
    2. **Issues Verifiable Credentials** for each developer
    3. **Posts a Job** for a Senior Backend Developer
    4. **Runs Matching** to rank candidates
    5. **Performs Bias Detection** and generates a fairness report
    6. **Logs Everything** to the audit trail
    """)
    
    st.warning("⚠️ This will create sample data in your system")
    
    if st.button("🚀 Run Full Demo", type="primary"):
        with st.spinner("Running demo... This may take a few seconds"):
            success, result = api_request("POST", "/demo/run")
        
        if success:
            st.success("✅ Demo completed successfully!")
            
            # Show steps
            steps = result.get("steps", [])
            
            progress = st.progress(0)
            for i, step in enumerate(steps):
                progress.progress((i + 1) / len(steps))
                
                step_name = step.get("step", "Unknown Step")
                
                if "Developer" in step_name and "registered" in step_name:
                    st.markdown(f"### 🧑‍💻 {step_name}")
                    profile = step.get("profile", {})
                    col1, col2 = st.columns(2)
                    with col1:
                        st.markdown(f"**Skills:** {', '.join(profile.get('skills', []))}")
                    with col2:
                        st.markdown(f"**Experience:** {profile.get('years_experience', 'N/A')} years")
                
                elif "Job posted" in step_name:
                    st.markdown(f"### 📢 {step_name}")
                    job = step.get("job", {})
                    st.markdown(f"""
                    <div class="job-card">
                        <h4>{job.get('title', 'N/A')}</h4>
                        <p><strong>Job ID:</strong> {job.get('job_id', 'N/A')}</p>
                        <p><strong>Skills:</strong> {', '.join(job.get('criteria', {}).get('required_skills', []))}</p>
                    </div>
                    """, unsafe_allow_html=True)
                
                elif "Candidates added" in step_name:
                    st.markdown(f"### 👥 {step_name}")
                    st.metric("Candidates", step.get("count", 0))
                
                elif "Matching completed" in step_name:
                    st.markdown(f"### 🔍 {step_name}")
                    top_candidates = step.get("top_candidates", [])
                    for j, cand in enumerate(top_candidates, 1):
                        st.markdown(f"**#{j}** - Score: {cand.get('score', 0):.2f}")
                        st.markdown(f"  *{cand.get('reasoning', 'N/A')}*")
                
                elif "Bias analysis" in step_name:
                    st.markdown(f"### ⚖️ {step_name}")
                    status = step.get("status", "UNKNOWN")
                    status_class = f"status-{status.lower()}"
                    
                    col1, col2 = st.columns(2)
                    with col1:
                        st.markdown(f"**Status:** <span class='{status_class}'>{status}</span>", unsafe_allow_html=True)
                    with col2:
                        di = step.get("disparate_impact")
                        st.metric("Disparate Impact", f"{di:.3f}" if di else "N/A")
                    st.markdown(f"**Explanation:** {step.get('explanation', 'N/A')}")
            
            # Summary
            st.markdown("---")
            st.markdown("### 📊 Demo Summary")
            
            summary = result.get("summary", {})
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Developers", summary.get("developers_registered", 0))
            with col2:
                st.metric("Jobs Posted", 1)
            with col3:
                st.metric("Candidates Matched", summary.get("candidates_matched", 0))
            with col4:
                st.metric("Top Score", f"{summary.get('top_score', 0):.2f}")
            
            st.balloons()
        else:
            st.error(f"Demo failed: {result}")

# ─────────────────────────────────────────────────────────────────────────────
# Footer
# ─────────────────────────────────────────────────────────────────────────────

st.markdown("---")
st.markdown(
    "<center>Built for ZYND AICKATHON 2025 | Fair Hiring Network - Future of Work</center>",
    unsafe_allow_html=True
)
