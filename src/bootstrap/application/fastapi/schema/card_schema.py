from typing import Any

from pydantic import BaseModel

from tasker_service.domain.model.card.card_spec import CardSpec, FieldSpec


class FieldSpecSchema(BaseModel):
    name: str
    label: str
    type: str
    required: bool
    default: Any = None
    choices: list[str]
    minimum: int | None = None
    maximum: int | None = None
    pair: list[str] | None = None
    help: str = ""
    shown_when: dict[str, str] | None = None

    @classmethod
    def from_domain(cls, field: FieldSpec) -> FieldSpecSchema:
        return cls(
            name=field.name,
            label=field.label,
            type=field.type.value,
            required=field.required,
            default=field.default,
            choices=list(field.choices),
            minimum=field.minimum,
            maximum=field.maximum,
            pair=list(field.pair) if field.pair else None,
            help=field.help,
            shown_when={"field": field.shown_when[0], "equals": field.shown_when[1]}
            if field.shown_when
            else None,
        )


class CardSpecSchema(BaseModel):
    kind: str
    label: str
    description: str
    category: str
    color: str
    inputs: list[str]
    outputs: list[str]
    fields: list[FieldSpecSchema]
    creatable: bool
    container: bool

    @classmethod
    def from_domain(cls, spec: CardSpec) -> CardSpecSchema:
        return cls(
            kind=spec.kind.value,
            label=spec.label,
            description=spec.description,
            category=spec.category.value,
            color=spec.color,
            inputs=list(spec.inputs),
            outputs=list(spec.outputs),
            fields=[FieldSpecSchema.from_domain(field) for field in spec.fields],
            creatable=spec.creatable,
            container=spec.container,
        )


class CardCatalogSchema(BaseModel):
    cards: list[CardSpecSchema]

    @classmethod
    def from_domain(cls, specs: tuple[CardSpec, ...]) -> CardCatalogSchema:
        return cls(cards=[CardSpecSchema.from_domain(spec) for spec in specs])
