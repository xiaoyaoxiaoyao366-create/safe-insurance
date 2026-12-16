# 持久化操作
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from .models import Product
from decimal import Decimal

class ProductRepository:
    def __init__(self,session:AsyncSession):
        self.session = session

    async def query_by_category(self,category:str | None ) -> list[Product]:
        # 1. 组织动态条件
        # 1.1 必须是上架产品
        conditions = [Product.status == 'active']
        if category:
            conditions.append(Product.category == category)

        result =  await self.session.scalars(
            select(Product)
            .where(*conditions)
            .order_by(Product.id.asc())
        )

        return list(result.all())

    async def find_limited_by_category(
            self,
            category:str,
            premium_min: Decimal | None,
            limit_per_category:int
    ) -> list[Product]:
        # 1. 组织动态条件
        # 1.1 必须是上架产品
        conditions = [
            Product.status == 'active',
            Product.category == category
            ]
        if premium_min is not None:
            conditions.append(Product.min_premium < premium_min)

        products =  await self.session.scalars(
            select(Product)
            .where(*conditions)
            .order_by(
                Product.min_premium.asc().nullslast(),
                Product.id.asc()
            )
            .limit(limit_per_category)
        )

        return list(products.all())