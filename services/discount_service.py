from decimal import Decimal

from datetime import datetime

from sqlalchemy.orm import joinedload

from flask import jsonify

from extensions import db, socketio

from models.discount import Discount

from models.category import Category

from models.product import (
    Product,
    ProductVariant
)

from utils.response import (
    success,
    error
)


class DiscountService:

    # =====================================
    # GET ACTIVE DISCOUNT FOR VARIANT
    # =====================================

    @staticmethod
    def get_active_discount_for_variant(
        variant_id
    ):

        now = datetime.utcnow()

        return (

            Discount.query

            .filter(
                Discount.product_variant_id == variant_id,
                Discount.is_active.is_(True)
            )

            .filter(
                db.or_(
                    Discount.start_at.is_(None),
                    Discount.start_at <= now
                )
            )

            .filter(
                db.or_(
                    Discount.end_at.is_(None),
                    Discount.end_at >= now
                )
            )

            .order_by(
                Discount.priority.desc(),
                Discount.created_at.desc()
            )

            .first()
        )

    # =====================================
    # GET PARENT CATEGORIES
    # =====================================

    @staticmethod
    def get_parent_categories():

        try:

            categories = (

                Category.query

                .filter(
                    Category.parent_id.is_(None)
                )

                .order_by(Category.name.asc())

                .all()
            )

            data = []

            for item in categories:

                data.append({

                    "id": item.id,

                    "name": item.name
                })

            return success(
                "Parent categories",
                data
            )

        except Exception as e:

            return error(
                f"Get parent categories failed: {str(e)}"
            )

    # =====================================
    # GET CHILD CATEGORIES
    # =====================================

    @staticmethod
    def get_child_categories(parent_id):

        try:

            categories = (

                Category.query

                .filter(
                    Category.parent_id == parent_id
                )

                .order_by(Category.name.asc())

                .all()
            )

            data = []

            for item in categories:

                data.append({

                    "id": item.id,

                    "name": item.name
                })

            return success(
                "Child categories",
                data
            )

        except Exception as e:

            return error(
                f"Get child categories failed: {str(e)}"
            )

    # =====================================
    # GET PRODUCTS BY CATEGORY
    # =====================================

    @staticmethod
    def get_products_by_category(
        category_id
    ):

        try:

            products = (

                Product.query

                .options(
                    joinedload(Product.brand)
                )

                .filter(
                    Product.category_id == category_id,
                    Product.deleted_at.is_(None)
                )

                .order_by(
                    Product.created_at.desc()
                )

                .all()
            )

            data = []

            for item in products:

                data.append({

                    "id": item.id,

                    "name": item.name,

                    "product_code":
                        item.product_code,

                    "brand_name":
                        item.brand.name
                        if item.brand
                        else None
                })

            return success(
                "Products by category",
                data
            )

        except Exception as e:

            return error(
                f"Get products failed: {str(e)}"
            )

    # =====================================
    # GET VARIANTS BY PRODUCT
    # =====================================

    @staticmethod
    def get_variants_by_product(
        product_id
    ):

        try:

            variants = (

                ProductVariant.query

                .filter(
                    ProductVariant.product_id == product_id,
                    ProductVariant.deleted_at.is_(None)
                )

                .order_by(
                    ProductVariant.created_at.desc()
                )

                .all()
            )

            data = []

            for item in variants:

                data.append({

                    "id": item.id,

                    "variant_name":
                        item.variant_name,

                    "price":
                        float(item.price),

                    "quantity":
                        item.quantity
                })

            return success(
                "Variants by product",
                data
            )

        except Exception as e:

            return error(
                f"Get variants failed: {str(e)}"
            )

    # =====================================
    # GET VARIANT OPTIONS
    # =====================================

    @staticmethod
    def get_variant_options():

        try:

            variants = (

                ProductVariant.query

                .options(
                    joinedload(ProductVariant.product)
                )

                .filter(
                    ProductVariant.deleted_at.is_(None)
                )

                .all()
            )

            data = []

            for variant in variants:

                data.append({

                    "id": variant.id,

                    "product_name":
                        variant.product.name
                        if variant.product
                        else None,

                    "variant_name":
                        variant.variant_name
                })

            return success(
                "Variant options",
                data
            )

        except Exception as e:

            return error(
                f"Get variant options failed: {str(e)}"
            )

    # =====================================
    # GET ALL DISCOUNTS (CẬP NHẬT - HIỂN THỊ CẢ PRODUCT/CATEGORY)
    # =====================================

    @staticmethod
    def get_all(page=1, limit=10):

        query = (

            Discount.query

            .options(
                joinedload(Discount.variant)
                .joinedload(ProductVariant.product),
                joinedload(Discount.product),
                joinedload(Discount.category)
            )

            .order_by(
                Discount.priority.desc(),
                Discount.created_at.desc()
            )
        )

        paginated = query.paginate(
            page=page,
            per_page=limit,
            error_out=False
        )

        items = paginated.items

        total = paginated.total

        data = []

        now = datetime.utcnow()

        for discount in items:

            is_currently_active = bool(

                discount.is_active

                and

                (
                    not discount.start_at
                    or
                    discount.start_at <= now
                )

                and

                (
                    not discount.end_at
                    or
                    discount.end_at >= now
                )
            )

            # Xây dựng response theo từng level
            item_data = {
                "id": discount.id,
                "discount_level": discount.discount_level,
                "discount_type": discount.discount_type,
                "discount_value": str(discount.discount_value),
                "start_at": discount.start_at.isoformat() if discount.start_at else None,
                "end_at": discount.end_at.isoformat() if discount.end_at else None,
                "priority": discount.priority,
                "is_active": discount.is_active,
                "is_currently_active": is_currently_active,
                "created_at": discount.created_at.isoformat() if discount.created_at else None
            }

            # THÊM THÔNG TIN THEO CẤP ĐỘ
            if discount.discount_level == 'variant' and discount.variant:
                item_data["product_variant_id"] = discount.product_variant_id
                item_data["variant_name"] = discount.variant.variant_name
                item_data["product_name"] = discount.variant.product.name if discount.variant.product else None
            elif discount.discount_level == 'product' and discount.product:
                item_data["product_id"] = discount.product_id
                item_data["product_name"] = discount.product.name
                item_data["apply_to_all_variants"] = discount.apply_to_all_variants
            elif discount.discount_level == 'category' and discount.category:
                item_data["category_id"] = discount.category_id
                item_data["category_name"] = discount.category.name
                item_data["apply_to_all_products"] = discount.apply_to_all_products

            data.append(item_data)

        return success(

            "Discount list",

            {

                "items": data,

                "total": total,

                "page": page,

                "pages":
                    (total + limit - 1) // limit
            }
        )

    # =====================================
    # GET DISCOUNT DETAIL (CẬP NHẬT)
    # =====================================

    @staticmethod
    def get_by_id(discount_id):

        discount = (

            Discount.query

            .options(
                joinedload(Discount.variant)
                .joinedload(ProductVariant.product),
                joinedload(Discount.product),
                joinedload(Discount.category)
            )

            .get(discount_id)
        )

        if not discount:

            return error("Discount not found")

        now = datetime.utcnow()

        is_currently_active = bool(

            discount.is_active

            and

            (
                not discount.start_at
                or
                discount.start_at <= now
            )

            and

            (
                not discount.end_at
                or
                discount.end_at >= now
            )
        )

        data = {

            "id": discount.id,

            "discount_level": discount.discount_level,

            "discount_type": discount.discount_type,

            "discount_value":
                str(discount.discount_value),

            "start_at":
                discount.start_at.isoformat()
                if discount.start_at
                else None,

            "end_at":
                discount.end_at.isoformat()
                if discount.end_at
                else None,

            "priority":
                discount.priority,

            "is_active":
                discount.is_active,

            "is_currently_active":
                is_currently_active,

            "created_at":
                discount.created_at.isoformat()
                if discount.created_at
                else None
        }

        # THÊM THÔNG TIN THEO CẤP ĐỘ
        if discount.discount_level == 'variant' and discount.variant:
            data["product_variant_id"] = discount.product_variant_id
            data["variant_name"] = discount.variant.variant_name
            data["product_name"] = discount.variant.product.name if discount.variant.product else None
        elif discount.discount_level == 'product' and discount.product:
            data["product_id"] = discount.product_id
            data["product_name"] = discount.product.name
            data["apply_to_all_variants"] = discount.apply_to_all_variants
        elif discount.discount_level == 'category' and discount.category:
            data["category_id"] = discount.category_id
            data["category_name"] = discount.category.name
            data["apply_to_all_products"] = discount.apply_to_all_products

        return success(
            "Discount detail",
            data
        )

    # =====================================
    # CREATE DISCOUNT (CẬP NHẬT - HỖ TRỢ NHIỀU CẤP ĐỘ)
    # =====================================

    @staticmethod
    def create(data):

        if not data:
            return error(
                "Request body is required"
            )

        try:

            # LẤY DISCOUNT LEVEL (MẶC ĐỊNH LÀ variant)
            discount_level = data.get(
                "discount_level", "variant"
            )

            discount_type = data.get(
                "discount_type"
            )

            discount_value = data.get(
                "discount_value"
            )

            start_at = data.get(
                "start_at"
            )

            end_at = data.get(
                "end_at"
            )

            priority = int(
                data.get("priority", 0)
            )

            is_active = data.get(
                "is_active",
                True
            )

            # VALIDATE CHUNG
            if discount_type not in [
                "percent",
                "fixed"
            ]:
                return error(
                    "Invalid discount type"
                )

            if discount_value is None:
                return error(
                    "Discount value is required"
                )

            if float(discount_value) < 0:
                return error(
                    "Discount value must be >= 0"
                )

            if (
                discount_type == "percent"
                and
                float(discount_value) > 100
            ):
                return error(
                    "Percent discount cannot exceed 100"
                )

            # PARSE DATES
            start_at_dt = (
                datetime.fromisoformat(start_at)
                if start_at
                else None
            )

            end_at_dt = (
                datetime.fromisoformat(end_at)
                if end_at
                else None
            )

            if (
                start_at_dt
                and
                end_at_dt
                and
                start_at_dt >= end_at_dt
            ):
                return error(
                    "start_at must be before end_at"
                )

            # =========================
            # CASE 1: VARIANT LEVEL
            # =========================
            if discount_level == "variant":

                product_variant_id = data.get(
                    "product_variant_id"
                )

                if not product_variant_id:
                    return error(
                        "product_variant_id is required for variant level discount"
                    )

                variant = ProductVariant.query.get(
                    product_variant_id
                )

                if not variant:
                    return error(
                        "Product variant not found"
                    )

                if (
                    discount_type == "fixed"
                    and
                    Decimal(str(discount_value))
                    >= variant.price
                ):
                    return error(
                        "Fixed discount cannot exceed product price"
                    )

                discount = Discount(

                    discount_level="variant",
                    product_variant_id=product_variant_id,
                    discount_type=discount_type,
                    discount_value=Decimal(str(discount_value)),
                    start_at=start_at_dt,
                    end_at=end_at_dt,
                    priority=priority,
                    is_active=is_active
                )

                db.session.add(discount)
                db.session.commit()

                socketio.emit("discount_updated")

                return success(
                    "Discount created successfully for variant",
                    {"id": discount.id, "affected_variants": 1},
                    201
                )

            # =========================
            # CASE 2: PRODUCT LEVEL (ALL VARIANTS)
            # =========================
            elif discount_level == "product":

                product_id = data.get("product_id")

                if not product_id:
                    return error(
                        "product_id is required for product level discount"
                    )

                # Lấy tất cả variants của product
                variants = ProductVariant.query.filter_by(
                    product_id=product_id,
                    deleted_at=None
                ).all()

                if not variants:
                    return error(
                        "No variants found for this product"
                    )

                # Tạo discount cho từng variant
                created_ids = []
                for variant in variants:
                    
                    # Kiểm tra fixed discount có vượt quá giá không
                    if discount_type == "fixed" and Decimal(str(discount_value)) >= variant.price:
                        continue  # Bỏ qua variant này nếu discount > giá
                    
                    discount = Discount(

                        discount_level="product",
                        product_id=product_id,
                        product_variant_id=variant.id,
                        discount_type=discount_type,
                        discount_value=Decimal(str(discount_value)),
                        start_at=start_at_dt,
                        end_at=end_at_dt,
                        priority=priority,
                        is_active=is_active,
                        apply_to_all_variants=True
                    )

                    db.session.add(discount)
                    created_ids.append(discount)

                db.session.commit()

                socketio.emit("discount_updated")

                return success(
                    f"Discount created for {len(created_ids)} variants",
                    {
                        "affected_variants": len(created_ids),
                        "product_id": product_id
                    },
                    201
                )

            # =========================
            # CASE 3: CATEGORY LEVEL (ALL PRODUCTS IN CATEGORY)
            # =========================
            elif discount_level == "category":

                category_id = data.get("category_id")

                if not category_id:
                    return error(
                        "category_id is required for category level discount"
                    )

                # Lấy tất cả products trong category
                products = Product.query.filter_by(
                    category_id=category_id,
                    deleted_at=None
                ).all()

                if not products:
                    return error(
                        "No products found in this category"
                    )

                # Lấy tất cả variants của các products
                all_variants = []
                for product in products:
                    variants = ProductVariant.query.filter_by(
                        product_id=product.id,
                        deleted_at=None
                    ).all()
                    all_variants.extend(variants)

                if not all_variants:
                    return error(
                        "No variants found in this category"
                    )

                # Tạo discount cho từng variant
                created_count = 0
                for variant in all_variants:
                    
                    if discount_type == "fixed" and Decimal(str(discount_value)) >= variant.price:
                        continue
                    
                    discount = Discount(

                        discount_level="category",
                        category_id=category_id,
                        product_variant_id=variant.id,
                        discount_type=discount_type,
                        discount_value=Decimal(str(discount_value)),
                        start_at=start_at_dt,
                        end_at=end_at_dt,
                        priority=priority,
                        is_active=is_active,
                        apply_to_all_products=True
                    )

                    db.session.add(discount)
                    created_count += 1

                db.session.commit()

                socketio.emit("discount_updated")

                return success(
                    f"Discount created for {created_count} variants in category",
                    {
                        "affected_variants": created_count,
                        "category_id": category_id
                    },
                    201
                )

            else:
                return error(
                    f"Invalid discount_level: {discount_level}"
                )

        except Exception as e:

            db.session.rollback()

            return error(
                f"Create discount failed: {str(e)}"
            )

    # =====================================
    # UPDATE DISCOUNT (CẬP NHẬT - HỖ TRỢ PRODUCT/CATEGORY)
    # =====================================

    @staticmethod
    def update(discount_id, data):

        discount = Discount.query.get(
            discount_id
        )

        if not discount:
            return error("Discount not found")

        try:

            if "discount_type" in data:

                if data.get("discount_type") not in [
                    "percent",
                    "fixed"
                ]:
                    return error(
                        "Invalid discount type"
                    )

                discount.discount_type = (
                    data.get("discount_type")
                )

            if "discount_value" in data:

                value = Decimal(
                    str(data.get("discount_value"))
                )

                if value < 0:
                    return error(
                        "Discount value must be >= 0"
                    )

                discount.discount_value = value

            if "start_at" in data:

                discount.start_at = (
                    datetime.fromisoformat(
                        data.get("start_at")
                    )
                    if data.get("start_at")
                    else None
                )

            if "end_at" in data:

                discount.end_at = (
                    datetime.fromisoformat(
                        data.get("end_at")
                    )
                    if data.get("end_at")
                    else None
                )

            if (
                discount.start_at
                and
                discount.end_at
                and
                discount.start_at >= discount.end_at
            ):
                return error(
                    "start_at must be before end_at"
                )

            if "priority" in data:

                discount.priority = int(
                    data.get("priority", 0)
                )

            if "is_active" in data:

                discount.is_active = (
                    data.get("is_active")
                )

            db.session.commit()

            socketio.emit("discount_updated")

            return success(
                "Discount updated successfully"
            )

        except Exception as e:

            db.session.rollback()

            return error(
                f"Update discount failed: {str(e)}"
            )

    # =====================================
    # DELETE DISCOUNT
    # =====================================

    @staticmethod
    def delete(discount_id):

        discount = Discount.query.get(
            discount_id
        )

        if not discount:
            return error("Discount not found")

        try:

            db.session.delete(discount)

            db.session.commit()

            socketio.emit("discount_updated")

            return success(
                "Discount deleted successfully"
            )

        except Exception as e:

            db.session.rollback()

            return error(
                f"Delete discount failed: {str(e)}"
            )

    # =====================================
    # TOGGLE ACTIVE
    # =====================================

    @staticmethod
    def toggle_active(discount_id):

        discount = Discount.query.get(
            discount_id
        )

        if not discount:
            return error("Discount not found")

        try:

            discount.is_active = (
                not discount.is_active
            )

            db.session.commit()

            socketio.emit("discount_updated")

            now = datetime.utcnow()

            is_currently_active = bool(

                discount.is_active

                and

                (
                    not discount.start_at
                    or
                    discount.start_at <= now
                )

                and

                (
                    not discount.end_at
                    or
                    discount.end_at >= now
                )
            )

            return success(

                "Toggle discount success",

                {

                    "id": discount.id,

                    "is_active":
                        discount.is_active,

                    "is_currently_active":
                        is_currently_active
                }
            )

        except Exception as e:

            db.session.rollback()

            return error(
                f"Toggle discount failed: {str(e)}"
            )

    # =====================================
    # ========== CÁC HÀM MỚI THÊM ==========
    # =====================================

    # =====================================
    # CREATE DISCOUNT FOR PRODUCT (ALL VARIANTS)
    # =====================================

    @staticmethod
    def create_for_product(data):
        """
        Tạo discount cho TẤT CẢ biến thể của một sản phẩm
        """
        if not data:
            return error("Request body is required")

        # Thêm discount_level vào data
        data["discount_level"] = "product"
        
        return DiscountService.create(data)

    # =====================================
    # CREATE DISCOUNT FOR CATEGORY
    # =====================================

    @staticmethod
    def create_for_category(data):
        """
        Tạo discount cho TẤT CẢ sản phẩm trong danh mục
        """
        if not data:
            return error("Request body is required")

        # Thêm discount_level vào data
        data["discount_level"] = "category"
        
        return DiscountService.create(data)

    # =====================================
    # GET DISCOUNTS BY PRODUCT
    # =====================================

    @staticmethod
    def get_by_product(product_id):
        """
        Lấy tất cả discounts của một sản phẩm
        """
        try:
            discounts = Discount.query.filter(
                Discount.product_id == product_id,
                Discount.discount_level == "product"
            ).order_by(Discount.priority.desc()).all()

            data = []
            for discount in discounts:
                data.append({
                    "id": discount.id,
                    "discount_type": discount.discount_type,
                    "discount_value": str(discount.discount_value),
                    "start_at": discount.start_at.isoformat() if discount.start_at else None,
                    "end_at": discount.end_at.isoformat() if discount.end_at else None,
                    "priority": discount.priority,
                    "is_active": discount.is_active
                })

            return success("Discounts by product", data)

        except Exception as e:
            return error(f"Get discounts by product failed: {str(e)}")

    # =====================================
    # GET DISCOUNTS BY CATEGORY
    # =====================================

    @staticmethod
    def get_by_category(category_id):
        """
        Lấy tất cả discounts của một danh mục
        """
        try:
            discounts = Discount.query.filter(
                Discount.category_id == category_id,
                Discount.discount_level == "category"
            ).order_by(Discount.priority.desc()).all()

            data = []
            for discount in discounts:
                data.append({
                    "id": discount.id,
                    "discount_type": discount.discount_type,
                    "discount_value": str(discount.discount_value),
                    "start_at": discount.start_at.isoformat() if discount.start_at else None,
                    "end_at": discount.end_at.isoformat() if discount.end_at else None,
                    "priority": discount.priority,
                    "is_active": discount.is_active
                })

            return success("Discounts by category", data)

        except Exception as e:
            return error(f"Get discounts by category failed: {str(e)}")