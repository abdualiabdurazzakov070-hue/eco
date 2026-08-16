from fastapi import FastAPI, HTTPException, status
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, ValidationError
from typing import List, Any, Union, Dict
from engine import EcoClimateCoreEngine, ClimateData
from predictor import EcoClimatePredictor
import os
import json
import logging

# Logging setup
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# FastAPI app
app = FastAPI(
    title="EcoClimate Uzbekistan Core Engine API",
    description="Central AI Engine providing B2C Safety Alerts, B2G Admin Dashboards, and AI Predictions.",
    version="1.1.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files
static_dir = os.path.join(os.path.dirname(__file__), "dist")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")


class HealthResponse(BaseModel):
    status: str
    version: str
    engine: str
    features: List[str]


class ProcessResponse(BaseModel):
    status: str
    mode: str
    data: Any


class PredictRequest(BaseModel):
    historical_data: List[Dict[str, Any]] = Field(..., description="List of historical climate readings")
    region: str = Field(..., description="Region name")
    horizon: str = Field("24h", description="Prediction horizon: 24h, 3d, or 7d")


class PredictResponse(BaseModel):
    status: str
    mode: str = "PREDICTION"
    data: Any


class ErrorResponse(BaseModel):
    detail: str


@app.get("/", response_class=HTMLResponse)
def read_root():
    """Serve the main HTML dashboard."""
    html_path = os.path.join(os.path.dirname(__file__), "index.html")
    if os.path.exists(html_path):
        with open(html_path, "r", encoding="utf-8") as f:
            return f.read()
    return "<h1>EcoClimate Uzbekistan API is running. index.html not found.</h1>"


@app.get("/health", response_model=HealthResponse)
def health_check():
    """Health check endpoint."""
    return HealthResponse(
        status="healthy",
        version="1.1.0",
        engine="EcoClimateCoreEngine",
        features=["ALERT", "ADMIN_DASHBOARD", "AI_PREDICTION"]
    )


@app.post("/process", response_model=ProcessResponse)
def process_request(payload: Union[ClimateData, List[ClimateData]]):
    """
    Process climate data for either ALERT or ADMIN_DASHBOARD mode.

    - Single object → ALERT mode (returns JSON alert)
    - List of objects → ADMIN_DASHBOARD mode (returns Markdown report)
    """
    try:
        if isinstance(payload, list):
            if len(payload) == 0:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Empty list provided. At least one region data required."
                )
            dicts = [item.model_dump() for item in payload]
            logger.info(f"Processing ADMIN_DASHBOARD for {len(dicts)} regions")
            result = EcoClimateCoreEngine.process(dicts)
            return ProcessResponse(
                status="success",
                mode="ADMIN_DASHBOARD",
                data=result
            )
        else:
            data_dict = payload.model_dump()
            logger.info(f"Processing ALERT for region: {data_dict.get('region', 'unknown')}")
            result = EcoClimateCoreEngine.process(data_dict)
            return ProcessResponse(
                status="success",
                mode="ALERT",
                data=result
            )
    except ValidationError as e:
        logger.error(f"Validation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Validation error: {str(e)}"
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Processing error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal processing error: {str(e)}"
        )


@app.post("/predict", response_model=PredictResponse)
def predict_request(request: PredictRequest):
    """
    AI-powered climate prediction endpoint.

    Accepts historical climate data and returns predictions for specified horizon.
    """
    try:
        if not request.historical_data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Historical data cannot be empty. Provide at least one data point."
            )

        valid_horizons = ["24h", "3d", "7d"]
        if request.horizon not in valid_horizons:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid horizon. Must be one of: {', '.join(valid_horizons)}"
            )

        logger.info(f"Processing PREDICTION for region: {request.region}, horizon: {request.horizon}")
        result = EcoClimateCoreEngine.predict(
            request.historical_data,
            request.region,
            request.horizon
        )
        return PredictResponse(
            status="success",
            mode="PREDICTION",
            data=result
        )
    except ValidationError as e:
        logger.error(f"Validation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Validation error: {str(e)}"
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Prediction error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Prediction error: {str(e)}"
        )


@app.get("/predict/demo", response_model=PredictResponse)
def predict_demo(region: str = "Toshkent", horizon: str = "24h"):
    """
    Demo prediction endpoint that generates synthetic data and returns predictions.
    Useful for testing without providing historical data.
    """
    try:
        valid_horizons = ["24h", "3d", "7d"]
        if horizon not in valid_horizons:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid horizon. Must be one of: {', '.join(valid_horizons)}"
            )

        logger.info(f"Generating DEMO PREDICTION for region: {region}, horizon: {horizon}")
        sample_data = EcoClimatePredictor.generate_sample_data(region, hours=48)
        result = EcoClimateCoreEngine.predict(sample_data, region, horizon)
        return PredictResponse(
            status="success",
            mode="PREDICTION_DEMO",
            data=result
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Demo prediction error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Demo prediction error: {str(e)}"
        )


@app.exception_handler(ValidationError)
async def validation_exception_handler(request, exc):
    """Handle Pydantic validation errors."""
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"status": "error", "detail": str(exc)}
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "api:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
        log_level="info"
    )
