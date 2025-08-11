#!/usr/bin/env python
"""Test script for project world WebSocket functionality."""

import asyncio
import json
import websockets
from uuid import UUID

# Test configuration
API_BASE = "http://localhost:3001"
WS_BASE = "ws://localhost:3001"
TEST_PROJECT_ID = "550e8400-e29b-41d4-a716-446655440000"  # Replace with actual project ID


async def test_websocket_connection():
    """Test WebSocket connection and message flow."""
    
    uri = f"{WS_BASE}/ws/projects/{TEST_PROJECT_ID}/world"
    
    print(f"Connecting to {uri}...")
    
    try:
        async with websockets.connect(uri) as websocket:
            print("✓ Connected successfully")
            
            # Test 1: Request initial state
            print("\nTest 1: Requesting world state...")
            await websocket.send(json.dumps({
                "type": "request_state"
            }))
            
            response = await websocket.recv()
            data = json.loads(response)
            print(f"✓ Received response: {data['type']}")
            
            # Test 2: Request metrics
            print("\nTest 2: Requesting metrics...")
            await websocket.send(json.dumps({
                "type": "request_metrics"
            }))
            
            response = await websocket.recv()
            data = json.loads(response)
            print(f"✓ Received response: {data['type']}")
            
            # Test 3: Send control command
            print("\nTest 3: Sending control command (initialize)...")
            await websocket.send(json.dumps({
                "type": "control",
                "command": "initialize"
            }))
            
            response = await websocket.recv()
            data = json.loads(response)
            print(f"✓ Received response: {data['type']}")
            
            # Test 4: Listen for periodic updates
            print("\nTest 4: Listening for periodic updates (10 seconds)...")
            start_time = asyncio.get_event_loop().time()
            update_count = 0
            
            while asyncio.get_event_loop().time() - start_time < 10:
                try:
                    response = await asyncio.wait_for(websocket.recv(), timeout=1.0)
                    data = json.loads(response)
                    update_count += 1
                    print(f"  Update {update_count}: {data['type']}")
                except asyncio.TimeoutError:
                    continue
            
            print(f"✓ Received {update_count} updates")
            
            print("\n✅ All tests passed!")
            
    except websockets.exceptions.WebSocketException as e:
        print(f"❌ WebSocket error: {e}")
    except Exception as e:
        print(f"❌ Error: {e}")


if __name__ == "__main__":
    print("Project World WebSocket Test")
    print("=" * 40)
    print("\nNote: Make sure the backend is running and update TEST_PROJECT_ID")
    print("with an actual project ID from your database.\n")
    
    asyncio.run(test_websocket_connection())