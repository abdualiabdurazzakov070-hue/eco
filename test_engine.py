from engine import EcoClimateCoreEngine, ClimateData

def test_severity_calculation():
    # GREEN
    assert EcoClimateCoreEngine.calculate_severity(30, 3, 30) == "GREEN"
    # YELLOW
    assert EcoClimateCoreEngine.calculate_severity(36, 6, 60) == "YELLOW"
    # ORANGE
    assert EcoClimateCoreEngine.calculate_severity(41, 9, 110) == "ORANGE"
    # RED
    assert EcoClimateCoreEngine.calculate_severity(44, 12, 160) == "RED"
    print("test_severity_calculation passed!")

def test_severity_calculation_gaps():
    # Test boundary and intermediate gap values that previously fell back to GREEN
    # UV index 10.5 should be ORANGE
    assert EcoClimateCoreEngine.calculate_severity(30, 10.5, 30) == "ORANGE"
    # UV index 7.5 should be YELLOW
    assert EcoClimateCoreEngine.calculate_severity(30, 7.5, 30) == "YELLOW"
    # AQI 100.5 should be ORANGE
    assert EcoClimateCoreEngine.calculate_severity(30, 3, 100.5) == "ORANGE"
    # AQI 50.5 should be YELLOW
    assert EcoClimateCoreEngine.calculate_severity(30, 3, 50.5) == "YELLOW"
    print("test_severity_calculation_gaps passed!")

def test_alert_generation():
    data = {
        "request_type": "ALERT",
        "region": "Buxoro",
        "temperature": 43.0,
        "humidity": 15.0,
        "uv_index": 12.0,
        "aqi": 165.0,
        "water_reserve_status": "Critical",
        "tourist_count": 8000
    }
    result = EcoClimateCoreEngine.process(data)
    assert result["mode"] == "SAFETY_ALERT"
    assert result["severity"] == "RED"
    assert "alert_id" in result
    assert result["region"] == "Buxoro"
    assert isinstance(result["recommended_actions"], list)
    assert isinstance(result["safe_time_slots"], list)
    print("test_alert_generation passed!")

def test_admin_dashboard_generation():
    data_list = [
        {
            "request_type": "ADMIN_DASHBOARD",
            "region": "Toshkent",
            "temperature": 43.0,
            "humidity": 20.0,
            "uv_index": 11.0,
            "aqi": 160.0,
            "water_reserve_status": "Low",
            "tourist_count": 20000
        }
    ]
    report = EcoClimateCoreEngine.process(data_list)
    assert "# 🌍 EcoClimate Uzbekistan - B2G/B2B Strategic Admin Dashboard" in report
    assert "EXECUTIVE SUMMARY" in report
    assert "CRITICAL REGIONS" in report
    assert "TURISTLAR XAVFSIZLIGI VA OQIMI" in report
    assert "STRATEGIK TAVSIYALAR" in report
    print("test_admin_dashboard_generation passed!")

if __name__ == "__main__":
    test_severity_calculation()
    test_severity_calculation_gaps()
    test_alert_generation()
    test_admin_dashboard_generation()
    print("All tests passed successfully!")
