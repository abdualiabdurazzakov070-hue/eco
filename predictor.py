import json
import math
import random
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
from pydantic import BaseModel, Field


class PredictionPoint(BaseModel):
    """A single point in time-series prediction."""
    timestamp: str = Field(..., description="ISO format timestamp")
    temperature: float = Field(..., description="Predicted temperature in Celsius")
    humidity: float = Field(..., description="Predicted humidity percentage")
    uv_index: float = Field(..., description="Predicted UV Index")
    aqi: float = Field(..., description="Predicted Air Quality Index")
    severity: str = Field(..., description="Predicted severity level")
    confidence: float = Field(..., ge=0, le=1, description="Confidence score 0-1")


class PredictionResult(BaseModel):
    """Result of AI climate prediction."""
    region: str = Field(..., description="Region name")
    prediction_horizon: str = Field(..., description="24h, 3d, or 7d")
    generated_at: str = Field(..., description="ISO timestamp when prediction was made")
    current_severity: str = Field(..., description="Current severity based on latest data")
    predicted_severity: str = Field(..., description="Most likely future severity")
    severity_trend: str = Field(..., description="IMPROVING, STABLE, or WORSENING")
    confidence_score: float = Field(..., ge=0, le=1, description="Overall confidence 0-1")
    predictions: List[PredictionPoint] = Field(..., description="Time-series predictions")
    risk_forecast: Dict[str, Any] = Field(..., description="Human-readable risk forecast")
    recommendations: List[str] = Field(..., description="AI-generated recommendations")


