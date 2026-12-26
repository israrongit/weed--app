r"""Run the weed app with waitress, a real server instead of Flask's debug server (lesson 18).

From the weed-app folder:
    .venv\Scripts\python.exe web\serve.py        → only this computer:  http://127.0.0.1:8080
    .venv\Scripts\python.exe web\serve.py lan    → every device on your Wi-Fi (home network only!)
Stop it with Ctrl + C.

app.py is not changed: `python web\app.py` still starts the debug server for learning.
"""

import socket
import sys

from waitress import serve

from app import app, set_up_logging   # the same Flask app as always. Importing doesn't start the debug
                         # server: app.run() only runs when app.py is started directly.

PORT = 8080              # a "door number" on the computer. Debug server = 5000, this one = 8080.


def wifi_address():
    """This computer's address on the local network, e.g. 192.168.1.23.

    Trick: "connecting" a UDP socket sends no data, but makes Windows choose the network
    card it would use to go out. That card's address is the one other devices can reach.
    """
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except OSError:
        return "unknown (are you connected to Wi-Fi?)"
    finally:
        s.close()


if __name__ == "__main__":
    if "lan" in sys.argv:
        host = "0.0.0.0"         # listen on ALL network cards → reachable from your Wi-Fi
        print(f"On your phone (same Wi-Fi), open: http://{wifi_address()}:{PORT}")
        print("Anyone on this Wi-Fi can open the login page (lesson 22). Home network only!")
    else:
        host = "127.0.0.1"       # "localhost": only this computer can connect
        print(f"Open: http://127.0.0.1:{PORT}")

    set_up_logging()         # lesson 29: write the app's diary to logs/app.log
    # threads=4: up to 4 visitors are handled at the same time
    serve(app, host=host, port=PORT, threads=4)
