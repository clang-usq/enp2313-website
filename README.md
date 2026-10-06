# E13A ENP2313 Project

A simple local dev server using Python and FastAPI, for use with PyTorch and Torchvision

## Run locally

Install Python >3.13, then run from the repository folder using:

```powershell
cd enp2313-project
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\fastapi.exe dev main.py
```

Open http://127.0.0.1:8000/home to view the website.

## Files

- `enp2313-project/main.py`: web server and routes.
- `enp2313-project/views/`: HTML pages.
- `enp2313-project/static/`: CSS, JavaScript, and images, served at `/static`.

Press `Ctrl+C` to stop the server.
