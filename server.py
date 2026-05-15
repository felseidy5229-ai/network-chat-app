import socket
import threading
import os

HOST = "0.0.0.0"
PORT = int(os.environ.get("PORT", 5050))

clients = []

server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

server.bind((HOST, PORT))
server.listen()

print("Server is running...")
print(f"Listening on {HOST}:{PORT}")


def broadcast(data, sender_client):
    disconnected_clients = []

    for client in clients:
        if client != sender_client:
            try:
                client.sendall(data)
            except:
                disconnected_clients.append(client)

    for client in disconnected_clients:
        if client in clients:
            clients.remove(client)
        client.close()


def handle_client(client):
    while True:
        try:
            data = client.recv(4096)

            if not data:
                break

            broadcast(data, client)

        except:
            break

    if client in clients:
        clients.remove(client)

    client.close()


while True:
    client, address = server.accept()
    print(f"New connection from {address}")

    clients.append(client)

    thread = threading.Thread(target=handle_client, args=(client,))
    thread.daemon = True
    thread.start()