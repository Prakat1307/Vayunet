import json
import logging
import os
from typing import Optional
import requests
logger = logging.getLogger(__name__)
LLM_BASE_URL = 'https://api.groq.com/openai/v1'
LLM_PRIMARY_MODEL = 'llama-3.3-70b-versatile'
LLM_FALLBACK_MODEL = 'llama3-8b-8192'
TIMEOUT = 20
CPCB_HEALTH_IMPLICATIONS = {'Good': 'Minimal impact on health. Air quality is considered satisfactory.', 'Satisfactory': 'Minor breathing discomfort to sensitive people (those with lung or heart disease, children, elderly).', 'Moderate': 'Breathing discomfort to people with lung and heart disease, children and older adults.', 'Poor': 'Breathing discomfort on prolonged exposure. General public may experience discomfort.', 'Very Poor': 'Respiratory illness on prolonged exposure. Effects may be more serious for sensitive groups.', 'Severe': 'Health warnings of emergency conditions. The entire population is likely to be affected.'}
SYSTEM_PROMPT = 'You are a public health advisory generator for an Indian city air quality platform.\nYou will be given structured JSON data only: current AQI, AQI category, forecast peak AQI, dominant pollutant,\nward context flags (school_nearby, hospital_nearby, outdoor_workers), and official CPCB health implications.\n\nRules:\n1. Only use facts present in the provided JSON. Never invent AQI numbers, locations, or health claims \n   not supported by the CPCB health implication text provided.\n2. Write two versions of the same advisory: one in English (key "en"), one in the specified regional language (key "regional").\n3. Keep each advisory to 2-3 plain-language sentences:\n   (a) what the air quality means right now,\n   (b) one specific, concrete action for the specified population context if flagged (e.g., "Schools should limit outdoor activities" or "Outdoor workers should wear N95 masks"),\n   (c) the outlook if forecast_peak_aqi is meaningfully higher (>20 points) than current_aqi.\n4. Do not use clinical/technical jargon. Write for a general resident, not a doctor.\n5. Keep advisory sentences under 30 words each.\n6. Output ONLY valid JSON matching this exact schema — no commentary outside the JSON:\n   {"en": "string", "regional": "string", "language": "ta|kn|hi"}'

def _call_llm(prompt: str, use_fallback: bool=False) -> Optional[str]:
    api_key = os.environ.get('GROQ_API_KEY', '') or os.environ.get('GEMINI_API_KEY', '')
    if not api_key:
        logger.warning('GROQ_API_KEY not set — returning template advisory')
        return None
    import openai
    try:
        client = openai.OpenAI(api_key=api_key, base_url=LLM_BASE_URL if 'GROQ_API_KEY' in os.environ else None)
        model_name = LLM_FALLBACK_MODEL if use_fallback else LLM_PRIMARY_MODEL
        response = client.chat.completions.create(model=model_name, messages=[{'role': 'user', 'content': prompt}], temperature=0.3, max_tokens=512, response_format={'type': 'json_object'})
        return response.choices[0].message.content
    except Exception as e:
        error_msg = str(e)
        if '404' in error_msg and (not use_fallback):
            logger.warning('%s unavailable (404), falling back to %s', LLM_PRIMARY_MODEL, LLM_FALLBACK_MODEL)
            return _call_llm(prompt, use_fallback=True)
        logger.error('LLM call failed for %s: %s', LLM_PRIMARY_MODEL if not use_fallback else LLM_FALLBACK_MODEL, e)
        return None

def _parse_advisory_json(text: str, language: str) -> Optional[dict]:
    if not text:
        return None
    try:
        text = text.strip()
        if text.startswith('```'):
            text = text.split('```')[1]
            if text.startswith('json'):
                text = text[4:]
        obj = json.loads(text.strip())
        if 'en' in obj and 'regional' in obj:
            return {'en': obj['en'], 'regional': obj['regional'], 'language': language}
    except Exception as e:
        logger.debug('Advisory JSON parse failed: %s', e)
    return None

