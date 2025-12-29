# Infrastructure Issue Detection System - Flask Web App

A Flask-based web application for detecting infrastructure issues in road images and videos using computer vision.

## Features

- 📷 **Image Upload**: Upload and analyze static images
- 🎥 **Video Upload**: Process video files frame by frame
- 📹 **Live Camera**: Real-time detection using webcam
- 🔍 **Multiple Detection Types**:
  - Potholes and Cracks
  - Streetlight Issues
  - Waterlogging
  - Traffic Sign Obstruction
- 💾 **Save Results**: Export detection results to text files

## Installation

1. Install Python dependencies:
```bash
pip install -r requirements.txt
```

2. Create the uploads directory (automatically created on first run)

## Running the Application

```bash
python app.py
```

The application will be available at `http://localhost:5000`

## Usage

1. **Load Image**: Click "Load Image" to upload and analyze a single image
2. **Load Video**: Click "Load Video" to process a video file
3. **Live Camera**: Click "Live Camera" to start real-time detection from your webcam
4. **Select Detections**: Check/uncheck detection types you want to enable
5. **Save Results**: Click "Save Results" to export detection data

## API Endpoints

- `GET /` - Main page
- `POST /process_image` - Process uploaded image
- `POST /process_frame` - Process frame from camera/video
- `POST /save_results` - Save detection results to file

## Technology Stack

- **Backend**: Flask (Python)
- **Computer Vision**: OpenCV
- **Frontend**: HTML5, CSS3, JavaScript
- **Image Processing**: NumPy, PIL

## Notes

- Maximum file size: 100MB
- Supported image formats: PNG, JPG, JPEG, BMP
- Supported video formats: MP4, AVI, MOV, MKV
- Results are saved in the `uploads/` directory


