import streamlit as st
import cv2
import numpy as np
import pandas as pd
from datetime import datetime
import time
import os
import tempfile
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
import winsound
import pyttsx3
import threading


# TensorFlow
import tensorflow as tf
from tensorflow.keras.models import load_model
from tensorflow.keras.applications import InceptionV3
from tensorflow.keras.applications.inception_v3 import preprocess_input

# Page configuration
st.set_page_config(
    page_title="GuardianAI | Activity Intelligence",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Premium CSS
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;800&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }
    
    .main {
        background-color: #0e1117;
    }
    
    .stMetric {
        background-color: #1e2130;
        padding: 15px;
        border-radius: 12px;
        border: 1px solid #30363d;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    }
    
    .stMetric:hover {
        border-color: #58a6ff;
        transform: translateY(-2px);
        transition: all 0.3s ease;
    }
    
    .status-card {
        padding: 20px;
        border-radius: 15px;
        margin-bottom: 20px;
        color: white;
        text-align: center;
        font-weight: bold;
    }
    
    .status-normal { background: linear-gradient(135deg, #28a745, #1e7e34); }
    .status-warning { background: linear-gradient(135deg, #ffc107, #d39e00); }
    .status-critical { background: linear-gradient(135deg, #dc3545, #bd2130); }

    .sidebar .sidebar-content {
        background-color: #161b22;
    }
    
    .plot-container {
        border-radius: 15px;
        overflow: hidden;
    }
</style>
""", unsafe_allow_html=True)

# Constants
NUM_FRAMES = 20
IMG_SIZE = (224, 224)

# Labels and Threat Levels
labels_dict = {
    "Vandalism": 0, "Stealing": 1, "Shoplifting": 2, "Shooting": 3,
    "Robbery": 4, "Roadaccidents": 5, "Normal": 6, "Walking": 7,
    "Walking_While_Using_Phone": 8, "Walking_While_Reading_Book": 9,
    "Standing_Still": 10, "Sitting": 11, "Fighting": 12, "Explosion": 13,
    "Meet_and_Split": 14, "Burglary": 15, "Clapping": 16, "Assault": 17,
    "Arson": 18, "Arrest": 19, "Abuse": 20
}
reverse_labels = {v: k for k, v in labels_dict.items()}

threat_config = {
    "CRITICAL": {"color": "#ff4b4b", "bg": "status-critical"},
    "HIGH": {"color": "#ffa500", "bg": "status-warning"},
    "MEDIUM": {"color": "#ffeb3b", "bg": "status-warning"},
    "NORMAL": {"color": "#00ff00", "bg": "status-normal"},
    "LOW": {"color": "#00d2ff", "bg": "status-normal"}
}

# Map Class IDs to Threat Types
threat_map = {
    0: "MEDIUM", 1: "HIGH", 2: "MEDIUM", 3: "CRITICAL", 4: "CRITICAL",
    5: "HIGH", 6: "NORMAL", 7: "NORMAL", 8: "LOW", 9: "LOW",
    10: "NORMAL", 11: "NORMAL", 12: "CRITICAL", 13: "CRITICAL",
    14: "LOW", 15: "CRITICAL", 16: "NORMAL", 17: "CRITICAL",
    18: "CRITICAL", 19: "HIGH", 20: "HIGH"
}

# Cache models
@st.cache_resource
def load_ai_engine():
    tf.keras.backend.clear_session()
    # InceptionV3 for fast feature mapping
    inception = InceptionV3(weights='imagenet', include_top=False, pooling='avg', input_shape=(224, 224, 3))
    inception.trainable = False
    
    # Main Activity Model
    model_path = r"C:\My Drive\DL1\HumanActivity&SuspiciousBehaviorVideoDataset\dataset-video-split\trained_models\model2_inception_timedist_lstm_final.h5"
    activity_model = load_model(model_path)
    
    return inception, activity_model

# Initialize TTS Engine in a separate function
def speak_alert(text):
    def _speak():
        engine = pyttsx3.init()
        engine.say(text)
        engine.runAndWait()
    threading.Thread(target=_speak, daemon=True).start()

def play_beep():
    winsound.Beep(1000, 500) # Frequency 1000Hz, Duration 500ms


# Initialize Session State for Analytics
if "history_df" not in st.session_state:
    st.session_state.history_df = pd.DataFrame(columns=["Timestamp", "Activity", "Confidence", "Threat"])
if "current_threat" not in st.session_state:
    st.session_state.current_threat = "NORMAL"
if "last_alert_time" not in st.session_state:
    st.session_state.last_alert_time = 0
if "feature_buffer" not in st.session_state:
    st.session_state.feature_buffer = []


# Sidebar
with st.sidebar:
    st.image("https://img.icons8.com/fluency/96/security-shield.png", width=80)
    st.title("GuardianAI Control")
    st.divider()
    
    source = st.radio("Intelligence Source", ["🎥 Live Camera", "📂 Video Analytics"])
    st.divider()
    
    with st.expander("🛠️ Advanced Parameters"):
        conf_threshold = st.slider("Detection Sensitivity", 0.1, 1.0, 0.45)
        pred_stride = st.slider("Analysis Stride (Frames)", 1, 15, 8)
        max_logs = st.number_input("Max History Logs", 50, 500, 100)

# Main Application Tabs
tab_monitor, tab_analytics = st.tabs(["📺 Live Monitoring", "📊 Threat Intelligence"])

with tab_monitor:
    col_v, col_s = st.columns([2, 1])
    
    with col_v:
        st.subheader("Surveillance Feed")
        video_placeholder = st.empty()
        
        # Load Engines
        inception, activity_model = load_ai_engine()
        
        def run_inference(frame_buffer, feature_buffer):
            # Only extract features for the NEWEST frame in the buffer
            # This is a major speed optimization
            new_frame = frame_buffer[-1]
            preprocessed = preprocess_input(np.expand_dims(new_frame, axis=0).astype('float32'))
            new_feature = inception.predict(preprocessed, verbose=0)[0]
            
            feature_buffer.append(new_feature)
            if len(feature_buffer) > 20:
                feature_buffer.pop(0)
            
            if len(feature_buffer) < 20:
                return None, feature_buffer
                
            # LSTM prediction on the 20 features
            prediction = activity_model.predict(np.expand_dims(np.array(feature_buffer), axis=0), verbose=0)
            return prediction[0], feature_buffer


        if "Live" in source:
            active = st.toggle("Activate Intelligence Engine", False)
            if active:
                cap = cv2.VideoCapture(0)
                frame_buffer = []
                frame_idx = 0
                last_label = "Scanning..."
                last_conf = 0.0
                
                while cap.isOpened():
                    ret, frame = cap.read()
                    if not ret: break
                    
                    frame_idx += 1
                    # Optimized Analysis
                    display_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    model_frame = cv2.resize(display_frame, (224, 224))
                    frame_buffer.append(model_frame)
                    if len(frame_buffer) > 20: frame_buffer.pop(0)

                    # Extract features for every frame but only run LSTM at stride
                    # Actually, for maximum speed, we can skip feature extraction for non-stride frames
                    # but LSTM needs a continuous sequence. So we extract features for every frame.
                    pred, st.session_state.feature_buffer = run_inference(frame_buffer, st.session_state.feature_buffer)
                    
                    if pred is not None and frame_idx % pred_stride == 0:
                        cid = np.argmax(pred)
                        conf = float(pred[cid])
                        
                        if conf > conf_threshold:
                            last_label = reverse_labels.get(cid, "Unknown")
                            last_conf = conf
                            threat_lv = threat_map.get(cid, "NORMAL")
                            st.session_state.current_threat = threat_lv
                            
                            # Audio Alerts with Cooldown (5 seconds)
                            if threat_lv in ["HIGH", "CRITICAL"] and (time.time() - st.session_state.last_alert_time > 5):
                                play_beep()
                                speak_alert(f"Warning: {last_label} activity detected")
                                st.session_state.last_alert_time = time.time()

                            # Log to History
                            new_row = {
                                "Timestamp": datetime.now().strftime("%H:%M:%S"),
                                "Activity": last_label,
                                "Confidence": round(conf * 100, 1),
                                "Threat": threat_lv
                            }
                            st.session_state.history_df = pd.concat([
                                pd.DataFrame([new_row]), 
                                st.session_state.history_df
                            ]).head(max_logs)

                    
                    # Overlay UI
                    overlay_color = (0, 255, 0) if st.session_state.current_threat == "NORMAL" else (255, 0, 0)
                    cv2.rectangle(display_frame, (0, 0), (600, 60), (0,0,0), -1)
                    cv2.putText(display_frame, f"TARGET: {last_label} | {last_conf*100:.1f}%", (20, 40), 
                                cv2.FONT_HERSHEY_SIMPLEX, 0.9, overlay_color, 2)
                    
                    video_placeholder.image(display_frame, use_container_width=True)
                    
                cap.release()
        
        else: # Video File Analysis
            uploaded = st.file_uploader("Upload Surveillance Footage", type=["mp4", "mov", "avi"])
            if uploaded:
                tfile = tempfile.NamedTemporaryFile(delete=False)
                tfile.write(uploaded.read())
                cap = cv2.VideoCapture(tfile.name)
                
                frame_buffer = []
                frame_idx = 0
                last_label = "Analyzing..."
                last_conf = 0.0
                
                while cap.isOpened():
                    ret, frame = cap.read()
                    if not ret: break
                    
                    frame_idx += 1
                    display_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    model_frame = cv2.resize(display_frame, (224, 224))
                    frame_buffer.append(model_frame)
                    if len(frame_buffer) > 20: frame_buffer.pop(0)
                    
                    pred, st.session_state.feature_buffer = run_inference(frame_buffer, st.session_state.feature_buffer)

                    if pred is not None and frame_idx % pred_stride == 0:
                        cid = np.argmax(pred)
                        conf = float(pred[cid])
                        if conf > conf_threshold:
                            last_label = reverse_labels.get(cid, "Unknown")
                            last_conf = conf
                            threat_lv = threat_map.get(cid, "NORMAL")
                            st.session_state.current_threat = threat_lv
                            
                            if threat_lv in ["HIGH", "CRITICAL"] and (time.time() - st.session_state.last_alert_time > 5):
                                play_beep()
                                speak_alert(f"Surveillance Alert: {last_label}")
                                st.session_state.last_alert_time = time.time()

                            new_row = {"Timestamp": datetime.now().strftime("%H:%M:%S"), "Activity": last_label, "Confidence": round(conf * 100, 1), "Threat": threat_lv}
                            st.session_state.history_df = pd.concat([pd.DataFrame([new_row]), st.session_state.history_df]).head(max_logs)

                    
                    overlay_color = (0, 255, 0) if st.session_state.current_threat == "NORMAL" else (255, 0, 0)
                    cv2.rectangle(display_frame, (0, 0), (600, 60), (0,0,0), -1)
                    cv2.putText(display_frame, f"Footage: {last_label} | {last_conf*100:.1f}%", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.9, overlay_color, 2)
                    video_placeholder.image(display_frame, use_container_width=True)
                cap.release()

    with col_s:
        st.subheader("Status Matrix")
        t_lv = st.session_state.current_threat
        bg_class = threat_config[t_lv]["bg"]
        st.markdown(f'<div class="status-card {bg_class}">THREAT LEVEL: {t_lv}</div>', unsafe_allow_html=True)
        
        st.metric("Detection Confidence", f"{st.session_state.history_df['Confidence'].iloc[0] if not st.session_state.history_df.empty else 0}%")
        st.metric("Total Alerts", len(st.session_state.history_df[st.session_state.history_df['Threat'] != 'NORMAL']))
        
        st.divider()
        st.subheader("📜 Event Log")
        if not st.session_state.history_df.empty:
            st.dataframe(st.session_state.history_df, use_container_width=True, hide_index=True)
        else:
            st.write("Awaiting data...")

with tab_analytics:
    st.subheader("📊 Threat Intelligence Dashboard")
    
    if not st.session_state.history_df.empty:
        c1, c2 = st.columns(2)
        
        with c1:
            # Activity Distribution
            fig_dist = px.pie(st.session_state.history_df, names='Activity', title='Activity Distribution', 
                             hole=0.4, color_discrete_sequence=px.colors.sequential.RdBu)
            fig_dist.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', font_color="white")
            st.plotly_chart(fig_dist, use_container_width=True)
            
        with c2:
            # Threat Timeline
            fig_line = px.line(st.session_state.history_df.sort_index(ascending=False), x='Timestamp', y='Confidence', color='Activity',
                              title='Confidence Timeline', markers=True)
            fig_line.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', font_color="white")
            st.plotly_chart(fig_line, use_container_width=True)
            
        st.divider()
        # Threat Level Summary
        threat_counts = st.session_state.history_df['Threat'].value_counts().reset_index()
        fig_bar = px.bar(threat_counts, x='Threat', y='count', color='Threat', 
                        title='Threat Severity Summary',
                        color_discrete_map={k: v['color'] for k, v in threat_config.items()})
        st.plotly_chart(fig_bar, use_container_width=True)
    else:
        st.info("No analytics available. Start the surveillance feed to generate intelligence.")
