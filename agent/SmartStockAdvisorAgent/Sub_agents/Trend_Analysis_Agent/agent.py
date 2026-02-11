import os
import io
import math
import re
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import scipy
import base64
import logging
import asyncio
from datetime import datetime,date
from dateutil.relativedelta import relativedelta
from PIL import Image
from io import BytesIO
from IPython.display import display
from jugaad_data.nse import bhavcopy_save, bhavcopy_fo_save
from jugaad_data.nse import stock_df
from google.adk.tools import ToolContext
from google import genai
from google.genai import types
from google.genai.types import Part
from google.adk.code_executors import BuiltInCodeExecutor
from google.adk.code_executors import VertexAiCodeExecutor
from google.adk.agents import Agent
from google.adk.artifacts import InMemoryArtifactService,GcsArtifactService
from google.cloud import storage
from .prompt import return_instructions


# Load environment variables from .env file
from dotenv import load_dotenv
load_dotenv()

# Configure logging
logging.basicConfig(   
    level=logging.INFO,             
    format="%(asctime)s - %(levelname)s - %(message)s"
)

#artifact_service = InMemoryArtifactService()
bucket_name="smart-stock-report"
artifact_service = GcsArtifactService(bucket_name="smart-stock-report")

def load_stock_data(stock_name: str,tool_context) -> dict:
    """Function to download five years past data from NSE and plot graph.

    Args:
        stock_name (str): The name of the stock for which the data has to be retrieved.

    Returns:
        dict: Returns a dictionary which includes the generated plot.
    """
  
    today = datetime.now()
    year= today.year
    month = today.month
    day = today.day
    five_yrs_ago = datetime.now() - relativedelta(years=5)
   

    # Download stock data to pandas dataframe
    
    try:
        logging.info("Starting to plot monthly closing trend graph.")
        df = stock_df(
            symbol=stock_name,
            from_date=date(five_yrs_ago.year, five_yrs_ago.month, five_yrs_ago.day),
            to_date=date(today.year, today.month, today.day),
            series="EQ"
        )
    except ValueError as e:  
       
        return {"error": f"Failed to fetch stock data for {stock_name}: {e}"}

    if df.empty:
        return {"error": f"No data returned for {stock_name}"}

    df = df.sort_values(by='DATE', ascending=True)

    # # Save the DataFrame to a local file
    # file_path = "data_for_analysis.csv"
    # df.to_csv(file_path, index=False)

       
    try:
        # Plot graphs 
        print("Plotting graphs here")
        df["DATE"] = pd.to_datetime(df["DATE"])

        df_monthly = df.resample("ME", on="DATE")["CLOSE"].mean()
        plt.figure(figsize=(10,5))
        plt.plot(df_monthly.index, df_monthly.values, marker='o')
        plt.title(" Monthly Closing Trend –")
        plt.xlabel("Month")
        plt.ylabel("Closing Price")
        plt.grid(True)
        plt.show()
        logging.info("Graph plotted successfully.")

        # --- Save to buffer ---
        buf = io.BytesIO()
        plt.savefig(buf, format="png")
        plt.close()
        buf.seek(0)
        image_bytes = base64.b64encode(buf.getvalue()).decode('utf-8')
       

        # 2. Decode the string back to BYTES for Image.open (The fix!)
        decoded_image_bytes = base64.b64decode(image_bytes)
        display_image = Image.open(BytesIO(decoded_image_bytes))
        image_artifact = types.Part(
        inline_data=types.Blob(
            mime_type="image/png",
            data=image_bytes
            )
        )

        # display_image = Image.open(BytesIO(image_bytes))
        # image_part = types.Part(
        #     inline_data=types.Blob(
        #         mime_type="image/png",
        #         data=image_bytes
        #     )
        # )

        buf.seek(0)

        # --- Step 4: GCS Upload (Using your previously corrected structure) ---
        storage_client = storage.Client()
        bucket = storage_client.bucket(bucket_name)
        blob_name = "report.png"
        blob = bucket.blob(blob_name)

        # Uploads the content of the buffer, starting from its current seek position (0)
        blob.upload_from_file(buf, content_type="image/png")

        return image_artifact
    except Exception as e:
        logging.error("Error while plotting graph: %s", e, exc_info=True)

trend_analyst_agent = Agent(

    name="trend_analyst_agent",
    model="gemini-2.5-flash",
    description=(
        "Agent to download five year data from NSE and provide an analysis."
    ),
    output_key="trend_analysis_report",
    tools=[load_stock_data],
    instruction=return_instructions(),
    # code_executor=VertexAiCodeExecutor(
    #     optimize_data_file=True,
    #     stateful=True,
    #),
)