# MediSense AI — Frontend Module (Team Nexora)

React + TypeScript + Vite + Tailwind CSS + Leaflet frontend for **MediSense AI**.

## Prerequisites

- **Node.js** v18+ (v20 LTS recommended) and `npm`
- **FastAPI Backend** running (default: `http://localhost:8000/api/v1`)

## Setup Instructions

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

Open `http://localhost:5173`.

## Environment Variables

| Variable | Default | Description |
| --- | --- | --- |
| `VITE_API_BASE_URL` | `http://localhost:8000/api/v1` | FastAPI backend API base URL |
| `VITE_ENABLE_DEMO_SANDBOX` | `false` | Enables Sandbox UI Preview mode without a backend |
| `VITE_API_PROXY_TARGET` | `http://localhost:8000` | Optional Vite dev proxy target for `/api` |

## Available Scripts

- `npm run dev` — Start Vite development server
- `npm run build` — TypeScript typecheck (`tsc`) + production Vite bundle
- `npm run preview` — Preview production build locally
- `npm test` — Run Vitest + React Testing Library suite

## Key Architectural Guarantees

1. **No Fake AI or Triage Results**: Geeni AI (`/ai/geeni/chat`) and Smart Triage (`/triage/evaluate`) rely strictly on backend responses and display transparent error/fallback states if unreachable.
2. **Real Facility Discovery**: Hospital & Pharmacy Discovery queries FastAPI `/discovery/facilities` and falls back to live OpenStreetMap Nominatim + Overpass queries—never hardcoded hospitals or fabricated inventory.
3. **Separated QRs & Sandbox Labelling**: Appointment Check-In QR codes and Sandbox Payment QR codes are rendered separately, and Sandbox Preview / Online Sandbox Payments are explicitly labelled.
4. **Backend-Enforced RBAC & Consent**: Doctor access to patient records checks `consent_granted` from the backend, and the Admin Portal exposes zero unrestricted patient medical records.
5. **Offline Drafts & PWA**: Symptom intake and clinical notes preserve local drafts while offline; `public/manifest.webmanifest` and `public/sw.js` provide installable PWA shell support without caching `/api` responses.
