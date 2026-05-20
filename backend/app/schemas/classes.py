from pydantic import BaseModel


class ClassCreate(BaseModel):
    name: str


class ClassUpdate(BaseModel):
    name: str


class ClassOut(BaseModel):
    id:          int
    name:        str
    image_count: int

    class Config:
        from_attributes = True
