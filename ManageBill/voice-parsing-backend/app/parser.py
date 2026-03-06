import re
import spacy
from typing import List, Dict, Any

# Load spaCy Vietnamese model từ vi_spacy
# Model từ: https://github.com/trungtv/vi_spacy
# Tên model: vi_core_news_lg
try:
    nlp = spacy.load("vi_core_news_lg")
    print("✓ Loaded Vietnamese spaCy model: vi_core_news_lg")
except (OSError, IOError) as e:
    # Fallback nếu không có model
    print(f"⚠ Warning: Vietnamese spaCy model not found. Using regex parsing (fallback).")
    print(f"   Error: {e}")
    print("   Install model: pip install https://gitlab.com/trungtv/vi_spacy/-/raw/master/packages/vi_core_news_lg-3.6.0/dist/vi_core_news_lg-3.6.0.tar.gz")
    nlp = None

# Vietnamese numbers mapping
VIETNAMESE_NUMBERS = {
    'một': 1, 'hai': 2, 'ba': 3, 'bốn': 4, 'năm': 5,
    'sáu': 6, 'bảy': 7, 'tám': 8, 'chín': 9, 'mười': 10,
    'mười một': 11, 'mười hai': 12, 'mười ba': 13,
    'mười bốn': 14, 'mười lăm': 15, 'mười sáu': 16,
    'mười bảy': 17, 'mười tám': 18, 'mười chín': 19,
    'hai mươi': 20
}

def parse_vietnamese_number(num_str: str) -> int:
    """Convert Vietnamese number string to integer"""
    if not num_str:
        return 1
    normalized = num_str.lower().strip()
    if normalized in VIETNAMESE_NUMBERS:
        return VIETNAMESE_NUMBERS[normalized]
    try:
        parsed = int(normalized)
        return parsed if parsed > 0 else 1
    except:
        return 1

def clean_text(text: str) -> str:
    """Clean and normalize Vietnamese text"""
    if not text:
        return ""
    
    # Remove noise words
    noise_words = ['chưa', 'phẩy', 'phải', 'được', 'ạ', 'ơi', 'nhé', 'nhỉ']
    
    cleaned = text.lower().strip()
    # Replace punctuation with space
    cleaned = re.sub(r'[,.!?]+', ' ', cleaned)
    # Normalize spaces
    cleaned = re.sub(r'\s+', ' ', cleaned)
    
    # Remove noise words
    for word in noise_words:
        pattern = r'\b' + re.escape(word) + r'\b'
        cleaned = re.sub(pattern, '', cleaned, flags=re.IGNORECASE)
    
    return cleaned.strip()

def parse_voice_order(text: str) -> List[Dict[str, Any]]:
    """
    Parse Vietnamese voice order text to structured data
    Sử dụng spaCy Vietnamese để tokenize, extract entities và phân tích cấu trúc câu
    
    Input: "Một phần sờ điệp một phần hào, một phần ốc hương, một nước suối"
    Output: [
        {"quantity": 1, "dishName": "sờ điệp"},
        {"quantity": 1, "dishName": "hào"},
        {"quantity": 1, "dishName": "ốc hương"},
        {"quantity": 1, "dishName": "nước suối"}
    ]
    """
    if not text or not isinstance(text, str):
        return []
    
    cleaned = clean_text(text)
    if not cleaned:
        return []
    
    results = []
    
    # Sử dụng spaCy Vietnamese để parse
    if nlp:
        try:
            doc = nlp(cleaned)
            results = parse_with_spacy(doc, cleaned)
            if results and len(results) > 0:
                # Đánh dấu tất cả items là từ spaCy
                for item in results:
                    item['_parsed_by'] = 'spacy'
                print(f"✓ Parsed {len(results)} items using spaCy Vietnamese")
                return results
            # Nếu spaCy không parse được, fallback to regex
            print("⚠ spaCy parsed 0 items, falling back to regex")
        except Exception as e:
            print(f"⚠ spaCy processing error: {e}, falling back to regex")
    
    # Fallback: dùng regex patterns
    results = parse_with_regex(cleaned)
    # Đánh dấu tất cả items là từ regex
    for item in results:
        item['_parsed_by'] = 'regex'
    if results:
        print(f"✓ Parsed {len(results)} items using regex (fallback)")
    return results

