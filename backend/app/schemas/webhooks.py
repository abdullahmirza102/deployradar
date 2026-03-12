from pydantic import BaseModel


class GitHubWebhook(BaseModel):
    repository: dict
    deployment: dict
    deployment_status: dict | None = None
    sender: dict | None = None


class GitLabWebhook(BaseModel):
    project: dict
    object_attributes: dict
    user: dict | None = None
