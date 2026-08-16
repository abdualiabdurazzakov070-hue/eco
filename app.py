import streamlit as st
import json
import pandas as pd
from datetime import datetime
from engine import EcoClimateCoreEngine, ClimateData
from predictor import EcoClimatePredictor

# Page config
st.set_page_config(
    page_title="EcoClimate Uzbekistan - AI Core Engine",
    page_icon="🌍",
    layout="wide"
)

# Custom CSS for better styling
st.markdown("""
    <style>
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    .stTabs [data-baseweb="tab"] {
        padding: 10px 20px;
        border-radius: 8px 8px 0 0;
    }
    .severity-red {
        background-color: #dc2626;
        color: white;
        padding: 10px;
        border-radius: 8px;
        font-weight: bold;
    }
    .severity-orange {
        background-color: #ea580c;
        color: white;
        padding: 10px;
        border-radius: 8px;
        font-weight: bold;
    }
    .severity-yellow {
        background-color: #ca8a04;
        color: white;
        padding: 10px;
        border-radius: 8px;
        font-weight: bold;
    }
    .severity-green {
        background-color: #16a34a;
        color: white;
        padding: 10px;
        border-radius: 8px;
        font-weight: bold;
    }
    </style>
""", unsafe_allow_html=True)

# Header
st.title("🌍 EcoClimate Uzbekistan - Central AI Engine")
st.markdown("Real-time climate & ecological analysis platform for B2C (Tourist Safety & Alerts) and B2G/B2B (Government Analytics & Decision Making).")
st.markdown("---")

# Tabs
tab1, tab2, tab3, tab4 = st.tabs([
    "🚨 Safety & Alerts (B2C)",
    "📊 Admin Dashboard (B2G/B2B)",
    "🔮 AI Prediction",
    "ℹ️ Ma'lumot va Qoidalar"
])

# ─── TAB 1: B2C Safety & Alerts ───
with tab1:
    st.header("Turistlar va Aholi uchun Xavfsizlik va Ogohlantirishlar (Alert Mode)")
    st.markdown("Kiruvchi real-time klimatik va ekologik ko'rsatkichlarni kiriting:")

    col1, col2 = st.columns(2)
    with col1:
        region = st.selectbox(
            "Hudud (Region)",
            ["Toshkent", "Samarqand", "Buxoro", "Xiva", "Farg'ona", "Namangan",
             "Navoiy", "Qashqadaryo", "Surxondaryo", "Jizzax", "Sirdaryo", "Qoraqalpog'iston"]
        )
        temperature = st.slider("Harorat (°C)", 10.0, 50.0, 38.0, 0.5)
        humidity = st.slider("Namlik (%)", 5.0, 100.0, 25.0, 1.0)
    with col2:
        uv_index = st.slider("UV Index", 0.0, 15.0, 7.5, 0.5)
        aqi = st.slider("AQI / PM2.5", 10.0, 300.0, 75.0, 5.0)
        water_reserve = st.selectbox("Suv zaxirasi statusi", ["Optimal", "Normal", "Low", "Critical"])
        tourist_count = st.number_input("Hududdagi turistlar soni", 0, 100000, 12000, 500)

    # Real-time preview
    preview_severity = EcoClimateCoreEngine.calculate_severity(temperature, uv_index, aqi)
    st.markdown(f"**Joriy baholash:** `{preview_severity}`")

    if st.button("🚨 Ogohlantirish yaratish (Generate Alert)", type="primary", use_container_width=True):
        input_data = {
            "request_type": "ALERT",
            "region": region,
            "temperature": temperature,
            "humidity": humidity,
            "uv_index": uv_index,
            "aqi": aqi,
            "water_reserve_status": water_reserve,
            "tourist_count": tourist_count
        }

        with st.spinner("AI dvigateli hisoblamoqda..."):
            result = EcoClimateCoreEngine.process(input_data)

        # Display severity badge
        sev = result.get("severity", "UNKNOWN")
        if sev == "RED":
            st.error(f"🔴 SEVERITY: {sev} (Ekstremal xavf)")
        elif sev == "ORANGE":
            st.warning(f"🟠 SEVERITY: {sev} (Yuqori xavf)")
        elif sev == "YELLOW":
            st.warning(f"🟡 SEVERITY: {sev} (O'rtacha xavf)")
        else:
            st.success(f"🟢 SEVERITY: {sev} (Xavfsiz / Yashil)")

        # Display alert details in expandable sections
        col_info, col_actions = st.columns(2)
        with col_info:
            st.subheader("📍 Asosiy Ma'lumotlar")
            info_data = {
                "Alert ID": result.get("alert_id", "N/A"),
                "Hudud": result.get("region", "N/A"),
                "Xavf darajasi": result.get("severity", "N/A"),
                "Sarlavha": result.get("title_uz", "N/A"),
            }
            st.json(info_data)

        with col_actions:
            st.subheader("🛡 Tavsiya etilgan harakatlar")
            for i, action in enumerate(result.get("recommended_actions", []), 1):
                st.markdown(f"{i}. {action}")

            st.subheader("⏰ Xavfsiz vaqt oralig'lari")
            for slot in result.get("safe_time_slots", []):
                st.markdown(f"- `{slot}`")

        # Full JSON output
        st.subheader("📋 JSON Output (Qat'iy format):")
        st.code(json.dumps(result, indent=2, ensure_ascii=False), language="json")

        # Download button
        json_str = json.dumps(result, indent=2, ensure_ascii=False)
        st.download_button(
            label="📥 JSON ni yuklab olish",
            data=json_str,
            file_name=f"alert_{result.get('alert_id', 'unknown')}.json",
            mime="application/json"
        )

