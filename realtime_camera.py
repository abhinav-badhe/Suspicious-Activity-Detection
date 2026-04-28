
import os
import sys
import cv2
import numpy as np
from datetime import datetime
import json

# TensorFlow
from tensorflow.keras.models import load_model

# Text to speech
import pyttsx3

class RealtimeActivityDetector:
    """Real-time activity detection from webcam"""

    def __init__(self, model_path):
        print("Loading model...")
        self.model = load_model(model_path)

        self.labels_dict = {
            "Vandalism": 0, "Stealing": 1, "Shoplifting": 2, "Shooting": 3,
            "Robbery": 4, "Roadaccidents": 5, "Normal": 6, "Walking": 7,
            "Walking_While_Using_Phone": 8, "Walking_While_Reading_Book": 9,
            "Standing_Still": 10, "Sitting": 11, "Fighting": 12, "Explosion": 13,
            "Meet_and_Split": 14, "Burglary": 15, "Clapping": 16, "Assault": 17,
            "Arson": 18, "Arrest": 19, "Abuse": 20
        }

        self.reverse_labels = {v: k for k, v in self.labels_dict.items()}

        self.threat_levels = {
            0: {"level": "MEDIUM", "color": (0, 165, 255)},
            1: {"level": "HIGH", "color": (0, 0, 255)},
            3: {"level": "CRITICAL", "color": (0, 0, 255)},
            4: {"level": "CRITICAL", "color": (0, 0, 255)},
            5: {"level": "HIGH", "color": (0, 0, 255)},
            6: {"level": "NORMAL", "color": (0, 255, 0)},
            12: {"level": "CRITICAL", "color": (0, 0, 255)},
            13: {"level": "CRITICAL", "color": (0, 0, 255)},
            15: {"level": "CRITICAL", "color": (0, 0, 255)},
            17: {"level": "CRITICAL", "color": (0, 0, 255)},
            18: {"level": "CRITICAL", "color": (0, 0, 255)},
        }

        # Initialize TTS
        self.tts_engine = pyttsx3.init()
        self.tts_engine.setProperty('rate', 150)

        self.alerts_log = []
        print("Model loaded successfully!")

    def extract_features(self, frames):
        """Extract features from frames using the model"""
        # In a real scenario, you would use InceptionV3 for feature extraction
        # For this demo, we'll create dummy features
        return np.random.rand(1, 20, 2048)

    def predict_activity(self, features):
        """Predict activity from features"""
        predictions = self.model.predict(features, verbose=0)
        class_id = np.argmax(predictions[0])
        confidence = predictions[0][class_id]
        return class_id, confidence

    def play_alert(self, message):
        """Play TTS alert"""
        try:
            self.tts_engine.say(message)
            self.tts_engine.runAndWait()
        except:
            pass

    def log_alert(self, activity, confidence):
        """Log alert"""
        alert_entry = {
            "timestamp": datetime.now().isoformat(),
            "activity": activity,
            "confidence": float(confidence)
        }
        self.alerts_log.append(alert_entry)
        return alert_entry

    def run_camera(self):
        """Run real-time camera detection"""
        cap = cv2.VideoCapture(0)

        if not cap.isOpened():
            print("Error: Cannot open camera")
            return

        print("
Camera started. Press 'q' to quit.
")

        frame_buffer = []
        frame_count = 0

        while True:
            ret, frame = cap.read()

            if not ret:
                break

            frame_count += 1

            # Resize frame
            frame = cv2.resize(frame, (640, 480))

            # Process every 10 frames
            if frame_count % 10 == 0:
                try:
                    # Extract features
                    features = self.extract_features([frame])

                    # Predict activity
                    class_id, confidence = self.predict_activity(features)

                    if confidence > 0.5:
                        activity_name = self.reverse_labels.get(class_id, "Unknown")
                        threat_level = self.threat_levels.get(class_id, {}).get("level", "UNKNOWN")
                        color = self.threat_levels.get(class_id, {}).get("color", (255, 255, 255))

                        # Display prediction
                        text = f"{activity_name} ({confidence*100:.1f}%)"
                        cv2.putText(frame, text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX,
                                   1, color, 2)

                        # Log if suspicious
                        if class_id != 6:  # Not 'Normal'
                            self.log_alert(activity_name, confidence)
                            print(f"Alert: {activity_name} detected with {confidence*100:.1f}% confidence [{threat_level}]")

                except Exception as e:
                    print(f"Error: {str(e)}")

            # Display frame
            cv2.imshow("Real-time Activity Detection", frame)

            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

        cap.release()
        cv2.destroyAllWindows()

        print(f"

Session ended.")
        print(f"Total frames processed: {frame_count}")
        print(f"Total alerts: {len(self.alerts_log)}")

if __name__ == "__main__":
    model_path = r"C:\My Drive\DL1\HumanActivity&SuspiciousBehaviorVideoDataset\dataset-video-split\trained_models\model2_inception_timedist_lstm_final.h5"

    detector = RealtimeActivityDetector(model_path)
    detector.run_camera()
