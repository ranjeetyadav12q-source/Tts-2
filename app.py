from fastapi import FastAPI, Response
from pydantic import BaseModel
import edge_tts

app = FastAPI()

class TTSRequest(BaseModel):
    text: str
    voice: str = "hi-IN-MadhurNeural"
    rate: str = "+0%"
    pitch: str = "+0Hz"

@app.get("/")
async def health():
    return {"status": "ok", "service": "render-edge-tts-worker"}

@app.post("/")
async def generate_tts(req: TTSRequest):
    communicate = edge_tts.Communicate(
        req.text,
        req.voice,
        rate=req.rate,
        pitch=req.pitch
    )
    buf = bytearray()
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            buf.extend(chunk["data"])
    if len(buf) <= 100:
        return Response(content=b"", status_code=500)
    return Response(content=bytes(buf), media_type="audio/mpeg")
