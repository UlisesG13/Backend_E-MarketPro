import httpx
from ports.storage_port import StoragePort
from domain.exceptions import StorageUploadError
from core.logger import logger


class SupabaseStorageAdapter(StoragePort):
    def __init__(self, supabase_url: str, service_key: str):
        self.base_url = f"{supabase_url}/storage/v1"
        self.headers = {
            "Authorization": f"Bearer {service_key}",
            "apikey": service_key,
        }

    def _object_url(self, bucket: str, path: str) -> str:
        return f"{self.base_url}/object/{bucket}/{path}"

    async def upload_file(self, bucket: str, path: str, file_bytes: bytes, content_type: str) -> str:
        url = self._object_url(bucket, path)
        headers = {**self.headers, "Content-Type": content_type, "x-upsert": "true"}
        logger.info("Supabase Storage: uploading %s/%s (%d bytes)", bucket, path, len(file_bytes))

        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(url, content=file_bytes, headers=headers)

        logger.info("Supabase Storage: upload response status=%d path=%s", response.status_code, path)
        if response.status_code not in (200, 201):
            logger.error("Supabase Storage upload failed: %s", response.text)
            raise StorageUploadError(f"Failed to upload file: {response.text}")

        return await self.get_public_url(bucket, path)

    async def delete_file(self, bucket: str, path: str) -> None:
        url = f"{self.base_url}/object/{bucket}"
        logger.info("Supabase Storage: deleting %s/%s", bucket, path)

        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.delete(url, headers=self.headers, json={"prefixes": [path]})

        logger.info("Supabase Storage: delete response status=%d", response.status_code)
        if response.status_code not in (200, 204):
            logger.warning("Supabase Storage delete warning: %s", response.text)

    async def get_public_url(self, bucket: str, path: str) -> str:
        return f"{self.base_url}/object/public/{bucket}/{path}"
