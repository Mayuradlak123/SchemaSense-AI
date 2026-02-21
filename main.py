from pathlib import Path
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
import json
import os

from api.routes import connection, agent, pages
from api.core.e2e_security import decrypt_data, encrypt_data
from core.logger import logger

app = FastAPI(
    title="SchemaSense AI",
    description="AI-powered multi-database schema analyzer and query generator",
    version="1.0.0",
)

# ─── Global Validation Error Logger ───────────────────────────
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    # Log the detailed Pydantic errors
    logger.error(f"❌ Validation Error for {request.url.path}: {exc.errors()}")
    # Return as plain dict; the middleware will encrypt it automatically
    return JSONResponse(
        status_code=422,
        content={"success": False, "detail": exc.errors(), "message": "Validation failed"}
    )

# ─── Encryption Middleware ────────────────────────────────────
@app.middleware("http")
async def encryption_middleware(request: Request, call_next):
    path = request.url.path
    if not path.startswith("/api") or path == "/api/handshake":
        return await call_next(request)

    # 1. Decrypt Request Body
    if request.method in ["POST", "PUT"]:
        try:
            body = await request.body()
            if body:
                payload = json.loads(body)
                if isinstance(payload, dict) and "cipher" in payload and "iv" in payload:
                    try:
                        decrypted_payload = decrypt_data(payload)
                        logger.info(f"🔐 Decrypted {request.method} {path}")
                        # logger.debug(f"Payload keys: {list(decrypted_payload.keys())}")
                        
                        new_body_bytes = json.dumps(decrypted_payload).encode()
                        
                        # Replace the body in the request object so downstream sees the decrypted version
                        # Starlette stores the body in _body once it's read
                        request._body = new_body_bytes
                        
                        # Also replace _receive for anything that reads the stream directly
                        async def receive():
                            return {"type": "http.request", "body": new_body_bytes}
                        request._receive = receive
                        
                        # Update Content-Length header
                        headers = dict(request.headers)
                        headers["content-length"] = str(len(new_body_bytes))
                        # We can't directly mutate request.headers as it's immutable
                        # But we can update the scope
                        scope = request.scope
                        new_headers = []
                        for k, v in scope["headers"]:
                            if k.lower() == b"content-length":
                                new_headers.append((b"content-length", str(len(new_body_bytes)).encode()))
                            else:
                                new_headers.append((k, v))
                        scope["headers"] = new_headers
                        
                    except Exception as de:
                        logger.error(f"❌ Decryption failed for {path}: {str(de)}")
        except Exception as e:
            logger.error(f"❌ Error processing body in middleware: {str(e)}")

    # 2. Process Request
    try:
        response = await call_next(request)
    except Exception as e:
        logger.error(f"❌ Server Error in {path}: {str(e)}")
        # If it crashes, return a 500 JSON that gets encrypted below
        response = JSONResponse(status_code=500, content={"success": False, "message": str(e)})

    # 3. Encrypt Response Body (only for JSON)
    path = request.url.path
    if response.headers.get("content-type") == "application/json" and path != "/api/handshake":
        try:
            # Check if it's already encrypted (should not happen with the fixes above)
            # but for safety let's avoid double encryption
            response_body = b""
            async for chunk in response.body_iterator:
                response_body += chunk
            
            data = json.loads(response_body)
            if not (isinstance(data, dict) and "cipher" in data and "iv" in data):
                encrypted_data = encrypt_data(data)
                return JSONResponse(content=encrypted_data, status_code=response.status_code)
            else:
                # Already encrypted, return as is
                return Response(content=response_body, status_code=response.status_code, media_type="application/json")
        except Exception as e:
            logger.error(f"❌ Response encryption failed: {str(e)}")
            return response

    return response


# ─── Handshake (Get Key) ──────────────────────────────────────
@app.get("/api/handshake")
async def handshake():
    """Returns the encryption key for the client. In a real app, this would be more secure."""
    return {"key": os.getenv("ENCRYPTION_KEY", "")}


# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files
STATIC_DIR = Path(__file__).resolve().parent / "static"
STATIC_DIR.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# Register routers
app.include_router(connection.router)
app.include_router(agent.router)
app.include_router(pages.router)


@app.get("/health")
def health_check():
    return {"status": 200, "success": True, "message": "SchemaSense AI is running 🚀"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
