# Voice Parsing Backend API

Backend API để parse voice order từ tiếng Việt sang structured data, sử dụng spaCy NLP và expose qua Cloudflare Tunnel.

## Cài đặt

### Cách 1: Dùng Conda (Khuyến nghị)

```bash
# Tạo conda environment từ file environment.yml
conda env create -f environment.yml

# Activate environment
conda activate voice-parsing-backend

# Install Vietnamese spaCy model từ vi_spacy
# Model từ: https://github.com/trungtv/vi_spacy
pip install https://gitlab.com/trungtv/vi_spacy/-/raw/master/packages/vi_core_news_lg-3.6.0/dist/vi_core_news_lg-3.6.0.tar.gz
```

### Cách 2: Dùng pip với virtual environment

```bash
# Tạo virtual environment
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# hoặc
venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Install Vietnamese spaCy model từ vi_spacy
# Model từ: https://github.com/trungtv/vi_spacy
pip install https://gitlab.com/trungtv/vi_spacy/-/raw/master/packages/vi_core_news_lg-3.6.0/dist/vi_core_news_lg-3.6.0.tar.gz
```

### Lưu ý về Vietnamese spaCy model

Model Vietnamese được lấy từ repo [trungtv/vi_spacy](https://github.com/trungtv/vi_spacy):
- Model name: `vi_core_news_lg`
- Cần package `pyvi` (đã có trong requirements.txt)
- Install từ GitLab URL (xem hướng dẫn trên)

### 3. Kiểm tra model đã cài đặt thành công

```bash
# Chạy script kiểm tra
python test_model.py
```

Script sẽ kiểm tra:
- ✓ spacy đã được cài đặt
- ✓ pyvi đã được cài đặt  
- ✓ Model vi_spacy_model có thể load được
- ✓ Test parsing Vietnamese text

### 4. Chạy server

```bash
# Cách 1: Dùng start.sh
chmod +x start.sh
./start.sh

# Cách 2: Dùng uvicorn trực tiếp
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

## Cấu hình Whisper API

Để sử dụng endpoint `/parse-audio`, bạn cần cấu hình URL của Whisper API:

```bash
# Set environment variable
export WHISPER_API_URL=http://localhost:8000/transcribe

# Hoặc tạo file .env
echo "WHISPER_API_URL=http://localhost:8000/transcribe" > .env
```

**Lưu ý:** Đảm bảo Whisper API đã được host và chạy trước khi sử dụng endpoint này.

## API Endpoints

### GET `/`
Thông tin về API

### GET `/health`
Health check endpoint

### POST `/parse-order`
Parse voice order text và match với menu items

**Request Body:**
```json
{
  "text": "Một phần ốc hương, một phần sò điệp",
  "menuItems": [
    {
      "id": "1",
      "name": "Ốc Hương",
      "category": "oc",
      "price": 69000
    }
  ],
  "currentCategory": "oc"
}
```

**Response:**
```json
{
  "matchedItems": [
    {
      "menuItemId": "1",
      "quantity": 1,
      "name": "Ốc Hương",
      "confidence": 0.95,
      "originalDishName": "ốc hương"
    }
  ],
  "unmatchedItems": [],
  "transcript": "Một phần ốc hương, một phần sò điệp"
}
```

## Testing

### Test Parser trực tiếp (không cần server)

```bash
# Test parse text trực tiếp
python test_parse.py "Một phần ốc hương, một phần sò điệp"

# Hoặc dán text dài
python test_parse.py "Một phần sờ điệp một phần hào, một phần ốc hương, một phần cơm chiên tỏi, một nước suối, một nghêu thái"
```

### Test API endpoint (cần server chạy)

```bash
# Terminal 1: Chạy server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2: Test API
python test_api.py "Một phần ốc hương, một phần sò điệp"
```

### Test API với curl:

```bash
curl -X POST http://localhost:8000/parse-order \
  -H "Content-Type: application/json" \
  -d '{
    "text": "một phần ốc hương, một phần sò điệp",
    "menuItems": [
      {
        "id": "1",
        "name": "Ốc Hương",
        "category": "oc",
        "price": 69000
      },
      {
        "id": "2",
        "name": "Sò Điệp",
        "category": "oc",
        "price": 50000
      }
    ],
    "currentCategory": "oc"
  }'
```

### POST `/parse-audio`
Parse voice order từ audio file (sử dụng Whisper API để transcribe)

**Request (multipart/form-data):**
- `file`: Audio file (webm, mp3, wav, etc.)
- `menuItems`: JSON string của danh sách menu items
- `currentCategory`: Category hiện tại (optional)

**Example với curl:**
```bash
curl -X POST http://localhost:8000/parse-audio \
  -F "file=@audio.webm" \
  -F 'menuItems=[{"id":"1","name":"Ốc Hương","category":"oc","price":69000}]' \
  -F "currentCategory=oc"
```

**Example với JavaScript (fetch):**
```javascript
const formData = new FormData();
formData.append('file', audioFile);
formData.append('menuItems', JSON.stringify(menuItems));
formData.append('currentCategory', 'oc');

const response = await fetch('http://localhost:8000/parse-audio', {
  method: 'POST',
  body: formData
});

const result = await response.json();
```

**Response:** (giống như `/parse-order`)
```json
{
  "matchedItems": [...],
  "unmatchedItems": [...],
  "transcript": "Một phần ốc hương, một phần sò điệp"
}
```

**Flow:**
1. Client gửi audio file đến `/parse-audio`
2. Backend gửi audio file đến Whisper API để transcribe
3. Backend parse text đã transcribe và match với menu items
4. Trả về kết quả với transcript từ Whisper

## Cloudflare Tunnel Setup

Xem chi tiết trong file `BACKEND_SETUP_GUIDE.md` trong thư mục cha.

