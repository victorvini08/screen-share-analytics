# aiortc video server for receiving shared screen
import asyncio
import os
from aiohttp import web
import pandas as pd
import aiohttp_cors
from aiortc import RTCPeerConnection, RTCSessionDescription, VideoStreamTrack
from aiortc.contrib.media import MediaRecorder
import cv2
import numpy as np
import pytesseract
import video_state

latest_ocr_text = ""
latest_ocr_structured = []
use_ocr = True

async def index(request):
    content = "WebRTC aiortc video receiver running."
    return web.Response(content_type="text/plain", text=content)

async def offer(request):
    params = await request.json()
    offer = RTCSessionDescription(sdp=params["sdp"], type=params["type"])
    pc = RTCPeerConnection()
    print("[WebRTC] RTC peer created and offer received.")
    frame_task = None
    latest_path = os.path.join(os.path.dirname(__file__), "latest_frame.jpg")
    tmp_path = os.path.join(os.path.dirname(__file__), "latest_frame.tmp")
    file_lock = asyncio.Lock()

    @pc.on("track")
    def on_track(track):
        print(f"[WebRTC] Track received: kind={track.kind}")
        if track.kind == "video":
            async def recv_frames():
                global latest_ocr_text, latest_ocr_structured
                min_interval_ms = 500  # save at most ~2 fps
                last_saved_ms = 0
                try:
                    loop = asyncio.get_running_loop()
                    while True:
                        frame = await track.recv()
                        now_ms = int(loop.time() * 1000)
                        if now_ms - last_saved_ms < min_interval_ms:
                            continue
                        # Convert to ndarray
                        img = frame.to_ndarray(format="bgr24")
                        # Encode JPEG
                        ok, buf = cv2.imencode('.jpg', img, [int(cv2.IMWRITE_JPEG_QUALITY), 90])
                        if ok:
                            jpeg_bytes = buf.tobytes()
                            video_state.set_latest_frame_jpeg(jpeg_bytes)
                            # Atomic write: write to temp then replace
                            try:
                                async with file_lock:
                                    with open(tmp_path, 'wb') as f:
                                        f.write(jpeg_bytes)
                                    os.replace(tmp_path, latest_path)
                                last_saved_ms = now_ms
                                # print("[WebRTC] Atomically updated latest_frame.jpg")
                            except OSError as e:
                                print(f"[WebRTC] Error writing frame to disk: {e}")
                        if use_ocr:
                            try:
                                plain_text = pytesseract.image_to_string(img)
                                latest_ocr_text = plain_text
                            except Exception:
                                pass
                except Exception as e:
                    print(f"[WebRTC] recv_frames task error: {type(e).__name__}: {e}")
                finally:
                    print("[WebRTC] recv_frames exiting (track ended or task cancelled)")
            nonlocal frame_task
            if frame_task is None:
                frame_task = asyncio.create_task(recv_frames())

    @pc.on("connectionstatechange")
    async def on_state_change():
        print(f"[WebRTC] connection state: {pc.connectionState}")
        if pc.connectionState in ("failed", "closed", "disconnected"):
            try:
                await pc.close()
            except Exception:
                pass
            if frame_task and not frame_task.done():
                frame_task.cancel()
            for p in (latest_path, tmp_path):
                if os.path.exists(p):
                    try:
                        os.remove(p)
                        print(f"[WebRTC] {os.path.basename(p)} deleted after connection close.")
                    except OSError:
                        pass

    await pc.setRemoteDescription(offer)
    answer = await pc.createAnswer()
    await pc.setLocalDescription(answer)
    print("[WebRTC] Answer created and set. Returning to client.")

    # Return immediately so the browser can setRemoteDescription and start streaming
    return web.json_response({
        "sdp": pc.localDescription.sdp,
        "type": pc.localDescription.type
    })


def create_app():
    app = web.Application()
    app.router.add_get("/", index)
    app.router.add_post("/webrtc/offer", offer)
    cors = aiohttp_cors.setup(app, defaults={
        "*": aiohttp_cors.ResourceOptions(
                allow_credentials=True,
                expose_headers="*",
                allow_headers="*",
            )
    })
    for route in list(app.router.routes()):
        cors.add(route)
    return app

if __name__ == "__main__":
    import signal
    import sys
    
    def _cleanup_on_exit(*args):
        for p in ("latest_frame.jpg", "latest_frame.tmp"):
            path = os.path.join(os.path.dirname(__file__), p)
            if os.path.exists(path):
                try:
                    os.remove(path)
                    print(f"[WebRTC] {p} deleted on process exit.")
                except OSError:
                    pass
        sys.exit(0)

    signal.signal(signal.SIGINT, _cleanup_on_exit)
    signal.signal(signal.SIGTERM, _cleanup_on_exit)
    app = create_app()
    web.run_app(app, port=8081)
