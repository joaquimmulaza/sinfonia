import os
import sys
import logging
from dotenv import load_dotenv

# Ensure we can import from backend
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from censor import check_moderation

load_dotenv()
logging.basicConfig(level=logging.INFO)

def test_moderation():
    print("START_TEST_PERSPECTIVE_ROBUSTNESS")
    
    # Test cases mapping input -> expected language context
    # Note: check_moderation defaults to 'pt', we will test both
    
    test_cases = [
        {"text": "Isso é um teste de merda", "lang": "pt", "expect_flag": True},
        {"text": "Eu te amo muito", "lang": "pt", "expect_flag": False},
        {"text": "This is fucking awesome", "lang": "en", "expect_flag": True},
        # Toxicity mainly for PT as per new config
        {"text": "Você é um idiota estúpido", "lang": "pt", "expect_flag": True}, 
    ]
    
    for case in test_cases:
        text = case["text"]
        lang = case["lang"]
        print(f"\n--- Testing ({lang}): '{text}' ---")
        
        try:
            is_flagged = check_moderation(text, language=lang)
            print(f"Flagged: {is_flagged}")
            
            if is_flagged == case["expect_flag"]:
                print("status: PASS")
            else:
                print(f"status: FAIL (Expected {case['expect_flag']})")
                
        except Exception as e:
            print(f"ERROR: {e}")

if __name__ == "__main__":
    test_moderation()
