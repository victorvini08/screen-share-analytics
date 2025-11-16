import asyncio
import sys
import os
import pytest
from aiohttp import web

# Ensure parent backend directory is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import webrtc_video_server

@pytest.mark.asyncio
async def test_app_index(aiohttp_client):
    client = await aiohttp_client(webrtc_video_server.create_app())
    resp = await client.get("/")
    assert resp.status == 200
    body = await resp.text()
    assert "WebRTC aiortc video receiver" in body

@pytest.mark.asyncio
async def test_offer_accepts_dummy(aiohttp_client):
    client = await aiohttp_client(webrtc_video_server.create_app())
    # Minimal dummy offer (not a real SDP)
    dummy_offer = {"sdp": "v=0", "type": "offer"}
    resp = await client.post("/webrtc/offer", json=dummy_offer)
    assert resp.status == 200
    data = await resp.json()
    assert "sdp" in data
    assert "type" in data
