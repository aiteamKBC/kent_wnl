# Desk preview renderer

Blender must be available to both Django and its django-q worker.

On Windows, run `backend/.venv/Scripts/python.exe scripts/setup_tryon_blender.py` from the repository root, then restart Django. The installer verifies the official Blender 4.5.9 LTS archive checksum and extracts it into the ignored `.tools/blender` directory. Development settings discover it automatically. An explicit `BLENDER_PATH` takes precedence.

The backend Dockerfile installs Blender and sets `BLENDER_PATH=/usr/bin/blender`. Rebuild and deploy both backend and worker images to apply this dependency. Non-Docker deployments must install Blender and configure its executable path. Keep the existing django-q worker running when `Q_SYNC=False`.

`TRYON_THREADS` defaults to 2 to leave CPU capacity for other requests. `TRYON_TIMEOUT` defaults to 300 seconds. Products still need their own valid 3D models. Photo uploads and results also require the configured private storage service to be reachable.

Verify `site.features.try_on` in `/api/settings/?lang=ar`, then open a product's 3D view and use the desk preview button. Upload a desk photo, select its four corners, enter the width and generate the preview. Confirm the result image and download load. Development renders inline, so submission can take time before returning.
