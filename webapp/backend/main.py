from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from contextlib import asynccontextmanager
import joblib
import pandas as pd
import numpy as np
from pathlib import Path
import logging
import traceback
import time

from pipeline import FeatureEngineeringTransformer, TargetEncoder
from options_extractor import extract_options
from data_config import COLUMNS_GROUPS

logging.basicConfig(level=logging.INFO)

MODEL_PATH = Path(__file__).parent / "model" / "sklearn_gb_model_bundle.joblib"
model_bundle = None
options_data = None


def load_model_bundle():
    try:
        if not MODEL_PATH.exists():
            absolute_path = MODEL_PATH.absolute()
            print(absolute_path)
            raise FileNotFoundError(
                f"Model file not found at {absolute_path}\n"
                f"Please ensure the file 'car_price_model_bundle.joblib' exists in the {MODEL_PATH.parent} directory."
            )

        model_bundle = joblib.load(MODEL_PATH)

        if not model_bundle.get("feature_cols", []):
            raise ValueError("Model bundle does not contain feature_cols")

        if not model_bundle.get("pipeline"):
            raise ValueError("Model bundle does not contain pipeline")

        print(f"✓ Model loaded successfully from {MODEL_PATH.absolute()}")
        return model_bundle

    except Exception as e:
        print(f"✗ Error loading model: {e}")
        traceback.print_exc()


@asynccontextmanager
async def lifespan(app: FastAPI):
    global model_bundle, options_data

    model_bundle = load_model_bundle()
    try:
        options_data = extract_options()
        print("✓ Form options loaded")
    except Exception as e:
        print(f"✗ Warning: Could not load options data: {e}")
        options_data = None

    yield

    # clear
    del model_bundle
    del options_data


app = FastAPI(title="Car Price Prediction API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class CarPredictionRequest(BaseModel):
    # Required numeric features
    year: int = Field(..., ge=1900, le=2030, description="Manufacturing year")
    mileage: float = Field(..., ge=0, description="Vehicle mileage in km")
    engine_capacity: float = Field(..., ge=0, description="Engine capacity in cm3")
    engine_power: float = Field(..., gt=0, description="Engine power in HP")
    door_count: int = Field(..., ge=2, le=6, description="Number of doors")
    nr_seats: int = Field(..., ge=2, le=9, description="Number of seats")

    # Required categorical features
    make: str = Field(..., min_length=1, description="Car make/brand")
    model: str = Field(..., min_length=1, description="Car model")
    fuel_type: str = Field(..., description="Fuel type")
    gearbox: str = Field(..., description="Gearbox type")
    body_type: str = Field(..., description="Body type")
    color: str = Field(..., description="Car color")

    # Optional equipment features (boolean, default False)
    bluetooth_interface: Optional[bool] = Field(
        False, description="Bluetooth interface"
    )
    radio: Optional[bool] = Field(False, description="Radio")
    hands_free_system: Optional[bool] = Field(False, description="Hands-free system")
    usb_in: Optional[bool] = Field(False, description="USB input")
    sport_seats_front: Optional[bool] = Field(False, description="Sport seats front")
    leather_steering_wheel: Optional[bool] = Field(
        False, description="Leather steering wheel"
    )
    rain_sensor: Optional[bool] = Field(False, description="Rain sensor")
    power_windows_front: Optional[bool] = Field(
        False, description="Power windows front"
    )
    tinted_rear_windows: Optional[bool] = Field(
        False, description="Tinted rear windows"
    )
    esp: Optional[bool] = Field(False, description="ESP (Electronic Stability Program)")
    power_assisted_brakes: Optional[bool] = Field(
        False, description="Power assisted brakes"
    )
    driver_airbag: Optional[bool] = Field(False, description="Driver airbag")
    passenger_airbag: Optional[bool] = Field(False, description="Passenger airbag")
    head_airbags_front: Optional[bool] = Field(False, description="Head airbags front")
    side_airbag_driver: Optional[bool] = Field(False, description="Side airbag driver")
    child_seat_fixation: Optional[bool] = Field(
        False, description="Child seat fixation"
    )


class CarPredictionResponse(BaseModel):
    predicted_price: float = Field(..., description="Predicted price in PLN")
    predicted_log_price: float = Field(..., description="Predicted log price")
    message: str = Field(..., description="Message to show under the predicted price")


@app.get("/")
async def root():
    return {
        "message": "Car Price Prediction API",
        "version": "1.0.0",
        "model_loaded": model_bundle is not None,
        "options_loaded": options_data is not None,
    }


@app.get("/options", response_model=Dict[str, Any])
async def get_options():
    """
    Get all available options for the form:
    - hierarchy_map: make -> model_list
    - simple_lists: dict of field -> list of unique values
    """
    if options_data is None:
        raise HTTPException(status_code=503, detail="Options data not loaded")

    return options_data


@app.get("/options/models/{make}")
async def get_models_for_make(make: str):
    """Get models for a specific make."""
    if options_data is None:
        raise HTTPException(status_code=503, detail="Options data not loaded")

    model_list = options_data.get("hierarchy_map").get(make.lower().strip(), None)
    if not model_list:
        raise HTTPException(status_code=404, detail=f"Make '{make}' not found")

    return model_list


@app.post("/predict", response_model=CarPredictionResponse)
async def predict_car_price(request: CarPredictionRequest):
    """
    Predict car price based on car features.
    """
    if model_bundle is None:
        raise HTTPException(status_code=503, detail="Model not loaded")

    try:
        start_time = time.time()
        feature_cols = model_bundle.get("feature_cols", [])
        car_data = request.model_dump(include=feature_cols)

        # convert booleans to 1 / 0
        for col in COLUMNS_GROUPS["boolean"]:
            if col in car_data:
                car_data[col] = int(bool(car_data[col]))

        car_df = pd.DataFrame([car_data]).astype(
            {col: int for col in COLUMNS_GROUPS["boolean"] if col in car_data}
        )

        # insert missing values
        missing_cols = set(feature_cols).difference(set(car_df.columns))
        for col in missing_cols:
            car_df[col] = 0 if col in COLUMNS_GROUPS["boolean"] else None

        # predict
        pipeline = model_bundle.get("pipeline")
        predicted_log_price = pipeline.predict(car_df)
        predicted_log_price_value = float(predicted_log_price[0])
        predicted_price = np.expm1(predicted_log_price_value)
        predicted_price = max(0, predicted_price)
        duration = time.time() - start_time

        return CarPredictionResponse(
            predicted_price=round(predicted_price, 2),
            predicted_log_price=round(predicted_log_price_value, 4),
            message=f"Processing time: {duration:.4f} seconds",
        )

    except Exception as e:
        logging.exception(e)
        raise HTTPException(status_code=500, detail=f"Prediction error: {str(e)}")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
