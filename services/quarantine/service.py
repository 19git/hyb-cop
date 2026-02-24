#!/usr/bin/env python3
import os
import re
import structlog
from fastapi import FastAPI, HTTPException, Request
import uvicorn

structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer()
    ]
)
logger = structlog.get_logger()

app = FastAPI(title="Quarantine Service", version="0.1.0")

@app.middleware("http")
async def add_correlation_id(request: Request, call_next):
    correlation_id = request.headers.get("X-Correlation-ID", "unknown")
    logger.bind(correlation_id=correlation_id)
    response = await call_next(request)
    response.headers["X-Correlation-ID"] = correlation_id
    return response

def scan_for_threats(text: str) -> dict:
    threats = []
    
    sql_patterns = [
        r"'\s*OR\s*'1'='1",
        r"'\s*--",
        r"UNION\s+SELECT",
        r"DROP\s+TABLE",
        r"INSERT\s+INTO",
        r"DELETE\s+FROM"
    ]
    
    for pattern in sql_patterns:
        if re.search(pattern, text, re.IGNORECASE):
            threats.append({"type": "sql_injection", "pattern": pattern})
    
    xss_patterns = [
        r"<script>",
        r"javascript:",
        r"onerror=",
        r"onload=",
        r"alert\("
    ]
    
    for pattern in xss_patterns:
        if re.search(pattern, text, re.IGNORECASE):
            threats.append({"type": "xss", "pattern": pattern})
    
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    if re.search(email_pattern, text):
        threats.append({"type": "pii", "subtype": "email"})
    
    credit_card_pattern = r'\b\d{4}[- ]?\d{4}[- ]?\d{4}[- ]?\d{4}\b'
    if re.search(credit_card_pattern, text):
        threats.append({"type": "pii", "subtype": "credit_card"})
    
    return {
        "has_threats": len(threats) > 0,
        "threats": threats,
        "text_length": len(text)
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "quarantine"}

@app.get("/ready")
async def readiness_check():
    return {"status": "ready"}

@app.post("/v1/scan")
async def scan_text(request: Request, payload: dict):
    text = payload.get("text", "")
    if not text:
        logger.warning("empty_text_received")
        raise HTTPException(status_code=400, detail="text field required")
    
    scan_result = scan_for_threats(text)
    
    logger.info(
        "scan_completed",
        has_threats=scan_result["has_threats"],
        text_length=scan_result["text_length"],
        threat_count=len(scan_result["threats"])
    )
    
    return {
        "request_id": request.headers.get("X-Correlation-ID"),
        "scan_result": scan_result,
        "action": "blocked" if scan_result["has_threats"] else "allowed"
    }

if __name__ == "__main__":
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run(app, host="0.0.0.0", port=8000)
