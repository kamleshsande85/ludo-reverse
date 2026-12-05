# Ludo Reverse ↶

A responsive, real-time 2–4-player Ludo game with **unlimited forward/reverse movement**, classic capture rules, private room codes and guest/registered players.

## Status

**V1 foundation / local development build.** Includes playable four-color practice mode, a 15×15 board, Django API, SQLite-backed room state and a Channels WebSocket implementation. This is **not yet a production-hardened release**; power-ups, reconnection credentials, deployment automation and complete browser integration testing are future work.

## Stack

- React 18, Vite, CSS Grid, Lucide icons
- Django 5, Django REST Framework, Token Authentication
- Django Channels / Daphne, SQLite for local development
- Optional Redis channel layer for multi-process broadcasts

## Run locally

You need Python 3.11+ and Node.js 20+.

**Terminal 1: Backend**

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
python manage.py migrate --run-syncdb
python manage.py runserver 8000
```

**Terminal 2: Frontend**

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173**. Use **Try practice board** to play all four colors without the backend. For online rooms, start the backend, open two browser sessions, create a room, join with its code, mark everyone ready, and use the creator's **Start game** button.

> For development, the in-memory channel layer is single-process only. Use Redis for multiple server processes. Do not expose the default development configuration publicly.

## Test

```bash
cd frontend && npm test && npm run build
cd ../backend && python manage.py test
```

## Rules in this milestone

- Rolling a six releases a token from its yard.
- Forward moves count toward a 57-step finish. A token must land on 57 exactly.
- Backward moves are unlimited but cannot leave the yard, go past the entry point or reverse through the home lane.
- Safe squares prevent capture. Landing on an unprotected opposing token captures it.
- Rolling a six or capturing a token grants another turn. Otherwise turns rotate among joined players.
- Dice values and all online moves are validated server-side.

## Security/deployment notes

- Guest room credentials are bearer secrets. **Do not share a `player_key`**, and do not log it.
- The WebSocket snapshot intentionally omits all guest bearer secrets. Room codes are not authentication; keep guest keys private.
- Token auth is implemented for optional registered accounts; hardening with throttling, secure token storage, guest restoration and CORS origin restrictions is required for public rollout.
- Django's runserver and SQLite are development tools. Production needs HTTPS/WSS, ASGI workers, PostgreSQL, Redis, proper secrets, migrations and deployment/monitoring.

## Roadmap

- [x] React UI, CSS Grid board, practice engine, auth API, room API, lobby and WebSockets
- [ ] Automated end-to-end browser tests and multiplayer stress tests
- [ ] Server-authoritative reverse selection UX and no-move handling polish
- [ ] Reconnect / resume room with durable credentials
- [ ] Configurable power-ups, room modes and sound
- [ ] Production deployment and security hardening

MIT licensed.
