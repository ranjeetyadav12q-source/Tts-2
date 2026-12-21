import asyncio
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response
import edge_tts

app = FastAPI()


@app.get("/")
@app.get("/api/index")
async def health():
    return {"status": "ok", "service": "vercel-tts-worker"}


async def _synthesize(text: str, voice: str, rate: str, pitch: str) -> bytes:
    comm = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch)
    stream = comm.stream().__aiter__()
    buf = bytearray()
    try:
        while True:
            try:
                chunk = await asyncio.wait_for(stream.__anext__(), timeout=20)
            except StopAsyncIteration:
                break
            if chunk["type"] == "audio":
                buf.extend(chunk["data"])
    finally:
        try:
            await asyncio.wait_for(stream.aclose(), timeout=3.0)
        except Exception:
            pass
    return bytes(buf)


@app.post("/")
@app.post("/api/index")
async def generate_tts(request: Request):
    try:
        body = await request.json()
    except Exception:
        return JSONResponse({"error": "Invalid JSON"}, status_code=400)

    text = str(body.get("text", "")).strip()
    voice = str(body.get("voice", "hi-IN-MadhurNeural"))
    rate = str(body.get("rate", "+0%"))
    pitch = str(body.get("pitch", "+0Hz"))

    if not text:
        return JSONResponse({"error": "Empty text"}, status_code=400)

    try:
        audio = await asyncio.wait_for(_synthesize(text, voice, rate, pitch), timeout=50)
        if len(audio) <= 100:
            return JSONResponse({"error": "EmptyAudio"}, status_code=503)
        return Response(content=audio, media_type="audio/mpeg")
    except asyncio.TimeoutError:
        return JSONResponse({"error": "Timeout"}, status_code=503)
    except Exception as err:
        return JSONResponse({"error": str(err)[:180]}, status_code=503)
