import os
os.environ['PROJ_LIB'] = r"C:\Users\mfurq\.conda\envs\geo_agent\Library\share\proj"
import pandas as pd
import geopandas as gpd
import numpy as np
import zipfile
from shapely.geometry import Point
# Keep your existing import
from ai_mapper import get_column_mapping

def clean_and_save(input_path, output_folder):
    filename_only = os.path.basename(input_path)
    file_name, file_ext = os.path.splitext(filename_only)
    file_ext = file_ext.lower()
    
    # Track the original format for saving later
    original_format = file_ext 
    if input_path.endswith(".zip"):
        original_format = ".shp" # Assume zip contains shapefile

    print(f"\n🔧 Mechanic: Started working on {filename_only}...")
    
    # =========================================================
    # PHASE 1: SMART INGESTION
    # =========================================================
    is_csv = False
    gdf = None
    df = None # Used for non-spatial cleaning
    
    try:
        if file_ext == ".csv":
            df = pd.read_csv(input_path)
            is_csv = True
        else:
            # Load GeoJSON, Shapefile, Zip
            gdf = gpd.read_file(input_path)
            # Create a dataframe view for cleaning data columns
            df = pd.DataFrame(gdf.drop(columns='geometry', errors='ignore'))
            is_csv = False
    except Exception as e:
        print(f"❌ Error reading file: {e}")
        return None

    # =========================================================
    # PHASE 2: AI MAPPING (CSV Only)
    # =========================================================
    if is_csv:
        try:
            print("🧠 AI Analyst: identifying columns...")
            # Detect Lat/Lon columns
            data_sample = df.head(5).to_markdown(index=False)
            mapping = get_column_mapping(data_sample)
            
            if mapping and mapping.get('latitude_col') and mapping.get('longitude_col'):
                lat_col = mapping['latitude_col']
                lon_col = mapping['longitude_col']
                df = df.rename(columns={lat_col: 'latitude', lon_col: 'longitude'})
                df = df.dropna(subset=['latitude', 'longitude'])
            else:
                print("⚠️ AI could not find Lat/Lon columns.")
                return None
        except Exception as e:
            print(f"⚠️ AI Mapping failed: {e}")
            return None

    # =========================================================
    # PHASE 3: DEEP CLEANING (Duplicates & Missing Values)
    # =========================================================
    print("🧹 Cleaning: Fixing duplicates and missing values...")
    
    # A. Remove Duplicates
    initial_count = len(df)
    # We drop duplicates based on attributes (ignoring geometry for speed)
    df = df.drop_duplicates()
    if len(df) < initial_count:
        print(f"   -> Removed {initial_count - len(df)} duplicate rows.")

    # B. Fix Missing Values
    for col in df.columns:
        if col in ['latitude', 'longitude', 'geometry']: continue
        
        # Numeric -> Fill with Median
        if pd.api.types.is_numeric_dtype(df[col]):
            if df[col].isnull().any():
                df[col] = df[col].fillna(df[col].median())
        # Text -> Fill with "Unknown"
        else:
            if df[col].isnull().any():
                df[col] = df[col].fillna("Unknown")

    # If it was CSV, create the GeoDataFrame now
    if is_csv:
        geometry = [Point(xy) for xy in zip(df.longitude, df.latitude)]
        gdf = gpd.GeoDataFrame(df, geometry=geometry, crs="EPSG:4326")
    else:
        # Update the GeoDataFrame with cleaned attributes
        # We merge the cleaned 'df' back into 'gdf'
        gdf = gpd.GeoDataFrame(df, geometry=gdf.geometry, crs=gdf.crs)

    # =========================================================
    # PHASE 4: COORDINATE FIXER & PROJECTION STANDARDIZATION
    # =========================================================
    print("🛠️ Mechanic: checking coordinates and projection...")

    # A. Reproject to WGS84 (Fix Mixed Projections)
    if gdf.crs and gdf.crs.to_string() != "EPSG:4326":
        print(f"   -> Reprojecting from {gdf.crs.to_string()} to EPSG:4326")
        gdf = gdf.to_crs("EPSG:4326")
    elif gdf.crs is None:
        print("   -> No projection found. Assuming EPSG:4326.")
        gdf.set_crs("EPSG:4326", allow_override=True, inplace=True)

    # B. Fix Swapped Coordinates (Points Only)
    # This logic checks if Lat is > 90 (impossible) and swaps X/Y
    if gdf.geometry.iloc[0].geom_type == "Point":
        def fix_point_geometry(point):
            if point.is_empty: return point
            # If Y (Lat) > 90 and X (Lon) <= 90, likely swapped
            if abs(point.y) > 90 and abs(point.x) <= 90:
                return Point(point.y, point.x) # Swap
            return point
        
        gdf['geometry'] = gdf['geometry'].map(fix_point_geometry)
        
        # Final Validity Filter
        valid_mask = gdf.geometry.apply(lambda p: abs(p.y) <= 90 and abs(p.x) <= 180)
        gdf = gdf[valid_mask]

    # =========================================================
    # PHASE 5: SAVE IN ORIGINAL FORMAT
    # =========================================================
    save_path = ""
    
    try:
        # Case 1: CSV -> Save as CSV
        if is_csv:
            save_filename = "clean_" + file_name + ".csv"
            save_path = os.path.join(output_folder, save_filename)
            
            # Extract corrected Lat/Lon from geometry back to columns
            gdf['latitude'] = gdf.geometry.y
            gdf['longitude'] = gdf.geometry.x
            
            # Save as plain DataFrame (dropping geometry)
            pd.DataFrame(gdf.drop(columns='geometry')).to_csv(save_path, index=False)
            print(f"✨ Success! Saved CSV to: {save_path}")

        # Case 2: Shapefile/Zip -> Save as ZIPPED Shapefile
        elif original_format in [".shp", ".zip"]:
            # 1. Save the loose Shapefile parts first
            temp_name = "clean_" + file_name
            temp_shp_path = os.path.join(output_folder, temp_name + ".shp")
            gdf.to_file(temp_shp_path, driver="ESRI Shapefile")
            
            # 2. Zip them up so the App sees ONE file
            zip_filename = temp_name + ".zip"
            zip_path = os.path.join(output_folder, zip_filename)
            
            with zipfile.ZipFile(zip_path, 'w') as zf:
                # Iterate through common shapefile extensions
                for ext in ['.shp', '.shx', '.dbf', '.prj', '.cpg']:
                    part_file = temp_name + ext
                    part_path = os.path.join(output_folder, part_file)
                    if os.path.exists(part_path):
                        # Add to zip
                        zf.write(part_path, arcname=part_file)
                        # Remove the loose file to keep output folder clean
                        os.remove(part_path)
            
            save_path = zip_path
            print(f"✨ Success! Saved Shapefile Zip to: {save_path}")
            
        # Case 3: GeoJSON -> Save as GeoJSON
        else:
            save_filename = "clean_" + file_name + ".geojson"
            save_path = os.path.join(output_folder, save_filename)
            gdf.to_file(save_path, driver="GeoJSON")
            print(f"✨ Success! Saved GeoJSON to: {save_path}")

        return save_path

    except Exception as e:
        print(f"❌ Error saving file: {e}")
        return None