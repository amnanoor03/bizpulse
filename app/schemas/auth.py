from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class RegisterRequest(BaseModel):
    """Data the register endpoint accepts (SRS FR-1)."""

    model_config = ConfigDict(str_strip_whitespace=True)

    business_name: str = Field(min_length=1, max_length=255)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

    @field_validator("password")
    @classmethod
    def password_needs_a_number(cls, value: str) -> str:
        if not any(ch.isdigit() for ch in value):
            raise ValueError("Password must contain at least one number")
        return value


class LoginRequest(BaseModel):
    """Data the login endpoint accepts (SRS FR-2)."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)