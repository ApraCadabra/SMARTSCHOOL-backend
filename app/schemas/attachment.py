from pydantic import BaseModel, Field


class Attachment(BaseModel):
    attachment_id: int = Field(gt=0)
    file_path: str = Field(max_length=255)
    table_name: str = Field(max_length=100)
    foreign_key: int = Field(gt=0)

