import json
import random
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field
from predictor import EcoClimatePredictor, PredictionResult


class ClimateData(BaseModel):
    """Climate data model for a single region."""
    request_type: str = Field(..., description="ALERT or ADMIN_DASHBOARD")
    region: str = Field(..., description="Region name (e.g., Toshkent, Buxoro, Samarqand, Xiva)")
    temperature: float = Field(..., ge=-50, le=60, description="Temperature in Celsius")
    humidity: float = Field(..., ge=0, le=100, description="Humidity percentage")
    uv_index: float = Field(..., ge=0, le=20, description="UV Index")
    aqi: float = Field(..., ge=0, le=500, description="Air Quality Index / PM2.5")
    water_reserve_status: str = Field("Normal", description="Water reserve status: Optimal, Normal, Low, Critical")
    tourist_count: int = Field(0, ge=0, description="Number of tourists in the region")


class EcoClimateCoreEngine:
    """Central AI Engine for EcoClimate Uzbekistan platform."""

    # Severity thresholds
    THRESHOLDS = {
        "RED": {
            "temp": 42,
            "uv": 11,
            "aqi": 150
        },
        "ORANGE": {
            "temp_min": 40,
            "temp_max": 42,
            "uv_min": 8,
            "uv_max": 10.99,
            "aqi_min": 100.01,
            "aqi_max": 150
        },
        "YELLOW": {
            "temp_min": 35,
            "temp_max": 39.99,
            "uv_min": 6,
            "uv_max": 7.99,
            "aqi_min": 50.01,
            "aqi_max": 100
        }
    }

    WATER_RESERVE_WEIGHTS = {
        "Optimal": 0,
        "Normal": 0,
        "Low": 1,
        "Critical": 2
    }

    @staticmethod
    def calculate_severity(temp: float, uv: float, aqi: float, water_status: str = "Normal") -> str:
        """
        Calculate severity based on thresholds.

        Priority: RED > ORANGE > YELLOW > GREEN
        Water reserve status can elevate severity by one level if Critical.
        """
        # Base severity calculation
        if temp > 42 or uv >= 11 or aqi > 150:
            base_severity = "RED"
        elif (40 <= temp <= 42) or (8 <= uv < 11) or (100 < aqi <= 150):
            base_severity = "ORANGE"
        elif (35 <= temp < 40) or (6 <= uv < 8) or (50 < aqi <= 100):
            base_severity = "YELLOW"
        else:
            base_severity = "GREEN"

        # Water reserve escalation
        water_weight = EcoClimateCoreEngine.WATER_RESERVE_WEIGHTS.get(water_status, 0)
        if water_weight >= 2 and base_severity in ["GREEN", "YELLOW"]:
            # Critical water + non-red = escalate one level
            severity_map = {"GREEN": "YELLOW", "YELLOW": "ORANGE"}
            return severity_map.get(base_severity, base_severity)

        return base_severity

    @staticmethod
    def _get_severity_color(severity: str) -> str:
        """Get color code for severity."""
        colors = {
            "RED": "#dc2626",
            "ORANGE": "#ea580c",
            "YELLOW": "#ca8a04",
            "GREEN": "#16a34a"
        }
        return colors.get(severity, "#6b7280")

    @staticmethod
    def generate_alert(data: ClimateData) -> Dict[str, Any]:
        """Generate a safety alert for a single region."""
        severity = EcoClimateCoreEngine.calculate_severity(
            data.temperature, data.uv_index, data.aqi, data.water_reserve_status
        )
        alert_id = f"ALT-{random.randint(10000, 99999)}"

        # Determine water reserve impact message
        water_msg = ""
        if data.water_reserve_status == "Critical":
            water_msg = " Suv zaxirasi kritik darajada!"
        elif data.water_reserve_status == "Low":
            water_msg = " Suv zaxirasi past."

        # Titles and messages based on severity
        if severity == "RED":
            title = f"EKSTREMALLIK OGOHLANTIRISHI: {data.region}da haddan tashqari issiqlik/havo ifloslanishi!"
            message = (
                f"Havo harorati {data.temperature}°C va UV indeksi {data.uv_index} ga yetdi. "
                f"Ochiq havoda harakatlanish sog'liq uchun jiddiy xavf tug'diradi.{water_msg}"
            )
            actions = [
                "Soat 11:00 dan 17:00 gacha ochiq havoda yurishdan qat'iy saqlaning.",
                f"Eng yaqin konditsionerli salqin zona yoki mineral suv tarqatish punktiga murojaat qiling ({data.region} markaziy xiyobonlari).",
                "Ko'p iching, kiyimingizni ochiq va och rangli tuting.",
                f"Agar sog'lig'ingiz yomonlashsa, darhol 103 yoki {data.region} tibbiy tez yordamiga qo'ng'iroq qiling."
            ]
            safe_slots = ["06:00 - 10:00", "19:30 - 23:00"]
            emergency_level = "EVACUATION_RECOMMENDED"

        elif severity == "ORANGE":
            title = f"YUQORI XAVF: {data.region}da kuchli issiqlik va quyosh nurlari faolligi!"
            message = (
                f"Harorat {data.temperature}°C, UV {data.uv_index}. "
                f"Quyosh urishi va chang bo'roni xavfi yuqori.{water_msg}"
            )
            actions = [
                "Soat 12:00 - 16:00 oralig'ida soyada bo'ling va bosh kiyim taqing.",
                f"{data.region} turistik markazlaridagi favvoralar va maxsus salqinlashtirish burchaklaridan foydalaning.",
                "Har 30 daqiqada kamida 200ml suv iching.",
                "Bolalar va keksalarni ochiq havoda qoldirmang."
            ]
            safe_slots = ["07:00 - 11:00", "18:00 - 22:00"]
            emergency_level = "HIGH_ALERT"

        elif severity == "YELLOW":
            title = f"O'RTACHA XAVF: {data.region}da ehtiyotkorlik choralari ko'rilsin."
            message = (
                f"Harorat {data.temperature}°C, AQI {data.aqi}. "
                f"Sezgir insonlar va bolalar uchun ehtiyot shart.{water_msg}"
            )
            actions = [
                "Soat 13:00 - 15:00 da to'g'ridan-to'g'ri quyosh nurlaridan saqlaning.",
                f"{data.region}da joylashgan EcoClimate infokiosklari va suv punktlaridan foydalaning.",
                "Me'yoriy miqdorda suv ichishni davom ettiring."
            ]
            safe_slots = ["08:00 - 12:00", "17:00 - 21:00"]
            emergency_level = "MODERATE_ALERT"

        else:  # GREEN
            title = f"YASHIL REJIM: {data.region}da ob-havo sayohat uchun qulay."
            message = (
                f"Harorat {data.temperature}°C, havo musaffoligi yaxshi (AQI {data.aqi}). "
                f"Barcha turistik yo'nalishlar ochiq."
            )
            actions = [
                "Kun davomida me'yoriy miqdorda suv iching va quyosh krevidan foydalaning.",
                f"{data.region}ning barcha ochiq osmon ostidagi yodgorliklari va bog'larini bemalol ziyorat qilishingiz mumkin.",
                "Sayohatingizdan zavqlaning!"
            ]
            safe_slots = ["08:00 - 20:00"]
            emergency_level = "NORMAL"

        return {
            "mode": "SAFETY_ALERT",
            "alert_id": alert_id,
            "region": data.region,
            "severity": severity,
            "severity_color": EcoClimateCoreEngine._get_severity_color(severity),
            "emergency_level": emergency_level,
            "title_uz": title,
            "message_uz": message,
            "recommended_actions": actions,
            "safe_time_slots": safe_slots,
            "input_data": {
                "temperature": data.temperature,
                "humidity": data.humidity,
                "uv_index": data.uv_index,
                "aqi": data.aqi,
                "water_reserve_status": data.water_reserve_status,
                "tourist_count": data.tourist_count
            },
            "generated_at": "real-time"
        }

    @staticmethod
    def generate_admin_dashboard(data_list: List[ClimateData]) -> str:
        """Generate B2G/B2B Admin Dashboard report in structured Markdown."""
        if not data_list:
            return "# Xatolik\n\nMa'lumotlar ro'yxati bo'sh."

        total_tourists = sum(d.tourist_count for d in data_list)
        total_regions = len(data_list)

        # Calculate severities for all regions
        region_stats = []
        for d in data_list:
            sev = EcoClimateCoreEngine.calculate_severity(
                d.temperature, d.uv_index, d.aqi, d.water_reserve_status
            )
            region_stats.append({
                "data": d,
                "severity": sev
            })

        # Categorize regions
        red_regions = [r for r in region_stats if r["severity"] == "RED"]
        orange_regions = [r for r in region_stats if r["severity"] == "ORANGE"]
        yellow_regions = [r for r in region_stats if r["severity"] == "YELLOW"]
        green_regions = [r for r in region_stats if r["severity"] == "GREEN"]

        # Overall statistics
        avg_temp = sum(d.temperature for d in data_list) / total_regions
        avg_humidity = sum(d.humidity for d in data_list) / total_regions
        avg_aqi = sum(d.aqi for d in data_list) / total_regions
        avg_uv = sum(d.uv_index for d in data_list) / total_regions

        # Overall risk assessment
        critical_count = len(red_regions) + len(orange_regions)
        if critical_count > total_regions / 2:
            overall_status = "🔴 KRITIK HOLAT (EXTREME RISK)"
            overall_recommendation = "Favqulodda vaziyat rejimi faollashtirilishi shart!"
        elif critical_count > 0:
            overall_status = "🟠 YUQORI XAVF ZONASI (HIGH RISK)"
            overall_recommendation = "Tezkor choralarni ko'rish tavsiya etiladi."
        elif len(yellow_regions) > 0:
            overall_status = "🟡 O'RTACHA NAZORAT ZONASI (MODERATE RISK)"
            overall_recommendation = "Doimiy monitoring va ehtiyot choralarini saqlash."
        else:
            overall_status = "🟢 BARQAROR HOLAT (STABLE)"
            overall_recommendation = "Barcha ko'rsatkichlar normal. Standart monitoring davom ettirilsin."

        # Build report
        report = []
        report.append("# 🌍 EcoClimate Uzbekistan - B2G/B2B Strategic Admin Dashboard\n")
        report.append(f"**Sana/Vaqt:** Real-time Monitoring | **Jami Monitoringdagi Hududlar:** {total_regions}\n")

        # 1. EXECUTIVE SUMMARY
        report.append("## 1. 📊 EXECUTIVE SUMMARY (Vaziyatning umumiy bahosi)\n")
        report.append(f"- **Respublika bo'yicha umumiy ekologik va klimatik xavf indeksi:** {overall_status}")
        report.append(f"- **Umumiy tavsiya:** {overall_recommendation}")
        report.append(f"- **O'rtacha harorat:** {avg_temp:.1f}°C | **O'rtacha namlik:** {avg_humidity:.1f}%")
        report.append(f"- **O'rtacha AQI:** {avg_aqi:.1f} | **O'rtacha UV:** {avg_uv:.1f}")
        report.append(f"- **Jami faol turistlar oqimi:** {total_tourists:,} nafar.")
        report.append(f"- **Xavf taqsimoti:** 🔴 {len(red_regions)} | 🟠 {len(orange_regions)} | 🟡 {len(yellow_regions)} | 🟢 {len(green_regions)}\n")

        # 2. CRITICAL REGIONS
        report.append("## 2. 🚨 CRITICAL REGIONS (Xavf ostidagi hududlar)\n")
        if red_regions or orange_regions:
            if red_regions:
                report.append("### 🔴 Ekstremal Xavf (RED):\n")
                for r in red_regions:
                    d = r["data"]
                    report.append(
                        f"- **{d.region}** ({r['severity']}): Harorat {d.temperature}°C, "
                        f"UV {d.uv_index}, AQI {d.aqi}. Suv zaxirasi: *{d.water_reserve_status}*. "
                        f"Turistlar: {d.tourist_count:,} nafar."
                    )
                report.append("")

            if orange_regions:
                report.append("### 🟠 Yuqori Xavf (ORANGE):\n")
                for r in orange_regions:
                    d = r["data"]
                    report.append(
                        f"- **{d.region}** ({r['severity']}): Harorat {d.temperature}°C, "
                        f"UV {d.uv_index}, AQI {d.aqi}. Suv zaxirasi: *{d.water_reserve_status}*. "
                        f"Turistlar: {d.tourist_count:,} nafar."
                    )
                report.append("")
        else:
            report.append("- Hozirgi vaqtda kritik darajadagi hududlar mavjud emas, barcha hududlar barqaror zonada.\n")

        # 3. CROWD & RISK MANAGEMENT
        report.append("## 3. 👥 TURISTLAR XAVFSIZLIGI VA OQIMI (Crowd & Risk Management)\n")
        red_tourists = sum(r["data"].tourist_count for r in red_regions)
        orange_tourists = sum(r["data"].tourist_count for r in orange_regions)
        total_at_risk = red_tourists + orange_tourists

        report.append(f"- **Xavf zonasidagi turistlar:** ~{total_at_risk:,} nafar turist qizg'ish/qizil zonalarda.")
        if total_at_risk > 0:
            report.append(f"  - 🔴 Zonada: {red_tourists:,} nafar")
            report.append(f"  - 🟠 Zonada: {orange_tourists:,} nafar")
        report.append(
            "- **Yo'naltirish holati:** FVV va Turizm qo'mitasi hamkorligida avtomatlashgan SMS "
            "ogohlantirishlar yuborilib, ochiq maydonlardagi sayyohlar yopiq muzeylar, madaniy markazlar "
            "va konditsionerli dam olish zonalariga yo'naltirilmoqda."
        )
        report.append(
            "- **Infratuzilma tayyorgarligi:** Asosiy turistik shaharlarda (Samarqand, Buxoro, Xiva, Toshkent) "
            "120+ ta mobil salqinlashtirish nuqtalari va bepul ichimlik suvi tarqatish punktlari faollashtirildi.\n"
        )

        # 4. WATER RESERVE ANALYSIS
        report.append("## 4. 💧 SUV ZAXIRASI TAHLILI\n")
        critical_water = [r for r in region_stats if r["data"].water_reserve_status in ["Low", "Critical"]]
        if critical_water:
            report.append("**Ogohlantirish:** Quyidagi hududlarda suv zaxirasi past/kritik darajada:\n")
            for r in critical_water:
                d = r["data"]
                report.append(f"- **{d.region}**: {d.water_reserve_status} (Xavf darajasi: {r['severity']})")
        else:
            report.append("- Barcha hududlarda suv zaxirasi normal yoki optimal darajada.\n")

        # 5. STRATEGIC RECOMMENDATIONS
        report.append("\n## 5. 🛡 STRATEGIK TAVSIYALAR (B2G Actionable Steps)\n")

        if red_regions:
            report.append(
                "1. **🚨 Favqulodda Vaziyatlar Vazirligi (FVV):** "
                "Ekstremal xavfli hududlarda (RED) favqulodda vaziyat rejimi e'lon qilish, "
                "tibbiy tez yordam postlarini ko'paytirish va suv tarqatish punktlarini ikki baravar oshirish."
            )
        else:
            report.append(
                "1. **Favqulodda Vaziyatlar Vazirligi (FVV):** "
                "Yuqori xavfli hududlardagi ochiq turistik obyektlarda tibbiy tez yordam postlarini "
                "kuchaytirish va suv tarqatish punktlarini ko'paytirish."
            )

        report.append(
            "2. **Ekologiya, Atrof-muhitni muhofaza qilish va iqlim o'zgarishi vazirligi:** "
            "PM2.5 miqdori yuqori bo'lgan hududlarda sanoat korxonalari va transport vositalari "
            "chiqindilarini vaqtincha cheklash choralarini ko'rish."
        )

        report.append(
            "3. **Turizm qo'mitasi va gidlar assotsiatsiyasi:** "
            "Ekskursiya vaqtlarini ertalabki (07:00-11:00) va kechki (18:00-22:00) soatlarga o'tkazishni "
            "majburiy tavsiya sifatida kiritish hamda EcoClimate mobil ilovasi orqali push-bildirishnomalarni faollashtirish."
        )

        if critical_water:
            report.append(
                "4. **Suv xo'jaligi vazirligi:** "
                "Suv zaxirasi kritik darajada bo'lgan hududlarga qo'shimcha suv yetkazib berish, "
                "vaqtincha cheklash choralari va alternativ manbalarni faollashtirish."
            )

        # 6. REGIONAL SUMMARY TABLE
        report.append("\n## 6. 📋 HUDUDLAR BO'YICHA JADVAL\n")
        report.append("| Hudud | Harorat | Namlik | UV | AQI | Suv zaxirasi | Turistlar | Xavf |")
        report.append("|-------|---------|--------|-----|-----|--------------|-----------|------|")
        for r in region_stats:
            d = r["data"]
            sev_emoji = {"RED": "🔴", "ORANGE": "🟠", "YELLOW": "🟡", "GREEN": "🟢"}.get(r["severity"], "⚪")
            report.append(
                f"| {d.region} | {d.temperature:.1f}°C | {d.humidity:.1f}% | {d.uv_index:.1f} | "
                f"{d.aqi:.1f} | {d.water_reserve_status} | {d.tourist_count:,} | {sev_emoji} {r['severity']} |"
            )

        return "\n".join(report)

    @classmethod
    def process(cls, data_dict_or_list: Any) -> Any:
        """
        Main entry point for processing climate data.

        Args:
            data_dict_or_list: Single dict (ALERT) or list of dicts (ADMIN_DASHBOARD)

        Returns:
            Dict for ALERT mode, str (Markdown) for ADMIN_DASHBOARD mode
        """
        if isinstance(data_dict_or_list, list):
            if not data_dict_or_list:
                return "# Xatolik\n\nBo'sh ma'lumotlar ro'yxati."
            parsed = [
                ClimateData(**item) if isinstance(item, dict) else item
                for item in data_dict_or_list
            ]
            return cls.generate_admin_dashboard(parsed)

        elif isinstance(data_dict_or_list, dict):
            data = ClimateData(**data_dict_or_list)
            request_type = data.request_type.upper()

            if request_type == "ALERT":
                return cls.generate_alert(data)
            elif request_type == "ADMIN_DASHBOARD":
                return cls.generate_admin_dashboard([data])
            else:
                return {
                    "error": "Invalid request_type",
                    "message": "Use 'ALERT' or 'ADMIN_DASHBOARD'.",
                    "received": request_type
                }
        else:
            raise ValueError(
                f"Unsupported input format. Expected dict or list, got {type(data_dict_or_list).__name__}"
            )

    @classmethod
    def predict(cls, historical_data: List[Dict[str, Any]], region: str, horizon: str = "24h") -> Dict[str, Any]:
        """
        AI-powered climate prediction for a region.

        Args:
            historical_data: List of historical climate readings with timestamps
            region: Region name
            horizon: Prediction horizon - "24h", "3d", or "7d"

        Returns:
            Dictionary containing prediction results
        """
        result = EcoClimatePredictor.predict(historical_data, region, horizon)
        return result.model_dump()


