import socket
import threading
import tkinter as tk
from tkinter import filedialog, simpledialog, ttk
from datetime import datetime
from PIL import Image, ImageTk
import io
import os
import time

HOST = "127.0.0.1"
PORT = 5050

END_TEXT = b"<END_TEXT>"
END_IMAGE = b"<END_IMAGE>"
END_FILE = b"<END_FILE>"
CHUNK_SIZE = 4096

os.makedirs("received_files", exist_ok=True)

client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
client.connect((HOST, PORT))

root = tk.Tk()
root.title("Python Chat App")
root.geometry("650x720")
root.configure(bg="#ECE5DD")

name = simpledialog.askstring("Name", "Enter your name:", parent=root)
if not name:
    name = "Unknown"

hd_mode = tk.BooleanVar()


def current_time():
    return datetime.now().strftime("%I:%M %p")


def add_text_message(message, side):
    container = tk.Frame(chat_frame, bg="#ECE5DD")

    bubble = tk.Label(
        container,
        text=message,
        bg="#DCF8C6" if side == "right" else "#FFFFFF",
        fg="black",
        padx=12,
        pady=7,
        wraplength=360,
        justify="left",
        font=("Arial", 11)
    )

    time_label = tk.Label(
        container,
        text=current_time(),
        bg="#ECE5DD",
        fg="gray",
        font=("Arial", 8)
    )

    if side == "right":
        bubble.pack(anchor="e")
        time_label.pack(anchor="e", padx=5)
        container.pack(anchor="e", pady=5, padx=10)
    else:
        bubble.pack(anchor="w")
        time_label.pack(anchor="w", padx=5)
        container.pack(anchor="w", pady=5, padx=10)

    canvas.update_idletasks()
    canvas.yview_moveto(1)


def add_image_message(photo, side):
    container = tk.Frame(chat_frame, bg="#ECE5DD")

    label = tk.Label(container, image=photo, bg="#ECE5DD")
    label.image = photo

    time_label = tk.Label(
        container,
        text=current_time(),
        bg="#ECE5DD",
        fg="gray",
        font=("Arial", 8)
    )

    if side == "right":
        label.pack(anchor="e")
        time_label.pack(anchor="e", padx=5)
        container.pack(anchor="e", pady=5, padx=10)
    else:
        label.pack(anchor="w")
        time_label.pack(anchor="w", padx=5)
        container.pack(anchor="w", pady=5, padx=10)

    canvas.update_idletasks()
    canvas.yview_moveto(1)


def send_message():
    message = entry.get().strip()
    if message == "":
        return

    full_message = f"{name}: {message}"
    packet = b"TEXT|" + full_message.encode("utf-8") + END_TEXT

    try:
        client.sendall(packet)
        add_text_message(full_message, "right")
        entry.delete(0, tk.END)
    except:
        status_label.config(text="Disconnected", fg="red")


def send_image():
    file_path = filedialog.askopenfilename(
        filetypes=[("Images", "*.png *.jpg *.jpeg")]
    )

    if not file_path:
        return

    try:
        original_image = Image.open(file_path)

        if hd_mode.get():
            with open(file_path, "rb") as f:
                image_data = f.read()
        else:
            img = original_image.copy()
            img.thumbnail((700, 700))

            buffer = io.BytesIO()
            img.convert("RGB").save(buffer, format="JPEG", quality=35)
            image_data = buffer.getvalue()

        client.sendall(b"IMAGE|" + image_data + END_IMAGE)

        preview = original_image.copy()
        preview.thumbnail((220, 220))
        photo = ImageTk.PhotoImage(preview)
        add_image_message(photo, "right")

    except Exception as e:
        add_text_message(f"Image error: {e}", "right")


def send_file_thread(file_path):
    try:
        filename = os.path.basename(file_path)

        progress_bar.start(10)
        status_label.config(text=f"Sending {filename}...", fg="orange")

        header = b"FILE|" + filename.encode("utf-8") + b"|"
        client.sendall(header)

        with open(file_path, "rb") as f:
            while True:
                chunk = f.read(CHUNK_SIZE)

                if not chunk:
                    break

                client.sendall(chunk)
                time.sleep(0.001)

        client.sendall(END_FILE)

        progress_bar.stop()
        status_label.config(text="Connected", fg="green")
        add_text_message(f"You sent file: {filename}", "right")

    except Exception as e:
        progress_bar.stop()
        status_label.config(text="File sending failed", fg="red")
        add_text_message(f"File error: {e}", "right")


