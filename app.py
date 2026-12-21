import asyncio
import os
from aiohttp import web
import edge_tts


async def health(request: web.Request) -> web.Response:
    return web.json_response({"status": "ok", "service": "render-tts-worker"})


async def _synthesize(text: str, voice: str, rate: str, pitch: str) -> bytes:
    comm = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch)
    stream = comm.stream().__aiter__()
    buf = bytearray()
    try:
        while True:
            try:
                chunk = await asyncio.wait_for(stream.__anext__(), timeout=25)
            except StopAsyncIteration:
                break
            if chunk["type"] == "audio":
                buf.extend(chunk["data"])
    finally:
        try:
            await asyncio.wait_for(stream.aclose(), timeout=5.0)
        except Exception:
            pass
    return bytes(buf)


async def generate_tts(request: web.Request) -> web.Response:
    try:
        body = await request.json()
    except Exception:
        return web.json_response({"error": "Invalid JSON"}, status=400)

    text = str(body.get("text", "")).strip()
    voice = str(body.get("voice", "hi-IN-MadhurNeural"))
    rate = str(body.get("rate", "+0%"))
    pitch = str(body.get("pitch", "+0Hz"))

    if not text:
        return web.json_response({"error": "Empty text"}, status=400)

    try:
        audio = await asyncio.wait_for(_synthesize(text, voice, rate, pitch), timeout=90)
        if len(audio) <= 100:
            return web.json_response({"error": "EmptyAudio"}, status=503)
        return web.Response(body=audio, content_type="audio/mpeg")
    except asyncio.TimeoutError:
        print("TTS Error: Timeout")
        return web.json_response({"error": "Timeout"}, status=503)
    except Exception as err:
        print(f"TTS Error: {type(err).__name__}: {err}")
        return web.json_response({"error": str(err)[:180]}, status=503)


app = web.Application(client_max_size=5 * 1024 * 1024)
app.router.add_get("/", health)
app.router.add_post("/", generate_tts)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    web.run_app(app, host="0.0.0.0", port=port)
