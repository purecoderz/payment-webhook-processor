from pydantic import BaseModel, Field, ConfigDict, field_validator

class WebhookEventCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    event_id: str = Field(max_length=100, min_length=1)
    amount: int = Field(gt=0)
    currency: str = Field(max_length=3, min_length=3, default="NGN")
    customer_email: str | None = Field(max_length=255, default=None)
    
    @field_validator("currency", mode="after")
    @classmethod
    def normalize_currency(cls, value:str)-> str:
        return value.upper()
        

class WebhookEventResponse(BaseModel):
    id: int
    event_id: str
    amount: int
    currency: str
    customer_email: str | None
    status: str
    
    model_config = ConfigDict(from_attributes=True)
    
    
    
