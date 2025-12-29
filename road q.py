import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import cv2
import numpy as np
from PIL import Image, ImageTk
import threading
from datetime import datetime
import os
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import json

# =========================
# Simple Tooltip Helper
# =========================
class ToolTip:
    def __init__(self, widget, text, delay=500):
        self.widget = widget
        self.text = text
        self.delay = delay
        self.tip_window = None
        self.id = None

        self.widget.bind("<Enter>", self.on_enter)
        self.widget.bind("<Leave>", self.on_leave)

    def on_enter(self, event=None):
        self.schedule()

    def on_leave(self, event=None):
        self.unschedule()
        self.hide_tip()

    def schedule(self):
        self.unschedule()
        self.id = self.widget.after(self.delay, self.show_tip)

    def unschedule(self):
        if self.id:
            self.widget.after_cancel(self.id)
            self.id = None

    def show_tip(self, event=None):
        if self.tip_window or not self.text:
            return
        x, y, _, cy = self.widget.bbox("insert") if self.widget.winfo_ismapped() else (0, 0, 0, 0)
        x = x + self.widget.winfo_rootx() + 30
        y = y + self.widget.winfo_rooty() + cy + 10

        self.tip_window = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.wm_geometry(f"+{x}+{y}")

        frame = ttk.Frame(tw, padding=5)
        frame.pack(fill=tk.BOTH, expand=True)

        label = ttk.Label(
            frame, text=self.text, justify=tk.LEFT,
            font=("Segoe UI", 9)
        )
        label.pack()

    def hide_tip(self):
        if self.tip_window:
            self.tip_window.destroy()
            self.tip_window = None


