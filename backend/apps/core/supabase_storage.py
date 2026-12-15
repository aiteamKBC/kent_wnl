"""Django file storage backed by Supabase's Storage API."""

import mimetypes
import tempfile
from datetime import datetime
from urllib.parse import quote, urlsplit

import requests
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured, SuspiciousFileOperation
from django.core.files import File
from django.core.files.storage import Storage
from django.utils.deconstruct import deconstructible


@deconstructible
class SupabaseStorage(Storage):
    def __init__(self, bucket, public=False):
        self.bucket = bucket
        self.public = public
        self.base_url = settings.SUPABASE_URL.rstrip("/")
        self.key = settings.SUPABASE_SECRET_KEY
        if urlsplit(self.base_url).scheme != "https" or not self.key:
            raise ImproperlyConfigured(
                "Supabase storage requires an HTTPS project URL and a backend secret key."
            )

    def _name(self, name):
        name = str(name).replace("\\", "/")
        if not name or name.startswith("/") or any(p in ("", ".", "..") for p in name.split("/")):
            raise SuspiciousFileOperation("Invalid storage object name.")
        return name

    def _object_path(self, name):
        return quote(self.bucket, safe="") + "/" + quote(self._name(name), safe="/")

    def _request(self, method, path, **kwargs):
        headers = {"apikey": self.key, **kwargs.pop("headers", {})}
        if not self.key.startswith("sb_secret_"):
            headers["Authorization"] = "Bearer " + self.key
        response = requests.request(
            method,
            self.base_url + "/storage/v1/" + path,
            headers=headers,
            # requests uses the connect timeout while writing the request body too.
            timeout=(300, 300) if "data" in kwargs else (10, 120),
            **kwargs,
        )
        if response.status_code >= 400:
            try:
                error = response.json()
            except ValueError:
                error = {}
            response.close()
            if (
                response.status_code == 404
                or error.get("code") in ("NoSuchKey", "NotFound")
                or str(error.get("statusCode")) == "404"
            ):
                raise FileNotFoundError(path)
            # Do not expose request headers, credentials or response bodies in errors.
            raise OSError(f"Supabase Storage returned HTTP {response.status_code}.")
        return response

    def _open(self, name, mode="rb"):
        if mode not in ("r", "rb"):
            raise ValueError("Use storage.save() to write files.")
        temp = tempfile.SpooledTemporaryFile(max_size=8 * 1024 * 1024, mode="w+b")  # noqa: SIM115 - returned File owns the handle
        try:
            with self._request(
                "GET", "object/authenticated/" + self._object_path(name), stream=True
            ) as response:
                for chunk in response.iter_content(1024 * 1024):
                    temp.write(chunk)
            temp.seek(0)
            return File(temp, name=name)
        except Exception:
            temp.close()
            raise

    def _save(self, name, content):
        name = self._name(name)
        if hasattr(content, "seek"):
            content.seek(0)
        suffix = name.rsplit(".", 1)[-1].lower()
        content_type = {"webp": "image/webp", "glb": "model/gltf-binary", "webm": "video/webm"}.get(
            suffix
        )
        headers = {
            "Content-Type": content_type
            or mimetypes.guess_type(name)[0]
            or "application/octet-stream",
            "Cache-Control": "max-age=3600" if self.public else "no-store",
            "x-upsert": "false",
        }
        with self._request(
            "POST", "object/" + self._object_path(name), data=content, headers=headers
        ):
            pass
        return name

    def delete(self, name):
        with self._request(
            "DELETE", "object/" + quote(self.bucket, safe=""), json={"prefixes": [self._name(name)]}
        ):
            pass

    def _info(self, name):
        with self._request(
            "GET", "object/info/authenticated/" + self._object_path(name)
        ) as response:
            return response.json()

    def exists(self, name):
        try:
            self._info(name)
            return True
        except FileNotFoundError:
            return False

    def size(self, name):
        info = self._info(name)
        return int(info.get("size", info.get("metadata", {}).get("size", 0)))

    def url(self, name):
        if not self.public:
            raise ValueError("Private files must be served by an authorized Django view.")
        return self.base_url + "/storage/v1/object/public/" + self._object_path(name)

    def get_modified_time(self, name):
        info = self._info(name)
        return datetime.fromisoformat(info["last_modified"].replace("Z", "+00:00"))

    def listdir(self, path):
        prefix = self._name(path.rstrip("/")) if path else ""
        directories, files, offset = [], [], 0
        while True:
            with self._request(
                "POST",
                "object/list/" + quote(self.bucket, safe=""),
                json={
                    "prefix": prefix,
                    "limit": 1000,
                    "offset": offset,
                    "sortBy": {"column": "name", "order": "asc"},
                },
            ) as response:
                rows = response.json()
            for row in rows:
                (files if row.get("id") else directories).append(row["name"])
            if len(rows) < 1000:
                return directories, files
            offset += len(rows)