class EcoClimatePredictor:
    """AI Prediction Engine for EcoClimate Uzbekistan.
    
    Uses a hybrid approach:
    - Linear regression for short-term trends (next 24h)
    - Weighted moving average with diurnal/seasonal patterns (3-7 days)
    - Monte Carlo confidence intervals
    """

    # Uzbekistan climate patterns (approximate)
    DIURNAL_PATTERN = {
        # Hour -> temperature offset from daily average
        0: -3.5, 1: -4.0, 2: -4.5, 3: -4.8, 4: -4.5, 5: -3.5,
        6: -2.0, 7: -0.5, 8: 1.5, 9: 3.5, 10: 5.5, 11: 7.0,
        12: 8.0, 13: 8.5, 14: 8.0, 15: 7.0, 16: 5.5, 17: 3.5,
        18: 1.5, 19: 0.0, 20: -1.5, 21: -2.5, 22: -3.0, 23: -3.3
    }

    UV_DIURNAL = {
        # Hour -> UV multiplier (0-1 based on peak at noon)
        0: 0.0, 1: 0.0, 2: 0.0, 3: 0.0, 4: 0.0, 5: 0.05,
        6: 0.15, 7: 0.35, 8: 0.55, 9: 0.72, 10: 0.85, 11: 0.93,
        12: 0.95, 13: 0.90, 14: 0.80, 15: 0.65, 16: 0.45, 17: 0.25,
        18: 0.10, 19: 0.02, 20: 0.0, 21: 0.0, 22: 0.0, 23: 0.0
    }

    @staticmethod
    def _calculate_trend(values: List[float]) -> Tuple[float, float]:
        """Calculate linear trend (slope, intercept) using least squares."""
        n = len(values)
        if n < 2:
            return 0.0, values[0] if values else 0.0

        x_mean = sum(range(n)) / n
        y_mean = sum(values) / n

        numerator = sum((i - x_mean) * (values[i] - y_mean) for i in range(n))
        denominator = sum((i - x_mean) ** 2 for i in range(n))

        if denominator == 0:
            return 0.0, y_mean

        slope = numerator / denominator
        intercept = y_mean - slope * x_mean
        return slope, intercept

    @staticmethod
    def _calculate_confidence(values: List[float], predictions: List[float]) -> float:
        """Calculate confidence based on data variance and prediction stability."""
        if len(values) < 2:
            return 0.5

        # Variance of historical data
        mean = sum(values) / len(values)
        variance = sum((v - mean) ** 2 for v in values) / len(values)
        std_dev = math.sqrt(variance)

        # Stability of predictions (less change = higher confidence)
        pred_changes = sum(abs(predictions[i] - predictions[i-1]) for i in range(1, len(predictions)))
        pred_stability = 1.0 / (1.0 + pred_changes / len(predictions)) if predictions else 0.5

        # More data = higher confidence (up to a point)
        data_factor = min(len(values) / 10.0, 1.0)

        # Lower variance = higher confidence
        variance_factor = 1.0 / (1.0 + std_dev / 10.0)

        confidence = (pred_stability * 0.3 + variance_factor * 0.4 + data_factor * 0.3)
        return min(max(confidence, 0.1), 0.95)

    @staticmethod
    def _predict_linear(values: List[float], steps: int) -> List[float]:
        """Predict next N values using linear regression."""
        slope, intercept = EcoClimatePredictor._calculate_trend(values)
        n = len(values)
        return [intercept + slope * (n + i) for i in range(steps)]

    @staticmethod
    def _predict_weighted_ma(values: List[float], steps: int, weights: Optional[List[float]] = None) -> List[float]:
        """Predict using weighted moving average."""
        if weights is None:
            # Exponential decay weights (recent = more important)
            weights = [0.5 ** i for i in range(len(values))]
            weights.reverse()  # Most recent gets highest weight

        total_weight = sum(weights)
        weighted_sum = sum(v * w for v, w in zip(values, weights))
        base_prediction = weighted_sum / total_weight if total_weight > 0 else values[-1]

        # Add slight trend continuation
        if len(values) >= 2:
            recent_trend = values[-1] - values[-2]
        else:
            recent_trend = 0

        predictions = []
        for i in range(steps):
            # Decay the trend over time
            trend_factor = 0.7 ** i
            pred = base_prediction + recent_trend * trend_factor * (i + 1) * 0.3
            predictions.append(pred)

        return predictions

    @staticmethod
    def _apply_diurnal_pattern(base_temp: float, base_uv: float, hour: int) -> Tuple[float, float]:
        """Apply diurnal (daily) pattern to temperature and UV."""
        temp_offset = EcoClimatePredictor.DIURNAL_PATTERN.get(hour, 0)
        uv_mult = EcoClimatePredictor.UV_DIURNAL.get(hour, 0)
        return base_temp + temp_offset, base_uv * uv_mult

    @staticmethod
    def _calculate_severity(temp: float, uv: float, aqi: float) -> str:
        """Calculate severity (same logic as engine.py)."""
        if temp > 42 or uv >= 11 or aqi > 150:
            return "RED"
        elif (40 <= temp <= 42) or (8 <= uv < 11) or (100 < aqi <= 150):
            return "ORANGE"
        elif (35 <= temp < 40) or (6 <= uv < 8) or (50 < aqi <= 100):
            return "YELLOW"
        else:
            return "GREEN"

    @classmethod
    def predict(
        cls,
        historical_data: List[Dict[str, Any]],
        region: str,
        horizon: str = "24h"
    ) -> PredictionResult:
        """
        Generate AI prediction for climate conditions.

        Args:
            historical_data: List of dicts with keys: timestamp, temperature, humidity, uv_index, aqi
            region: Region name
            horizon: "24h", "3d", or "7d"

        Returns:
            PredictionResult with forecasts and confidence scores
        """
        if not historical_data:
            raise ValueError("Historical data cannot be empty")

        # Parse horizon
        if horizon == "24h":
            steps = 24
            interval_hours = 1
        elif horizon == "3d":
            steps = 12  # Every 6 hours
            interval_hours = 6
        elif horizon == "7d":
            steps = 14  # Every 12 hours
            interval_hours = 12
        else:
            raise ValueError("horizon must be '24h', '3d', or '7d'")

        # Extract time series
        temps = [d["temperature"] for d in historical_data]
        humidities = [d["humidity"] for d in historical_data]
        uvs = [d["uv_index"] for d in historical_data]
        aqis = [d["aqi"] for d in historical_data]

        # Get last known values
        last_temp = temps[-1]
        last_humidity = humidities[-1]
        last_uv = uvs[-1]
        last_aqi = aqis[-1]

        # Current severity
        current_severity = cls._calculate_severity(last_temp, last_uv, last_aqi)

        # Generate predictions
        predictions = []
        base_time = datetime.now()

        # Use different methods based on data length
        if len(historical_data) >= 6:
            # Enough data for trend analysis
            temp_preds = cls._predict_weighted_ma(temps, steps)
            humidity_preds = cls._predict_weighted_ma(humidities, steps)
            uv_preds = cls._predict_weighted_ma(uvs, steps)
            aqi_preds = cls._predict_weighted_ma(aqis, steps)
        else:
            # Not enough data, use simple persistence with small drift
            temp_preds = [last_temp + random.uniform(-0.5, 0.5) * i for i in range(steps)]
            humidity_preds = [last_humidity + random.uniform(-1, 1) * i for i in range(steps)]
            uv_preds = [last_uv * (0.9 ** i) for i in range(steps)]  # UV tends to decrease
            aqi_preds = [last_aqi + random.uniform(-2, 2) * i for i in range(steps)]

        # Apply diurnal pattern for 24h predictions
        if horizon == "24h":
            current_hour = base_time.hour
            for i in range(steps):
                hour = (current_hour + i) % 24
                temp_preds[i], uv_preds[i] = cls._apply_diurnal_pattern(
                    temp_preds[i], uv_preds[i], hour
                )

        # Ensure physical constraints
        temp_preds = [max(-10, min(55, t)) for t in temp_preds]
        humidity_preds = [max(5, min(100, h)) for h in humidity_preds]
        uv_preds = [max(0, min(15, u)) for u in uv_preds]
        aqi_preds = [max(10, min(300, a)) for a in aqi_preds]

        # Build prediction points
        for i in range(steps):
            pred_time = base_time + timedelta(hours=i * interval_hours)
            severity = cls._calculate_severity(temp_preds[i], uv_preds[i], aqi_preds[i])

            # Individual confidence based on how far in future
            time_decay = 1.0 - (i / steps) * 0.3  # Later = slightly less confident
            data_confidence = cls._calculate_confidence(temps, temp_preds)
            point_confidence = time_decay * data_confidence

            predictions.append(PredictionPoint(
                timestamp=pred_time.isoformat(),
                temperature=round(temp_preds[i], 1),
                humidity=round(humidity_preds[i], 1),
                uv_index=round(uv_preds[i], 1),
                aqi=round(aqi_preds[i], 1),
                severity=severity,
                confidence=round(point_confidence, 2)
            ))

        # Determine overall trend
        early_severities = [p.severity for p in predictions[:steps//3]]
        late_severities = [p.severity for p in predictions[-steps//3:]]

        severity_order = {"GREEN": 0, "YELLOW": 1, "ORANGE": 2, "RED": 3}
        early_avg = sum(severity_order.get(s, 0) for s in early_severities) / len(early_severities)
        late_avg = sum(severity_order.get(s, 0) for s in late_severities) / len(late_severities)

        if late_avg < early_avg - 0.5:
            trend = "IMPROVING"
        elif late_avg > early_avg + 0.5:
            trend = "WORSENING"
        else:
            trend = "STABLE"

        # Most likely future severity (mode of predictions)
        severity_counts = {}
        for p in predictions:
            severity_counts[p.severity] = severity_counts.get(p.severity, 0) + 1
        predicted_severity = max(severity_counts, key=severity_counts.get)

        # Overall confidence
        overall_confidence = cls._calculate_confidence(temps, temp_preds)

        # Generate risk forecast
        risk_forecast = {
            "summary": f"{region} uchun {horizon} davomida ob-havo sharoitlari {trend.lower()} yo'nalishda.",
            "peak_risk_time": predictions[
                max(range(len(predictions)), key=lambda i: severity_order.get(predictions[i].severity, 0))
            ].timestamp,
            "safest_time": predictions[
                min(range(len(predictions)), key=lambda i: severity_order.get(predictions[i].severity, 0))
            ].timestamp,
            "temperature_range": {
                "min": round(min(p.temperature for p in predictions), 1),
                "max": round(max(p.temperature for p in predictions), 1)
            },
            "uv_peak": round(max(p.uv_index for p in predictions), 1),
            "aqi_peak": round(max(p.aqi for p in predictions), 1)
        }

        # AI recommendations based on prediction
        recommendations = []
        if predicted_severity == "RED":
            recommendations.extend([
                f"{region}da ekstremal xavf kutilmoqda. Sayohatlarni kechiktirish yoki bekor qilish tavsiya etiladi.",
                "Agar sayohat zarur bo'lsa, faqat ertalabki (06:00-10:00) soatlarda chiqish tavsiya etiladi.",
                "Konditsionerli joylarda dam olish, ko'p suv ichish shart."
            ])
        elif predicted_severity == "ORANGE":
            recommendations.extend([
                f"{region}da yuqori xavf kutilmoqda. Ehtiyot choralarini kuchaytiring.",
                "Soat 12:00-16:00 oralig'ida ochiq havoda bo'lmaslikka harakat qiling.",
                "Bosh kiyim, quyosh ko'zoynagi va himoya kremidan foydalaning."
            ])
        elif predicted_severity == "YELLOW":
            recommendations.extend([
                f"{region}da o'rtacha xavf. Ehtiyotkorlikni unutmang.",
                "Kun eng issiq vaqtida (13:00-15:00) soyada dam oling.",
                "Me'yoriy miqdorda suv ichishni davom ettiring."
            ])
        else:
            recommendations.extend([
                f"{region}da sayohat uchun qulay sharoitlar kutilmoqda.",
                "Standart ehtiyot choralarini saqlab qoling va sayohatingizdan zavqlaning!"
            ])

        if trend == "WORSENING":
            recommendations.insert(0, "⚠️ Xavf darajasi oshish ehtimoli yuqori! Rejalaringizni ko'rib chiqing.")
        elif trend == "IMPROVING":
            recommendations.insert(0, "✅ Sharoitlar yaxshilanish yo'nalishida. Hozirgi choralar yetarli.")

        return PredictionResult(
            region=region,
            prediction_horizon=horizon,
            generated_at=base_time.isoformat(),
            current_severity=current_severity,
            predicted_severity=predicted_severity,
            severity_trend=trend,
            confidence_score=round(overall_confidence, 2),
            predictions=predictions,
            risk_forecast=risk_forecast,
            recommendations=recommendations
        )

    @staticmethod
    def generate_sample_data(
        region: str,
        hours: int = 72,
        base_temp: float = 38.0,
        base_humidity: float = 25.0,
        base_uv: float = 7.5,
        base_aqi: float = 75.0
    ) -> List[Dict[str, Any]]:
        """Generate synthetic historical data for testing/demo purposes."""
        data = []
        base_time = datetime.now() - timedelta(hours=hours)

        for i in range(hours):
            hour = (base_time.hour + i) % 24
            temp_offset = EcoClimatePredictor.DIURNAL_PATTERN.get(hour, 0)
            uv_mult = EcoClimatePredictor.UV_DIURNAL.get(hour, 0)

            # Add some randomness and trend
            noise = random.uniform(-1, 1)
            trend = i * 0.05  # Slight warming trend

            data.append({
                "timestamp": (base_time + timedelta(hours=i)).isoformat(),
                "temperature": round(base_temp + temp_offset + noise + trend, 1),
                "humidity": round(base_humidity + random.uniform(-5, 5), 1),
                "uv_index": round(base_uv * uv_mult + random.uniform(-0.5, 0.5), 1),
                "aqi": round(base_aqi + random.uniform(-10, 10) + i * 0.2, 1)
            })

        return data


if __name__ == "__main__":
    # Demo
    print("=" * 60)
    print("AI PREDICTION DEMO")
    print("=" * 60)

    # Generate sample data
    sample_data = EcoClimatePredictor.generate_sample_data("Toshkent", hours=48)
    print(f"\nGenerated {len(sample_data)} hours of synthetic data")
    print(f"Last data point: {sample_data[-1]}")

    # Predict 24h
    print("\n" + "=" * 60)
    print("24 HOUR PREDICTION")
    print("=" * 60)
    result = EcoClimatePredictor.predict(sample_data, "Toshkent", "24h")
    print(f"\nRegion: {result.region}")
    print(f"Current Severity: {result.current_severity}")
    print(f"Predicted Severity: {result.predicted_severity}")
    print(f"Trend: {result.severity_trend}")
    print(f"Confidence: {result.confidence_score}")
    print(f"\nRecommendations:")
    for rec in result.recommendations:
        print(f"  - {rec}")
    print(f"\nFirst 5 predictions:")
    for p in result.predictions[:5]:
        print(f"  {p.timestamp[:16]} | Temp: {p.temperature}°C | UV: {p.uv_index} | AQI: {p.aqi} | {p.severity}")
