"""Khởi động ứng dụng Flask trên máy cục bộ."""
import os

from backend.application import create_app


if __name__ == "__main__":
    create_app().run(host=os.environ.get("NVQS_HOST", "127.0.0.1"),
                     port=int(os.environ.get("NVQS_PORT", "5000")),
                     debug=os.environ.get("NVQS_DEBUG") == "1")
