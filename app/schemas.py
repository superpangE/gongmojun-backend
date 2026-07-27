from pydantic import BaseModel


class UserOut(BaseModel):
    id: int
    provider: str
    nickname: str


class MeStatusOut(BaseModel):
    logged_in: bool
    user: UserOut | None = None
