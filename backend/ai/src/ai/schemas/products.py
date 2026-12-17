from pydantic import AliasChoices, BaseModel, ConfigDict, Field


class Product(BaseModel):
    model_config = ConfigDict(extra="ignore", from_attributes=True)

    id: int
    name: str
    price: int
    description: str | None = None
    categories: list[str] = Field(default_factory=list)
    stock: int
    image_url: str | None = Field(
        default=None,
        validation_alias=AliasChoices("imageUrl", "image_url"),
        serialization_alias="imageUrl",
    )


class IndexedProduct(BaseModel):
    id: int
    name: str
    document: str


def index_product(product: Product) -> IndexedProduct:
    categories = ", ".join(sorted(category.strip() for category in product.categories))
    parts = [f"Name: {product.name.strip()}"]
    if categories:
        parts.append(f"Categories: {categories}")
    if product.description and product.description.strip():
        parts.append(f"Description: {product.description.strip()}")
    return IndexedProduct(
        id=product.id,
        name=product.name.strip(),
        document="\n".join(parts),
    )