def parse_with_spacy(doc, cleaned_text: str) -> List[Dict[str, Any]]:
    """
    Parse sử dụng spaCy Vietnamese model
    Tận dụng tokenization, POS tagging, và dependency parsing
    """
    results = []
    tokens = list(doc)
    
    i = 0
    while i < len(tokens):
        token = tokens[i]
        
        # Tìm số lượng (NUM, digit, hoặc từ số tiếng Việt)
        quantity = None
        if token.is_digit or (token.pos_ == "NUM"):
            # Số dạng digit: "1", "2", etc.
            quantity = parse_vietnamese_number(token.text)
            i += 1
        elif token.text.lower() in VIETNAMESE_NUMBERS:
            # Từ số tiếng Việt: "một", "hai", etc.
            quantity = VIETNAMESE_NUMBERS[token.text.lower()]
            i += 1
        else:
            # Không phải số, skip token này
            i += 1
            continue
        
        # Bỏ qua từ "phần" hoặc unit words sau số
        if i < len(tokens) and tokens[i].text.lower() in ['phần', 'chai', 'ly', 'cốc', 'bát', 'đĩa', 'lọ', 'hộp']:
            i += 1
        
        # Lấy tên món (các từ liên tiếp cho đến dấu phẩy hoặc số mới)
        if quantity and i < len(tokens):
            dish_words = []
            # Lấy các từ cho đến khi gặp dấu phẩy, số mới, hoặc từ "phần"
            while i < len(tokens):
                token = tokens[i]
                
                # Dừng khi gặp dấu phẩy hoặc dấu chấm
                if token.text in [',', '.']:
                    i += 1  # Skip dấu phẩy
                    break
                
                # Dừng khi gặp số mới (NUM, digit, hoặc từ số) - QUAN TRỌNG: phải dừng ngay
                if (token.is_digit or 
                    token.pos_ == "NUM" or 
                    token.text.lower() in VIETNAMESE_NUMBERS):
                    # Đây là số mới, dừng lại (không thêm vào dish_name, không skip token)
                    break
                
                # Dừng khi gặp từ "phần" (bắt đầu món mới)
                if token.text.lower() == 'phần':
                    break
                
                # Thêm từ vào tên món (bỏ qua unit words)
                if token.text.lower() not in ['chai', 'ly', 'cốc', 'bát', 'đĩa', 'lọ', 'hộp']:
                    dish_words.append(token.text)
                i += 1
            
            if dish_words:
                dish_name = ' '.join(dish_words).strip()
                # Clean dish name
                dish_name = re.sub(r'[.\s]+$', '', dish_name).strip()
                if len(dish_name) >= 2:
                    results.append({
                        "quantity": quantity,
                        "dishName": dish_name,
                        "_parsed_by": "spacy"  # Đánh dấu parse bằng spaCy
                    })
    
    return results

