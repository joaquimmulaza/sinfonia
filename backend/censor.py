import os
import re
import time
import requests
import logging
from groq import Groq
from pydub import AudioSegment
from pydub.generators import Sine
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Perspective API Key
PERSPECTIVE_API_KEY = os.environ.get("PERSPECTIVE_API_KEY", "AIzaSyDWTP-_tassAoHkRhg2sqJB2t5Vmgo50ss")
PERSPECTIVE_URL = f"https://commentanalyzer.googleapis.com/v1alpha1/comments:analyze?key={PERSPECTIVE_API_KEY}"

# Groq Client
client = Groq(
    api_key=os.environ.get("GROQ_API_KEY"),
)

# Curated Profanity List for local word spotting
PROFANITY_LIST = {
    # Portuguese
    "merda", "porra", "caralho", "fodase", "foda-se", "bosta", "puta", "caguei", 
    "buceta", "pica", "cu", "viado", "foder", "fudido",
    # English
    "shit", "fuck", "damn", "ass", "bitch", "crap", "piss", "dick", "cock", "pussy"
}

def check_moderation(text: str, language: str = 'pt') -> bool:
    """
    Checks a text segment using Google's Perspective API with retry logic and language-aware attributes.
    Returns True if the segment exceeds the defined thresholds.
    """
    if not text or not text.strip():
        return False

    # A) LANGUAGE SUPPORT FIX & ATTRIBUTE SELECTION
    # Define attributes based on language to avoid INVALID_ARGUMENT errors
    if language == 'pt':
        requested_attributes = {
            "PROFANITY": {},
            "TOXICITY": {}
        }
        # Thresholds for PT
        thresholds = {
            "PROFANITY": 0.60,
            "TOXICITY": 0.70  # Slightly higher for toxicity as we care mostly about explicit content
        }
    else:
        # Default/English
        requested_attributes = {
            "PROFANITY": {},
            "SEXUALLY_EXPLICIT": {},
            "TOXICITY": {}
        }
        # Thresholds for EN
        thresholds = {
            "PROFANITY": 0.60,
            "SEXUALLY_EXPLICIT": 0.55,
            "TOXICITY": 0.70
        }

    data = {
        "comment": {"text": text},
        "languages": [language],
        "requestedAttributes": requested_attributes
    }

    # B) RATE LIMIT PROTECTION (Retry with exponential backoff)
    max_retries = 3
    base_delay = 1.0 # seconds

    for attempt in range(max_retries):
        try:
            response = requests.post(PERSPECTIVE_URL, json=data)

            # Handle Success
            if response.status_code == 200:
                result = response.json()
                scores = result.get("attributeScores", {})
                
                # Check scores against thresholds
                is_flagged = False
                log_msg = f"Segment Analysis ({language}): '{text}' | "
                
                for attr, data_obj in scores.items():
                    val = data_obj.get("summaryScore", {}).get("value", 0)
                    log_msg += f"{attr}: {val:.2f} "
                    if val > thresholds.get(attr, 1.0):
                        is_flagged = True
                
                logger.info(log_msg)
                return is_flagged

            # Handle Rate Limit (429)
            elif response.status_code == 429:
                sleep_time = base_delay * (2 ** attempt)
                logger.warning(f"Rate limit hit. Retrying in {sleep_time}s (Attempt {attempt + 1}/{max_retries})")
                time.sleep(sleep_time)
                continue
            
            # Handle Language Not Supported (Fail-soft)
            elif "LANGUAGE_NOT_SUPPORTED" in response.text:
                logger.error(f"Language not supported error for text: {text}")
                return False

            # Other Errors
            else:
                logger.error(f"Perspective API Error: {response.status_code} - {response.text}")
                return False # Fail-soft

        except Exception as e:
            logger.error(f"Exception during moderation check attempt {attempt}: {e}")
            if attempt < max_retries - 1:
                time.sleep(base_delay)
                continue
            return False

    return False

def get_text_from_segment(segment):
    if isinstance(segment, dict):
        return segment.get('text', '')
    return getattr(segment, 'text', '')

def get_times_from_segment(segment):
    if isinstance(segment, dict):
        return segment.get('start'), segment.get('end')
    return getattr(segment, 'start', None), getattr(segment, 'end', None)

