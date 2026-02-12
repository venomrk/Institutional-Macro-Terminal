import sys
import types
import asyncio
import logging
import uvicorn
from contextlib import asynccontextmanager
from typing import Literal, Optional, List, Dict, Any, Union
from fastapi import FastAPI

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("store_runner")

# Surgical Mock of the problematic server_launcher to avoid gunicorn import
mock_launcher = types.ModuleType("agentlightning.utils.server_launcher")
class MockLauncher:
    def __init__(self, **kwargs): self.access_endpoint = "http://127.0.0.1:45993"
    def start(self): pass
    async def stop(self): pass
@asynccontextmanager
async def noop_context():
    yield

mock_launcher.noop_context = noop_context
mock_launcher.PythonServerLauncher = MockLauncher
mock_launcher.PythonServerLauncherArgs = lambda **kwargs: types.SimpleNamespace(
    host="127.0.0.1", port=4747, launch_mode="thread", healthcheck_url=None, n_workers=1, log_level=20, access_log=False
)
mock_launcher.LaunchMode = Literal["asyncio", "thread", "mp"]
sys.modules["agentlightning.utils.server_launcher"] = mock_launcher

# Now we can safely import agentlightning components
from agentlightning.store.memory import InMemoryLightningStore
from agentlightning.store.client_server import LightningStoreServer

async def main():
    logger.info("Initializing Windows-compatible Lightning Store...")
    
    # Initialize the store
    store = InMemoryLightningStore(thread_safe=True)
    
    # Initialize the server wrapper (routes are set up in __init__)
    # We pass dummy values where needed because we'll run it manually
    server = LightningStoreServer(store=store, host="127.0.0.1", port=45993)
    
    # The server wrapper created a FastAPI app at server.app
    app = server.app
    
    logger.info("Starting Uvicorn server on http://127.0.0.1:45993")
    config = uvicorn.Config(app, host="127.0.0.1", port=45993, log_level="info")
    uvicorn_server = uvicorn.Server(config)
    await uvicorn_server.serve()

if __name__ == "__main__":
    import asyncio
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Server stopped by user.")
