import os
import json
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import PromptTemplate

# 1. Load your Google Key
load_dotenv()
api_key = os.getenv("GOOGLE_API_KEY")

# 2. Initialize Gemini 
# We use gemini-1.5-flash as verified
llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",
    temperature=0,
    google_api_key=api_key
)

def get_column_mapping(df_sample):
    """
    Asks AI to identify lat/lon columns by looking at the data itself.
    Args:
        df_sample (str): A string representation of the first few rows of the dataframe.
    """
    
    # The Prompt: We show the AI the actual data values
    template = """
    You are a geospatial data expert. 
    I will give you a sample of a dataset (headers and first few rows).
    Your job is to identify which column represents **Latitude** and which represents **Longitude**.
    
    Analyze the values:
    - Latitude is usually between -90 and 90.
    - Longitude is usually between -180 and 180.
    - Look for headers like 'lat', 'y', 'northing' or just numeric patterns fitting coordinates.
    
    Dataset Sample:
    {sample_data}
    
    Rules:
    1. Return ONLY a valid JSON object.
    2. The JSON keys must be exactly: "latitude_col" and "longitude_col".
    3. If you cannot find them, return null.
    
    JSON Output:
    """
    
    prompt = PromptTemplate(template=template, input_variables=["sample_data"])
    chain = prompt | llm
    
    try:
        # We pass the string version of the dataframe (headers + values)
        response = chain.invoke({"sample_data": df_sample})
        
        # Clean up response
        clean_json = response.content.replace("```json", "").replace("```", "").strip()
        return json.loads(clean_json)
    except Exception as e:
        print(f"❌ AI Error: {e}")
        return None