if __name__ == "__main__":
    # Test samples
    print("=" * 60)
    print("TEST 1: RED Alert")
    print("=" * 60)
    sample_alert = {
        "request_type": "ALERT",
        "region": "Toshkent",
        "temperature": 43.5,
        "humidity": 20.0,
        "uv_index": 11.5,
        "aqi": 160.0,
        "water_reserve_status": "Critical",
        "tourist_count": 15000
    }
    print(json.dumps(EcoClimateCoreEngine.process(sample_alert), indent=2, ensure_ascii=False))

    print("\n" + "=" * 60)
    print("TEST 2: GREEN Alert")
    print("=" * 60)
    sample_alert2 = {
        "request_type": "ALERT",
        "region": "Farg'ona",
        "temperature": 32.0,
        "humidity": 55.0,
        "uv_index": 4.0,
        "aqi": 35.0,
        "water_reserve_status": "Optimal",
        "tourist_count": 5000
    }
    print(json.dumps(EcoClimateCoreEngine.process(sample_alert2), indent=2, ensure_ascii=False))

    print("\n" + "=" * 60)
    print("TEST 3: Admin Dashboard")
    print("=" * 60)
    sample_dashboard = [
        {
            "request_type": "ADMIN_DASHBOARD",
            "region": "Toshkent",
            "temperature": 44.0,
            "humidity": 18.0,
            "uv_index": 11.2,
            "aqi": 155.0,
            "water_reserve_status": "Low",
            "tourist_count": 25000
        },
        {
            "request_type": "ADMIN_DASHBOARD",
            "region": "Buxoro",
            "temperature": 42.5,
            "humidity": 20.0,
            "uv_index": 10.5,
            "aqi": 120.0,
            "water_reserve_status": "Low",
            "tourist_count": 18000
        },
        {
            "request_type": "ADMIN_DASHBOARD",
            "region": "Samarqand",
            "temperature": 39.0,
            "humidity": 28.0,
            "uv_index": 8.0,
            "aqi": 85.0,
            "water_reserve_status": "Normal",
            "tourist_count": 32000
        }
    ]
    print(EcoClimateCoreEngine.process(sample_dashboard))

    # Test 4: AI Prediction
    print("\n" + "=" * 60)
    print("TEST 4: AI Prediction")
    print("=" * 60)
    sample_history = EcoClimatePredictor.generate_sample_data("Toshkent", hours=48)
    prediction = EcoClimateCoreEngine.predict(sample_history, "Toshkent", "24h")
    print(f"Region: {prediction['region']}")
    print(f"Current: {prediction['current_severity']} -> Predicted: {prediction['predicted_severity']}")
    print(f"Trend: {prediction['severity_trend']}")
    print(f"Confidence: {prediction['confidence_score']}")
    print(f"Recommendations: {len(prediction['recommendations'])}")
