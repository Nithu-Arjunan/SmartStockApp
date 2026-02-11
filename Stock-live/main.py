from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI,HTTPException,Request, Form,Query
from fastapi.responses import FileResponse, JSONResponse,HTMLResponse, RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from jugaad_data.nse import NSELive
from jugaad_data.nse import stock_df
from typing import Dict, Any
import base64
from io import BytesIO
from datetime import datetime,date
from dateutil.relativedelta import relativedelta
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

# --- Core Logic  ---

# -----Function to get live data from NSE ------
def get_live_stockprice_data(stock_symbol: str) -> Dict[str, Any]:
    nse = NSELive()
    stock_symbol = stock_symbol.upper()

    try:
        data = nse.stock_quote(stock_symbol)
        if 'info' not in data or 'companyName' not in data['info']:
            raise ValueError(f"No valid data found for symbol: {stock_symbol}")
        stock_name = data["info"]["companyName"]
        last_price = data['priceInfo']['lastPrice']
        preopen_data = data.get('preOpenMarket', {}).get('preopen', [])
        preopen_prices = [entry['price'] for entry in preopen_data if 'price' in entry]
        return {"stock_name": stock_name, "last_price": last_price, "preopen_prices": preopen_prices}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch data for {stock_symbol}: {str(e)}")

# -----Function to get historical data from NSE and plot graphs------



def load_stock_data(stock_name: str):
    today = datetime.now()
    five_yrs_ago = datetime.now() - relativedelta(years=5)

    try:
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
    df["DATE"] = pd.to_datetime(df["DATE"])
    df_monthly = df.resample("ME", on="DATE")["CLOSE"].mean()

    # --- Generate Matplotlib graph into Base64 ---
    fig, ax = plt.subplots(figsize=(8,2))
    ax.plot(df_monthly.index, df_monthly.values, marker='o')
    ax.set_title(f"Monthly Closing Trend – {stock_name}")
    ax.set_xlabel("Month")
    ax.set_ylabel("Closing Price")
    ax.grid(True)

    # Save to base64 buffer
    buffer = BytesIO()
    plt.savefig(buffer, format="png")
    buffer.seek(0)
    encoded_image = base64.b64encode(buffer.read()).decode("utf-8")
    plt.close(fig)

    return {
    "status": "success",
    "stock": stock_name,
    "image_base64": encoded_image
}

# --- FastAPI Setup ---
app = FastAPI(
    title="NSE Stock Price API",
    description="A simple API to fetch live stock data using jugaad-data.",
    version="1.0.0"
)


# --- Enable CORS ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- API endpoint ---

@app.get("/stock-price", summary="Get Live Stock Price")
async def get_price(
    symbol: str = Query("INFY", alias="symbol", min_length=3, max_length=10)
):
    return get_live_stockprice_data(symbol)

@app.options("/stock-price")
async def stock_price_options():
    return {}

@app.options("/stock-history")
async def history_options():
    return JSONResponse(
        content={"message": "ok"},
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET, OPTIONS",
            "Access-Control-Allow-Headers": "*",
        }
    )

@app.get("/stock-history", summary="Get 5-year historical trend graph")
async def get_stock_history(symbol: str = Query("INFY", alias="symbol", min_length=3, max_length=10)):
    result = load_stock_data(symbol)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])

    img_bytes = BytesIO(base64.b64decode(result["image_base64"]))

    return StreamingResponse(
        img_bytes,
        media_type="image/png",
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET, OPTIONS",
            "Access-Control-Allow-Headers": "*",
        }
    )
    #return StreamingResponse(img_bytes, media_type="image/png")
    # fig = result["fig"]
    # buf = BytesIO()
    # fig.savefig(buf, format="png")
    # buf.seek(0)
    # plt.close(fig)
    # return StreamingResponse(buf, media_type="image/png")
   