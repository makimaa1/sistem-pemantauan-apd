"""
Script peluncur server Sistem Pemantauan APD.
Menangani sinyal interupsi (Ctrl+C) secara bersih dan cepat di Windows.
"""

import sys
import uvicorn

if __name__ == "__main__":
    try:
        uvicorn.run(
            "app.main:app",
            host="127.0.0.1",
            port=8000,
            reload=True,
            timeout_graceful_shutdown=1,
        )
    except KeyboardInterrupt:
        print("\n[INFO] Server dimatikan secara bersih.")
        sys.exit(0)

