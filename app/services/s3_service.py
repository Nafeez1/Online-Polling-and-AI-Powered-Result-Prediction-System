"""
Storage Service — abstraction for local vs AWS S3 storage.

STORAGE_MODE=local  → files saved to /uploads directory (default for development)
STORAGE_MODE=s3     → files uploaded to AWS S3 (set up when deploying to EC2)

Switch by changing STORAGE_MODE in your .env file.
AWS credentials must NEVER be hardcoded. Use IAM roles on EC2.
"""
import os
from flask import current_app
from werkzeug.datastructures import FileStorage


class LocalStorage:
    """Saves files to a local directory. Used during development."""

    def _upload_dir(self):
        folder = current_app.config.get("UPLOAD_FOLDER", "uploads")
        os.makedirs(folder, exist_ok=True)
        return folder

    def upload(self, file: FileStorage, filename: str) -> dict:
        path = os.path.join(self._upload_dir(), filename)
        file.save(path)
        return {"success": True, "location": path}

    def list_files(self) -> list:
        folder = self._upload_dir()
        try:
            return [
                {"name": f, "location": os.path.join(folder, f)}
                for f in os.listdir(folder)
                if os.path.isfile(os.path.join(folder, f))
            ]
        except FileNotFoundError:
            return []

    def get_download_url(self, filename: str) -> dict:
        folder = self._upload_dir()
        path = os.path.join(folder, filename)
        if os.path.exists(path):
            return {"success": True, "url": f"/uploads/{filename}"}
        return {"success": False, "error": "File not found"}


class S3Storage:
    """
    AWS S3 storage adapter.
    Only activated when STORAGE_MODE=s3.

    AWS credentials must come from:
      - IAM role attached to EC2 instance (recommended for production)
      - Environment variables AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY (local S3 testing only)
    """

    def _client(self):
        import boto3
        return boto3.client("s3", region_name=current_app.config.get("AWS_REGION", "us-east-1"))

    def _bucket(self):
        return current_app.config.get("S3_BUCKET_NAME", "")

    def upload(self, file: FileStorage, filename: str) -> dict:
        try:
            client = self._client()
            client.upload_fileobj(file, self._bucket(), filename)
            region = current_app.config.get("AWS_REGION", "us-east-1")
            url = f"https://{self._bucket()}.s3.{region}.amazonaws.com/{filename}"
            return {"success": True, "location": url}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def list_files(self) -> list:
        try:
            client = self._client()
            response = client.list_objects_v2(Bucket=self._bucket())
            return [
                {"name": obj["Key"], "size": obj["Size"], "last_modified": str(obj["LastModified"])}
                for obj in response.get("Contents", [])
            ]
        except Exception as e:
            current_app.logger.error(f"S3 list error: {e}")
            return []

    def get_download_url(self, filename: str) -> dict:
        try:
            client = self._client()
            url = client.generate_presigned_url(
                "get_object",
                Params={"Bucket": self._bucket(), "Key": filename},
                ExpiresIn=3600,
            )
            return {"success": True, "url": url}
        except Exception as e:
            return {"success": False, "error": str(e)}


class StorageService:
    """Factory that returns the correct storage backend based on config."""

    @staticmethod
    def _backend():
        mode = current_app.config.get("STORAGE_MODE", "local")
        if mode == "s3":
            return S3Storage()
        return LocalStorage()

    @classmethod
    def upload(cls, file: FileStorage, filename: str) -> dict:
        return cls._backend().upload(file, filename)

    @classmethod
    def list_files(cls) -> list:
        return cls._backend().list_files()

    @classmethod
    def get_download_url(cls, filename: str) -> dict:
        return cls._backend().get_download_url(filename)
