from enum import Enum
from typing import Optional
from pydantic import BaseModel

class AQICategory(str, Enum):
    GOOD = 'Good'
    SATISFACTORY = 'Satisfactory'
    MODERATE = 'Moderate'
    POOR = 'Poor'
    VERY_POOR = 'Very Poor'
    SEVERE = 'Severe'

class DataSource(str, Enum):
    WAQI = 'waqi'
    DATAGOV = 'data.gov.in'
    OPENAQ = 'openaq'
    CACHE = 'cache'

class RiskLevel(str, Enum):
    LOW = 'low'
    MODERATE = 'moderate'
    HIGH = 'high'
    SEVERE = 'severe'

class RegionalLanguage(str, Enum):
    TAMIL = 'ta'
    KANNADA = 'kn'
    HINDI = 'hi'

class PollutantReading(BaseModel):
    pm25: Optional[float] = None
    pm10: Optional[float] = None
    no2: Optional[float] = None
    o3: Optional[float] = None
    so2: Optional[float] = None
    co: Optional[float] = None

class StationReading(BaseModel):
    station_id: str
    station_name: str
    city: str
    ward: Optional[str] = None
    lat: float
    lon: float
    aqi: float
    category: AQICategory
    dominant_pollutant: str
    pollutants: PollutantReading
    source: DataSource
    last_updated: str

class ForecastPoint(BaseModel):
    timestamp: str
    predicted_aqi: float
    lower_bound: float
    upper_bound: float

class ForecastEvaluation(BaseModel):
    rmse: float
    baseline_rmse: float
    improvement_pct: float

class ForecastResponse(BaseModel):
    station_id: str
    generated_at: str
    model: str
    horizon_hours: int
    points: list[ForecastPoint]
    evaluation: ForecastEvaluation

class AdvisoryText(BaseModel):
    en: str
    regional: str
    language: RegionalLanguage

class AdvisoryResponse(BaseModel):
    ward: str
    current_aqi: float
    forecast_peak_aqi: float
    risk_level: RiskLevel
    context_flags: list[str]
    advisory: AdvisoryText

class HealthResponse(BaseModel):
    status: str
    last_live_fetch: Optional[str] = None
    data_source: DataSource
    cities_loaded: list[str]

def aqi_to_category(aqi: float) -> AQICategory:
    if aqi <= 50:
        return AQICategory.GOOD
    elif aqi <= 100:
        return AQICategory.SATISFACTORY
    elif aqi <= 200:
        return AQICategory.MODERATE
    elif aqi <= 300:
        return AQICategory.POOR
    elif aqi <= 400:
        return AQICategory.VERY_POOR
    else:
        return AQICategory.SEVERE

def aqi_to_risk(aqi: float) -> RiskLevel:
    if aqi <= 100:
        return RiskLevel.LOW
    elif aqi <= 200:
        return RiskLevel.MODERATE
    elif aqi <= 300:
        return RiskLevel.HIGH
    else:
        return RiskLevel.SEVERE