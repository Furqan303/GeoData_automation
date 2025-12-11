import os
import shutil
import time
import streamlit as st
import folium
from streamlit_folium import st_folium
import zipfile
# Import your existing logic
from cleaner import clean_and_save  # Ensure this import matches your actual file structure

# --- CONFIGURATION ---
st.set_page_config(page_title="GeoAI Agent", page_icon="🌍")

UPLOAD_DIR = "input_folder"
OUTPUT_DIR = "output_folder"
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

# --- 🧹 RESET LOGIC (The Fix) ---
def reset_session():
    """Wipes out previous data when the user clicks 'X' or uploads a new file."""
    # 1. Clear Session State
    if "processing_complete" in st.session_state:
        st.session_state.processing_complete = False
    if "result_file" in st.session_state:
        st.session_state.result_file = None
    
    # 2. Wipe Input Folder
    if os.path.exists(UPLOAD_DIR):
        for f in os.listdir(UPLOAD_DIR):
            try:
                os.remove(os.path.join(UPLOAD_DIR, f))
            except Exception:
                pass # Ignore errors if file is open

    # 3. Wipe Output Folder
    if os.path.exists(OUTPUT_DIR):
        for f in os.listdir(OUTPUT_DIR):
            try:
                os.remove(os.path.join(OUTPUT_DIR, f))
            except Exception:
                pass

# --- UI HEADER ---
st.title("🌍 GeoData Assist")
st.markdown("Upload your CSV, SHP, or GeoJSON.")

# --- STEP 1: FILE UPLOAD WITH AUTO-RESET ---
# The 'on_change' parameter triggers 'reset_session' the moment you click 'X' or add a file
uploaded_file = st.file_uploader(
    "Drop a file here...", 
    type=["csv", "geojson", "zip", "shp"],
    on_change=reset_session 
)

