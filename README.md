# 🌍 GIS data preprocessing (GeoAI Agent)

GeoData Assist is an automated, AI-powered tool for cleaning, standardizing, and visualizing geospatial data. It allows you to effortlessly drop dirty geospatial files (CSV, Shapefile, GeoJSON) and outputs cleaned, standardized files ready for analysis. 

You can interact with the system via a **Streamlit Web Application** for a visual experience with map previews, or run the **Background Watchdog Agent** to automatically process files dropped into a specific folder.

## ✨ Features

- **Multi-Format Support:** Handles `CSV`, `GeoJSON`, `Shapefile` (and Zipped Shapefiles).
- **AI-Powered Mapping:** Uses Google Gemini (via LangChain) to intelligently identify Latitude and Longitude columns in CSV files based on data context, even if headers are non-standard.
- **Deep Data Cleaning:** Automatically removes duplicate rows and fills missing values (using median for numerics and "Unknown" for text).
- **Coordinate & Projection Fixer:** 
  - Standardizes all geospatial data to `EPSG:4326` (WGS84).
  - Automatically detects and fixes swapped coordinates (Lat > 90).
- **Interactive Web UI:** Built with Streamlit, providing an easy-to-use upload interface, one-click processing, download buttons, and an interactive Folium map preview.
- **Watchdog Automation:** A background script that continuously monitors an `input_folder`, automatically processes incoming files, and saves them to an `output_folder`.

## 📦 Prerequisites

Make sure you have Python installed along with the following libraries:

```bash
pip install streamlit pandas geopandas folium streamlit-folium numpy shapely python-dotenv langchain-google-genai langchain-core watchdog
```

You will also need a **Google API Key** for the AI column mapping feature.
1. Create a `.env` file in the root directory.
2. Add your Google API Key:
   ```env
   GOOGLE_API_KEY=your_google_api_key_here
   ```

## 🚀 Usage

### 1. Web Application Mode (Streamlit)
The easiest way to use the tool with a visual interface and map previews.

```bash
streamlit run app.py
```
- Open the provided local URL in your browser.
- Upload a file (`.csv`, `.geojson`, `.zip`, `.shp`).
- Click **"🚀 Run AI Analysis"**.
- Download the cleaned file or preview it directly on the interactive map.

### 2. Background Automation Mode (Watchdog)
Ideal for batch processing or integrating into other workflows.

```bash
python main.py
```
- The agent will start watching the `input_folder/` directory.
- Drop any supported file into `input_folder/`.
- Wait a few seconds for the agent to detect and clean it.
- The cleaned file will appear in `output_folder/`.

## 📂 Project Structure

- `app.py`: Streamlit web application for interactive uploading, processing, and map visualization.
- `main.py`: Watchdog script that monitors the input folder for automated background processing.
- `cleaner.py`: The core data processing engine (handles smart ingestion, cleaning, projection fixes, and saving).
- `ai_mapper.py`: Connects to Google Gemini to intelligently map latitude/longitude columns in CSV files.
- `input_folder/`: Default directory for dropping raw files (used by `main.py`).
- `output_folder/`: Default directory where cleaned files are saved.

## 🤝 Contributing

Contributions are welcome! Feel free to open an issue or submit a pull request if you'd like to improve the cleaning logic, add support for more formats, or enhance the UI.
