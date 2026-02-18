# SentinelAI Backend - Setup & Fixes Documentation

## Problems Fixed

### 1. Missing Dependencies
**Problem:** Import errors for fastapi, uvicorn, cv2, ultralytics, reportlab, websockets
**Solution:** Created `requirements.txt` and installed all dependencies

### 2. NumPy Version Compatibility
**Problem:** opencv-python incompatible with numpy 2.x
**Solution:** Downgraded to numpy<2 for compatibility

### 3. Missing Python Package Structure
**Problem:** Pylance couldn't resolve local module imports (yolo_service, engine, service)
**Solution:** Added `__init__.py` files to make proper Python packages:
- `backend/__init__.py`
- `backend/services/__init__.py`
- `event_engine/__init__.py`
- `alert_service/__init__.py`

### 4. Missing API Endpoints
**Problem:** Backend was missing critical endpoints mentioned in README
**Solution:** Added all required endpoints:
- `POST /event` - Event ingestion
- `GET /detect` - Object detection
- `WebSocket /ws/alerts` - Real-time alerts
- `GET /incident/{id}/summary` - LLM summary
- `GET /incident/{id}/pdf` - PDF export
- `GET /live_feed` - MJPEG camera stream
- `GET /health` - Health check

### 5. Missing WebSocket Broadcast
**Problem:** No mechanism to broadcast alerts to connected clients
**Solution:** Added `broadcast_alerts()` async task and startup event

## Installation Instructions

### Step 1: Install Dependencies
```bash
cd CCTvAnalysis
pip install -r requirements.txt
```

### Step 2: Configure Environment
```bash
cp .env.example .env
# Edit .env with your settings (optional for basic demo)
```

### Step 3: Start Backend
```bash
cd backend
python main.py
```
Or with uvicorn:
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## Dependencies Installed

```
fastapi==0.109.0          # Web framework
uvicorn[standard]==0.27.0 # ASGI server
numpy<2                   # Numerical computing (v1.x for compatibility)
opencv-python==4.9.0.80   # Computer vision
ultralytics==8.1.0        # YOLOv8 models
reportlab==4.0.9          # PDF generation
requests==2.31.0          # HTTP client
websockets==12.0          # WebSocket support
python-multipart==0.0.6   # Form data parsing
```

## API Endpoints

### Health Check
```
GET /health
Response: {"status": "ok"}
```

### Event Ingestion
```
POST /event
Body: {
  "event_type": "intrusion",
  "confidence": 0.85,
  "timestamp": 1234567890,
  "camera_id": "cam_1",
  "tenant_id": "school_1"
}
Response: {
  "incident": true,
  "alert": {...},
  "incident_id": "1234567890"
}
```

### Object Detection
```
GET /detect
Response: [
  {
    "incident": true,
    "alert": {...}
  }
]
```

### WebSocket Alerts
```
WebSocket /ws/alerts
Receives real-time alert broadcasts
```

### Incident Summary
```
GET /incident/{incident_id}/summary
Response: {
  "summary": "LLM-generated explanation..."
}
```

### Incident PDF Export
```
GET /incident/{incident_id}/pdf
Response: PDF file download
```

### Live Camera Feed
```
GET /live_feed
Response: MJPEG stream from webcam
```

## Project Structure

```
CCTvAnalysis/
├── backend/
│   ├── __init__.py          # NEW: Package marker
│   ├── main.py              # FIXED: Complete API implementation
│   └── services/
│       ├── __init__.py      # NEW: Package marker
│       └── yolo_service.py  # Object detection service
├── event_engine/
│   ├── __init__.py          # NEW: Package marker
│   └── engine.py            # Event processing logic
├── alert_service/
│   ├── __init__.py          # NEW: Package marker
│   └── service.py           # Alert generation service
├── requirements.txt         # NEW: Python dependencies
└── .env                     # Environment configuration
```

## Testing

### Test Health Endpoint
```bash
curl http://localhost:8000/health
```

### Test Live Feed
Open in browser: http://localhost:8000/live_feed

### Test Detection
```bash
curl http://localhost:8000/detect
```

### Test WebSocket
```javascript
const ws = new WebSocket('ws://localhost:8000/ws/alerts');
ws.onmessage = (event) => console.log(JSON.parse(event.data));
```

## Troubleshooting

### Pylance Import Errors
If you still see import warnings in VS Code:
1. Reload VS Code window: `Ctrl+Shift+P` → "Developer: Reload Window"
2. Or restart Python language server: `Ctrl+Shift+P` → "Python: Restart Language Server"

### Camera Not Found
If webcam doesn't work:
- Check camera permissions
- Try different camera index in `cv2.VideoCapture(0)` → change 0 to 1, 2, etc.

### NumPy Compatibility
If you see numpy warnings:
```bash
pip uninstall numpy
pip install "numpy<2"
```

## Next Steps

1. **Start AI Worker**: `cd ai_worker && python worker.py worker fight`
2. **Start Dashboard**: `cd dashboard && npm install && npm run dev`
3. **Configure LLM** (optional): Set `LLM_API_BASE`, `LLM_API_KEY`, `LLM_MODEL` in `.env`

## Event Types Supported

- `fight` - Fight/violence detection
- `gate_accident` - Gate accident detection
- `intrusion` - Unauthorized entry
- `abandoned_object` - Abandoned baggage
- `fire_smoke` - Fire/smoke detection
- `exam_malpractice` - Exam cheating detection

## Notes

- Backend runs on port 8000 by default
- WebSocket connections are maintained for real-time alerts
- Incidents are stored in-memory (use Redis/DB for production)
- Camera feed uses webcam index 0 by default
- PDF reports include incident summary and priority

---
**Status:** ✅ All issues resolved and documented
**Last Updated:** 2025
