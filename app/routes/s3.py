import os
from flask import Blueprint, request, send_from_directory, current_app
from flask_login import login_required
from app.routes.admin import admin_required
from app.utils import success, error, log_action
from werkzeug.utils import secure_filename

s3_bp = Blueprint("s3", __name__, url_prefix="/api/admin")

ALLOWED_EXTENSIONS = {"csv", "json", "xlsx"}


def _allowed(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@s3_bp.post("/upload")
@admin_required
def upload_file():
    if "file" not in request.files:
        return error("No file provided")

    file = request.files["file"]
    if not file.filename:
        return error("No file selected")
    if not _allowed(file.filename):
        return error("File type not allowed. Use CSV or JSON.")

    filename = secure_filename(file.filename)

    from app.services.s3_service import StorageService
    result = StorageService.upload(file, filename)

    if result.get("success"):
        log_action("file.upload", f"File uploaded: {filename}")
        return success({"filename": filename, "location": result.get("location")}, "File uploaded")
    return error(result.get("error", "Upload failed"))


@s3_bp.get("/files")
@admin_required
def list_files():
    from app.services.s3_service import StorageService
    files = StorageService.list_files()
    return success({"files": files})


@s3_bp.get("/download/<filename>")
@admin_required
def download_file(filename):
    from app.services.s3_service import StorageService
    result = StorageService.get_download_url(filename)
    if result.get("success"):
        return success({"url": result["url"]})
    return error(result.get("error", "File not found"), 404)
