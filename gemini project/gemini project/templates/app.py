import os
import json
from io import BytesIO
from flask import Flask, request, render_template, redirect, url_for
from werkzeug.utils import secure_filename
import PIL.Image
from google import genai
from google.genai import types
from pydantic import BaseModel, Field
from typing import List, Literal, Optional

# --- 1. CONFIGURATION ---

app = Flask(__name__)
# Set your API Key
# IMPORTANT: Replace "YOUR_VALID_API_KEY_HERE" with your actual, clean key.
os.environ["GEMINI_API_KEY"] = "AIzaSyBJebgPoV6FCyEciZlup0TFzr_qDl6pcRo" # <-- REPLACE THIS WITH YOUR REAL, CLEAN KEY
client = genai.Client() 
MODEL_NAME = 'gemini-2.5-flash'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}
# ... rest of the code

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# --- 2. STRUCTURED OUTPUT SCHEMA (RE-USED FROM MODULE 1) ---
class HazardDetail(BaseModel):
    hazard_type: Literal[
        "Potholes / Cracks",
        "Broken or Malfunctioning Streetlights",
        "Waterlogging / Drainage issues",
        "Traffic Sign Obstruction",
        "No Hazard Detected"
    ] = Field(description="The category of the infrastructure defect.")
    description: str = Field(description="A concise, factual description of the visual evidence.")
    severity: Literal["Low", "Medium", "High"] = Field(
        description="Estimated severity score: Low, Medium, or High."
    )

class RoadHazardReport(BaseModel):
    hazards: List[HazardDetail]

# --- 3. GEMINI CORE FUNCTION (MODIFIED FOR IN-MEMORY PROCESSING) ---
def analyze_road_hazard(image_data: bytes) -> Optional[dict]:
    """Analyzes image data (bytes) for road hazards using Gemini."""
    try:
        # Load image from bytes into PIL Image object
        img = PIL.Image.open(BytesIO(image_data))
        
        system_prompt = (
            "You are an expert AI Civil Engineer. Analyze the provided street view image for infrastructure defects from the Target Classes list. "
            "If multiple hazards exist, list all. If none are found, return the 'No Hazard Detected' type. Output strictly adheres to the JSON schema."
        )

        config = types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=RoadHazardReport,
        )

        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=[system_prompt, img],
            config=config,
        )
        
        # Parse the JSON string output
        return json.loads(response.text)

    except Exception as e:
        print(f"Gemini Analysis Error: {e}")
        return None

# --- 4. FLASK ROUTES ---

@app.route('/', methods=['GET', 'POST'])
def upload_file():
    # Renders the initial upload form
    if request.method == 'GET':
        return render_template('index.html')

    # Handles the file submission
    if request.method == 'POST':
        if 'file' not in request.files:
            return redirect(request.url)
        
        file = request.files['file']
        
        if file.filename == '' or not allowed_file(file.filename):
            return render_template('index.html', error="Invalid file type. Please use JPG or PNG.")

        if file:
            # Read the image file into memory (bytes)
            image_data = file.read()
            
            # Call the Gemini analysis function
            report = analyze_road_hazard(image_data)
            
            if report and report.get('hazards'):
                return render_template('index.html', 
                                       report=report.get('hazards'), 
                                       filename=secure_filename(file.filename))
            else:
                return render_template('index.html', error="Analysis failed or no valid report was generated.")

if __name__ == '__main__':
    # Ensure this is set for development only. Use a production WSGI server for deployment.
    app.run(debug=True)
