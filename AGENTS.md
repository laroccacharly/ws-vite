Goal: test a WebSocket connection from a Vite React app to a FastAPI server.

- The FastAPI server exposes a WebSocket route at `/logs`.
- The FastAPI backend uses its lifespan to append a new line to `server/logs.txt` every second, simulating live logs.
- The frontend consists of a single page that connects to the FastAPI `/logs` endpoint and displays the log stream live over WebSocket.

- On the frontend, logs should default to the latest entries and automatically follow new incoming lines.
- Users should still be able to scroll up within a separate log viewer area to inspect older lines.
- Provide a `Auto-follow` button that re-pins the view to the bottom so the latest logs remain visible.