# ─── TAB 2: B2G/B2B Admin Dashboard ───
with tab2:
    st.header("Ekologiya va Turizm Vazirliklari uchun Analitik Hisobot (Admin Dashboard)")
    st.markdown("Respublika bo'ylab bir nechta hududlarning real-time holatini tahlil qilish va B2G strategik tavsiyalar olish.")

    # Default preset regions
    preset_data = [
        {"request_type": "ADMIN_DASHBOARD", "region": "Toshkent", "temperature": 44.0, "humidity": 18.0, "uv_index": 11.2, "aqi": 155.0, "water_reserve_status": "Low", "tourist_count": 25000},
        {"request_type": "ADMIN_DASHBOARD", "region": "Buxoro", "temperature": 42.5, "humidity": 20.0, "uv_index": 10.5, "aqi": 120.0, "water_reserve_status": "Low", "tourist_count": 18000},
        {"request_type": "ADMIN_DASHBOARD", "region": "Samarqand", "temperature": 39.0, "humidity": 28.0, "uv_index": 8.0, "aqi": 85.0, "water_reserve_status": "Normal", "tourist_count": 32000},
        {"request_type": "ADMIN_DASHBOARD", "region": "Xiva", "temperature": 41.0, "humidity": 22.0, "uv_index": 9.5, "aqi": 95.0, "water_reserve_status": "Normal", "tourist_count": 12000},
        {"request_type": "ADMIN_DASHBOARD", "region": "Farg'ona", "temperature": 34.0, "humidity": 45.0, "uv_index": 4.5, "aqi": 40.0, "water_reserve_status": "Optimal", "tourist_count": 9000},
    ]

    st.subheader("Monitoringdagi hududlar ma'lumotlari (Preset / Simulation)")

    # JSON editor with validation
    edited_data_str = st.text_area(
        "JSON ma'lumotlar ro'yxati:",
        value=json.dumps(preset_data, indent=2, ensure_ascii=False),
        height=250
    )

    col_btn1, col_btn2, _ = st.columns([1, 1, 2])
    with col_btn1:
        generate_btn = st.button("📊 Strategik Hisobotni Shakllantirish", type="primary", use_container_width=True)
    with col_btn2:
        reset_btn = st.button("🔄 Standart ma'lumotlarni tiklash", use_container_width=True)

    if reset_btn:
        st.rerun()

    if generate_btn:
        try:
            parsed_list = json.loads(edited_data_str)
            if not isinstance(parsed_list, list):
                st.error("❌ Ma'lumotlar ro'yxat (list) formatida bo'lishi kerak!")
            elif len(parsed_list) == 0:
                st.error("❌ Kamida bitta hudud ma'lumotini kiriting!")
            else:
                with st.spinner("AI dvigateli strategik hisobotni tuzmoqda..."):
                    report = EcoClimateCoreEngine.process(parsed_list)

                st.markdown("---")
                st.success("✅ Strategik hisobot muvaffaqiyatli yaratildi!")

                # Display report in a nice container
                with st.container():
                    st.markdown(report)

                # Download report as markdown
                st.download_button(
                    label="📥 Hisobotni Markdown sifatida yuklab olish",
                    data=report,
                    file_name="ecoclimate_admin_report.md",
                    mime="text/markdown"
                )
        except json.JSONDecodeError as e:
            st.error(f"❌ JSON formatida xatolik: {e}")
        except Exception as e:
            st.error(f"❌ Xatolik yuz berdi: {e}")
            st.exception(e)

