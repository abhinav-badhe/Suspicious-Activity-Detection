import os
import cv2
import numpy as np
import pandas as pd
import tensorflow as tf
from tensorflow.keras.applications import InceptionV3
from tensorflow.keras.applications.inception_v3 import preprocess_input
from tqdm import tqdm
import concurrent.futures
import time

# --- CONFIGURATION ---
DATASET_ROOT = r"C:\My Drive\DL1\HumanActivity&SuspiciousBehaviorVideoDataset\dataset-video-split"
CSV_PATH = os.path.join(DATASET_ROOT, 'dataset_labels_complete.csv')
FEATURES_DIR = os.path.join(DATASET_ROOT, 'extracted_features')
OS_CPU_COUNT = os.cpu_count() or 4
BATCH_SIZE = 8  # Number of videos to process in one model batch (optional optimization)
NUM_FRAMES = 20
TARGET_SIZE = (224, 224)

os.makedirs(FEATURES_DIR, exist_ok=True)

def extract_frames_from_video(video_path, num_frames=20, target_size=(224, 224)):
    """Extract evenly-spaced frames from a video."""
    try:
        cap = cv2.VideoCapture(video_path)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        if total_frames < 1:
            cap.release()
            return None
        
        frames = []
        frame_indices = np.linspace(0, total_frames - 1, num_frames, dtype=int)
        
        for frame_idx in frame_indices:
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
            ret, frame = cap.read()
            
            if ret:
                frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                frame = cv2.resize(frame, target_size)
                frames.append(frame)
            else:
                if frames:
                    frames.append(frames[-1])
                else:
                    # Pad with black frame if video is corrupt at start
                    frames.append(np.zeros((target_size[0], target_size[1], 3), dtype=np.uint8))
        
        cap.release()
        
        if len(frames) == num_frames:
            return np.array(frames)
        return None
    except Exception:
        return None

def main():
    print("="*70)
    print("FAST FEATURE EXTRACTION (OPTIMIZED FOR WINDOWS CPU)")
    print("="*70)

    # 1. Load Dataset
    if not os.path.exists(CSV_PATH):
        print(f"Error: CSV not found at {CSV_PATH}")
        return
    
    df = pd.read_csv(CSV_PATH)
    print(f"Loaded {len(df)} video records.")

    # 2. Load Model
    print("Loading InceptionV3 Model...")
    model = InceptionV3(
        weights='imagenet',
        include_top=False,
        pooling='avg',
        input_shape=(224, 224, 3)
    )
    model.trainable = False
    print("Model ready.")

    # 3. Filter out already processed videos
    pending_rows = []
    for idx, row in df.iterrows():
        feature_filename = f"{row['split']}_{row['class_id']:02d}_{row['video_filename'].replace('.', '_')}.npy"
        feature_path = os.path.join(FEATURES_DIR, feature_filename)
        if not os.path.exists(feature_path):
            pending_rows.append((row, feature_path))

    total_pending = len(pending_rows)
    print(f"Found {total_pending} videos to process.")
    
    if total_pending == 0:
        print("All videos already processed! Nothing to do.")
        return

    # 4. Processing Loop
    successful = 0
    failed = 0
    
    # We use a ThreadPool for I/O (video reading) and run the model in the main thread
    # This keeps the CPU busy decoding while the model is predicting
    with tqdm(total=total_pending, desc="Extracting Features") as pbar:
        # To avoid memory overflow, we process in chunks
        chunk_size = 16 
        for i in range(0, total_pending, chunk_size):
            chunk = pending_rows[i:i + chunk_size]
            
            # Step A: Parallel video reading
            video_frames = []
            target_paths = []
            
            with concurrent.futures.ThreadPoolExecutor(max_workers=min(OS_CPU_COUNT, 8)) as executor:
                future_to_path = {
                    executor.submit(extract_frames_from_video, os.path.join(DATASET_ROOT, r[0]['video_path'])): r[1] 
                    for r in chunk
                }
                
                for future in concurrent.futures.as_completed(future_to_path):
                    f_path = future_to_path[future]
                    try:
                        frames = future.result()
                        if frames is not None:
                            video_frames.append(frames)
                            target_paths.append(f_path)
                        else:
                            failed += 1
                    except Exception:
                        failed += 1

            # Step B: Model Prediction (Batch)
            if video_frames:
                # Concatenate all frames from all videos in this chunk into one big batch
                # shape: (len(video_frames) * 20, 224, 224, 3)
                batch_input = np.vstack(video_frames)
                batch_preprocessed = preprocess_input(batch_input.astype('float32'))
                
                # Predict
                all_features = model.predict(batch_preprocessed, batch_size=32, verbose=0)
                
                # Split features back to individual videos and save
                for j in range(len(video_frames)):
                    start_idx = j * NUM_FRAMES
                    end_idx = (j + 1) * NUM_FRAMES
                    video_feat = all_features[start_idx:end_idx]
                    np.save(target_paths[j], video_feat)
                    successful += 1
            
            pbar.update(len(chunk))

    print("\n" + "="*70)
    print("EXTRACTION COMPLETE!")
    print(f"Successful: {successful}")
    print(f"Failed:     {failed}")
    print(f"Features saved in: {FEATURES_DIR}")
    print("="*70)

if __name__ == "__main__":
    main()
