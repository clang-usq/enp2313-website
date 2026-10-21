# E13A ENP2313 Project

A simple local dev server using Python and FastAPI, for use with PyTorch and Torchvision

## Run locally

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and use python >3.13 . From the repository folder, run:

```powershell
cd enp2313-project
python -m uv sync
python -m uv run fastapi dev main.py
```

Open http://127.0.0.1:8000/home to view the website.

`uv sync` creates the `.venv` environment and installs the project dependencies. You do not need to activate the environment when using `uv run`.

To start the site again later, run `python -m uv run fastapi dev main.py` from `enp2313-project`.

To run the site open to other devices on network use
`uv run fastapi dev --host 0.0.0.0 --port 8000 `

## Files

- `enp2313-project/main.py`: web server and routes.
- `enp2313-project/views/`: HTML pages.
- `enp2313-project/static/`: css, js, and images, served at `/static`.

## Screenshots
### Desktop
![Desktop Screenshot](./enp2313-project/static/images/desktop.png)

### Phone
![Phone Mode Screenshot](./enp2313-project/static/images/phone.png)
