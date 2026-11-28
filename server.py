#server
import socket
import threading

clients = []
lock = threading.Lock()

def broadcast(data):
    with lock:
        for client in clients[:]:
            try:
                client.sendall(data)
            except:
                clients.remove(client)

def handle_client(client):
    while True:
        try:
            data = client.recv(4096)
            if not data:
                break
            broadcast(data)
        except:
            break

    with lock:
        if client in clients:
            clients.remove(client)
    client.close()

server = socket.socket()
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind(("0.0.0.0", 8080))
server.listen()

while True:
    client, addr = server.accept()
    with lock:
        clients.append(client)
    threading.Thread(target=handle_client, args=(client,), daemon=True).start()