class InfrastructureDetector:
    """Main detection engine for infrastructure issues"""

    def __init__(self):
        self.detection_methods = {
            'potholes': self.detect_potholes,
            'streetlights': self.detect_streetlights,
            'waterlogging': self.detect_waterlogging,
            'traffic_signs': self.detect_traffic_signs
        }

        # Hazard descriptions and severity thresholds
        self.hazard_info = {
            'Pothole/Crack': {
                'description': 'Road surface damage that can cause vehicle damage and accidents',
                'severity_thresholds': {'low': 1000, 'medium': 5000, 'high': 15000}
            },
            'Working Streetlight': {
                'description': 'Functional streetlight providing adequate illumination',
                'severity_thresholds': None  # Not a hazard
            },
            'Potential Dark Area': {
                'description': 'Insufficient lighting that may pose safety risks',
                'severity_thresholds': None  # Always medium
            },
            'Waterlogging': {
                'description': 'Standing water indicating drainage issues, flood risk',
                'severity_thresholds': {'low': 5000, 'medium': 15000, 'high': 30000}
            },
            'Traffic Sign - Clear': {
                'description': 'Visible traffic sign in good condition',
                'severity_thresholds': None  # Not a hazard
            },
            'Traffic Sign - Obstructed': {
                'description': 'Blocked or damaged sign reducing road safety',
                'severity_thresholds': None  # Always high
            }
        }

    def calculate_severity(self, detection):
        """Calculate severity score based on detection parameters"""
        det_type = detection['type']

        if det_type not in self.hazard_info:
            return 'Low', 0.3

        info = self.hazard_info[det_type]

        # Non-hazard items
        if det_type in ['Working Streetlight', 'Traffic Sign - Clear']:
            return 'Info', 0.0

        # Fixed severity items
        if det_type == 'Potential Dark Area':
            return 'Medium', 0.6
        if det_type == 'Traffic Sign - Obstructed':
            return 'High', 0.9

        # Calculate based on area for potholes and waterlogging
        if 'bbox' in detection:
            x, y, w, h = detection['bbox']
            area = w * h
            thresholds = info['severity_thresholds']

            if area < thresholds['low']:
                return 'Low', 0.3
            elif area < thresholds['medium']:
                return 'Medium', 0.6
            else:
                return 'High', 0.9

        return 'Low', 0.3

    def detect_potholes(self, frame):
        """Detect potholes and pavement cracks using edge detection and contour analysis"""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)

        edges = cv2.Canny(blurred, 50, 150)
        kernel = np.ones((3, 3), np.uint8)
        dilated = cv2.dilate(edges, kernel, iterations=2)

        contours, _ = cv2.findContours(dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        detected = []
        for contour in contours:
            area = cv2.contourArea(contour)
            if 500 < area < 50000:
                x, y, w, h = cv2.boundingRect(contour)
                aspect_ratio = float(w) / h if h > 0 else 0

                if 0.3 < aspect_ratio < 3.0:
                    detection = {
                        'type': 'Pothole/Crack',
                        'bbox': (x, y, w, h),
                        'confidence': min(area / 10000, 1.0),
                        'area': area
                    }
                    severity, sev_score = self.calculate_severity(detection)
                    detection['severity'] = severity
                    detection['severity_score'] = sev_score

                    detected.append(detection)

                    # Color code by severity
                    color = (0, 255, 0) if severity == 'Low' else (0, 165, 255) if severity == 'Medium' else (0, 0, 255)
                    cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
                    cv2.putText(frame, f'Pothole-{severity}', (x, y - 10),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

        return frame, detected

    def detect_streetlights(self, frame):
        """Detect malfunctioning streetlights using brightness analysis"""
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

        lower_bright = np.array([0, 0, 200])
        upper_bright = np.array([180, 50, 255])
        bright_mask = cv2.inRange(hsv, lower_bright, upper_bright)

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        contours_bright, _ = cv2.findContours(bright_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        detected = []
        for contour in contours_bright:
            area = cv2.contourArea(contour)
            if 100 < area < 5000:
                x, y, w, h = cv2.boundingRect(contour)
                detection = {
                    'type': 'Working Streetlight',
                    'bbox': (x, y, w, h),
                    'confidence': 0.7,
                    'area': area
                }
                severity, sev_score = self.calculate_severity(detection)
                detection['severity'] = severity
                detection['severity_score'] = sev_score

                detected.append(detection)
                cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
                cv2.putText(frame, 'Light OK', (x, y - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

        h, w = frame.shape[:2]
        top_region = gray[0:h // 3, :]
        avg_brightness = np.mean(top_region)

        if avg_brightness < 40:
            detection = {
                'type': 'Potential Dark Area',
                'bbox': (10, 10, 200, 50),
                'confidence': 0.6,
                'area': 10000
            }
            severity, sev_score = self.calculate_severity(detection)
            detection['severity'] = severity
            detection['severity_score'] = sev_score

            detected.append(detection)
            cv2.putText(frame, 'Dark Area-Medium', (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 165, 255), 2)

        return frame, detected

    def detect_waterlogging(self, frame):
        """Detect waterlogging and drainage issues"""
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

        lower_water = np.array([90, 50, 50])
        upper_water = np.array([130, 255, 200])
        water_mask = cv2.inRange(hsv, lower_water, upper_water)

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        _, dark_wet = cv2.threshold(gray, 60, 255, cv2.THRESH_BINARY_INV)

        combined_mask = cv2.bitwise_or(water_mask, dark_wet)
        kernel = np.ones((7, 7), np.uint8)
        combined_mask = cv2.morphologyEx(combined_mask, cv2.MORPH_CLOSE, kernel)

        contours, _ = cv2.findContours(combined_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        detected = []
        for contour in contours:
            area = cv2.contourArea(contour)
            if area > 2000:
                x, y, w, h = cv2.boundingRect(contour)
                detection = {
                    'type': 'Waterlogging',
                    'bbox': (x, y, w, h),
                    'confidence': min(area / 20000, 1.0),
                    'area': area
                }
                severity, sev_score = self.calculate_severity(detection)
                detection['severity'] = severity
                detection['severity_score'] = sev_score

                detected.append(detection)

                color = (0, 255, 0) if severity == 'Low' else (0, 165, 255) if severity == 'Medium' else (0, 0, 255)
                cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
                cv2.putText(frame, f'Water-{severity}', (x, y - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

        return frame, detected

    def detect_traffic_signs(self, frame):
        """Detect obstructed or damaged traffic signs"""
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

        lower_red1 = np.array([0, 100, 100])
        upper_red1 = np.array([10, 255, 255])
        lower_red2 = np.array([160, 100, 100])
        upper_red2 = np.array([180, 255, 255])

        red_mask1 = cv2.inRange(hsv, lower_red1, upper_red1)
        red_mask2 = cv2.inRange(hsv, lower_red2, upper_red2)
        red_mask = cv2.bitwise_or(red_mask1, red_mask2)

        lower_yellow = np.array([15, 100, 100])
        upper_yellow = np.array([35, 255, 255])
        yellow_mask = cv2.inRange(hsv, lower_yellow, upper_yellow)

        lower_blue = np.array([100, 100, 100])
        upper_blue = np.array([130, 255, 255])
        blue_mask = cv2.inRange(hsv, lower_blue, upper_blue)

        sign_mask = cv2.bitwise_or(red_mask, yellow_mask)
        sign_mask = cv2.bitwise_or(sign_mask, blue_mask)

        contours, _ = cv2.findContours(sign_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        detected = []
        for contour in contours:
            area = cv2.contourArea(contour)
            if 500 < area < 30000:
                x, y, w, h = cv2.boundingRect(contour)
                aspect_ratio = float(w) / h if h > 0 else 0

                if 0.5 < aspect_ratio < 2.0:
                    roi = sign_mask[y:y + h, x:x + w]
                    fill_ratio = np.sum(roi > 0) / (w * h) if w * h > 0 else 0

                    status = 'Clear' if fill_ratio > 0.6 else 'Obstructed'

                    detection = {
                        'type': f'Traffic Sign - {status}',
                        'bbox': (x, y, w, h),
                        'confidence': fill_ratio,
                        'area': area
                    }
                    severity, sev_score = self.calculate_severity(detection)
                    detection['severity'] = severity
                    detection['severity_score'] = sev_score

                    detected.append(detection)

                    color = (0, 255, 0) if status == 'Clear' else (0, 0, 255)
                    cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
                    cv2.putText(frame, f'{status}', (x, y - 10),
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


class InfrastructureDetectionGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Rsoad Guardian")
        self.root.geometry("1400x900")

        # Use a nicer ttk theme
        self.style = ttk.Style()
        try:
            self.style.theme_use("clam")
        except tk.TclError:
            pass

        # Some custom styles
        self.style.configure("Title.TLabel", font=("Segoe UI", 18, "bold"))
        self.style.configure("Subtitle.TLabel", font=("Segoe UI", 10))
        self.style.configure("Stat.TLabel", font=("Segoe UI", 16, "bold"))
        self.style.configure("Chip.TLabel", font=("Segoe UI", 10, "bold"))
        self.style.configure("Chip.TFrame", relief="solid", borderwidth=1, padding=5)

        self.detector = InfrastructureDetector()
        self.current_source = None
        self.is_running = False
        self.cap = None

        # Statistics tracking
        self.all_detections = []
        self.session_stats = {
            'potholes': 0,
            'streetlights': 0,
            'waterlogging': 0,
            'traffic_signs': 0,
            'severity_counts': {'Low': 0, 'Medium': 0, 'High': 0, 'Info': 0}
        }

        # Extra UI state
        self.risk_level_var = tk.StringVar(value="Risk Level: N/A")
        self.current_source_var = tk.StringVar(value="Source: None")
        self.theme_mode = tk.StringVar(value="Light")

        self.setup_menu()
        self.setup_gui()

        # Keyboard shortcuts
        self.bind_shortcuts()

    # =========================
    # UI Setup
    # =========================
    def setup_menu(self):
        menubar = tk.Menu(self.root)

        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="Load Image\tCtrl+I", command=self.load_image)
        file_menu.add_command(label="Load Video\tCtrl+V", command=self.load_video)
        file_menu.add_command(label="Live Camera\tCtrl+C", command=self.start_camera)
        file_menu.add_separator()
        file_menu.add_command(label="Generate Report", command=self.generate_report)
        file_menu.add_command(label="Export Results", command=self.save_results)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.on_closing)
        menubar.add_cascade(label="File", menu=file_menu)

        view_menu = tk.Menu(menubar, tearoff=0)
        view_menu.add_command(label="Reset Statistics", command=self.reset_statistics)
        view_menu.add_command(label="Toggle Theme (Light/Dark)", command=self.toggle_theme)
        menubar.add_cascade(label="View", menu=view_menu)

        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="About", command=self.show_about)
        menubar.add_cascade(label="Help", menu=help_menu)

        self.root.config(menu=menubar)

    def setup_gui(self):
        """Setup the enhanced GUI layout"""
        # Top Title + Quick Info Bar
        top_container = ttk.Frame(self.root, padding=(10, 5))
        top_container.pack(fill=tk.X)

        left_title = ttk.Frame(top_container)
        left_title.pack(side=tk.LEFT, anchor="w")

        title_label = ttk.Label(
            left_title,
            text="🛣️ Infrastructure Issue Detection System",
            style="Title.TLabel"
        )
        title_label.pack(anchor="w")

        subtitle_label = ttk.Label(
            left_title,
            text="Advanced Analysis with Severity Assessment & Reporting",
            style="Subtitle.TLabel"
        )
        subtitle_label.pack(anchor="w")

        right_chips = ttk.Frame(top_container)
        right_chips.pack(side=tk.RIGHT, anchor="e", padx=10)

        # Chip: Risk level
        risk_frame = ttk.Frame(right_chips, style="Chip.TFrame")
        risk_frame.pack(side=tk.LEFT, padx=5)
        ttk.Label(risk_frame, textvariable=self.risk_level_var, style="Chip.TLabel").pack()

        # Chip: Source
        source_frame = ttk.Frame(right_chips, style="Chip.TFrame")
        source_frame.pack(side=tk.LEFT, padx=5)
        ttk.Label(source_frame, textvariable=self.current_source_var, style="Chip.TLabel").pack()

        # Control Panel
        control_frame = ttk.LabelFrame(self.root, text="Controls & Settings", padding=10)
        control_frame.pack(fill=tk.X, padx=10, pady=5)

        # Split control panel into left/right
        control_left = ttk.Frame(control_frame)
        control_left.pack(side=tk.LEFT, fill=tk.X, expand=True)

        control_right = ttk.Frame(control_frame)
        control_right.pack(side=tk.RIGHT, fill=tk.X, expand=False)

        # Input selection buttons (Left)
        btn_frame = ttk.Frame(control_left)
        btn_frame.pack(fill=tk.X, pady=5)

        btn_image = ttk.Button(btn_frame, text="📷 Load Image", command=self.load_image)
        btn_image.pack(side=tk.LEFT, padx=5)
        ToolTip(btn_image, "Select and analyze a single image (Ctrl+I)")

        btn_video = ttk.Button(btn_frame, text="🎥 Load Video", command=self.load_video)
        btn_video.pack(side=tk.LEFT, padx=5)
        ToolTip(btn_video, "Select and analyze a video file (Ctrl+V)")

        btn_cam = ttk.Button(btn_frame, text="📹 Live Camera", command=self.start_camera)
        btn_cam.pack(side=tk.LEFT, padx=5)
        ToolTip(btn_cam, "Use your webcam as live input (Ctrl+C)")

        btn_stop = ttk.Button(btn_frame, text="⏹ Stop", command=self.stop_processing)
        btn_stop.pack(side=tk.LEFT, padx=5)
        ToolTip(btn_stop, "Stop current video/camera processing")

        # Reporting buttons (Right)
        report_btn_frame = ttk.Frame(control_right)
        report_btn_frame.pack(fill=tk.X, pady=5, anchor="e")

        btn_report = ttk.Button(report_btn_frame, text="📊 Generate Report", command=self.generate_report)
        btn_report.pack(side=tk.LEFT, padx=5)
        ToolTip(btn_report, "Open a detailed session report")

        btn_export = ttk.Button(report_btn_frame, text="💾 Export Results", command=self.save_results)
        btn_export.pack(side=tk.LEFT, padx=5)
        ToolTip(btn_export, "Save detections and statistics as JSON/TXT")

        btn_email = ttk.Button(report_btn_frame, text="📧 Email Report", command=self.prepare_email_report)
        btn_email.pack(side=tk.LEFT, padx=5)
        ToolTip(btn_email, "Get clean text to paste into email")

        btn_reset = ttk.Button(report_btn_frame, text="🔄 Reset Stats", command=self.reset_statistics)
        btn_reset.pack(side=tk.LEFT, padx=5)
        ToolTip(btn_reset, "Clear current session statistics and logs")

        # Detection type selection
        detection_frame = ttk.LabelFrame(control_frame, text="Enable Detections", padding=5)
        detection_frame.pack(fill=tk.X, pady=5)

        self.detection_vars = {
            'potholes': tk.BooleanVar(value=True),
            'streetlights': tk.BooleanVar(value=True),
            'waterlogging': tk.BooleanVar(value=True),
            'traffic_signs': tk.BooleanVar(value=True)
        }

        ttk.Checkbutton(
            detection_frame, text="🕳️ Potholes/Cracks",
            variable=self.detection_vars['potholes']
        ).pack(side=tk.LEFT, padx=10)
        ttk.Checkbutton(
            detection_frame, text="💡 Streetlights",
            variable=self.detection_vars['streetlights']
        ).pack(side=tk.LEFT, padx=10)
        ttk.Checkbutton(
            detection_frame, text="🌊 Waterlogging",
            variable=self.detection_vars['waterlogging']
        ).pack(side=tk.LEFT, padx=10)
        ttk.Checkbutton(
            detection_frame, text="🚦 Traffic Signs",
            variable=self.detection_vars['traffic_signs']
        ).pack(side=tk.LEFT, padx=10)

        # Main content area with notebook
        main_notebook = ttk.Notebook(self.root)
        main_notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        # Tab 1: Detection View
        detection_tab = ttk.Frame(main_notebook)
        main_notebook.add(detection_tab, text="🔍 Detection View")

        # Split detection tab
        detection_paned = ttk.PanedWindow(detection_tab, orient=tk.HORIZONTAL)
        detection_paned.pack(fill=tk.BOTH, expand=True)

        # Video display
        video_frame = ttk.LabelFrame(detection_paned, text="Video Feed", padding=5)
        detection_paned.add(video_frame, weight=3)

        self.canvas = tk.Canvas(video_frame, bg="black")
        self.canvas.pack(fill=tk.BOTH, expand=True)

        # Detection results panel
        results_frame = ttk.LabelFrame(detection_paned, text="Detection Results", padding=5)
        detection_paned.add(results_frame, weight=2)

        # Results text with scrollbar
        self.results_text = scrolledtext.ScrolledText(results_frame, wrap=tk.WORD)
        self.results_text.pack(fill=tk.BOTH, expand=True)

        # Configure text tags for formatting
        self.results_text.tag_config("title", font=("Segoe UI", 11, "bold"), foreground="blue")
        self.results_text.tag_config("hazard_high", font=("Segoe UI", 10, "bold"), foreground="red")
        self.results_text.tag_config("hazard_medium", font=("Segoe UI", 10, "bold"), foreground="orange")
        self.results_text.tag_config("hazard_low", font=("Segoe UI", 10), foreground="green")
        self.results_text.tag_config("info", font=("Segoe UI", 9), foreground="gray")

        # Small toolbar under results
        results_toolbar = ttk.Frame(results_frame)
        results_toolbar.pack(fill=tk.X, pady=3)
        btn_clear_log = ttk.Button(results_toolbar, text="🧹 Clear Log", command=lambda: self.results_text.delete(1.0, tk.END))
        btn_clear_log.pack(side=tk.LEFT, padx=2)
        ToolTip(btn_clear_log, "Clear all text in the Detection Results panel")

        # Tab 2: Statistics & Charts
        stats_tab = ttk.Frame(main_notebook)
        main_notebook.add(stats_tab, text="📊 Statistics & Analytics")

        # Summary statistics frame
        summary_frame = ttk.LabelFrame(stats_tab, text="Summary Statistics", padding=10)
        summary_frame.pack(fill=tk.X, padx=5, pady=5)

        stats_grid = ttk.Frame(summary_frame)
        stats_grid.pack()

        self.stat_labels = {}
        stat_names = [
            ('Total Detections', 'total'),
            ('Potholes/Cracks', 'potholes'),
            ('Streetlights', 'streetlights'),
            ('Waterlogging', 'waterlogging'),
            ('Traffic Signs', 'traffic_signs'),
            ('High Severity', 'high'),
            ('Medium Severity', 'medium'),
            ('Low Severity', 'low')
        ]

        for idx, (label, key) in enumerate(stat_names):
            row = idx // 4
            col = idx % 4

            frame = ttk.Frame(stats_grid, relief=tk.RIDGE, borderwidth=1, padding=5)
            frame.grid(row=row, column=col, padx=5, pady=5, sticky='nsew')

            ttk.Label(frame, text=label, font=("Segoe UI", 9)).pack()
            self.stat_labels[key] = ttk.Label(frame, text="0", style="Stat.TLabel")
            self.stat_labels[key].pack()

        for i in range(4):
            stats_grid.columnconfigure(i, weight=1)

        # Charts frame
        charts_frame = ttk.Frame(stats_tab)
        charts_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Create matplotlib figure for charts
        self.fig = Figure(figsize=(12, 5), dpi=100)
        self.canvas_chart = FigureCanvasTkAgg(self.fig, master=charts_frame)
        self.canvas_chart.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        # Initialize empty charts
        self.update_charts()

        # Status bar
        self.status_var = tk.StringVar(value="Ready - Load an image or video to begin analysis")
        status_bar = ttk.Label(self.root, textvariable=self.status_var,
                               relief=tk.SUNKEN, anchor=tk.W)
        status_bar.pack(fill=tk.X, side=tk.BOTTOM)

    # =========================
    # Keyboard + Theme + About
    # =========================
    def bind_shortcuts(self):
        self.root.bind("<Control-i>", lambda e: self.load_image())
        self.root.bind("<Control-I>", lambda e: self.load_image())
        self.root.bind("<Control-v>", lambda e: self.load_video())
        self.root.bind("<Control-V>", lambda e: self.load_video())
        self.root.bind("<Control-c>", lambda e: self.start_camera())
        self.root.bind("<Control-C>", lambda e: self.start_camera())

    def toggle_theme(self):
        if self.theme_mode.get() == "Light":
            # Very simple "dark" tweak
            self.theme_mode.set("Dark")
            self.style.configure("TFrame", background="#1f2933")
            self.style.configure("TLabel", background="#1f2933", foreground="#e5e7eb")
            self.style.configure("Title.TLabel", background="#1f2933", foreground="#f9fafb")
            self.style.configure("Subtitle.TLabel", background="#1f2933", foreground="#9ca3af")
        else:
            self.theme_mode.set("Light")
            # Reset basics (not perfect, but enough)
            self.style.configure("TFrame", background="")
            self.style.configure("TLabel", background="", foreground="")
            self.style.configure("Title.TLabel", background="", foreground="")
            self.style.configure("Subtitle.TLabel", background="", foreground="")

    def show_about(self):
        messagebox.showinfo(
            "About",
            "Infrastructure Issue Detection System\n"
            "Enhanced GUI with analytics & reporting.\n\n"
            "Controls:\n"
            "  Ctrl+I - Load Image\n"
            "  Ctrl+V - Load Video\n"
            "  Ctrl+C - Live Camera\n\n"
            "All detection logic unchanged; UI only."
        )

    # =========================
    # Core GUI Logic (unchanged logic, just extra UI bits)
    # =========================
    def update_statistics(self, detections):
        """Update session statistics"""
        for det in detections:
            det_type = det['type']
            severity = det.get('severity', 'Info')

            # Update type counts
            if 'Pothole' in det_type:
                self.session_stats['potholes'] += 1
            elif 'Streetlight' in det_type or 'Dark' in det_type:
                self.session_stats['streetlights'] += 1
            elif 'Water' in det_type:
                self.session_stats['waterlogging'] += 1
            elif 'Sign' in det_type:
                self.session_stats['traffic_signs'] += 1

            # Update severity counts
            if severity in self.session_stats['severity_counts']:
                self.session_stats['severity_counts'][severity] += 1

        # Update display
        total = sum([v for k, v in self.session_stats.items() if k != 'severity_counts'])
        self.stat_labels['total'].config(text=str(total))
        self.stat_labels['potholes'].config(text=str(self.session_stats['potholes']))
        self.stat_labels['streetlights'].config(text=str(self.session_stats['streetlights']))
        self.stat_labels['waterlogging'].config(text=str(self.session_stats['waterlogging']))
        self.stat_labels['traffic_signs'].config(text=str(self.session_stats['traffic_signs']))
        self.stat_labels['high'].config(text=str(self.session_stats['severity_counts']['High']))
        self.stat_labels['medium'].config(text=str(self.session_stats['severity_counts']['Medium']))
        self.stat_labels['low'].config(text=str(self.session_stats['severity_counts']['Low']))

        # Update charts
        self.update_charts()

        # Update live risk label (UI only, using same idea as report)
        self.update_risk_level()

    def update_risk_level(self):
        total = sum([v for k, v in self.session_stats.items() if k != 'severity_counts'])
        if total == 0:
            self.risk_level_var.set("Risk Level: N/A")
            return

        risk_score = (
            self.session_stats['severity_counts']['High'] * 0.9 +
            self.session_stats['severity_counts']['Medium'] * 0.6 +
            self.session_stats['severity_counts']['Low'] * 0.3
        )
        avg_risk = risk_score / total
        if avg_risk > 0.7:
            level = "HIGH"
        elif avg_risk > 0.4:
            level = "MEDIUM"
        else:
            level = "LOW"
        self.risk_level_var.set(f"Risk Level: {level} ({avg_risk:.2f})")

    def update_charts(self):
        """Update analytics charts"""
        self.fig.clear()

        # Create subplots
        ax1 = self.fig.add_subplot(131)
        ax2 = self.fig.add_subplot(132)
        ax3 = self.fig.add_subplot(133)

        # Chart 1: Detection types
        types = ['Potholes', 'Streetlights', 'Waterlogging', 'Traffic Signs']
        counts = [
            self.session_stats['potholes'],
            self.session_stats['streetlights'],
            self.session_stats['waterlogging'],
            self.session_stats['traffic_signs']
        ]
        colors = ['#e74c3c', '#f39c12', '#3498db', '#9b59b6']

        ax1.bar(types, counts, color=colors)
        ax1.set_title('Detections by Type', fontsize=10, fontweight='bold')
        ax1.set_ylabel('Count')
        ax1.tick_params(axis='x', rotation=45, labelsize=8)

        # Chart 2: Severity distribution
        severities = ['High', 'Medium', 'Low']
        sev_counts = [
            self.session_stats['severity_counts']['High'],
            self.session_stats['severity_counts']['Medium'],
            self.session_stats['severity_counts']['Low']
        ]
        sev_colors = ['#e74c3c', '#f39c12', '#2ecc71']

        if sum(sev_counts) > 0:
            ax2.pie(sev_counts, labels=severities, colors=sev_colors, autopct='%1.1f%%', startangle=90)
            ax2.set_title('Severity Distribution', fontsize=10, fontweight='bold')
        else:
            ax2.text(0.5, 0.5, 'No Data', ha='center', va='center', transform=ax2.transAxes)
            ax2.set_title('Severity Distribution', fontsize=10, fontweight='bold')

        # Chart 3: Risk score timeline (placeholder for now)
        if len(self.all_detections) > 0:
            recent = self.all_detections[-20:]
            timestamps = list(range(len(recent)))
            scores = [d.get('severity_score', 0) for d in recent]
            ax3.plot(timestamps, scores, marker='o', color='#e74c3c', linewidth=2)
            ax3.fill_between(timestamps, scores, alpha=0.3, color='#e74c3c')
            ax3.set_title('Recent Risk Scores', fontsize=10, fontweight='bold')
            ax3.set_xlabel('Detection #')
            ax3.set_ylabel('Risk Score')
            ax3.set_ylim(0, 1)
        else:
            ax3.text(0.5, 0.5, 'No Data', ha='center', va='center', transform=ax3.transAxes)
            ax3.set_title('Recent Risk Scores', fontsize=10, fontweight='bold')

        self.fig.tight_layout()
        self.canvas_chart.draw()

    def get_enabled_detections(self):
        """Get list of enabled detection types"""
        return [k for k, v in self.detection_vars.items() if v.get()]

    def load_image(self):
        """Load and process a single image"""
        file_path = filedialog.askopenfilename(
            filetypes=[("Image files", "*.jpg *.jpeg *.png *.bmp")]
        )

        if file_path:
            self.stop_processing()
            self.current_source = 'image'
            self.current_source_var.set(f"Source: Image ({os.path.basename(file_path)})")

            frame = cv2.imread(file_path)
            if frame is not None:
                self.process_and_display(frame)
                self.status_var.set(f"✓ Image loaded: {os.path.basename(file_path)}")

    def load_video(self):
        """Load and process a video file"""
        file_path = filedialog.askopenfilename(
            filetypes=[("Video files", "*.mp4 *.avi *.mov *.mkv")]
        )

        if file_path:
            self.stop_processing()
            self.current_source = 'video'
            self.current_source_var.set(f"Source: Video ({os.path.basename(file_path)})")
            self.cap = cv2.VideoCapture(file_path)

            if self.cap.isOpened():
                self.is_running = True
                self.status_var.set(f"▶ Video playing: {os.path.basename(file_path)}")
                threading.Thread(target=self.process_video, daemon=True).start()
            else:
                messagebox.showerror("Error", "Could not open video file")

    def start_camera(self):
        """Start live camera feed"""
        self.stop_processing()
        self.current_source = 'camera'
        self.current_source_var.set("Source: Live Camera")
        self.cap = cv2.VideoCapture(0)

        if self.cap.isOpened():
            self.is_running = True
            self.status_var.set("📹 Live camera active")
            threading.Thread(target=self.process_video, daemon=True).start()
        else:
            messagebox.showerror("Error", "Could not access camera")

    def process_video(self):
        """Process video frames in a loop"""
        while self.is_running and self.cap.isOpened():
            ret, frame = self.cap.read()

            if not ret:
                if self.current_source == 'video':
                    self.status_var.set("Video ended")
                self.is_running = False
                break

            self.process_and_display(frame)
            cv2.waitKey(30)

    def process_and_display(self, frame):
        """Process frame and display results"""
        enabled = self.get_enabled_detections()
        results = self.detector.process_frame(frame, enabled)

        # Store detections
        self.all_detections.extend(results['detections'])

        # Update statistics
        if results['detections']:
            self.update_statistics(results['detections'])

        # Display processed frame
        self.display_frame(results['frame'])

        # Update results text
        self.update_results(results['detections'])

    def display_frame(self, frame):
        """Display frame on canvas"""
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w = frame_rgb.shape[:2]

        canvas_w = self.canvas.winfo_width()
        canvas_h = self.canvas.winfo_height()

        if canvas_w > 1 and canvas_h > 1:
            scale = min(canvas_w / w, canvas_h / h)
            new_w = int(w * scale)
            new_h = int(h * scale)

            frame_resized = cv2.resize(frame_rgb, (new_w, new_h))

            img = Image.fromarray(frame_resized)
            imgtk = ImageTk.PhotoImage(image=img)

            self.canvas.delete("all")
            self.canvas.create_image(canvas_w // 2, canvas_h // 2, image=imgtk, anchor=tk.CENTER)
            self.canvas.image = imgtk

    def update_results(self, detections):
        """Update results text area with enhanced formatting"""
        if self.current_source == 'image':
            self.results_text.delete(1.0, tk.END)

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        if detections:
            self.results_text.insert(tk.END, f"\n{'=' * 40}\n", "title")
            self.results_text.insert(tk.END, f"Detection Report\n", "title")
            self.results_text.insert(tk.END, f"{timestamp}\n", "title")
            self.results_text.insert(tk.END, f"{'=' * 40}\n\n", "title")
            self.results_text.insert(tk.END, f"Found {len(detections)} issue(s)\n\n")

            for i, det in enumerate(detections, 1):
                severity = det.get('severity', 'Info')
                tag = f"hazard_{severity.lower()}"

                self.results_text.insert(tk.END, f"[{i}] {det['type']}\n", tag)
                self.results_text.insert(tk.END, f"━━━━━━━━━━━━━━━━━━━━\n")

                # Add description
                if det['type'] in self.detector.hazard_info:
                    desc = self.detector.hazard_info[det['type']]['description']
                    self.results_text.insert(tk.END, f"Description: {desc}\n", "info")

                self.results_text.insert(tk.END, f"Severity: {severity}\n", tag)
                self.results_text.insert(tk.END, f"Confidence: {det['confidence']:.2%}\n")

                if 'bbox' in det:
                    x, y, w, h = det['bbox']
                    self.results_text.insert(tk.END, f"Location: ({x}, {y})\n")
                    self.results_text.insert(tk.END, f"Size: {w}x{h} px\n")

                if 'area' in det:
                    self.results_text.insert(tk.END, f"Area: {det['area']:.0f} sq.px\n")

                # Risk assessment
                if severity == 'High':
                    self.results_text.insert(tk.END, "⚠️ IMMEDIATE ACTION REQUIRED\n", "hazard_high")
                elif severity == 'Medium':
                    self.results_text.insert(tk.END, "⚡ Requires attention soon\n", "hazard_medium")
                elif severity == 'Low':
                    self.results_text.insert(tk.END, "✓ Monitor for changes\n", "hazard_low")

                self.results_text.insert(tk.END, "\n")

        self.results_text.see(tk.END)

    def generate_report(self):
        """Generate comprehensive analysis report"""
        report_window = tk.Toplevel(self.root)
        report_window.title("Comprehensive Analysis Report")
        report_window.geometry("800x600")

        report_text = scrolledtext.ScrolledText(report_window, wrap=tk.WORD, font=("Courier", 10))
        report_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Generate report content
        report_content = self.create_report_content()
        report_text.insert(1.0, report_content)
        report_text.config(state=tk.DISABLED)

        # Buttons
        btn_frame = ttk.Frame(report_window)
        btn_frame.pack(fill=tk.X, padx=10, pady=10)

        ttk.Button(btn_frame, text="💾 Save Report",
                   command=lambda: self.save_report_to_file(report_content)).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="📋 Copy to Clipboard",
                   command=lambda: self.copy_to_clipboard(report_content)).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Close",
                   command=report_window.destroy).pack(side=tk.RIGHT, padx=5)

    def create_report_content(self):
        """Create formatted report content"""
        report = []
        report.append("=" * 80)
        report.append("INFRASTRUCTURE ISSUE DETECTION REPORT")
        report.append("=" * 80)
        report.append(f"\nGenerated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append(f"Analysis Period: Current Session")
        report.append("\n" + "=" * 80)

        # Executive Summary
        report.append("\nEXECUTIVE SUMMARY")
        report.append("-" * 80)
        total = sum([v for k, v in self.session_stats.items() if k != 'severity_counts'])
        report.append(f"Total Issues Detected: {total}")
        report.append(f"\nSeverity Breakdown:")
        report.append(f"  • High Priority:   {self.session_stats['severity_counts']['High']} issues")
        report.append(f"  • Medium Priority: {self.session_stats['severity_counts']['Medium']} issues")
        report.append(f"  • Low Priority:    {self.session_stats['severity_counts']['Low']} issues")

        # Calculate risk score
        risk_score = (
            self.session_stats['severity_counts']['High'] * 0.9 +
            self.session_stats['severity_counts']['Medium'] * 0.6 +
            self.session_stats['severity_counts']['Low'] * 0.3
        )

        if total > 0:
            avg_risk = risk_score / total
            risk_level = "HIGH" if avg_risk > 0.7 else "MEDIUM" if avg_risk > 0.4 else "LOW"
            report.append(f"\nOverall Risk Assessment: {risk_level} (Score: {avg_risk:.2f})")

        # Detailed Findings
        report.append("\n\n" + "=" * 80)
        report.append("DETAILED FINDINGS BY CATEGORY")
        report.append("=" * 80)

        categories = [
            ('Potholes & Road Cracks', 'potholes', 'Road surface integrity issues'),
            ('Streetlight Issues', 'streetlights', 'Lighting and visibility concerns'),
            ('Waterlogging', 'waterlogging', 'Drainage and flood risks'),
            ('Traffic Sign Issues', 'traffic_signs', 'Traffic control device problems')
        ]

        for title, key, desc in categories:
            count = self.session_stats[key]
            report.append(f"\n{title.upper()}")
            report.append("-" * 80)
            report.append(f"Description: {desc}")
            report.append(f"Count: {count}")

            if count > 0:
                # Find detections of this type
                type_detections = [d for d in self.all_detections
                                   if self.categorize_detection(d['type']) == key]

                high_sev = len([d for d in type_detections if d.get('severity') == 'High'])
                med_sev = len([d for d in type_detections if d.get('severity') == 'Medium'])
                low_sev = len([d for d in type_detections if d.get('severity') == 'Low'])

                report.append(f"  High Severity: {high_sev}")
                report.append(f"  Medium Severity: {med_sev}")
                report.append(f"  Low Severity: {low_sev}")

                # Recommendations
                report.append(f"\nRecommendations:")
                if high_sev > 0:
                    report.append(f"  ⚠️  {high_sev} HIGH priority {title.lower()} require immediate attention")
                if med_sev > 0:
                    report.append(f"  ⚡ {med_sev} MEDIUM priority {title.lower()} should be addressed within 30 days")
                if low_sev > 0:
                    report.append(f"  ℹ️  {low_sev} LOW priority {title.lower()} should be monitored")

        # Action Items
        report.append("\n\n" + "=" * 80)
        report.append("RECOMMENDED ACTIONS")
        report.append("=" * 80)

        high_priority_count = self.session_stats['severity_counts']['High']
        medium_priority_count = self.session_stats['severity_counts']['Medium']

        report.append("\nIMMEDIATE ACTIONS (24-48 hours):")
        if high_priority_count > 0:
            report.append(f"  1. Dispatch repair crews to address {high_priority_count} high-priority issues")
            report.append(f"  2. Set up warning signs/barriers at hazardous locations")
            report.append(f"  3. Conduct safety assessment of identified areas")
        else:
            report.append(f"  ✓ No immediate actions required")

        report.append("\nSHORT-TERM ACTIONS (1-4 weeks):")
        if medium_priority_count > 0:
            report.append(f"  1. Schedule maintenance for {medium_priority_count} medium-priority issues")
            report.append(f"  2. Allocate resources and materials for repairs")
            report.append(f"  3. Plan traffic management during repair work")
        else:
            report.append(f"  ✓ No short-term actions required")

        report.append("\nLONG-TERM ACTIONS:")
        report.append(f"  1. Conduct comprehensive infrastructure audit")
        report.append(f"  2. Develop preventive maintenance schedule")
        report.append(f"  3. Monitor identified locations for deterioration")
        report.append(f"  4. Update infrastructure database with findings")

        # Footer
        report.append("\n\n" + "=" * 80)
        report.append("END OF REPORT")
        report.append("=" * 80)
        report.append("\nThis report was generated by the Infrastructure Issue Detection System")
        report.append("For questions or concerns, please contact the maintenance department")

        return "\n".join(report)

    def categorize_detection(self, det_type):
        """Categorize detection type"""
        if 'Pothole' in det_type or 'Crack' in det_type:
            return 'potholes'
        elif 'Light' in det_type or 'Dark' in det_type:
            return 'streetlights'
        elif 'Water' in det_type:
            return 'waterlogging'
        elif 'Sign' in det_type:
            return 'traffic_signs'
        return 'other'

    def prepare_email_report(self):
        """Prepare a clean, email-ready report"""
        email_window = tk.Toplevel(self.root)
        email_window.title("Email-Ready Report")
        email_window.geometry("700x600")

        ttk.Label(email_window, text="📧 Email Report - Copy and paste this into your email",
                  font=("Segoe UI", 11, "bold")).pack(pady=10)

        email_text = scrolledtext.ScrolledText(email_window, wrap=tk.WORD, font=("Segoe UI", 10))
        email_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Create email-formatted content
        email_content = self.create_email_content()
        email_text.insert(1.0, email_content)

        # Buttons
        btn_frame = ttk.Frame(email_window)
        btn_frame.pack(fill=tk.X, padx=10, pady=10)

        ttk.Button(btn_frame, text="📋 Copy All",
                   command=lambda: self.copy_to_clipboard(email_content)).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="💾 Save as .txt",
                   command=lambda: self.save_report_to_file(email_content, "email_report")).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Close",
                   command=email_window.destroy).pack(side=tk.RIGHT, padx=5)

    def create_email_content(self):
        """Create clean email-formatted content"""
        lines = []
        lines.append("Subject: Infrastructure Issue Detection Report - " + datetime.now().strftime('%Y-%m-%d'))
        lines.append("\nDear Team,\n")
        lines.append("Please find below the automated infrastructure analysis report:\n")
        lines.append("-" * 60)

        total = sum([v for k, v in self.session_stats.items() if k != 'severity_counts'])

        lines.append(f"\nSUMMARY:")
        lines.append(f"Total Issues Detected: {total}")
        lines.append(f"\nCritical Issues (High Priority): {self.session_stats['severity_counts']['High']}")
        lines.append(f"Moderate Issues (Medium Priority): {self.session_stats['severity_counts']['Medium']}")
        lines.append(f"Minor Issues (Low Priority): {self.session_stats['severity_counts']['Low']}")

        lines.append(f"\n\nBREAKDOWN BY TYPE:")
        lines.append(f"• Potholes/Road Cracks: {self.session_stats['potholes']}")
        lines.append(f"• Streetlight Issues: {self.session_stats['streetlights']}")
        lines.append(f"• Waterlogging: {self.session_stats['waterlogging']}")
        lines.append(f"• Traffic Sign Issues: {self.session_stats['traffic_signs']}")

        lines.append(f"\n\nRECOMMENDED ACTIONS:")
        high_count = self.session_stats['severity_counts']['High']
        if high_count > 0:
            lines.append(f"⚠️  URGENT: {high_count} high-priority issues require immediate attention")

        medium_count = self.session_stats['severity_counts']['Medium']
        if medium_count > 0:
            lines.append(f"• {medium_count} medium-priority issues should be addressed within 30 days")

        low_count = self.session_stats['severity_counts']['Low']
        if low_count > 0:
            lines.append(f"• {low_count} low-priority issues should be monitored and scheduled for routine maintenance")

        if total == 0:
            lines.append("✓ No infrastructure issues detected in this analysis.")

        lines.append("\n" + "-" * 60)
        lines.append(f"\nReport Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append("Generated by: Infrastructure Issue Detection System")
        lines.append("\nFor detailed information or questions, please contact the infrastructure team.")
        lines.append("\nBest regards,")
        lines.append("Infrastructure Monitoring System")

        return "\n".join(lines)

    def save_report_to_file(self, content, prefix="report"):
        """Save report to file"""
        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            initialfile=f"{prefix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
        )

        if file_path:
            with open(file_path, 'w', encoding="utf-8") as f:
                f.write(content)
            messagebox.showinfo("Success", f"Report saved to:\n{file_path}")

    def copy_to_clipboard(self, text):
        """Copy text to clipboard"""
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        messagebox.showinfo("Copied", "Report copied to clipboard!")

    def save_results(self):
        """Save detection results with metadata"""
        file_path = filedialog.asksaveasfilename(
            defaultextension=".json",
            initialfile=f"detections_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
            filetypes=[("JSON files", "*.json"), ("Text files", "*.txt"), ("All files", "*.*")]
        )

        if file_path:
            data = {
                'timestamp': datetime.now().isoformat(),
                'statistics': self.session_stats,
                'detections': self.all_detections
            }

            if file_path.endswith('.json'):
                with open(file_path, 'w', encoding="utf-8") as f:
                    json.dump(data, f, indent=2)
            else:
                with open(file_path, 'w', encoding="utf-8") as f:
                    f.write(json.dumps(data, indent=2))

            messagebox.showinfo("Success", "Results saved successfully")

    def reset_statistics(self):
        """Reset all statistics"""
        if messagebox.askyesno("Reset Statistics", "Are you sure you want to reset all statistics?"):
            self.session_stats = {
                'potholes': 0,
                'streetlights': 0,
                'waterlogging': 0,
                'traffic_signs': 0,
                'severity_counts': {'Low': 0, 'Medium': 0, 'High': 0, 'Info': 0}
            }
            self.all_detections = []

            for key in self.stat_labels:
                self.stat_labels[key].config(text="0")

            self.update_charts()
            self.update_risk_level()
            self.results_text.delete(1.0, tk.END)
            self.status_var.set("Statistics reset - Ready for new analysis")

    def stop_processing(self):
        """Stop video processing"""
        self.is_running = False
        if self.cap:
            self.cap.release()
            self.cap = None
        self.status_var.set("⏹ Stopped")

    def on_closing(self):
        """Cleanup when closing application"""
        self.stop_processing()
        self.root.destroy()


def main():
    root = tk.Tk()
    app = InfrastructureDetectionGUI(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()


if __name__ == "__main__":
    main()
