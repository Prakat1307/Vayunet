import logging
from typing import Dict, Any
from agents.advisory_agent import generate_advisory

logger = logging.getLogger(__name__)

def generate_multi_channel_broadcast(
    ward: str,
    current_aqi: float,
    aqi_category: str,
    forecast_peak_aqi: float,
    dominant_pollutant: str,
    context_flags: list,
    language: str = "ta"
) -> Dict[str, Any]:
    raw_advisory = generate_advisory(
        ward=ward,
        current_aqi=current_aqi,
        aqi_category=aqi_category,
        forecast_peak_aqi=forecast_peak_aqi,
        dominant_pollutant=dominant_pollutant,
        context_flags=context_flags,
        language=language
    )
    
    en_text = raw_advisory.get("en", f"AQI in {ward} is {int(current_aqi)} ({aqi_category}). Take precautions.")
    reg_text = raw_advisory.get("regional", en_text)
    
    push_title = f"🚨 {ward} Air Quality Alert ({int(current_aqi)} AQI)" if current_aqi > 200 else f"⚠️ {ward} Health Advisory"
    mobile_push = {
        "channel": "MOBILE_PUSH_NOTIFICATION",
        "title": push_title,
        "body": reg_text if language != "en" else en_text,
        "action_label": "View Ward Heatmap & Guidance",
        "priority": "HIGH" if current_aqi > 200 else "NORMAL",
        "timestamp": "LIVE"
    }
    
    vms_display = {
        "channel": "ROADSIDE_LED_VMS_BOARD",
        "line1": f"AQI {int(current_aqi)} [{aqi_category.upper()}] - {ward.upper()}",
        "line2": "USE N95 MASK / SCHOOL OUTDOOR RESTRICTED" if current_aqi > 200 else "MONITOR SENSITIVE GROUPS",
        "bg_color": "#7E0023" if current_aqi > 300 else ("#FF7043" if current_aqi > 200 else "#F5C518"),
        "text_color": "#FFFFFF"
    }
    
    ivr_voice_script = {
        "channel": "IVR_REGIONAL_VOICE_ALERT",
        "language_code": language,
        "call_greeting": f"Namaskar. VayuNet Ward Air Quality Alert for {ward}.",
        "voice_transcript": f"{reg_text} Forecast peak is {int(forecast_peak_aqi)} AQI. Press 1 for health tips. Press 2 to repeat.",
        "estimated_duration_sec": 18
    }
    
    return {
        "ward": ward,
        "current_aqi": current_aqi,
        "language": language,
        "channels": {
            "mobile_push": mobile_push,
            "vms_display": vms_display,
            "ivr_voice_script": ivr_voice_script
        }
    }
