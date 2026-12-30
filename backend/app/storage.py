"""Private resume storage backed by the tenant-scoped database."""
import hashlib


class DatabaseResumeStorage:
    def put(self, resume, content: bytes):
        resume.content = content
        resume.sha256 = hashlib.sha256(content).hexdigest()

    def get(self, resume):
        return resume.content


storage = DatabaseResumeStorage()
