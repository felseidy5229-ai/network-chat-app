import asyncio
import os
import websockets

connected_clients = set()


async def handle_client(websocket):
    connected_clients.add(websocket)
    print("New client connected")

    try:
        async for message in websocket:
            disconnected = []

            for client in connected_clients:
                if client != websocket:
                    try:
                        await client.send(message)
                    except:
                        disconnected.append(client)

            for client in disconnected:
                connected_clients.discard(client)

    except:
        pass

    finally:
        connected_clients.discard(websocket)
        print("Client disconnected")


async def main():
    port = int(os.environ.get("PORT", 10000))

    async with websockets.serve(handle_client, "0.0.0.0", port, max_size=None):
        print(f"WebSocket server running on 0.0.0.0:{port}")
        await asyncio.Future()


asyncio.run(main())