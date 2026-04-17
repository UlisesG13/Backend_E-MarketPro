from abc import ABC, abstractmethod


class StoragePort(ABC):
    @abstractmethod
    async def upload_file(
        self,
        bucket: str,
        path: str,
        file_bytes: bytes,
        content_type: str,
    ) -> str:
        """Upload file and return its public URL."""
        ...

    @abstractmethod
    async def delete_file(self, bucket: str, path: str) -> None:
        ...

    @abstractmethod
    async def get_public_url(self, bucket: str, path: str) -> str:
        ...