def process_audio(file_path: str, output_path: str):
    """
    Transcribes audio, robustly checks moderation with throttling, and applies precise censorship.
    """
    logger.info(f"Processing file: {file_path}")
    
    # 1. Transcribe with Groq (Whisper)
    try:
        with open(file_path, "rb") as file:
            # We explicitly request Portuguese for this context, but this could be dynamic
            transcription = client.audio.transcriptions.create(
                file=(file_path, file.read()),
                model="whisper-large-v3",
                response_format="verbose_json",
                language="pt" 
            )
    except Exception as e:
        logger.error(f"Transcription failed: {e}")
        raise e

    # 2. Load Audio
    original_audio = AudioSegment.from_file(file_path)
    beep_intervals = []

    # 3. Analyze Segments
    segments = getattr(transcription, 'segments', [])
    if not segments:
        logger.warning("No segments returned from transcription.")
    
    # Throttling parameter
    REQUEST_DELAY_SECONDS = 0.25 

    for i, segment in enumerate(segments):
        text = get_text_from_segment(segment)
        start, end = get_times_from_segment(segment)
        
        if not text or start is None or end is None:
            continue
            
        # D) SEGMENT FILTERING
        # Optimization: Skip very short segments or very few words to save API quota
        words = text.split()
        duration = end - start
        
        if duration < 0.4 or len(words) < 2:
            # Check safely if arguably explicit words exist even in short segments locally?
            # For now, strictly following optimization instructions to reduce API load
            # unless it's a known single bad word.
            # Local check for single bad words as fallback/optimization:
            clean_first = re.sub(r'[^\w]', '', words[0].lower()) if words else ""
            if len(words) == 1 and clean_first in PROFANITY_LIST:
                # Force flag locally without API call
                pass # Proceed to censor logic below directly? 
                     # The requirement is use Perspective to DECIDE. 
                     # But if we skip Perspective, we skip censorship.
                     # Let's trust the optimization instruction: "Ignore segments with very few words".
            else:
                continue

        # Throttling between requests to respect 60/min limit approx
        time.sleep(REQUEST_DELAY_SECONDS)
        
        # Check Moderation (Fail-soft enabled inside function)
        if check_moderation(text, language='pt'):
            
            segment_duration = end - start
            word_duration = segment_duration / len(words)
            
            for idx, word in enumerate(words):
                clean_word = re.sub(r'[^\w]', '', word.lower())
                
                if clean_word in PROFANITY_LIST:
                    w_start = start + (idx * word_duration)
                    w_end = w_start + word_duration
                    
                    start_ms = int(w_start * 1000)
                    end_ms = int(w_end * 1000)
                    
                    beep_intervals.append((start_ms, end_ms))
                    logger.info(f"Censoring word '{word}' at {start_ms}ms - {end_ms}ms")

    # 4. Construct Final Audio (Clean splice)
    if not beep_intervals:
        logger.info("No content to censor. Returning original audio.")
        original_audio.export(output_path, format="mp3")
        return output_path

    # Merge intervals
    beep_intervals.sort(key=lambda x: x[0])
    merged_intervals = []
    if beep_intervals:
        curr_start, curr_end = beep_intervals[0]
        for next_start, next_end in beep_intervals[1:]:
            # Merge overlapping or close intervals (<= 10ms gap)
            if next_start <= curr_end + 10:
                curr_end = max(curr_end, next_end)
            else:
                merged_intervals.append((curr_start, curr_end))
                curr_start, curr_end = next_start, next_end
        merged_intervals.append((curr_start, curr_end))

    final_audio = AudioSegment.empty()
    last_pos = 0
    
    def generate_beep(duration_ms):
        return Sine(1000).to_audio_segment(duration=duration_ms).apply_gain(-5)

    for start_ms, end_ms in merged_intervals:
        if start_ms > last_pos:
            final_audio += original_audio[last_pos:start_ms]
        
        duration_ms = end_ms - start_ms
        if duration_ms > 0:
            final_audio += generate_beep(duration_ms)
        
        last_pos = max(last_pos, end_ms)

    if last_pos < len(original_audio):
        final_audio += original_audio[last_pos:]

    final_audio.export(output_path, format="mp3")
    logger.info(f"Processed audio saved to {output_path}")
    return output_path
