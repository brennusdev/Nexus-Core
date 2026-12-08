from pathlib import Path

import App.core.config as config


def _safe_name(name: str) -> str:
    name = name.replace("\\", "_").replace("/", "_").replace("\x00", "")
    return name[:255] or "arquivo"


def save_upload(filename: str, content: bytes) -> dict:
    name = _safe_name(filename)
    if config.STORAGE_BACKEND == "s3":
        if not config.S3_BUCKET:
            raise RuntimeError("S3_BUCKET não configurado.")
        try:
            import boto3
        except ImportError as exc:
            raise RuntimeError("Dependência boto3 não instalada.") from exc
        client = boto3.client(
            "s3",
            region_name=config.S3_REGION or None,
            aws_access_key_id=config.S3_ACCESS_KEY or None,
            aws_secret_access_key=config.S3_SECRET_KEY or None,
        )
        client.put_object(Bucket=config.S3_BUCKET, Key=name, Body=content)
        return {"backend": "s3", "name": name, "size": len(content)}
    if config.STORAGE_BACKEND == "azure":
        if not config.AZURE_STORAGE_CONNECTION_STRING or not config.AZURE_STORAGE_CONTAINER:
            raise RuntimeError("Azure Blob Storage não configurado.")
        try:
            from azure.storage.blob import BlobServiceClient
        except ImportError as exc:
            raise RuntimeError("Dependência azure-storage-blob não instalada.") from exc
        client = BlobServiceClient.from_connection_string(config.AZURE_STORAGE_CONNECTION_STRING)
        client.get_blob_client(container=config.AZURE_STORAGE_CONTAINER, blob=name).upload_blob(
            content,
            overwrite=True,
        )
        return {"backend": "azure", "name": name, "size": len(content)}

    root = Path(config.FILE_SANDBOX_ROOT).resolve() if config.FILE_SANDBOX_ROOT else (
        Path(__file__).resolve().parents[2] / "sandbox"
    )
    root.mkdir(parents=True, exist_ok=True)
    destination = root / name
    destination.write_bytes(content)
    return {"backend": "local", "name": name, "size": len(content)}
