#!/usr/bin/env python3
"""Geo distance service for the Rider App.

Run locally:
    python -m venv .venv
    .venv\\Scripts\\activate          (Windows)
    pip install -r requirements.txt
    uvicorn app.main:app --reload --port 8000
"""

def main() -> None:  # pragma: no cover
    import uvicorn

    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)


if __name__ == "__main__":
    main()