# ─── TAB 3: Info & Rules ───
with tab3:
    st.header("Platforma Qoidalari va Mezonlari")

    col_rules, col_about = st.columns(2)

    with col_rules:
        st.subheader("🚨 Gipoteza va Chegaralar (Thresholds)")
        st.markdown("""
        | Daraja | Harorat | UV Index | AQI | Tavsif |
        |--------|---------|----------|-----|--------|
        | 🟢 **GREEN (Low)** | < 35°C | < 6 | < 50 | Xavfsiz, sayohat uchun qulay |
        | 🟡 **YELLOW (Medium)** | 35-39°C | 6-7 | 50-100 | O'rtacha xavf, ehtiyotkorlik |
        | 🟠 **ORANGE (High)** | 40-42°C | 8-10 | 100-150 | Yuqori xavf, cheklashlar |
        | 🔴 **RED (Extreme)** | > 42°C | ≥ 11 | > 150 | Ekstremal xavf, ta'qiqlar |
        """)

        st.subheader("💧 Suv Zaxirasi Statuslari")
        st.markdown("""
        - **Optimal** - To'liq ta'minlangan
        - **Normal** - O'rtacha daraja
        - **Low** - Past daraja (ogohlantirish)
        - **Critical** - Kritik daraja (favqulodda vaziyat)
        """)

    with col_about:
        st.subheader("👥 B2G/B2B Qismi")
        st.markdown("""
        - **Executive Summary:** Umumiy xavf indeksi va statistikalar.
        - **Critical Regions:** Yuqori Heat Risk va past Eco Score'ga ega hududlar.
        - **Crowd & Risk Management:** Turistlar soni va xavfsiz zonalarga yo'naltirish.
        - **Strategic Recommendations:** FVV, Ekologiya va Turizm vazirliklari uchun tezkor choralar.
        """)

        st.subheader("🛠 Tizim Texnologiyalari")
        st.markdown("""
        - **Backend:** Python + FastAPI + Pydantic
        - **Frontend:** Streamlit / HTML + Tailwind CSS
        - **AI Engine:** Rule-based severity + Statistical prediction (Linear regression, Moving averages, Monte Carlo)
        - **Data Format:** JSON / Markdown
        """)

    st.markdown("---")
    st.info("📧 Aloqa: EcoClimate Uzbekistan Platform &copy; 2026 • Central AI Engine (B2C & B2G)")