if uploaded_file is not None:
    # Save the NEW file
    save_path = os.path.join(UPLOAD_DIR, uploaded_file.name)
    with open(save_path, "wb") as f:
        f.write(uploaded_file.getbuffer())

    st.success(f"File '{uploaded_file.name}' received!")

    # --- INITIALIZE SESSION STATE ---
    if "processing_complete" not in st.session_state:
        st.session_state.processing_complete = False
    if "result_file" not in st.session_state:
        st.session_state.result_file = None

    # --- STEP 2: THE TRIGGER ---
    if st.button("🚀 Run AI Analysis"):
        with st.spinner("🤖 AI Analyst is examining your data..."):
            try:
                # 1. Handle Zip Unpacking (if needed)
                actual_file_path = save_path
                if save_path.endswith(".zip"):
                    extract_path = os.path.join(UPLOAD_DIR, "unzipped_data")
                    os.makedirs(extract_path, exist_ok=True)
                    with zipfile.ZipFile(save_path, 'r') as zip_ref:
                        zip_ref.extractall(extract_path)
                    
                    # Find .shp in zip
                    for root, dirs, files in os.walk(extract_path):
                        for file in files:
                            if file.endswith(".shp"):
                                actual_file_path = os.path.join(root, file)
                                break
                
                # 2. CALL YOUR BACKEND
                # Ensure cleaner.py handles the actual_file_path correctly
                clean_and_save(actual_file_path, OUTPUT_DIR)
                time.sleep(1) 
                
                # 3. VERIFY OUTPUT
                files = os.listdir(OUTPUT_DIR)
                if files:
                    # Sort by modification time to get the newest file if multiple exist
                    files.sort(key=lambda x: os.path.getmtime(os.path.join(OUTPUT_DIR, x)), reverse=True)
                    st.session_state.result_file = files[0]
                    st.session_state.processing_complete = True
                    st.balloons()
                    st.success("✅ Cleaning Complete!")
                else:
                    st.error("Backend finished but no file was generated.")
                    
            except Exception as e:
                st.error(f"❌ Processing failed: {str(e)}")

    # --- STEP 3: PERSISTENT DISPLAY ---
    if st.session_state.processing_complete and st.session_state.result_file:
        
        result_file = st.session_state.result_file
        result_path = os.path.join(OUTPUT_DIR, result_file)
        
        # Check if file actually exists before trying to read it
        if os.path.exists(result_path):
            
            # A. Download Button
            with open(result_path, "rb") as file:
                st.download_button(
                    label="📥 Download Cleaned File",
                    data=file,
                    file_name=result_file,
                    mime="application/octet-stream"
                )
            
            # B. Quick Map Preview (Using your Fixed Logic)
            if result_file.lower().endswith((".geojson", ".shp", ".zip", ".csv", ".json")):
                import geopandas as gpd
                import pandas as pd
                
                try:
                    st.write("### Data Preview On Map")
                    m = folium.Map(location=[0, 0], zoom_start=2)
                    map_has_data = False
                    
                    # --- LOGIC 1: GeoJSON ---
                    if result_file.lower().endswith((".geojson", ".json")):
                        try:
                            gdf = gpd.read_file(result_path)
                            if gdf.crs and gdf.crs.to_string() != "EPSG:4326":
                                gdf = gdf.to_crs("EPSG:4326")
                            
                            if not gdf.empty and 'geometry' in gdf.columns:
                                first_geom_type = gdf.geometry.iloc[0].geom_type
                                
                                if 'Line' in first_geom_type or 'Polygon' in first_geom_type:
                                    folium.GeoJson(
                                        gdf,
                                        name="GeoJSON Geometry",
                                        style_function=lambda x: {'color': '#3388ff', 'weight': 3}
                                    ).add_to(m)
                                    map_has_data = True
                                elif 'Point' in first_geom_type:
                                    for idx, row in gdf.head(1000).iterrows():
                                        folium.CircleMarker(
                                            location=[row.geometry.y, row.geometry.x],
                                            radius=5, color="blue", fill=True, popup=f"ID: {idx}"
                                        ).add_to(m)
                                    map_has_data = True
                                    
                            if not map_has_data and 'latitude' in gdf.columns:
                                for idx, row in gdf.head(1000).iterrows():
                                    folium.CircleMarker(
                                        location=[row['latitude'], row['longitude']],
                                        radius=5, color="red", fill=True
                                    ).add_to(m)
                                map_has_data = True

                        except Exception as e:
                            st.error(f"GeoJSON Error: {e}")

                    # --- LOGIC 2: CSV ---
                    elif result_file.lower().endswith(".csv"):
                        df = pd.read_csv(result_path)
                        if 'latitude' in df.columns:
                            df = df.dropna(subset=['latitude', 'longitude'])
                            for index, row in df.head(1000).iterrows():
                                folium.CircleMarker(
                                    location=[row['latitude'], row['longitude']],
                                    radius=5, color="purple", fill=True, popup=f"Row {index}"
                                ).add_to(m)
                            map_has_data = True
                            gdf = gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(df.longitude, df.latitude))

                    # --- LOGIC 3: Shapefile ---
                    else:
                        read_path = result_path
                        if result_path.endswith(".zip"):
                            read_path = f"zip://{result_path}"

                        gdf = gpd.read_file(read_path)
                        if gdf.crs and gdf.crs.to_string() != "EPSG:4326":
                            gdf = gdf.to_crs("EPSG:4326")
                        
                        folium.GeoJson(gdf, name="Uploaded Data").add_to(m)
                        map_has_data = True

                    # --- RENDER MAP ---
                    if map_has_data:
                        # Intelligent Auto-Zoom
                        if 'gdf' in locals() and not gdf.empty:
                            bounds = gdf.total_bounds
                            m.fit_bounds([[bounds[1], bounds[0]], [bounds[3], bounds[2]]])
                        
                        st_folium(m, width=700, height=500)
                    
                except Exception as map_error:
                    st.warning(f"⚠️ Could not plot map: {map_error}")