import sys
import socket
import threading
from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QTextEdit, QLineEdit,
    QPushButton, QLabel, QHBoxLayout, QMessageBox, QInputDialog
)


class ReceiverThread(threading.Thread):
    def __init__(self, sock, callback):
        super().__init__(daemon=True)
        self.sock = sock
        self.callback = callback
        self.running = True

    def run(self):
        while self.running:
            try:
                data = self.sock.recv(1024)
                if not data:
                    self.callback("Connection closed by the other client", "system")
                    break
                self.callback(data.decode(), "other")
            except Exception as e:
                self.callback(f"Receive error: {e}", "system")
                break

class ChatClient(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("MiniChat 2P2")
        self.setGeometry(500, 200, 500, 400)

        layout = QVBoxLayout()
        self.status_label = QLabel("Status: Not connected")
        layout.addWidget(self.status_label)

        self.chat_area = QTextEdit()
        self.chat_area.setReadOnly(True)
        layout.addWidget(self.chat_area)

        self.input_line = QLineEdit()
        layout.addWidget(self.input_line)

        h_layout = QHBoxLayout()
        self.send_button = QPushButton("Send")
        self.connect_host_button = QPushButton("Start Host")
        self.connect_guest_button = QPushButton("Join as Guest")
        h_layout.addWidget(self.send_button)
        h_layout.addWidget(self.connect_host_button)
        h_layout.addWidget(self.connect_guest_button)
        layout.addLayout(h_layout)

        self.setLayout(layout)

        
        self.send_button.clicked.connect(self.send_message)
        self.connect_host_button.clicked.connect(self.start_host)
        self.connect_guest_button.clicked.connect(self.start_guest)

        self.username = ""
        self.sock = None
        self.receiver_thread = None

    def start_receiver(self):
        self.receiver_thread = ReceiverThread(self.sock, self.append_chat)
        self.receiver_thread.start()

    def send_message(self):
        if self.sock:
            msg = self.input_line.text().strip()
            if msg == "":
                return
            if msg.lower() == "quit":
                try:
                    self.sock.send("quit".encode())
                    self.sock.close()
                except:
                    pass
                self.append_chat("You logged out", "system")
                self.sock = None
            else:
                self.append_chat(msg, "me")
                try:
                    self.sock.send(msg.encode())
                except Exception as e:
                    self.append_chat(f"Send error: {e}", "system")
            self.input_line.clear()

    def append_chat(self, message, sender="me"):
        if sender == "me":
            html = f'''
            <div style="text-align: right; margin: 10px 0;">
                <span style="
                    background-color: #0084ff; 
                    color: white; 
                    padding: 10px 14px; 
                    border-radius: 18px; 
                    display: inline-block;
                    max-width: 70%;
                    word-wrap: break-word;">
                    {message}
                </span>
            </div>
            '''
        elif sender == "other":
            html = f'''
            <div style="text-align: left; margin: 10px 0;">
                <span style="
                    background-color: #e4e6eb; 
                    color: black; 
                    padding: 10px 14px; 
                    border-radius: 18px; 
                    display: inline-block;
                    max-width: 70%;
                    word-wrap: break-word;">
                    {message}
                </span>
            </div>
            '''
        else:  
            html = f'''
            <div style="text-align: center; color: red; margin: 10px 0;">
                {message}
            </div>
            '''
        self.chat_area.append(html)


    def start_host(self):
        self.username, ok = self.get_text("Username:", "Enter your username:")
        if not ok:
            return
        host, ok = self.get_text("Server IP:", "Enter Server IP:")
        if not ok:
            return
        port, ok = self.get_text("Server Port:", "Enter Port:", int)
        if not ok:
            return

        server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            server_sock.bind((host, port))
            server_sock.listen(1)
            self.status_label.setText(f"Waiting for client on {host}:{port}...")
        except OSError:
            QMessageBox.warning(self, "Error", "Server is already running or port in use")
            return

        def accept_client():
            client_sock, addr = server_sock.accept()
            self.sock = client_sock
            self.status_label.setText(f"Connected with {addr}")
            self.start_receiver()
            server_sock.close()

        threading.Thread(target=accept_client, daemon=True).start()

    
    def start_guest(self):
        self.username, ok = self.get_text("Username:", "Enter your username:")
        if not ok:
            return
        host, ok = self.get_text("Host IP:", "Enter Host IP:")
        if not ok:
            return
        port, ok = self.get_text("Host Port:", "Enter Port:", int)
        if not ok:
            return

        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            self.sock.connect((host, port))
            self.status_label.setText(f"Connected to server {host}:{port}")
            self.start_receiver()
        except Exception as e:
            QMessageBox.warning(self, "Connection Error", str(e))

    
    def get_text(self, title, label, input_type=str):
        text, ok = QInputDialog.getText(self, title, label)
        if ok and input_type == int:
            try:
                return int(text), ok
            except:
                QMessageBox.warning(self, "Input Error", "Please enter a valid number")
                return None, False
        return text, ok

if __name__ == "__main__":
    app = QApplication(sys.argv)
    chat = ChatClient()
    chat.show()
    sys.exit(app.exec())
