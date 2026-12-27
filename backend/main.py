from dotenv import load_dotenv
import sys

load_dotenv('.env.local')
load_dotenv()

sys.path.append('.')

# Must run before any module that calls firestore.client() at import time
from app.firebase_init import init_firebase
init_firebase()

from app.factory import create_app

app = create_app()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
