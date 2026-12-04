"""Windows portable entry point; no install or automatic network activity."""
from app.main import run

if __name__ == "__main__":
    print("OKhe synthetic test edition")
    print("Open http://127.0.0.1:8000 in your browser. Ctrl+C stops the service.")
    run()