def _template_advisory(payload: dict, language: str) -> dict:
    category = payload.get('aqi_category', 'Moderate')
    aqi = payload.get('current_aqi', 150)
    flags = payload.get('context_flags', [])
    forecast_peak = payload.get('forecast_peak_aqi', aqi)
    implication = CPCB_HEALTH_IMPLICATIONS.get(category, 'Monitor air quality conditions.')
    en_parts = [f'Current AQI is {int(aqi)} ({category}). {implication}']
    if 'school_nearby' in flags:
        en_parts.append('Schools should limit outdoor activities today.')
    elif 'hospital_nearby' in flags:
        en_parts.append('Patients and visitors at nearby hospitals should stay indoors.')
    elif 'outdoor_workers' in flags:
        en_parts.append('Outdoor workers should wear N95 masks and take frequent breaks indoors.')
    if forecast_peak > aqi + 20:
        en_parts.append(f'Air quality is expected to worsen — peak AQI may reach {int(forecast_peak)}. Take precautions early.')
    en_text = ' '.join(en_parts)
    regional_templates = {'ta': {'Good': 'தற்போது காற்றின் தரம் நல்லது (AQI: {aqi}). வெளியில் நடமாடலாம்.', 'Satisfactory': 'காற்றின் தரம் திருப்திகரமாக உள்ளது (AQI: {aqi}). உணர்திறன் உடையவர்கள் கவனமாக இருக்கவும்.', 'Moderate': 'காற்று மாசு நடுத்தர அளவில் உள்ளது (AQI: {aqi}). நீண்ட நேர வெளிப்புற செயல்பாடுகளை குறைக்கவும்.', 'Poor': 'காற்றின் தரம் மோசமாக உள்ளது (AQI: {aqi}). வெளியில் செல்வதை தவிர்க்கவும், மாஸ்க் அணியவும்.', 'Very Poor': 'மிகவும் மோசமான காற்று தரம் (AQI: {aqi}). அனைவரும் வீட்டிற்குள் இருக்கவும்.', 'Severe': 'ஆபத்தான காற்று மாசு (AQI: {aqi}). வெளியில் செல்வது மிகவும் ஆபத்தானது. உடனடியாக இல்லத்தில் தங்கவும்.'}, 'kn': {'Good': 'ಪ್ರಸ್ತುತ ಗಾಳಿಯ ಗುಣಮಟ್ಟ ಉತ್ತಮವಾಗಿದೆ (AQI: {aqi}). ಹೊರಗಡೆ ಚಟುವಟಿಕೆ ಸುರಕ್ಷಿತ.', 'Satisfactory': 'ಗಾಳಿಯ ಗುಣಮಟ್ಟ ತೃಪ್ತಿಕರವಾಗಿದೆ (AQI: {aqi}). ಸಂವೇದನಾಶೀಲ ವ್ಯಕ್ತಿಗಳು ಎಚ್ಚರಿಕೆಯಿಂದ ಇರಬೇಕು.', 'Moderate': 'ಗಾಳಿ ಮಾಲಿನ್ಯ ಮಧ್ಯಮ ಮಟ್ಟದಲ್ಲಿದೆ (AQI: {aqi}). ಹೊರಗಡೆ ದೀರ್ಘ ಸಮಯ ಕಳೆಯುವುದನ್ನು ಕಡಿಮೆ ಮಾಡಿ.', 'Poor': 'ಗಾಳಿಯ ಗುಣಮಟ್ಟ ಕಳಪೆಯಾಗಿದೆ (AQI: {aqi}). ಮಾಸ್ಕ್ ಧರಿಸಿ ಮನೆಯಲ್ಲಿ ಇರಿ.', 'Very Poor': 'ಅತ್ಯಂತ ಕಳಪೆ ಗಾಳಿ ಗುಣಮಟ್ಟ (AQI: {aqi}). ಎಲ್ಲರೂ ಒಳಗಡೆ ಉಳಿಯಿರಿ.', 'Severe': 'ಅಪಾಯಕರ ಗಾಳಿ ಮಾಲಿನ್ಯ (AQI: {aqi}). ತಕ್ಷಣ ಮನೆಯಲ್ಲಿ ಆಶ್ರಯ ಪಡೆಯಿರಿ.'}, 'hi': {'Good': 'वर्तमान वायु गुणवत्ता अच्छी है (AQI: {aqi})। बाहर जाना सुरक्षित है।', 'Satisfactory': 'वायु गुणवत्ता संतोषजनक है (AQI: {aqi})। संवेदनशील लोग सावधान रहें।', 'Moderate': 'वायु प्रदूषण मध्यम स्तर पर है (AQI: {aqi})। लंबे समय तक बाहर रहने से बचें।', 'Poor': 'वायु गुणवत्ता खराब है (AQI: {aqi})। मास्क पहनें और घर के अंदर रहें।', 'Very Poor': 'वायु गुणवत्ता बहुत खराब है (AQI: {aqi})। सभी लोग घर के अंदर रहें।', 'Severe': 'खतरनाक वायु प्रदूषण (AQI: {aqi})। तुरंत घर के अंदर जाएं, बाहर न निकलें।'}}
    regional_map = regional_templates.get(language, regional_templates['hi'])
    regional_text = regional_map.get(category, regional_map.get('Moderate', '')).format(aqi=int(aqi))
    if 'school_nearby' in flags and language == 'ta':
        regional_text += ' பள்ளி குழந்தைகள் வெளியில் விளையாடுவதை தவிர்க்கவும்.'
    elif 'outdoor_workers' in flags and language == 'ta':
        regional_text += ' வெளியில் வேலை செய்பவர்கள் N95 மாஸ்க் அணியவும்.'
    return {'en': en_text, 'regional': regional_text, 'language': language}

def generate_advisory(ward: str, current_aqi: float, aqi_category: str, forecast_peak_aqi: float, dominant_pollutant: str, context_flags: list[str], language: str='ta') -> dict:
    payload = {'ward': ward, 'current_aqi': round(current_aqi, 1), 'aqi_category': aqi_category, 'forecast_peak_aqi': round(forecast_peak_aqi, 1), 'dominant_pollutant': dominant_pollutant, 'context_flags': context_flags, 'health_implication': CPCB_HEALTH_IMPLICATIONS.get(aqi_category, ''), 'regional_language': language}
    prompt = f'{SYSTEM_PROMPT}\n\nInput: {json.dumps(payload, ensure_ascii=False)}'
    raw = _call_llm(prompt)
    result = _parse_advisory_json(raw or '', language) if raw else None
    if not result and raw is not None:
        strict_prompt = prompt + "\n\nIMPORTANT: Your previous response was not valid JSON. Output ONLY the JSON object with keys 'en', 'regional', 'language'. No other text. No markdown fences."
        raw2 = _call_llm(strict_prompt)
        result = _parse_advisory_json(raw2 or '', language) if raw2 else None
    if not result:
        logger.info('Using template fallback for advisory (%s, %s)', ward, language)
        result = _template_advisory(payload, language)
    return result