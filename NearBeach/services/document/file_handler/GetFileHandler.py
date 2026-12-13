from django.conf import LazySettings

from NearBeach.services.document.file_handler.AzureFileHandler import AzureFileHandler
from NearBeach.services.document.file_handler.FileHandler import FileHandler
from NearBeach.services.document.file_handler.LocalFileHandler import LocalFileHandler
from NearBeach.services.document.file_handler.S3FileHandler import S3FileHandler

def get_storage_name(local_settings: LazySettings) -> str:
    """Which storage the settings select: "s3", "azure" or "local" - S3 wins over Azure, as in get_file_handler"""
    if getattr(local_settings, "AWS_ACCESS_KEY_ID", None):
        return "s3"
    if getattr(local_settings, "AZURE_STORAGE_CONNECTION_STRING", None):
        return "azure"
    return "local"


def get_file_handler(local_settings: LazySettings) -> FileHandler:
    # Handle the document upload
    storage = get_storage_name(local_settings)
    if storage == "s3":
        return S3FileHandler(local_settings)
    if storage == "azure":
        return AzureFileHandler(local_settings)
    return LocalFileHandler(local_settings)
