# HyperRoute

HyperRoute is a full-stack architecture featuring a **Python FastAPI** backend (`/server`) and a **Next.js (App Router, Tailwind CSS, TypeScript)** frontend (`/client`).

## Project Structure

```text
HyperRoute/
├── client/          # Next.js App Router Frontend
│   ├── src/
│   │   ├── app/     # App router pages and globals
│   │   └── ...
│   ├── tailwind.config.ts
│   └── ...
└── server/          # Python FastAPI Backend
    ├── main.py      # App entrypoint & CORS config
    ├── requirements.txt
    └── ...
```

## Theme & Palette

The client uses an enterprise-tier dark UI design:
- **Deep background**: Slate Obsidian (`#0B0F19`)
- **Card layers**: Translucent Glassmorphism (`rgba(25, 32, 50, 0.65)` with `backdrop-blur-md` and border constraint `rgba(255,255,255,0.05)`)
- **Telemetry accents**:
  - Neon Cyan: `#00F2FE`
  - Radiant Magenta: `#F355DA`
  - Lime Cyber: `#39FF14`

## Getting Started

### Backend Server

1. Navigate to the server folder:
   ```bash
   cd server
   ```
2. (Recommended) Create and activate a virtual environment:
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .venv\Scripts\Activate.ps1
   # macOS/Linux:
   source .venv/bin/activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Start the server:
   ```bash
   uvicorn main:app --reload --port 8000
   ```
   - API endpoints will be at `http://localhost:8000`
   - Interactive docs will be at `http://localhost:8000/docs`

### Frontend Client

1. Navigate to the client folder:
   ```bash
   cd client
   ```
2. Install npm dependencies:
   ```bash
   npm install
   ```
3. Run the development server:
   ```bash
   npm run dev
   ```
   - Access the interface at `http://localhost:3000`
