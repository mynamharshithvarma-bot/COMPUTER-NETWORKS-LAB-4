import socket
import json
import struct
import os

HOST = input("Enter Server IP Address: ").strip()
PORT = 5000
BUFFER_SIZE = 4096

os.makedirs("downloads", exist_ok=True)


def send_json(sock, data):
    message = json.dumps(data).encode("utf-8")
    sock.sendall(struct.pack("!I", len(message)) + message)


def receive_exact(sock, size):
    data = b""

    while len(data) < size:
        chunk = sock.recv(min(BUFFER_SIZE, size - len(data)))

        if not chunk:
            raise ConnectionError("Server disconnected")

        data += chunk

    return data


def receive_json(sock):
    size = struct.unpack("!I", receive_exact(sock, 4))[0]
    return json.loads(receive_exact(sock, size))


# 1. SEND TEXT
def send_text():
    message = input("Enter text message: ")

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.connect((HOST, PORT))

        send_json(s, {
            "action": "text",
            "message": message
        })

        response = receive_json(s)
        print(response["message"])


# 2. UPLOAD FILE
def upload_file():
    path = input("Enter file path: ").strip().strip('"')

    if not os.path.isfile(path):
        print("File not found!")
        return

    filename = os.path.basename(path)
    size = os.path.getsize(path)

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.connect((HOST, PORT))

        send_json(s, {
            "action": "upload",
            "filename": filename,
            "size": size
        })

        response = receive_json(s)

        if response["status"] != "ready":
            print(response["message"])
            return

        with open(path, "rb") as file:
            while True:
                chunk = file.read(BUFFER_SIZE)

                if not chunk:
                    break

                s.sendall(chunk)

        response = receive_json(s)
        print(response["message"])


# 3. DOWNLOAD FILE
def download_file():
    filename = input("Enter filename to download: ").strip()

    if not filename or filename in (".", "..") or os.path.basename(filename) != filename:
        print("Invalid filename!")
        return

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.connect((HOST, PORT))

        send_json(s, {
            "action": "download",
            "filename": filename
        })

        response = receive_json(s)

        if response["status"] != "success":
            print(response["message"])
            return

        size = response["size"]
        save_path = os.path.join("downloads", filename)
        temp_path = save_path + ".part"

        try:
            with open(temp_path, "wb") as file:
                remaining = size

                while remaining > 0:
                    chunk = s.recv(min(BUFFER_SIZE, remaining))

                    if not chunk:
                        raise ConnectionError("Download interrupted")

                    file.write(chunk)
                    remaining -= len(chunk)

            os.replace(temp_path, save_path)

        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)

        print("File downloaded successfully!")
        print("Saved location:", save_path)


# MAIN MENU
while True:
    print("\n================================")
    print("       TCP FILE SHARING")
    print("================================")
    print("1. Send Text Message")
    print("2. Upload File")
    print("3. Download File")
    print("4. Exit")
    print("================================")

    choice = input("Enter your choice: ")

    try:
        if choice == "1":
            send_text()

        elif choice == "2":
            upload_file()

        elif choice == "3":
            download_file()

        elif choice == "4":
            print("Client disconnected!")
            break

        else:
            print("Invalid choice!")

    except (OSError, ConnectionError, ValueError) as error:
        print("Error:", error)