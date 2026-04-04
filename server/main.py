import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect

LOG_FILE = Path(__file__).resolve().parent / "logs.txt"
LOG_POLL_INTERVAL_SECONDS = 0.5


class ConnectionManager:
    def __init__(self) -> None:
        self._connections: set[WebSocket] = set()

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        if LOG_FILE.is_file():
            with LOG_FILE.open(encoding="utf-8") as f:
                for line in f:
                    await websocket.send_text(line.rstrip("\n"))
        self._connections.add(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        self._connections.discard(websocket)

    async def broadcast(self, message: str) -> None:
        for ws in list(self._connections):
            try:
                await ws.send_text(message)
            except Exception:
                self._connections.discard(ws)


manager = ConnectionManager()


async def log_tick_loop() -> None:
    counter = 0
    while True:
        await asyncio.sleep(1)
        counter += 1
        line = (
            f"{datetime.now(timezone.utc).isoformat()} simulated log line #{counter}\n"
        )
        LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
        with LOG_FILE.open("a", encoding="utf-8") as f:
            f.write(line)


async def watch_log_file_loop(
    log_file_path: Path, ws_manager: ConnectionManager
) -> None:
    position = log_file_path.stat().st_size if log_file_path.is_file() else 0
    partial_line = ""

    while True:
        await asyncio.sleep(LOG_POLL_INTERVAL_SECONDS)
        if not log_file_path.is_file():
            position = 0
            partial_line = ""
            continue

        file_size = log_file_path.stat().st_size
        if file_size < position:
            position = 0
            partial_line = ""

        if file_size == position:
            continue

        with log_file_path.open(encoding="utf-8") as f:
            f.seek(position)
            chunk = f.read()
            position = f.tell()

        if not chunk:
            continue

        partial_line += chunk
        lines = partial_line.split("\n")
        partial_line = lines.pop()

        for line in lines:
            await ws_manager.broadcast(line.rstrip("\r"))


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    log_tick_task = asyncio.create_task(log_tick_loop())
    file_watcher_task = asyncio.create_task(watch_log_file_loop(LOG_FILE, manager))
    tasks = [log_tick_task, file_watcher_task]
    yield
    for task in tasks:
        task.cancel()

    for task in tasks:
        try:
            await task
        except asyncio.CancelledError:
            pass


app = FastAPI(lifespan=lifespan)


@app.get("/")
def read_root():
    return {"Hello": "World"}


@app.websocket("/logs")
async def logs_ws(websocket: WebSocket) -> None:
    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
