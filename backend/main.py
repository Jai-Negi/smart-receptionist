from dotenv import load_dotenv

# Local development only: load backend/.env.local into the environment.
# Settings then read from the environment. Tests never import this module.
load_dotenv(".env.local")
load_dotenv()

from app.factory import create_app  # noqa: E402

app = create_app()

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
