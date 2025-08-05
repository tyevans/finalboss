#!/usr/bin/env python3
"""
Test script for WebSocket chat streaming functionality.
"""

import asyncio
import websockets
import json
import uuid
from datetime import datetime


async def test_websocket_chat():
    """Test WebSocket connection and chat streaming."""
    
    # Test configuration
    session_id = "550e8400-e29b-41d4-a716-446655440000"  # Mock UUID
    websocket_url = "ws://localhost:8000/chat/sessions/{}/ws".format(session_id)
    
    print(f"Connecting to WebSocket: {websocket_url}")
    
    try:
        async with websockets.connect(websocket_url) as websocket:
            print("✅ WebSocket connection established")
            
            # Send a test message
            test_message = {
                "type": "chat_message",
                "data": {
                    "session_id": session_id,
                    "message": "Hello, this is a test message for streaming.",
                    "temperature": 0.7,
                    "max_tokens": 100,
                    "include_memory": True,
                    "stream": True
                }
            }
            
            print(f"📤 Sending message: {test_message['data']['message']}")
            await websocket.send(json.dumps(test_message))
            
            # Listen for responses
            response_count = 0
            full_response = ""
            
            async for message in websocket:
                try:
                    data = json.loads(message)
                    event_type = data.get("event_type", "unknown")
                    
                    print(f"📥 Received event: {event_type}")
                    
                    if event_type == "message_chunk":
                        chunk = data.get("chunk", "")
                        full_response += chunk
                        print(f"   Chunk #{data.get('sequence', '?')}: '{chunk}'")
                        
                    elif event_type == "message_complete":
                        print(f"✅ Message completed!")
                        print(f"   Full response: {data.get('full_content', '')}")
                        print(f"   Tokens used: {data.get('tokens_used', 'N/A')}")
                        print(f"   Cost: ${data.get('cost', 'N/A')}")
                        break
                        
                    elif event_type == "message_error":
                        print(f"❌ Error: {data.get('error_message', 'Unknown error')}")
                        break
                        
                    elif event_type == "typing_start":
                        print("⌨️  Agent is typing...")
                        
                    elif event_type == "typing_stop":
                        print("⏹️  Agent stopped typing")
                        
                    elif event_type == "heartbeat":
                        print("💓 Heartbeat received")
                        
                    else:
                        print(f"   Data: {data}")
                    
                    response_count += 1
                    
                    # Safety limit
                    if response_count > 50:
                        print("⚠️  Reached response limit, breaking")
                        break
                        
                except json.JSONDecodeError as e:
                    print(f"❌ JSON decode error: {e}")
                    print(f"   Raw message: {message}")
                    
    except websockets.exceptions.ConnectionClosed as e:
        print(f"❌ WebSocket connection closed: {e}")
    except Exception as e:
        print(f"❌ Error: {e}")


async def test_heartbeat():
    """Test heartbeat functionality."""
    session_id = "550e8400-e29b-41d4-a716-446655440000"
    websocket_url = f"ws://localhost:8000/chat/sessions/{session_id}/ws"
    
    print(f"Testing heartbeat on: {websocket_url}")
    
    try:
        async with websockets.connect(websocket_url) as websocket:
            print("✅ WebSocket connection established for heartbeat test")
            
            # Send heartbeat
            heartbeat_message = {
                "type": "heartbeat",
                "timestamp": datetime.now().isoformat()
            }
            
            print("📤 Sending heartbeat")
            await websocket.send(json.dumps(heartbeat_message))
            
            # Wait for heartbeat response
            message = await websocket.recv()
            data = json.loads(message)
            
            print(f"📥 Heartbeat response: {data}")
            
            if data.get("event_type") == "heartbeat":
                print("✅ Heartbeat test passed")
            else:
                print("❌ Unexpected heartbeat response")
                
    except Exception as e:
        print(f"❌ Heartbeat test error: {e}")


if __name__ == "__main__":
    print("🚀 Starting WebSocket tests...")
    print("=" * 50)
    
    # Test basic connection and chat
    print("\n1. Testing chat message streaming...")
    asyncio.run(test_websocket_chat())
    
    print("\n" + "=" * 50)
    
    # Test heartbeat
    print("\n2. Testing heartbeat...")
    asyncio.run(test_heartbeat())
    
    print("\n✅ WebSocket tests completed!")
