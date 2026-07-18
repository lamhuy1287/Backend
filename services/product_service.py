from datetime import datetime

from sqlalchemy import asc, desc, func

from extensions import (
    db,
    socketio
)

from models.product import (
    Product,
    ProductVariant,
    ProductImage
)

from models.category import (
    Category,
    Brand
)

from utils.response import (
    success,
    error
)

from utils.discount_helper import (
    get_active_discount,
    get_variant_sale_price
)
from models.order import Order, OrderItem 


class ProductService:

    # =====================================
    # GET ALL CHILD CATEGORY IDS
    # =====================================

    @staticmethod
    def get_all_child_category_ids(category_id):
        ids = [category_id]
        children = Category.query.filter_by(parent_id=category_id).all()
        for child in children:
            ids.extend(ProductService.get_all_child_category_ids(child.id))
        return ids

    # =====================================
    # SERIALIZE VARIANT WITH DISCOUNT
    # =====================================

    @staticmethod
    def serialize_variant_with_discount(variant, include_timestamps=False):
        discount = get_active_discount(variant.id)
        sale_price = get_variant_sale_price(variant)
        
        data = {
            "id": variant.id,
            "variant_name": variant.variant_name,
            "price": str(variant.price),
            "sale_price": str(sale_price),
            "quantity": variant.quantity,
        }
        
        if discount:
            data["discount"] = {
                "id": discount.id,
                "type": discount.discount_type,
                "value": str(discount.discount_value)
            }
        else:
            data["discount"] = None
        
        if include_timestamps:
            data["created_at"] = variant.created_at.isoformat() if variant.created_at else None
        
        return data

    # =====================================
    # GET ALL PRODUCTS
    # =====================================

    @staticmethod
    def get_all(
        page=1,
        limit=10,
        keyword=None,
        category_id=None,
        brand_id=None,
        min_price=None,
        max_price=None,
        sort=None,
        stock_filter=None,
        hide_out_of_stock=True  # THAM SỐ MỚI
    ):
        try:
            # Bước 1: Xây dựng subquery lấy product_id thỏa mãn tất cả filter
            subq = db.session.query(Product.id).filter(Product.deleted_at.is_(None))

            # =========================
            # ẨN SẢN PHẨM HẾT HÀNG
            # =========================
            if hide_out_of_stock and (not stock_filter or stock_filter == "all" or stock_filter == "out_of_stock"):
                # Chỉ ẩn khi không lọc hoặc lọc all/out_of_stock
                # Nếu đang lọc out_of_stock thì vẫn hiển thị để quản lý
                if stock_filter != "out_of_stock":
                    # Lấy các sản phẩm có tổng quantity > 0
                    has_stock_subq = db.session.query(
                        ProductVariant.product_id
                    ).filter(
                        ProductVariant.deleted_at.is_(None),
                        ProductVariant.quantity > 0
                    ).distinct().subquery()
                    
                    subq = subq.filter(Product.id.in_(has_stock_subq))

            # Filter keyword
            if keyword:
                subq = subq.filter(Product.name.ilike(f"%{keyword}%"))

            # Filter category
            if category_id:
                category_ids = ProductService.get_all_child_category_ids(int(category_id))
                subq = subq.filter(Product.category_id.in_(category_ids))

            # Filter brand
            if brand_id:
                subq = subq.filter(Product.brand_id == brand_id)

            # Filter price
            if min_price is not None or max_price is not None:
                price_subq = db.session.query(ProductVariant.product_id).distinct()
                if min_price is not None:
                    price_subq = price_subq.filter(ProductVariant.price >= float(min_price))
                if max_price is not None:
                    price_subq = price_subq.filter(ProductVariant.price <= float(max_price))
                subq = subq.filter(Product.id.in_(price_subq.subquery()))

            # =========================
            # FILTER STOCK STATUS - CẬP NHẬT ĐẦY ĐỦ
            # =========================
            if stock_filter and stock_filter != "all":
                if stock_filter == "low_stock":
                    # Sản phẩm có tổng số lượng <= 5 và > 0
                    stock_summary = db.session.query(
                        ProductVariant.product_id,
                        func.sum(ProductVariant.quantity).label('total_qty')
                    ).filter(
                        ProductVariant.deleted_at.is_(None)
                    ).group_by(ProductVariant.product_id).having(
                        func.sum(ProductVariant.quantity) <= 5,
                        func.sum(ProductVariant.quantity) > 0
                    ).subquery()
                    subq = subq.join(stock_summary, Product.id == stock_summary.c.product_id)
                    
                elif stock_filter == "out_of_stock":
                    # Sản phẩm có tổng số lượng = 0
                    has_stock_ids = db.session.query(
                        ProductVariant.product_id
                    ).filter(
                        ProductVariant.deleted_at.is_(None),
                        ProductVariant.quantity > 0
                    ).distinct().subquery()
                    subq = subq.filter(~Product.id.in_(has_stock_ids))
                    
                elif stock_filter == "has_low_stock_variant":
                    # Sản phẩm có ít nhất 1 biến thể có quantity <= 5 và > 0
                    has_low_stock_ids = db.session.query(
                        ProductVariant.product_id
                    ).filter(
                        ProductVariant.deleted_at.is_(None),
                        ProductVariant.quantity <= 5,
                        ProductVariant.quantity > 0
                    ).distinct().subquery()
                    subq = subq.filter(Product.id.in_(has_low_stock_ids))
                    
                elif stock_filter == "has_out_of_stock_variant":
                    # Sản phẩm có ít nhất 1 biến thể có quantity = 0
                    has_out_of_stock_ids = db.session.query(
                        ProductVariant.product_id
                    ).filter(
                        ProductVariant.deleted_at.is_(None),
                        ProductVariant.quantity == 0
                    ).distinct().subquery()
                    subq = subq.filter(Product.id.in_(has_out_of_stock_ids))

            # Bước 2: Sort
            product_ids_query = subq.subquery()
            
            if sort == "price_asc":
                price_sort = db.session.query(
                    ProductVariant.product_id,
                    func.min(ProductVariant.price).label('min_price')
                ).group_by(ProductVariant.product_id).subquery()
                query = db.session.query(Product).filter(
                    Product.id.in_(product_ids_query)
                ).outerjoin(
                    price_sort,
                    Product.id == price_sort.c.product_id
                ).order_by(asc(price_sort.c.min_price))
            elif sort == "price_desc":
                price_sort = db.session.query(
                    ProductVariant.product_id,
                    func.min(ProductVariant.price).label('min_price')
                ).group_by(ProductVariant.product_id).subquery()
                query = db.session.query(Product).filter(
                    Product.id.in_(product_ids_query)
                ).outerjoin(
                    price_sort,
                    Product.id == price_sort.c.product_id
                ).order_by(desc(price_sort.c.min_price))
            else:
                query = db.session.query(Product).filter(
                    Product.id.in_(product_ids_query)
                ).order_by(Product.created_at.desc())

            # Bước 3: Pagination
            total = query.count()
            products = query.offset((page - 1) * limit).limit(limit).all()

            # Bước 4: Build response
            data = []
            for product in products:
                active_variants = [v for v in product.variants if v.deleted_at is None]
                
                # Giá thấp nhất
                min_product_price = 0
                if active_variants:
                    prices = [float(v.price) for v in active_variants]
                    min_product_price = min(prices) if prices else 0

                # Tính tổng số lượng
                total_quantity = sum(v.quantity for v in active_variants) if active_variants else 0
                
                # Phân tích từng biến thể
                low_stock_variants = []
                out_of_stock_variants = []
                
                for v in active_variants:
                    if 0 < v.quantity <= 5:
                        low_stock_variants.append({
                            "id": v.id,
                            "variant_name": v.variant_name,
                            "quantity": v.quantity
                        })
                    elif v.quantity == 0:
                        out_of_stock_variants.append({
                            "id": v.id,
                            "variant_name": v.variant_name,
                            "quantity": v.quantity
                        })
                
                # Xác định stock_status cho sản phẩm - CẬP NHẬT
                if total_quantity == 0:
                    stock_status = "out_of_stock"
                elif total_quantity <= 5:
                    stock_status = "low_stock"
                elif low_stock_variants:
                    stock_status = "has_low_stock_variant"
                elif out_of_stock_variants:
                    stock_status = "has_out_of_stock_variant"
                else:
                    stock_status = "in_stock"

                product_data = {
                    "id": product.id,
                    "name": product.name,
                    "description": product.description,
                    "product_code": product.product_code,
                    "category_id": product.category_id,
                    "category": {
                        "id": product.category.id,
                        "name": product.category.name
                    } if product.category else None,
                    "brand_id": product.brand_id,
                    "brand": {
                        "id": product.brand.id,
                        "name": product.brand.name
                    } if product.brand else None,
                    "created_at": product.created_at.isoformat() if product.created_at else None,
                    "price": min_product_price,
                    "total_quantity": total_quantity,
                    "stock_status": stock_status,
                    "low_stock_variants": low_stock_variants,
                    "out_of_stock_variants": out_of_stock_variants,
                    "variants": [
                        ProductService.serialize_variant_with_discount(v)
                        for v in active_variants
                    ],
                    "images": [
                        {
                            "id": img.id,
                            "image_url": img.image_url
                        }
                        for img in product.images
                    ]
                }
                data.append(product_data)

            return success("Product list", {
                "products": data,
                "total": total,
                "page": page,
                "limit": limit
            })
            
        except Exception as e:
            print(f"ERROR in get_all: {str(e)}")
            import traceback
            traceback.print_exc()
            return error(f"Internal server error: {str(e)}")

    # =====================================
    # GET DETAIL
    # =====================================

    @staticmethod
    def get_by_id(product_id):
        product = Product.query.filter(
            Product.id == product_id,
            Product.deleted_at.is_(None)
        ).first()

        if not product:
            return error("Product not found")

        active_variants = [v for v in product.variants if v.deleted_at is None]
        total_quantity = sum(v.quantity for v in active_variants) if active_variants else 0
        
        low_stock_variants = []
        out_of_stock_variants = []
        
        for v in active_variants:
            if 0 < v.quantity <= 5:
                low_stock_variants.append({
                    "id": v.id,
                    "variant_name": v.variant_name,
                    "quantity": v.quantity
                })
            elif v.quantity == 0:
                out_of_stock_variants.append({
                    "id": v.id,
                    "variant_name": v.variant_name,
                    "quantity": v.quantity
                })

        data = {
            "id": product.id,
            "name": product.name,
            "description": product.description,
            "product_code": product.product_code,
            "category_id": product.category_id,
            "category": {
                "id": product.category.id,
                "name": product.category.name
            } if product.category else None,
            "brand_id": product.brand_id,
            "brand": {
                "id": product.brand.id,
                "name": product.brand.name
            } if product.brand else None,
            "created_at": product.created_at.isoformat() if product.created_at else None,
            "updated_at": product.updated_at.isoformat() if product.updated_at else None,
            "total_quantity": total_quantity,
            "stock_status": "out_of_stock" if total_quantity == 0 else ("has_low_stock_variant" if low_stock_variants else ("low_stock" if total_quantity <= 5 else "in_stock")),
            "low_stock_variants": low_stock_variants,
            "out_of_stock_variants": out_of_stock_variants,
            "variants": [
                ProductService.serialize_variant_with_discount(v, include_timestamps=True)
                for v in product.variants if v.deleted_at is None
            ],
            "images": [{"id": img.id, "image_url": img.image_url} for img in product.images]
        }

        return success("Product detail", data)

    # =====================================
    # CREATE
    # =====================================

    @staticmethod
    def create(data):
        if not data:
            return error("Request body is required")

        try:
            name = data.get("name")
            product_code = data.get("product_code")
            category_id = data.get("category_id")
            brand_id = data.get("brand_id")
            description = data.get("description")
            variants = data.get("variants", [])
            images = data.get("images", [])

            if not name:
                return error("Product name is required")

            existing_product = Product.query.filter(
                Product.product_code == str(product_code).strip(),
                Product.deleted_at.is_(None)
            ).first()

            if existing_product:
                return error("Product code already exists")

            product = Product(
                name=str(name).strip(),
                product_code=str(product_code).strip(),
                category_id=category_id,
                brand_id=brand_id,
                description=str(description).strip() if description else None
            )

            db.session.add(product)
            db.session.flush()

            for variant in variants:
                product_variant = ProductVariant(
                    product_id=product.id,
                    variant_name=str(variant.get("variant_name")).strip(),
                    price=float(variant.get("price")),
                    quantity=int(variant.get("quantity"))
                )
                db.session.add(product_variant)

            for image in images:
                product_image = ProductImage(
                    product_id=product.id,
                    image_url=str(image.get("image_url")).strip()
                )
                db.session.add(product_image)

            db.session.commit()
            socketio.emit("product_created", {"product_id": product.id})

            return success("Create product success", {"product_id": product.id}, status=201)

        except Exception as e:
            db.session.rollback()
            return error(f"Database error: {str(e)}")
    
    # =====================================
    # UPDATE
    # =====================================
    
    @staticmethod
    def update(product_id, data):
        if not data:
            return error("Request body is required")

        try:
            product = Product.query.filter(
                Product.id == product_id,
                Product.deleted_at.is_(None)
            ).first()

            if not product:
                return error("Product not found")

            name = data.get("name")
            product_code = data.get("product_code")
            category_id = data.get("category_id")
            brand_id = data.get("brand_id")
            description = data.get("description")
            variants = data.get("variants", [])
            images = data.get("images")

            if not name:
                return error("Product name is required")

            existing_product = Product.query.filter(
                Product.product_code == str(product_code).strip(),
                Product.id != product_id,
                Product.deleted_at.is_(None)
            ).first()

            if existing_product:
                return error("Product code already exists")

            product.name = str(name).strip()
            product.product_code = str(product_code).strip()
            product.category_id = category_id
            product.brand_id = brand_id
            product.description = str(description).strip() if description else None
            product.updated_at = datetime.utcnow()

            # Delete old variants
            ProductVariant.query.filter_by(product_id=product.id).delete()

            # Create new variants
            for variant in variants:
                product_variant = ProductVariant(
                    product_id=product.id,
                    variant_name=str(variant.get("variant_name", "")).strip(),
                    price=float(variant.get("price", 0)),
                    quantity=int(variant.get("quantity", 0))
                )
                db.session.add(product_variant)

            # Update images
            if images is not None:
                ProductImage.query.filter_by(product_id=product.id).delete()
                for image in images:
                    image_url = image.get("image_url")
                    if not image_url:
                        continue
                    product_image = ProductImage(
                        product_id=product.id,
                        image_url=str(image_url).strip()
                    )
                    db.session.add(product_image)

            db.session.commit()
            socketio.emit("product_updated", {"product_id": product.id})

            return success("Update product success", {"product_id": product.id})

        except Exception as e:
            db.session.rollback()
            return error(f"Database error: {str(e)}")
    
    # =====================================
    # DELETE
    # =====================================
    
    @staticmethod
    def delete(product_id):
        try:
            product = Product.query.filter(
                Product.id == product_id,
                Product.deleted_at.is_(None)
            ).first()
            
            if not product:
                return error("Product not found")
            
            product.deleted_at = datetime.utcnow()
            db.session.commit()
            socketio.emit("product_deleted", {"product_id": product_id})
            
            return success("Product deleted successfully")
            
        except Exception as e:
            db.session.rollback()
            return error(f"Database error: {str(e)}")

    # =====================================
    # GET BEST SELLING PRODUCTS
    # =====================================

    @staticmethod
    def get_best_selling_products(limit=8):
        from models.order import Order, OrderItem
        
        try:
            top_products = (
                db.session.query(
                    Product.id,
                    Product.name,
                    Product.product_code,
                    Product.category_id,
                    Product.brand_id,
                    Product.description,
                    Product.created_at,
                    func.coalesce(func.sum(OrderItem.quantity), 0).label('total_sold')
                )
                .join(ProductVariant, ProductVariant.product_id == Product.id)
                .join(OrderItem, OrderItem.product_variant_id == ProductVariant.id)
                .join(Order, Order.id == OrderItem.order_id)
                .filter(
                    Order.status == "completed",
                    Product.deleted_at.is_(None)
                )
                .group_by(Product.id)
                .order_by(func.sum(OrderItem.quantity).desc())
                .limit(limit)
                .all()
            )
            
            data = []
            for row in top_products:
                variants = ProductVariant.query.filter(
                    ProductVariant.product_id == row.id,
                    ProductVariant.deleted_at.is_(None)
                ).all()
                
                variants_data = [ProductService.serialize_variant_with_discount(v) for v in variants]
                images = ProductImage.query.filter_by(product_id=row.id).all()
                images_data = [{"id": img.id, "image_url": img.image_url} for img in images]
                
                min_price = 0
                if variants:
                    prices = [float(v.price) for v in variants]
                    min_price = min(prices)
                
                product_data = {
                    "id": row.id,
                    "name": row.name,
                    "product_code": row.product_code,
                    "category_id": row.category_id,
                    "brand_id": row.brand_id,
                    "description": row.description,
                    "created_at": row.created_at.isoformat() if row.created_at else None,
                    "price": min_price,
                    "sold": int(row.total_sold or 0),
                    "variants": variants_data,
                    "images": images_data
                }
                data.append(product_data)
            
            return success("Best selling products", {"products": data, "total": len(data)})
            
        except Exception as e:
            print(f"ERROR in get_best_selling_products: {str(e)}")
            import traceback
            traceback.print_exc()
            return success("Best selling products", {"products": [], "total": 0})

    # =====================================
    # GET STOCK SUMMARY - CẬP NHẬT ĐẦY ĐỦ
    # =====================================

    @staticmethod
    def get_stock_summary():
        """
        Lấy tổng quan tình trạng tồn kho với 4 loại cảnh báo:
        1. low_stock: Sản phẩm có tổng số lượng <= 5 (và > 0)
        2. out_of_stock: Sản phẩm có tổng số lượng = 0
        3. has_low_stock_variant: Sản phẩm có ít nhất 1 biến thể có số lượng <= 5 (và > 0)
        4. has_out_of_stock_variant: Sản phẩm có ít nhất 1 biến thể có số lượng = 0
        """
        try:
            # Subquery tính tổng số lượng cho mỗi sản phẩm
            stock_subq = db.session.query(
                ProductVariant.product_id,
                func.sum(ProductVariant.quantity).label('total_quantity')
            ).filter(
                ProductVariant.deleted_at.is_(None)
            ).group_by(ProductVariant.product_id).subquery()
            
            # 1. Sản phẩm sắp hết hàng (tổng <= 5 và > 0)
            low_stock_count = db.session.query(Product).join(
                stock_subq,
                Product.id == stock_subq.c.product_id
            ).filter(
                Product.deleted_at.is_(None),
                stock_subq.c.total_quantity <= 5,
                stock_subq.c.total_quantity > 0
            ).count()
            
            # 2. Sản phẩm hết hàng (tổng = 0)
            out_of_stock_count = db.session.query(Product).outerjoin(
                stock_subq,
                Product.id == stock_subq.c.product_id
            ).filter(
                Product.deleted_at.is_(None),
                db.or_(
                    stock_subq.c.total_quantity == 0,
                    stock_subq.c.total_quantity.is_(None)
                )
            ).count()
            
            # 3. Sản phẩm có biến thể sắp hết
            # Lấy product_id có ít nhất 1 biến thể có quantity <= 5 và > 0
            has_low_stock_variant_subq = db.session.query(
                ProductVariant.product_id
            ).filter(
                ProductVariant.deleted_at.is_(None),
                ProductVariant.quantity <= 5,
                ProductVariant.quantity > 0
            ).distinct().subquery()
            
            has_low_stock_variant_count = db.session.query(Product).filter(
                Product.deleted_at.is_(None),
                Product.id.in_(has_low_stock_variant_subq)
            ).count()
            
            # 4. Sản phẩm có biến thể hết hàng
            # Lấy product_id có ít nhất 1 biến thể có quantity = 0
            has_out_of_stock_variant_subq = db.session.query(
                ProductVariant.product_id
            ).filter(
                ProductVariant.deleted_at.is_(None),
                ProductVariant.quantity == 0
            ).distinct().subquery()
            
            has_out_of_stock_variant_count = db.session.query(Product).filter(
                Product.deleted_at.is_(None),
                Product.id.in_(has_out_of_stock_variant_subq)
            ).count()
            
            total_products = Product.query.filter(Product.deleted_at.is_(None)).count()
            
            return success("Stock summary", {
                "low_stock": low_stock_count,                          # Sắp hết hàng (tổng)
                "out_of_stock": out_of_stock_count,                    # Hết hàng (tổng)
                "has_low_stock_variant": has_low_stock_variant_count,  # Có biến thể sắp hết
                "has_out_of_stock_variant": has_out_of_stock_variant_count,  # Có biến thể hết hàng
                "in_stock": total_products - low_stock_count - out_of_stock_count,
                "total_products": total_products
            })
            
        except Exception as e:
            print(f"ERROR in get_stock_summary: {str(e)}")
            import traceback
            traceback.print_exc()
            return error(f"Error: {str(e)}")