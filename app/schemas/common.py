from typing import Annotated, ClassVar

from pydantic import BaseModel, ConfigDict, StringConstraints, model_validator

Text300 = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
Text500 = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
LongText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=5000)]


class ReadModel(BaseModel):
    """Base das respostas: permite montar o schema a partir de um model ORM."""

    model_config = ConfigDict(from_attributes=True)


class PatchModel(BaseModel):
    """Base dos PATCH: campo omitido não muda, mas campo obrigatório não aceita null."""

    model_config = ConfigDict(extra="forbid")
    not_null: ClassVar[tuple[str, ...]] = ()

    @model_validator(mode="after")
    def reject_null(self):
        for field in self.not_null:
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} não pode ser null")
        return self
