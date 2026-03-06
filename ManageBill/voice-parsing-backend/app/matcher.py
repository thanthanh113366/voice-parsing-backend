from typing import List, Dict, Optional, Any
from difflib import SequenceMatcher
import re

# Try to import spacy for better similarity
try:
    import spacy
    _nlp = None
    try:
        _nlp = spacy.load("vi_core_news_lg")
    except (OSError, IOError):
        pass
except ImportError:
    _nlp = None

# Common pronunciation errors mapping (voice recognition mistakes)
PRONUNCIATION_FIXES = {
    'sờ': 'sò',
    'ấp': 'ốc',
    'hấp': '',  # "nghêu hấp thái" -> "nghêu thái"
    'long': 'lông',
    # Add more common mistakes here
}

def normalize_pronunciation(text: str) -> str:
    """
    Normalize common pronunciation errors from voice recognition
    """
    normalized = text.lower()
    
    # First, fix whole phrases (longer matches first)
    phrase_fixes = {k: v for k, v in PRONUNCIATION_FIXES.items() if ' ' in k}
    for wrong, correct in phrase_fixes.items():
        pattern = r'\b' + re.escape(wrong) + r'\b'
        if correct:
            normalized = re.sub(pattern, correct, normalized, flags=re.IGNORECASE)
        else:
            normalized = re.sub(pattern, '', normalized, flags=re.IGNORECASE)
    
    # Then, fix individual words
    word_fixes = {k: v for k, v in PRONUNCIATION_FIXES.items() if ' ' not in k}
    for wrong, correct in word_fixes.items():
        pattern = r'\b' + re.escape(wrong) + r'\b'
        if correct:
            normalized = re.sub(pattern, correct, normalized, flags=re.IGNORECASE)
        else:
            # Remove word if correction is empty
            normalized = re.sub(pattern, '', normalized, flags=re.IGNORECASE)
    
    # Clean up extra spaces
    normalized = re.sub(r'\s+', ' ', normalized).strip()
    return normalized

def similarity(a: str, b: str) -> float:
    """
    Calculate similarity between two strings (0-1)
    Uses spaCy word embeddings if available, otherwise falls back to SequenceMatcher
    """
    a_lower = a.lower().strip()
    b_lower = b.lower().strip()
    
    # Try spaCy similarity first (better for Vietnamese)
    if _nlp:
        try:
            doc_a = _nlp(a_lower)
            doc_b = _nlp(b_lower)
            # Use document similarity (word embeddings)
            if doc_a.has_vector and doc_b.has_vector:
                spacy_sim = doc_a.similarity(doc_b)
                # Combine with SequenceMatcher for better results
                seq_sim = SequenceMatcher(None, a_lower, b_lower).ratio()
                # Weighted average: 70% spaCy, 30% SequenceMatcher
                return 0.7 * spacy_sim + 0.3 * seq_sim
        except Exception:
            pass
    
    # Fallback to SequenceMatcher
    return SequenceMatcher(None, a_lower, b_lower).ratio()

def match_dish_to_menu(
    dish_name: str,
    menu_items: List[Dict[str, Any]],
    current_category: Optional[str] = None
) -> Optional[Dict[str, Any]]:
    """
    Match dish name to menu items using fuzzy matching
    
    Returns: {
        "menuItem": {...},
        "confidence": 0.0-1.0
    } or None
    """
    if not dish_name or not menu_items:
        return None
    
    # Normalize pronunciation errors first
    normalized_dish = normalize_pronunciation(dish_name)
    normalized_dish = normalized_dish.lower().strip()
    if not normalized_dish:
        return None
    
    # Priority items (current category)
    priority_items = []
    if current_category:
        priority_items = [item for item in menu_items if item.get('category') == current_category]
    
    # Step 1: Exact match in priority category
    if priority_items:
        for item in priority_items:
            if item.get('name', '').lower() == normalized_dish:
                return {
                    "menuItem": item,
                    "confidence": 1.0
                }
    
    # Step 2: Exact match in all items
    for item in menu_items:
        if item.get('name', '').lower() == normalized_dish:
            return {
                "menuItem": item,
                "confidence": 1.0
            }
    
    # Step 3: Fuzzy match in priority category (using spaCy similarity)
    if priority_items:
        best_match = None
        best_score = 0.0
        
        for item in priority_items:
            item_name = item.get('name', '').lower()
            score = similarity(normalized_dish, item_name)
            # Lower threshold for spaCy similarity (0.35 instead of 0.5)
            # spaCy word embeddings can give lower scores but still be correct
            threshold = 0.35 if _nlp else 0.5
            if score > best_score and score >= threshold:
                best_score = score
                best_match = item
        
        if best_match:
            return {
                "menuItem": best_match,
                "confidence": best_score
            }
    
    # Step 4: Fuzzy match in all items (using spaCy similarity)
    best_match = None
    best_score = 0.0
    
    for item in menu_items:
        item_name = item.get('name', '').lower()
        score = similarity(normalized_dish, item_name)
        # Lower threshold for spaCy similarity (0.35 instead of 0.5)
        threshold = 0.35 if _nlp else 0.5
        if score > best_score and score >= threshold:
            best_score = score
            best_match = item
    
    if best_match:
        return {
            "menuItem": best_match,
            "confidence": best_score
        }
    
    # Step 5: Partial match (contains)
    if len(normalized_dish) >= 3:
        # Priority category
        if priority_items:
            for item in priority_items:
                item_name = item.get('name', '').lower()
                if normalized_dish in item_name or item_name in normalized_dish:
                    return {
                        "menuItem": item,
                        "confidence": 0.75
                    }
        
        # All items
        for item in menu_items:
            item_name = item.get('name', '').lower()
            if normalized_dish in item_name or item_name in normalized_dish:
                return {
                    "menuItem": item,
                    "confidence": 0.75
                }
    
    return None

