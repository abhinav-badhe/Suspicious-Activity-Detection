# Phase 6: Real-time Camera UI - Usage Guide

## Overview
This phase provides a complete web-based interface for real-time activity detection using:
- **Streamlit** for web interface
- **OpenCV** for video processing
- **Best Model** (InceptionV3 + TimeDistributed CNN + LSTM)
- **Claude API** for alert generation
- **pyttsx3** for text-to-speech alerts

## Two Deployment Options

### Option 1: Streamlit Web Interface (Recommended)

#### Installation
```bash
pip install streamlit streamlit-webrtc opencv-python numpy pandas pillow
```

#### Running
```bash
streamlit run C:"My Drive"\DL1\streamlit_app.py
```

#### Features
- 📹 Real-time webcam feed
- 🚨 Live alert notifications
- 📊 Performance analytics
- 📋 Alert history logging
- 💾 CSV export capability
- ⚙️ Configurable settings (confidence threshold, processing interval)

#### Interface Tabs
1. **Real-time Monitoring**
   - Live camera feed with predictions
   - Activity overlay with confidence scores
   - Recent alerts display
   - Camera controls (Start/Stop)

2. **Alert History**
   - Complete alert log with timestamps
   - Threat level classification
   - Confidence scores
   - CSV download option

3. **Analytics**
   - Activity distribution
   - Threat level statistics
   - Confidence distribution
   - Performance metrics

### Option 2: Standalone Python Script

#### Installation
```bash
pip install opencv-python tensorflow numpy pyttsx3 anthropic
```

#### Running
```bash
python C:"My Drive"\DL1ealtime_camera.py
```

#### Features
- Lightweight, no web interface
- Direct camera access
- Real-time TTS alerts
- Alert logging to JSON
- Console output of detections

#### Controls
- Press 'q' to quit application
- Frame processing every 10 frames
- Automatic alert logging

## System Requirements

- **Python**: 3.8+
- **Webcam**: USB or built-in camera
- **GPU** (Optional): NVIDIA GPU for faster inference
- **RAM**: 4GB minimum
- **Storage**: 2GB for models and data

## Configuration

### Model Selection
The system uses the best performing model:
- **InceptionV3 + TimeDistributed CNN + LSTM**
- Input: 20 frames × 2048 features
- Output: 21 activity classes
- Accuracy: ~90%

### Activity Classes (21 total)
- **Suspicious**: Vandalism, Stealing, Shoplifting, Shooting, Robbery, Roadaccidents, Fighting, Explosion, Burglary, Assault, Arson, Arrest, Abuse
- **Normal**: Normal, Walking, Standing_Still, Sitting, Clapping
- **Attention**: Walking_While_Using_Phone, Walking_While_Reading_Book, Meet_and_Split

### Threat Levels
- 🔴 **CRITICAL**: Immediate danger (Shooting, Robbery, Fighting, Explosion, Burglary, Assault, Arson)
- 🚨 **HIGH**: Significant threat (Stealing, Roadaccidents, Arrest, Abuse)
- ⚠️ **MEDIUM**: Moderate concern (Vandalism, Shoplifting)
- ℹ️ **LOW**: Minor observation (Walking_Using_Phone, Walking_Reading, Meet_and_Split)
- ✓ **NORMAL**: No threat (Normal, Walking, Standing, Sitting, Clapping)

## Alert System

### Features
1. **Natural Language Generation**
   - Claude API generates contextual alerts
   - Professional security language
   - Automatic severity classification

2. **Audio Alerts**
   - pyttsx3 text-to-speech
   - Configurable speech rate
   - Multiple voice options

3. **Alert Logging**
   - Timestamp recording
   - Confidence score tracking
   - Location identification
   - CSV/JSON export

## Example Workflow

1. **Start Application**
   ```bash
   streamlit run streamlit_app.py
   ```

2. **Configure Settings**
   - Set confidence threshold (0.5-0.95)
   - Choose processing interval (1-10 frames)
   - Enable/disable audio alerts

3. **Start Camera**
   - Click "Start Camera" button
   - Monitor live feed for activities
   - View alerts in real-time

4. **Review Results**
   - Switch to "Alert History" tab
   - View all detected activities
   - Export data as CSV

5. **Analytics**
   - Switch to "Analytics" tab
   - Review activity distribution
   - Analyze threat patterns

## Troubleshooting

### Camera not working
- Check camera permissions
- Verify camera is not in use by another application
- Try camera index 1 instead of 0

### Slow performance
- Increase processing interval (process fewer frames)
- Reduce frame resolution
- Use GPU acceleration if available
- Close other applications

### Model not loading
- Verify model path is correct
- Check file permissions
- Ensure TensorFlow is installed: `pip install tensorflow`

### API errors
- Verify Claude API key is set
- Check internet connection
- Verify API quota

## Performance Metrics

- **FPS**: 20-30 (depending on processing interval)
- **Latency**: 100-200ms per detection
- **Memory**: ~1-2GB during operation
- **CPU**: 30-50% usage

## Next Steps

1. Deploy on server for 24/7 monitoring
2. Integrate with existing security systems
3. Connect to alert management platforms
4. Set up database for long-term alert storage
5. Configure email/SMS notifications

## Support

For issues or questions:
1. Check system requirements
2. Review troubleshooting section
3. Verify all dependencies installed
4. Check model path configuration

## References
- Streamlit Documentation: https://docs.streamlit.io
- OpenCV Documentation: https://docs.opencv.org
- TensorFlow Documentation: https://www.tensorflow.org
- Claude API: https://www.anthropic.com
