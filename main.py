import streamlit as st
import google.generativeai as genai
from PIL import Image
import pandas as pd
import json

# --- 1. PAGE CONFIGURATION & THEME ---
st.set_page_config(
    page_title="Road Rakshak 2.0",
    page_icon="🛣️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- 2. CUSTOM CSS (THE UI MAGIC) ---
st.markdown("""
    <style>
    /* Global Background & Font */
    .stApp {
        background-color: #0E1117;
        color: #FAFAFA;
    }
    
    /* Title Styling */
    .title-text {
        font-size: 50px;
        font-weight: 800;
        background: -webkit-linear-gradient(45deg, #FF4B4B, #FF914D);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0px;
    }
    
    /* Card Styling for Metrics */
    div[data-testid="stMetric"] {
        background-color: #262730;
        border: 1px solid #363940;
        padding: 15px;
        border-radius: 12px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.3);
    }
    div[data-testid="stMetricLabel"] {
        color: #A0A0A0;
    }
    
    /* Button Styling - Gradient Call to Action */
    .stButton>button {
        background: linear-gradient(90deg, #FF4B4B 0%, #FF914D 100%);
        color: white;
        border: none;
        border-radius: 25px;
        height: 50px;
        font-weight: bold;
        transition: all 0.3s ease;
        width: 100%;
    }
    .stButton>button:hover {
        transform: scale(1.02);
        box-shadow: 0 5px 15px rgba(255, 75, 75, 0.4);
    }
    
    /* Paper Effect for Letter */
    .paper-letter {
        background-color: #Fdfbf7;
        color: #2c2c2c;
        padding: 40px;
        border-radius: 5px;
        font-family: 'Times New Roman', serif;
        box-shadow: 0 10px 30px rgba(0,0,0,0.5);
        border: 1px solid #d3d3d3;
        margin-top: 20px;
    }
    
    /* Tab Styling */
    .stTabs [data-baseweb="tab-list"] {
        gap: 10px;
    }
    .stTabs [data-baseweb="tab"] {
        background-color: #1F2229;
        border-radius: 8px;
        padding: 10px 20px;
        border: 1px solid #363940;
    }
    .stTabs [aria-selected="true"] {
        background-color: #FF4B4B;
        color: white;
        border-color: #FF4B4B;
    }
    </style>
""", unsafe_allow_html=True)

# --- 3. SESSION STATE ---
if 'hazard_context' not in st.session_state:
    st.session_state['hazard_context'] = None
if 'analytics_context' not in st.session_state:
    st.session_state['analytics_context'] = "No specific historical data linked."

# --- 4. SIDEBAR ---
with st.sidebar:
    st.markdown("## ⚙️ **Control Panel**")
    
    # Input Area
    api_key = st.text_input("🔑 Google API Key", type="password")
    
    st.markdown("### **Model Settings**")
    model_name = st.selectbox(
        "AI Model", 
        ["gemini-1.5-flash", "gemini-pro", "gemini-1.5-pro"],
    )
    
    st.markdown("---")
    st.info("💡 **Tip:** Use '1.5-flash' for the fastest demo experience.")
    st.caption("Project Road Rakshak v2.0")

# --- 5. MAIN HEADER ---
col_head1, col_head2 = st.columns([3,1])
with col_head1:
    st.markdown('<p class="title-text">Road Rakshak 2.0</p>', unsafe_allow_html=True)
    st.markdown("### 🤖 AI-Powered Infrastructure & Safety Dashboard")
with col_head2:
    # Just a visual placeholder for a logo or status
    st.markdown("") 

# --- 6. TABS LOGIC ---
tab1, tab2, tab3 = st.tabs(["👁️ VISION (Analyze)", "📊 DATA (Insights)", "📢 ACTION (Report)"])

# === MODULE 1: VISION ===
with tab1:
    st.markdown("#### **Step 1: Visual Inspection**")
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.markdown("Upload street imagery to detect **Potholes, Lighting, or Drainage** issues.")
        uploaded_file = st.file_uploader("", type=["jpg", "png", "jpeg"])
        
        if uploaded_file:
            image = Image.open(uploaded_file)
            st.image(image, caption="Source Feed", use_container_width=True, channels="RGB")
    
    with col2:
        st.markdown("<br>", unsafe_allow_html=True) # Spacing
        if uploaded_file and api_key:
            if st.button("🔍 START ANALYSIS", use_container_width=True):
                # Configure AI
                try:
                    genai.configure(api_key=api_key)
                    model = genai.GenerativeModel(model_name)
                    
                    with st.spinner("Processing computer vision nodes..."):
                        # Prompt [cite: 13-18]
                        prompt = """
                        Analyze this image for infrastructure defects. 
                        Strictly identify: Potholes, Broken Lights, Waterlogging, Sign Obstruction.
                        Return JSON:
                        {
                            "hazard_detected": "Yes/No",
                            "hazard_type": "Title of Hazard",
                            "severity": "High/Medium/Low",
                            "description": "Short, technical description for an engineer.",
                            "confidence": "95%"
                        }
                        """
                        response = model.generate_content([prompt, image])
                        clean_text = response.text.replace("```json", "").replace("```", "").strip()
                        data = json.loads(clean_text)
                        
                        st.session_state['hazard_context'] = data
                        
                        # -- RESULT CARD --
                        st.markdown("---")
                        if data["hazard_detected"] == "Yes":
                            # Dynamic Color Logic
                            s_color = "#FF4B4B" if data['severity'] == "High" else "#FFA500"
                            
                            st.markdown(f"### 🚨 Hazard Detected")
                            
                            m1, m2, m3 = st.columns(3)
                            m1.metric("Type", data['hazard_type'])
                            m2.metric("Severity", data['severity'])
                            m3.metric("Confidence", data.get("confidence", "N/A"))
                            
                            st.markdown(f"""
                                <div style="background-color: {s_color}20; padding: 15px; border-left: 5px solid {s_color}; border-radius: 5px;">
                                    <strong>Engineers Note:</strong> {data['description']}
                                </div>
                            """, unsafe_allow_html=True)
                        else:
                            st.success("✅ No structural hazards detected.")

                except Exception as e:
                    st.error(f"Analysis Error: {e}")
        elif not api_key:
            st.warning("⚠️ Please enter API Key in sidebar")
        else:
            st.info("👈 Upload an image to begin.")

# === MODULE 2: ANALYTICS ===
with tab2:
    st.markdown("#### **Step 2: Historical Correlation**")
    
    col_data1, col_data2 = st.columns([2, 1])
    
    with col_data1:
        uploaded_csv = st.file_uploader("Upload Accident Data (CSV)", type=["csv"])
        if uploaded_csv:
            df = pd.read_csv(uploaded_csv)
            st.dataframe(df.head(5), use_container_width=True)
            
            if api_key and st.button("🧠 GENERATE INSIGHTS", key="btn_analytics"):
                with st.spinner("Correlating data points..."):
                    genai.configure(api_key=api_key)
                    model = genai.GenerativeModel(model_name)
                    
                    csv_txt = df.to_string(index=False)
                    prompt = f"Analyze this accident data (CSV): {csv_txt}. Summarize High-risk locations, Top Causes, and Time patterns in 3 bullet points."
                    
                    res = model.generate_content(prompt)
                    st.session_state['analytics_context'] = res.text
                    
                    st.success("Analysis Complete")
                    st.markdown(f"""
                    <div style="background-color: #262730; padding: 20px; border-radius: 10px; border: 1px solid #4F4F4F;">
                        {res.text}
                    </div>
                    """, unsafe_allow_html=True)

    with col_data2:
        st.markdown("### 📈 Visuals")
        if uploaded_csv:
            if 'Cause' in df.columns:
                st.caption("Accidents by Cause")
                st.bar_chart(df['Cause'].value_counts(), color="#FF4B4B")
            if 'Location' in df.columns:
                st.caption("Accidents by Location")
                st.bar_chart(df['Location'].value_counts(), color="#FF914D")

# === MODULE 3: REPORTING ===
with tab3:
    st.markdown("#### **Step 3: Civic Action**")
    
    c1, c2 = st.columns([1, 2])
    
    with c1:
        st.markdown("##### Configuration")
        location = st.text_input("📍 Incident Location", value="MG Road, District 4")
        st.caption("Auto-filled from Module 1 & 2:")
        
        h_data = st.session_state['hazard_context']
        
        # Status Badges
        if h_data and h_data.get('hazard_detected') == "Yes":
            st.markdown(f"✅ **Vision Data:** {h_data['hazard_type']}")
        else:
            st.markdown("❌ **Vision Data:** Not Ready")
            
        if len(st.session_state['analytics_context']) > 50:
             st.markdown("✅ **Analytics:** Linked")
        else:
             st.markdown("⚠️ **Analytics:** Not Linked")
             
        if st.button("✍️ DRAFT OFFICIAL LETTER", use_container_width=True):
            if api_key and h_data:
                with st.spinner("Drafting legal document..."):
                    genai.configure(api_key=api_key)
                    model = genai.GenerativeModel(model_name)
                    
                    prompt = f"""
                    Write a formal complaint letter to the Municipal Commissioner.
                    Details:
                    - Hazard: {h_data['hazard_type']} ({h_data['severity']})
                    - Description: {h_data['description']}
                    - Location: {location}
                    - Historical Context: {st.session_state['analytics_context']}
                    
                    Format: Professional Letterhead style.
                    """
                    letter_res = model.generate_content(prompt)
                    st.session_state['final_letter'] = letter_res.text
            else:
                st.error("Please complete Module 1 first.")

    with c2:
        if 'final_letter' in st.session_state:
            st.markdown(f"""
            <div class="paper-letter">
                <h3 style="text-align: center; color: #333;">OFFICIAL COMPLAINT</h3>
                <hr>
                <div style="white-space: pre-wrap;">
{st.session_state['final_letter']}
                </div>
                <br><br>
                <hr>
                <small style="color: #666;">Generated by Road Rakshak AI System</small>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.info("The generated letter will appear here on official virtual paper.")