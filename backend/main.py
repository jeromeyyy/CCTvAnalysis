from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
import uvicorn
import logging
import sys
import os
import io
import cv2
import asyncio
import time
from typing import List, Dict
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(BASE_DIR, "services"))
sys.path.append(os.path.join(BASE_DIR, "..", "event_engine"))
sys.path.append(os.path.join(BASE_DIR, "..", "alert_service"))

from yolo_service import detect_objects
from engine import process_event
from service import trigger_alert

logging.basicConfig(level=logging.INFO)
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

alerts_history = []
incidents = {}
active_alert_clients: List[WebSocket] = []
alert_broadcast_queue: asyncio.Queue = asyncio.Queue()


@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/event")
async def ingest_event(event: Dict):
    result = process_event(event)
    if result.get("incident"):
        alert = trigger_alert(result)
        incident_id = str(event.get("timestamp", time.time()))
        incidents[incident_id] = {"event": event, "alert": alert}
        alerts_history.append({"event": event, "alert": alert})
        await alert_broadcast_queue.put({"event": event, "alert": alert})
        return {"incident": True, "alert": alert, "incident_id": incident_id}
    return {"incident": False}

@app.get("/detect")
async def detect():
    detections = detect_objects()
    if not detections:
        return {"incident": False, "message": "No object detected"}
    results = []
    for event in detections:
        result = process_event(event)
        if result.get("incident"):
            alert = trigger_alert(result)
            incident_id = str(event["timestamp"])
            incidents[incident_id] = {"event": event, "alert": alert}
            alerts_history.append({"event": event, "alert": alert})
            await alert_broadcast_queue.put({"event": event, "alert": alert})
            results.append({"incident": True, "alert": alert})
    return results

@app.websocket("/ws/alerts")
async def websocket_alerts(websocket: WebSocket):
    await websocket.accept()
    active_alert_clients.append(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        active_alert_clients.remove(websocket)

@app.get("/incident/{incident_id}/summary")
def get_incident_summary(incident_id: str):
    incident = incidents.get(incident_id)
    if not incident:
        return {"error": "Incident not found"}
    return {"summary": incident["alert"].get("llm_explanation", "No summary available")}

@app.get("/incident/{incident_id}/pdf")
def get_incident_pdf(incident_id: str):
    incident = incidents.get(incident_id)
    if not incident:
        return {"error": "Incident not found"}
    buffer = io.BytesIO()
    p = canvas.Canvas(buffer, pagesize=letter)
    p.drawString(100, 750, f"Incident Report: {incident_id}")
    p.drawString(100, 730, f"Summary: {incident['alert'].get('summary', 'N/A')}")
    p.drawString(100, 710, f"Priority: {incident['alert'].get('priority', 'N/A')}")
    p.showPage()
    p.save()
    buffer.seek(0)
    return StreamingResponse(buffer, media_type="application/pdf", headers={"Content-Disposition": f"attachment; filename=incident_{incident_id}.pdf"})

def gen_frames():
    cap = cv2.VideoCapture(0)
    while True:
        success, frame = cap.read()
        if not success:
            break
        ret, buffer = cv2.imencode('.jpg', frame)
        frame = buffer.tobytes()
        yield (b'--frame\r\n' b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')
    cap.release()

@app.get("/live_feed")
def live_feed():
    return StreamingResponse(gen_frames(), media_type="multipart/x-mixed-replace; boundary=frame")


async def broadcast_alerts():
    while True:
        alert = await alert_broadcast_queue.get()
        for client in active_alert_clients:
            try:
                await client.send_json(alert)
            except:
                pass

@app.on_event("startup")
async def startup_event():
    asyncio.create_task(broadcast_alerts())

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
