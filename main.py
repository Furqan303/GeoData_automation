import time
import os
os.environ['PROJ_LIB'] = r"C:\Users\mfurq\.conda\envs\geo_agent\Library\share\proj"
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from cleaner import clean_and_save

# The folder we are watching
WATCH_DIR = "input_folder"
OUTPUT_DIR = "output_folder"

# Define allowed file types
ALLOWED_EXTENSIONS = (".csv", ".shp", ".geojson")

class Handler(FileSystemEventHandler):
    def on_created(self, event):
        # Ignore if it's a folder
        if event.is_directory:
            return None
        
        # Check if file ends with .csv, .shp, or .geojson (Case insensitive)
        filename = event.src_path.lower()
        if filename.endswith(ALLOWED_EXTENSIONS):
            print(f"\n📨 New file detected: {event.src_path}")
            
            # Wait 2 seconds (Shapefiles are larger/slower to copy)
            time.sleep(5)
            
            # Trigger the cleaning robot
            clean_and_save(event.src_path, OUTPUT_DIR)

if __name__ == '__main__':
    # Ensure the folders exist
    os.makedirs(WATCH_DIR, exist_ok=True)
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # Create the observer
    observer = Observer()
    event_handler = Handler()
    
    # Schedule the watch
    observer.schedule(event_handler, WATCH_DIR, recursive=False)
    observer.start()
    
    print(f"👀 GeoAI Agent is Active!") 
    print(f"   Watching for: {ALLOWED_EXTENSIONS}")
    print(f"   Drop files into '{WATCH_DIR}'...")
    
    try:
        while True:
            time.sleep(5)
    except KeyboardInterrupt:
        observer.stop()
        print("🛑 Agent Stopped.")
    
    observer.join()