# ─── TAB 4: AI Prediction ───
with tab4:
    st.header("🔮 AI Bashorat (Prediction Engine)")
    st.markdown("""
    **Sun'iy intellekt asosida ob-havo sharoitlarini bashorat qilish.**
    
    Algoritmlar:
    - 📈 **Chiziqli regressiya** - qisqa muddatli trendlar (24 soat)
    - 📊 **Vaznli ko'chma o'rtacha** - o'rtacha muddatli bashorat (3-7 kun)
    - 🎲 **Monte Carlo simulyatsiyasi** - ishonch oralig'lari
    """)

    col_pred1, col_pred2 = st.columns(2)

    with col_pred1:
        pred_region = st.selectbox(
            "Hududni tanlang",
            ["Toshkent", "Samarqand", "Buxoro", "Xiva", "Farg'ona", "Namangan",
             "Navoiy", "Qashqadaryo", "Surxondaryo", "Jizzax", "Sirdaryo", "Qoraqalpog'iston"],
            key="pred_region"
        )
        pred_horizon = st.selectbox(
            "Bashorat davomiyligi",
            ["24h - 1 kun", "3d - 3 kun", "7d - 7 kun"],
            key="pred_horizon"
        )
        horizon_map = {"24h - 1 kun": "24h", "3d - 3 kun": "3d", "7d - 7 kun": "7d"}
        selected_horizon = horizon_map[pred_horizon]

        st.markdown("**Demo ma'lumotlar:**")
        use_demo = st.checkbox("Sun'iy tarixiy ma'lumotlardan foydalanish (48 soat)", value=True)

        if not use_demo:
            st.markdown("**Yoki o'z ma'lumotlaringizni kiriting (JSON):**")
            custom_data = st.text_area(
                "Har soatlik ma'lumotlar (JSON array):",
                value='[\n  {"timestamp": "2024-01-01T00:00:00", "temperature": 35, "humidity": 30, "uv_index": 0, "aqi": 80}\n]',
                height=150
            )

    with col_pred2:
        st.markdown("**Bashorat sozlamalari:**")
        base_temp = st.slider("Bazaviy harorat (°C)", 20.0, 50.0, 38.0, 0.5, key="pred_temp")
        base_humidity = st.slider("Bazaviy namlik (%)", 5.0, 100.0, 25.0, 1.0, key="pred_hum")
        base_uv = st.slider("Bazaviy UV", 0.0, 15.0, 7.5, 0.5, key="pred_uv")
        base_aqi = st.slider("Bazaviy AQI", 10.0, 300.0, 75.0, 5.0, key="pred_aqi")

    if st.button("🔮 Bashoratni Generatsiya Qilish", type="primary", use_container_width=True):
        with st.spinner("AI dvigateli bashorat hisoblamoqda..."):
            try:
                if use_demo:
                    # Generate synthetic historical data
                    historical_data = EcoClimatePredictor.generate_sample_data(
                        region=pred_region,
                        hours=48,
                        base_temp=base_temp,
                        base_humidity=base_humidity,
                        base_uv=base_uv,
                        base_aqi=base_aqi
                    )
                else:
                    historical_data = json.loads(custom_data)

                # Run prediction
                result = EcoClimateCoreEngine.predict(
                    historical_data,
                    pred_region,
                    selected_horizon
                )

                # Display results
                st.success("✅ Bashorat muvaffaqiyatli generatsiya qilindi!")

                # Summary metrics
                col_m1, col_m2, col_m3, col_m4 = st.columns(4)
                with col_m1:
                    st.metric("Joriy xavf", result["current_severity"])
                with col_m2:
                    st.metric("Bashorat xavfi", result["predicted_severity"])
                with col_m3:
                    st.metric("Trend", result["severity_trend"])
                with col_m4:
                    st.metric("Ishonch", f"{result['confidence_score']:.0%}")

                # Recommendations
                st.subheader("🤖 AI Tavsiyalar")
                for rec in result["recommendations"]:
                    st.markdown(f"- {rec}")

                # Risk forecast
                st.subheader("📊 Risk Bashorati")
                rf = result["risk_forecast"]
                st.json(rf)

                # Predictions table
                st.subheader("📋 Soatlik/sohalik bashoratlar")
                df = pd.DataFrame(result["predictions"])
                # Format timestamp
                df["timestamp"] = df["timestamp"].apply(lambda x: x[:16] if isinstance(x, str) else x)
                st.dataframe(df, use_container_width=True)

                # Predictions chart
                st.subheader("📈 Bashorat grafigi")
                chart_data = pd.DataFrame(result["predictions"])
                chart_data["timestamp"] = pd.to_datetime(chart_data["timestamp"])
                chart_data = chart_data.set_index("timestamp")

                st.line_chart(chart_data[["temperature", "humidity", "uv_index", "aqi"]])

                # Severity timeline
                st.subheader("🚦 Xavf darajasi vaqtlari")
                severity_df = pd.DataFrame(result["predictions"])[["timestamp", "severity", "confidence"]]
                severity_df["timestamp"] = severity_df["timestamp"].apply(lambda x: x[:16] if isinstance(x, str) else x)
                st.dataframe(severity_df, use_container_width=True)

                # Download
                json_str = json.dumps(result, indent=2, ensure_ascii=False)
                st.download_button(
                    label="📥 Bashorat JSON ni yuklab olish",
                    data=json_str,
                    file_name=f"prediction_{pred_region}_{selected_horizon}.json",
                    mime="application/json"
                )

            except Exception as e:
                st.error(f"❌ Xatolik: {e}")
                st.exception(e)