def parse_with_regex(cleaned: str) -> List[Dict[str, Any]]:
    """
    Fallback: Parse sử dụng regex patterns
    (Chỉ dùng khi spaCy không có hoặc không parse được)
    """
    results = []
    
    # Pattern 1: "[Số] phần [Tên món]" - Số lượng ở trước
    # Example: "một phần ốc hương", "1 phần sò điệp"
    # Dừng khi gặp dấu phẩy hoặc số mới + "phần"
    pattern1 = re.compile(
        r'(\d+|một|hai|ba|bốn|năm|sáu|bảy|tám|chín|mười(?:\s+(?:một|hai|ba|bốn|năm|sáu|bảy|tám|chín))?)\s+phần\s+([^,\d]+?)(?=,\s*(?:\d+|một|hai|ba|bốn|năm|sáu|bảy|tám|chín|mười)\s+phần|$)',
        re.IGNORECASE
    )
    
    used_indices = []
    
    for match in pattern1.finditer(cleaned):
        start_idx = match.start()
        end_idx = match.end()
        
        # Check overlap
        overlaps = any(start_idx < used['end'] and end_idx > used['start'] for used in used_indices)
        if overlaps:
            continue
        
        quantity_str = match.group(1).strip()
        dish_name = match.group(2).strip()
        
        # Clean dish name
        dish_name = re.sub(r'[.\s]+$', '', dish_name).strip()
        
        if len(dish_name) < 2:
            continue
        
        quantity = parse_vietnamese_number(quantity_str)
        
        if quantity > 0 and len(dish_name) >= 2:
            results.append({
                "quantity": quantity,
                "dishName": dish_name,
                "_parsed_by": "regex"  # Đánh dấu parse bằng regex
            })
            used_indices.append({"start": start_idx, "end": end_idx})
    
    # Pattern 2: "[Số] [Tên món]" - Không có "phần"
    # Example: "một nước suối", "một nghêu thái"
    # Tìm các pattern còn lại (không overlap với pattern1)
    remaining_text = cleaned
    for used in sorted(used_indices, key=lambda x: x['start'], reverse=True):
        remaining_text = remaining_text[:used['start']] + ' ' + remaining_text[used['end']:]
    
    # Split by comma và xử lý từng segment
    segments = [s.strip() for s in remaining_text.split(',') if s.strip()]
    
    for segment in segments:
        # Pattern: [Số] [Unit?] [Tên món] (không có "phần")
        # Unit words: chai, ly, cốc, bát, đĩa, etc.
        # Example: "một nước suối", "một chai nước suối", "một nghêu thái"
        # Xử lý: "một chai nước suối" -> quantity=1, dishName="nước suối" (bỏ "chai")
        unit_words = ['chai', 'ly', 'cốc', 'bát', 'đĩa', 'lọ', 'hộp']
        pattern2 = re.compile(
            r'^(\d+|một|hai|ba|bốn|năm|sáu|bảy|tám|chín|mười)\s+(.+)$',
            re.IGNORECASE
        )
        
        match = pattern2.match(segment)
        if match:
            quantity_str = match.group(1).strip()
            dish_name = match.group(2).strip()
            
            # Loại bỏ unit words ở đầu dish_name
            for unit in unit_words:
                if dish_name.lower().startswith(unit + ' '):
                    dish_name = dish_name[len(unit):].strip()
                    break
            
            # Remove trailing punctuation
            dish_name = re.sub(r'[.\s]+$', '', dish_name).strip()
            
            if len(dish_name) >= 2:
                quantity = parse_vietnamese_number(quantity_str)
                results.append({
                    "quantity": quantity,
                    "dishName": dish_name,
                    "_parsed_by": "regex"  # Đánh dấu parse bằng regex
                })
        else:
            # Nếu không match pattern, thử extract dish name (mặc định quantity = 1)
            # Chỉ nếu segment không chứa số
            if not re.search(r'\d+|một|hai|ba|bốn|năm|sáu|bảy|tám|chín|mười', segment, re.IGNORECASE):
                dish_name = segment.replace('phần', '').strip()
                dish_name = re.sub(r'[.\s]+$', '', dish_name).strip()
                if len(dish_name) >= 2:
                    results.append({
                        "quantity": 1,
                        "dishName": dish_name,
                        "_parsed_by": "regex"  # Đánh dấu parse bằng regex
                    })
    
    # Remove duplicates
    unique_results = []
    seen = set()
    for item in results:
        key = f"{item['dishName'].lower()}_{item['quantity']}"
        if key not in seen:
            seen.add(key)
            unique_results.append(item)
    
    return unique_results

