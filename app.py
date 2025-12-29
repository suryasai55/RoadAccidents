import os
import cv2
import numpy as np
from flask import Flask, request, render_template, jsonify, Response, send_file
from werkzeug.utils import secure_filename
from PIL import Image
import base64
from io import BytesIO
from datetime import datetime
import json

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB max file size
app.config['SECRET_KEY'] = 'your-secret-key-here'

# Create upload folder if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

ALLOWED_IMAGE_EXTENSIONS = {'png', 'jpg', 'jpeg', 'bmp'}
ALLOWED_VIDEO_EXTENSIONS = {'mp4', 'avi', 'mov', 'mkv'}

class InfrastructureDetector:
    """Main detection engine for infrastructure issues"""
    
    def __init__(self):
        self.detection_methods = {
            'potholes': self.detect_potholes,
            'streetlights': self.detect_streetlights,
            'waterlogging': self.detect_waterlogging,
            'traffic_signs': self.detect_traffic_signs
        }
    
    def detect_potholes(self, frame):
        """Detect potholes and pavement cracks using edge detection and contour analysis"""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        
        # Edge detection for cracks
        edges = cv2.Canny(blurred, 50, 150)
        
        # Morphological operations to enhance crack patterns
        kernel = np.ones((3, 3), np.uint8)
        dilated = cv2.dilate(edges, kernel, iterations=2)
        
        # Find contours
        contours, _ = cv2.findContours(dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        detected = []
        for contour in contours:
            area = cv2.contourArea(contour)
            if 500 < area < 50000:  # Filter by reasonable size
                x, y, w, h = cv2.boundingRect(contour)
                aspect_ratio = float(w) / h if h > 0 else 0
                
                # Potholes tend to be somewhat circular or irregular
                if 0.3 < aspect_ratio < 3.0:
                    detected.append({
                        'type': 'Pothole/Crack',
                        'bbox': (x, y, w, h),
                        'confidence': min(area / 10000, 1.0)
                    })
                    cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 0, 255), 2)
                    cv2.putText(frame, 'Pothole', (x, y-10), 
                              cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)
        
        return frame, detected
    
    def detect_streetlights(self, frame):
        """Detect malfunctioning streetlights using brightness analysis"""
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        
        # Detect bright light sources (functioning lights)
        lower_bright = np.array([0, 0, 200])
        upper_bright = np.array([180, 50, 255])
        bright_mask = cv2.inRange(hsv, lower_bright, upper_bright)
        
        # Detect very dark areas (potential malfunctioning lights)
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        _, dark_mask = cv2.threshold(gray, 30, 255, cv2.THRESH_BINARY_INV)
        
        # Find bright spots (working lights)
        contours_bright, _ = cv2.findContours(bright_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        detected = []
        for contour in contours_bright:
            area = cv2.contourArea(contour)
            if 100 < area < 5000:
                x, y, w, h = cv2.boundingRect(contour)
                detected.append({
                    'type': 'Working Streetlight',
                    'bbox': (x, y, w, h),
                    'confidence': 0.7
                })
                cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
                cv2.putText(frame, 'Light OK', (x, y-10), 
                          cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
        
        # Check for dark regions that might indicate broken lights
        h, w = frame.shape[:2]
        top_region = gray[0:h//3, :]
        avg_brightness = np.mean(top_region)
        
        if avg_brightness < 40:
            detected.append({
                'type': 'Potential Dark Area',
                'bbox': (10, 10, 200, 50),
                'confidence': 0.6
            })
            cv2.putText(frame, 'Dark Area Detected', (10, 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 165, 255), 2)
        
        return frame, detected
    
    def detect_waterlogging(self, frame):
        """Detect waterlogging and drainage issues using color and reflection analysis"""
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        
        # Detect water-like colors (bluish, dark)
        lower_water = np.array([90, 50, 50])
        upper_water = np.array([130, 255, 200])
        water_mask = cv2.inRange(hsv, lower_water, upper_water)
        
        # Also detect very dark wet patches
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        _, dark_wet = cv2.threshold(gray, 60, 255, cv2.THRESH_BINARY_INV)
        
        # Combine masks
        combined_mask = cv2.bitwise_or(water_mask, dark_wet)
        
        # Morphological operations
        kernel = np.ones((7, 7), np.uint8)
        combined_mask = cv2.morphologyEx(combined_mask, cv2.MORPH_CLOSE, kernel)
        
        contours, _ = cv2.findContours(combined_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        detected = []
        for contour in contours:
            area = cv2.contourArea(contour)
            if area > 2000:  # Significant water patches
                x, y, w, h = cv2.boundingRect(contour)
                detected.append({
                    'type': 'Waterlogging',
                    'bbox': (x, y, w, h),
                    'confidence': min(area / 20000, 1.0)
                })
                cv2.rectangle(frame, (x, y), (x+w, y+h), (255, 0, 0), 2)
                cv2.putText(frame, 'Water Detected', (x, y-10), 
                          cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 0), 2)
        
        return frame, detected
    
    def detect_traffic_signs(self, frame):
        """Detect obstructed or damaged traffic signs"""
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        
        # Detect red signs (stop, yield, etc.)
        lower_red1 = np.array([0, 100, 100])
        upper_red1 = np.array([10, 255, 255])
        lower_red2 = np.array([160, 100, 100])
        upper_red2 = np.array([180, 255, 255])
        
        red_mask1 = cv2.inRange(hsv, lower_red1, upper_red1)
        red_mask2 = cv2.inRange(hsv, lower_red2, upper_red2)
        red_mask = cv2.bitwise_or(red_mask1, red_mask2)
        
        # Detect yellow/orange signs
        lower_yellow = np.array([15, 100, 100])
        upper_yellow = np.array([35, 255, 255])
        yellow_mask = cv2.inRange(hsv, lower_yellow, upper_yellow)
        
        # Detect blue signs
        lower_blue = np.array([100, 100, 100])
        upper_blue = np.array([130, 255, 255])
        blue_mask = cv2.inRange(hsv, lower_blue, upper_blue)
        
        # Combine all sign colors
        sign_mask = cv2.bitwise_or(red_mask, yellow_mask)
        sign_mask = cv2.bitwise_or(sign_mask, blue_mask)
        
        contours, _ = cv2.findContours(sign_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        detected = []
        for contour in contours:
            area = cv2.contourArea(contour)
            if 500 < area < 30000:
                x, y, w, h = cv2.boundingRect(contour)
                aspect_ratio = float(w) / h if h > 0 else 0
                
                # Traffic signs are usually square-ish or circular
                if 0.5 < aspect_ratio < 2.0:
                    # Check if partially obscured (simple heuristic)
                    roi = sign_mask[y:y+h, x:x+w]
                    fill_ratio = np.sum(roi > 0) / (w * h) if w * h > 0 else 0
                    
                    status = 'Clear' if fill_ratio > 0.6 else 'Obstructed'
                    color = (0, 255, 0) if status == 'Clear' else (0, 165, 255)
                    
                    detected.append({
                        'type': f'Traffic Sign - {status}',
                        'bbox': (x, y, w, h),
                        'confidence': fill_ratio
                    })
                    cv2.rectangle(frame, (x, y), (x+w, y+h), color, 2)
                    cv2.putText(frame, status, (x, y-10), 
                              cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
        
        return frame, detected
    
    def process_frame(self, frame, enabled_detections):
        """Process a single frame with enabled detections"""
        results = {'frame': frame.copy(), 'detections': []}
        
        for detection_type in enabled_detections:
            if detection_type in self.detection_methods:
                processed_frame, detections = self.detection_methods[detection_type](results['frame'])
                results['frame'] = processed_frame
                results['detections'].extend(detections)
        
        return results

# Initialize detector
detector = InfrastructureDetector()

def allowed_file(filename, allowed_extensions):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in allowed_extensions

def encode_image(frame):
    """Encode OpenCV frame to base64 string"""
    _, buffer = cv2.imencode('.jpg', frame)
    img_base64 = base64.b64encode(buffer).decode('utf-8')
    return img_base64

@app.route('/')
def index():
    """Main page"""
    return render_template('index.html')

@app.route('/process_image', methods=['POST'])
def process_image():
    """Process uploaded image"""
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    if file.filename == '' or not allowed_file(file.filename, ALLOWED_IMAGE_EXTENSIONS):
        return jsonify({'error': 'Invalid file type'}), 400
    
    # Get enabled detections
    enabled = request.form.getlist('detections[]')
    if not enabled:
        enabled = ['potholes', 'streetlights', 'waterlogging', 'traffic_signs']
    
    try:
        # Read image
        file_bytes = file.read()
        nparr = np.frombuffer(file_bytes, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if frame is None:
            return jsonify({'error': 'Could not decode image'}), 400
        
        # Process frame
        results = detector.process_frame(frame, enabled)
        
        # Encode processed image
        img_base64 = encode_image(results['frame'])
        
        return jsonify({
            'success': True,
            'image': img_base64,
            'detections': results['detections'],
            'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/process_frame', methods=['POST'])
def process_frame():
    """Process frame from live camera or video"""
    if 'frame' not in request.json:
        return jsonify({'error': 'No frame data provided'}), 400
    
    # Get enabled detections
    enabled = request.json.get('detections', ['potholes', 'streetlights', 'waterlogging', 'traffic_signs'])
    
    try:
        # Decode base64 image
        frame_data = request.json['frame'].split(',')[1]  # Remove data:image/jpeg;base64, prefix
        img_bytes = base64.b64decode(frame_data)
        nparr = np.frombuffer(img_bytes, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if frame is None:
            return jsonify({'error': 'Could not decode frame'}), 400
        
        # Process frame
        results = detector.process_frame(frame, enabled)
        
        # Encode processed image
        img_base64 = encode_image(results['frame'])
        
        return jsonify({
            'success': True,
            'image': img_base64,
            'detections': results['detections']
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/save_results', methods=['POST'])
def save_results():
    """Save detection results to file"""
    try:
        data = request.json
        results_text = data.get('results', '')
        
        if not results_text:
            return jsonify({'error': 'No results to save'}), 400
        
        # Save to file
        filename = f"results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        
        with open(filepath, 'w') as f:
            f.write(results_text)
        
        return jsonify({
            'success': True,
            'filename': filename,
            'message': 'Results saved successfully'
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)