def send_file():
    file_path = filedialog.askopenfilename()

    if not file_path:
        return

    thread = threading.Thread(target=send_file_thread, args=(file_path,))
    thread.daemon = True
    thread.start()


def receive_messages():
    buffer = b""

    while True:
        try:
            data = client.recv(CHUNK_SIZE)

            if not data:
                break

            buffer += data

            while True:
                if buffer.startswith(b"TEXT|") and END_TEXT in buffer:
                    packet, buffer = buffer.split(END_TEXT, 1)
                    text = packet[5:].decode("utf-8")
                    root.after(0, add_text_message, text, "left")

                elif buffer.startswith(b"IMAGE|") and END_IMAGE in buffer:
                    packet, buffer = buffer.split(END_IMAGE, 1)
                    image_data = packet[6:]

                    image = Image.open(io.BytesIO(image_data))
                    image.thumbnail((220, 220))

                    photo = ImageTk.PhotoImage(image)
                    root.after(0, add_image_message, photo, "left")

                elif buffer.startswith(b"FILE|") and END_FILE in buffer:
                    packet, buffer = buffer.split(END_FILE, 1)

                    parts = packet.split(b"|", 2)

                    if len(parts) < 3:
                        break

                    filename = parts[1].decode("utf-8")
                    file_data = parts[2]

                    safe_filename = os.path.basename(filename)
                    save_path = os.path.join("received_files", safe_filename)

                    with open(save_path, "wb") as f:
                        f.write(file_data)

                    root.after(
                        0,
                        add_text_message,
                        f"Received file: {safe_filename}",
                        "left"
                    )

                else:
                    break

        except:
            root.after(0, status_label.config, {"text": "Disconnected", "fg": "red"})
            break


def mouse_scroll(event):
    canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")


header = tk.Frame(root, bg="#075E54", height=60)
header.pack(fill="x")

title = tk.Label(
    header,
    text="Python Chat App",
    bg="#075E54",
    fg="white",
    font=("Arial", 16, "bold")
)
title.pack(pady=15)

main_frame = tk.Frame(root, bg="#ECE5DD")
main_frame.pack(side="top", fill="both", expand=True)

canvas = tk.Canvas(main_frame, bg="#ECE5DD", highlightthickness=0)
canvas.pack(side="left", fill="both", expand=True)

scrollbar = tk.Scrollbar(main_frame, command=canvas.yview)
scrollbar.pack(side="right", fill="y")

canvas.configure(yscrollcommand=scrollbar.set)

chat_frame = tk.Frame(canvas, bg="#ECE5DD")
canvas_window = canvas.create_window((0, 0), window=chat_frame, anchor="nw")


def resize_chat_frame(event):
    canvas.itemconfig(canvas_window, width=event.width)


canvas.bind("<Configure>", resize_chat_frame)

chat_frame.bind(
    "<Configure>",
    lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
)

canvas.bind_all("<MouseWheel>", mouse_scroll)

status_label = tk.Label(
    root,
    text="Connected",
    bg="#ECE5DD",
    fg="green",
    font=("Arial", 9)
)
status_label.pack(side="bottom", pady=2)

progress_bar = ttk.Progressbar(root, mode="indeterminate")
progress_bar.pack(side="bottom", fill="x", padx=10, pady=3)

bottom_frame = tk.Frame(root, bg="#D9D9D9")
bottom_frame.pack(side="bottom", fill="x")

entry = tk.Entry(bottom_frame, font=("Arial", 12))
entry.pack(side="left", fill="x", expand=True, padx=8, pady=10, ipady=5)

send_button = tk.Button(bottom_frame, text="Send", command=send_message)
send_button.pack(side="left", padx=4)

image_button = tk.Button(bottom_frame, text="Image", command=send_image)
image_button.pack(side="left", padx=4)

file_button = tk.Button(bottom_frame, text="File", command=send_file)
file_button.pack(side="left", padx=4)

hd_check = tk.Checkbutton(
    bottom_frame,
    text="HD",
    variable=hd_mode,
    bg="#D9D9D9"
)
hd_check.pack(side="left", padx=4)

entry.bind("<Return>", lambda event: send_message())

receive_thread = threading.Thread(target=receive_messages)
receive_thread.daemon = True
receive_thread.start()

root.mainloop()