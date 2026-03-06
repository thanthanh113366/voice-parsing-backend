#!/usr/bin/env python3
"""
Script để test API parse-audio endpoint với file audio
Usage: 
  python test_audio_api.py <path_to_audio_file> [--whisper|--web-speech]
  python test_audio_api.py --transcript "text here" [--web-speech]

Options:
  --whisper      Dùng Whisper API để transcribe (mặc định)
  --web-speech   Dùng transcript từ Web Speech API (Chrome)
  --transcript   Gửi transcript trực tiếp (bỏ qua transcribe)

Example:
  python test_audio_api.py audio.webm --whisper
  python test_audio_api.py audio.webm --web-speech
  python test_audio_api.py --transcript "Một phần ốc hương" --web-speech
"""

import sys
import json
import requests
import os
import argparse

def main():
    parser = argparse.ArgumentParser(
        description='Test voice parsing API với Whisper hoặc Web Speech API',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Dùng Whisper API (mặc định)
  python test_audio_api.py audio.webm
  python test_audio_api.py audio.webm --whisper
  
  # Dùng Web Speech API (transcript từ Chrome)
  python test_audio_api.py audio.webm --web-speech
  
  # Gửi transcript trực tiếp
  python test_audio_api.py --transcript "Một phần ốc hương, một phần sò điệp"
        """
    )
    
    parser.add_argument('audio_file', nargs='?', help='Path to audio file')
    parser.add_argument('--whisper', action='store_true', default=True, 
                       help='Dùng Whisper API để transcribe (mặc định)')
    parser.add_argument('--web-speech', action='store_true',
                       help='Dùng transcript từ Web Speech API (Chrome) - gửi trực tiếp đến /parse-order')
    parser.add_argument('--transcript', type=str,
                       help='Gửi transcript trực tiếp (bỏ qua transcribe)')
    parser.add_argument('--port', type=str, default=None,
                       help='API port (mặc định: 8000 hoặc từ env API_PORT)')
    
    args = parser.parse_args()
    
    # Determine API mode
    if args.transcript:
        # Direct transcript mode (Web Speech API hoặc manual input)
        use_whisper = False
        transcript = args.transcript
        audio_file_path = args.audio_file  # Optional, chỉ để reference
    elif args.web_speech:
        # Web Speech mode - cần transcript
        use_whisper = False
        if args.transcript:
            transcript = args.transcript
        else:
            print("✗ Với --web-speech, cần cung cấp transcript")
            print("  Ví dụ: python test_audio_api.py --web-speech --transcript 'Một phần ốc hương'")
            print("  Hoặc: python test_audio_api.py --transcript 'Một phần ốc hương' --web-speech")
            sys.exit(1)
        audio_file_path = args.audio_file  # Optional
    else:
        # Whisper mode (default) - cần audio file
        use_whisper = True
        if not args.audio_file:
            print("✗ Cần audio file khi dùng Whisper API")
            print("  Hoặc dùng --transcript để gửi text trực tiếp")
            parser.print_help()
            sys.exit(1)
        audio_file_path = args.audio_file
        transcript = None
    
    # Get port
    api_port = args.port or os.getenv("API_PORT", "8000")
    
    # Sample menu items
    menu_items = [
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
        },
        {
            "id": "3",
            "name": "Nước Suối",
            "category": "nuoc",
            "price": 10000
        },
        {
            "id": "4",
            "name": "Hào",
            "category": "oc",
            "price": 45000
        },
        {
            "id": "5",
            "name": "Cơm Chiên Tỏi",
            "category": "com",
            "price": 35000
        },
        {
            "id": "6",
            "name": "Nghêu Thái",
            "category": "oc",
            "price": 55000
        }
    ]
    
    # Check file exists (if using audio file)
    if audio_file_path and not os.path.exists(audio_file_path):
        print(f"✗ File không tồn tại: {audio_file_path}")
        sys.exit(1)
    
    print("=" * 60)
    if use_whisper:
        print("Testing API Parse Audio (Whisper API)")
        api_url = f"http://localhost:{api_port}/parse-audio"
        print(f"\nMode: Whisper API")
        print(f"Audio file: {audio_file_path}")
        if audio_file_path:
            print(f"File size: {os.path.getsize(audio_file_path)} bytes")
    else:
        print("Testing API Parse Order (Web Speech API / Direct Transcript)")
        api_url = f"http://localhost:{api_port}/parse-order"
        if transcript:
            print(f"\nMode: Direct Transcript")
            print(f"Transcript: {transcript}")
        else:
            print(f"\nMode: Web Speech API (cần transcript từ Chrome)")
            print(f"Audio file: {audio_file_path} (chỉ để reference)")
            print("⚠ Lưu ý: Với --web-speech, bạn cần gửi transcript từ frontend")
            print("  Hoặc dùng --transcript để test với text có sẵn")
    
    print(f"API URL: {api_url}")
    print("\nSending request...")
    
    try:
        if use_whisper:
            # Whisper mode: Send audio file to /parse-audio
            with open(audio_file_path, 'rb') as f:
                files = {
                    'file': (os.path.basename(audio_file_path), f, 'audio/webm')
                }
                data = {
                    'menuItems': json.dumps(menu_items),
                    'currentCategory': 'oc'
                }
                
                response = requests.post(api_url, files=files, data=data, timeout=60)
                response.raise_for_status()
        else:
            # Web Speech mode: Send transcript directly to /parse-order
            payload = {
                'text': transcript,
                'menuItems': menu_items,
                'currentCategory': 'oc'
            }
            
            response = requests.post(api_url, json=payload, timeout=30)
            response.raise_for_status()
        
        result = response.json()
        
        print("\n✓ Response:")
        print("-" * 60)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        print("-" * 60)
        
        print(f"\n✓ Transcript: {result.get('transcript', '')}")
        print(f"✓ Matched items: {len(result.get('matchedItems', []))}")
        print(f"✓ Unmatched items: {len(result.get('unmatchedItems', []))}")
        
        if result.get('matchedItems'):
            print("\n✓ Matched Items:")
            for item in result['matchedItems']:
                print(f"  - {item['quantity']}x {item['name']} (confidence: {item['confidence']:.2f})")
        
        if result.get('unmatchedItems'):
            print("\n⚠ Unmatched Items:")
            for item in result['unmatchedItems']:
                print(f"  - {item['quantity']}x {item['dishName']}")
        
        print("=" * 60)
        
    except requests.exceptions.ConnectionError:
        print("\n✗ Không thể kết nối đến server!")
        print(f"  Đảm bảo server đang chạy: uvicorn app.main:app --host 0.0.0.0 --port {api_port}")
        sys.exit(1)
    except requests.exceptions.Timeout:
        print("\n✗ Request timeout!")
        if use_whisper:
            print("  Whisper API có thể đang xử lý lâu...")
        sys.exit(1)
    except requests.exceptions.HTTPError as e:
        print(f"\n✗ HTTP Error: {e}")
        print(f"  Response: {response.text}")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()

