# Application — TikZ Network Generator

Prototype du mémoire : **capture de topologie réseau → code TikZ**.

```
application/
├── backend/     API FastAPI + pipeline (détection, graphe, génération)
├── frontend/    Interface React (Vite) ; Electron optionnel
├── samples/     Images de démonstration
└── scripts/     Démarrage Windows
```

## Démarrage

Deux terminaux, depuis `application/` :

**1. Backend**

```powershell
.\scripts\start-backend.ps1
```

API : http://127.0.0.1:8000/docs

**2. Frontend**

```powershell
.\scripts\start-frontend.ps1
```

Interface : http://localhost:5173

Collez une capture (Ctrl+V) ou importez `samples/star_topology.png`.

## Mode de détection

Par défaut, **heuristique OpenCV** (`SKIP_YOLO=true` dans `.env`) : pas besoin de GPU ni de PyTorch.

Quand un modèle YOLOv8 fine-tuné sera disponible :

1. Placer `best.pt` dans `backend/models/`
2. Dans `.env` : `SKIP_YOLO=false` et `YOLO_MODEL_PATH=./models/best.pt`
3. Installer `requirements.txt` (PyTorch + Ultralytics)

## Smoke test

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python scripts\smoke_test.py
```
