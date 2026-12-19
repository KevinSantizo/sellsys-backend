from rest_framework import serializers

from common.serializers import CompanyOwnedModelSerializer

from .models import Brand, Category, Product, UnitOfMeasure

from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from branches.models import Branch
from inventory.models import (
    InventoryLot,
    InventoryMovement,
    InventoryMovementType,
    ProductStock,
)

from django.db.models import F

class CategorySummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = (
            'id',
            'name',
            'is_active',
        )

        read_only_fields = fields


class CategoryListSerializer(serializers.ModelSerializer):
    parent_name = serializers.CharField(
        source='parent.name',
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = Category
        fields = (
            'id',
            'name',
            'parent_name',
            'is_active',
        )

        read_only_fields = fields


class CategoryDetailSerializer(
    CompanyOwnedModelSerializer
):
    parent_id = serializers.PrimaryKeyRelatedField(
        source='parent',
        queryset=Category.objects.filter(is_active=True),
        required=False,
        allow_null=True,
        write_only=True,
    )

    parent = CategorySummarySerializer(
        read_only=True,
    )

    children = CategorySummarySerializer(
        many=True,
        read_only=True,
    )

    class Meta:
        model = Category
        fields = (
            'id',
            'company_id',
            'name',
            'description',
            'parent_id',
            'parent',
            'children',
            'is_active',
            'created_at',
            'updated_at',
        )

        read_only_fields = (
            'id',
            'parent',
            'children',
            'created_at',
            'updated_at',
        )

    def validate(self, attrs):
        attrs = super().validate(attrs)

        parent = attrs.get('parent')

        if parent is None:
            return attrs

        company = attrs.get('company')

        if self.instance:
            company = self.instance.company

        if parent.company_id != company.id:
            raise serializers.ValidationError({
                'parent_id': (
                    'La categoría padre no pertenece '
                    'a la empresa seleccionada.'
                ),
            })

        if (
            self.instance
            and parent.id == self.instance.id
        ):
            raise serializers.ValidationError({
                'parent_id': (
                    'Una categoría no puede ser '
                    'su propio padre.'
                ),
            })

        current_parent = parent

        while current_parent is not None:
            if (
                self.instance
                and current_parent.id == self.instance.id
            ):
                raise serializers.ValidationError({
                    'parent_id': (
                        'La categoría seleccionada produciría '
                        'una relación circular.'
                    ),
                })

            current_parent = current_parent.parent

        return attrs


class BrandListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Brand
        fields = (
            'id',
            'name',
            'is_active',
        )

        read_only_fields = fields


class BrandDetailSerializer(
    CompanyOwnedModelSerializer
):
    class Meta:
        model = Brand
        fields = (
            'id',
            'company_id',
            'name',
            'description',
            'is_active',
            'created_at',
            'updated_at',
        )

        read_only_fields = (
            'id',
            'created_at',
            'updated_at',
        )


class UnitOfMeasureListSerializer(
    serializers.ModelSerializer
):
    unit_type_display = serializers.CharField(
        source='get_unit_type_display',
        read_only=True,
    )

    class Meta:
        model = UnitOfMeasure
        fields = (
            'id',
            'name',
            'symbol',
            'unit_type',
            'unit_type_display',
            'allows_decimal',
            'is_active',
        )

        read_only_fields = fields


class UnitOfMeasureDetailSerializer(
    CompanyOwnedModelSerializer
):
    symbol = serializers.CharField(
        required=False,
        allow_blank=True,
        trim_whitespace=True,
    )

    unit_type_display = serializers.CharField(
        source='get_unit_type_display',
        read_only=True,
    )

    class Meta:
        model = UnitOfMeasure
        fields = (
            'id',
            'company_id',
            'name',
            'symbol',
            'unit_type',
            'unit_type_display',
            'allows_decimal',
            'is_active',
            'created_at',
            'updated_at',
        )

        read_only_fields = (
            'id',
            'unit_type_display',
            'created_at',
            'updated_at',
        )

    def validate(self, attrs):
        attrs = super().validate(attrs)
        raw_symbol = attrs.get('symbol')
        if not raw_symbol or not raw_symbol.strip():
            name = attrs.get('name')
            if name is None and self.instance is not None:
                name = self.instance.name

            attrs['symbol'] = (name or '').strip()

        return attrs

class ProductListSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(
        source="company.name",
        read_only=True,
    )

    category_name = serializers.CharField(
        source="category.name",
        read_only=True,
        allow_null=True,
    )

    brand_name = serializers.CharField(
        source="brand.name",
        read_only=True,
        allow_null=True,
    )

    base_unit_symbol = serializers.CharField(
        required=False,
        source="base_unit.symbol",
        read_only=True,
        allow_null=True,
    )

    product_type_display = serializers.CharField(
        source="get_product_type_display",
        read_only=True,
    )

    current_stock = serializers.DecimalField(
        max_digits=14,
        decimal_places=3,
        read_only=True,
    )

    content_unit_symbol = serializers.CharField(
        required=False,
        source="content_unit.symbol",
        read_only=True,
        allow_null=True,
    )

    next_expiration_date = serializers.DateField(
        read_only=True,
    )

    class Meta:
        model = Product
        fields = (
            "id",
            "company_name",
            "name",
            "sku",
            "barcode",
            "product_type",
            "product_type_display",
            "category_name",
            "brand_name",
            "base_unit_symbol",
            "cost_price",
            "sale_price",
            "track_inventory",
            "current_stock",
            "is_active",
            "content_quantity",
            "content_unit_symbol",
            "image_url",
            "image_public_id",
            "next_expiration_date",
        )

        read_only_fields = fields


class ProductDetailSerializer(
    CompanyOwnedModelSerializer
):
    company_name = serializers.CharField(
        source="company.name",
        read_only=True,
    )

    category_id = serializers.PrimaryKeyRelatedField(
        source="category",
        queryset=Category.objects.all(),
        required=False,
        allow_null=True,
        write_only=True,
    )

    category = CategorySummarySerializer(
        read_only=True,
    )

    brand_id = serializers.PrimaryKeyRelatedField(
        source="brand",
        queryset=Brand.objects.all(),
        required=False,
        allow_null=True,
        write_only=True,
    )

    brand = BrandListSerializer(
        read_only=True,
    )

    base_unit_id = serializers.PrimaryKeyRelatedField(
        source="base_unit",
        queryset=UnitOfMeasure.objects.all(),
        required=False,
        allow_null=True,
        write_only=True,
    )

    base_unit = UnitOfMeasureListSerializer( read_only=True, )

    content_unit_id = serializers.PrimaryKeyRelatedField(
        source="content_unit",
        queryset=UnitOfMeasure.objects.all(),
        required=False,
        allow_null=True,
        write_only=True,
    )

    content_unit = UnitOfMeasureListSerializer(
        read_only=True,
    )

    package_unit_id = serializers.PrimaryKeyRelatedField(
        source="package_unit",
        queryset=UnitOfMeasure.objects.filter(
            is_active=True,
        ),
        required=False,
        allow_null=True,
        write_only=True,
    )

    package_unit = UnitOfMeasureListSerializer(
        read_only=True,
    )

    product_type_display = serializers.CharField(
        source="get_product_type_display",
        read_only=True,
    )

    branch_id = serializers.UUIDField(
        write_only=True,
        required=False,
        allow_null=True,
    )

    initial_stock = serializers.DecimalField(
        max_digits=14,
        decimal_places=3,
        min_value=Decimal("0.000"),
        write_only=True,
        required=False,
    )

    initial_lot_number = serializers.CharField(
        max_length=100,
        write_only=True,
        required=False,
        allow_blank=True,
        allow_null=True,
        default="",
    )

    initial_expiration_date = serializers.DateField(
        write_only=True,
        required=False,
        allow_null=True,
        default=None,
    )

    current_stock = serializers.DecimalField(
        max_digits=14,
        decimal_places=3,
        read_only=True,
    )

    def _get_initial_lot(self, obj):
        lots = obj.inventory_lots.filter(
            purchase_item__isnull=True,
        )

        request = self.context.get("request")
        branch_id = (
            request.query_params.get("branch_id")
            if request is not None
            else None
        )

        if branch_id:
            lots = lots.filter(branch_id=branch_id)

        return lots.order_by(
            "-received_at",
        ).first()

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        lot = self._get_initial_lot(instance)

        representation["initial_lot_number"] = (
            lot.lot_number
            if lot
            else None
        )
        representation["initial_expiration_date"] = (
            lot.expiration_date.isoformat()
            if lot and lot.expiration_date
            else None
        )

        return representation


    class Meta:
        model = Product
        fields = (
            "id",
            "company_id",
            "company_name",
            "name",
            "description",
            "sku",
            "barcode",
            "product_type",
            "product_type_display",
            "category_id",
            "category",
            "brand_id",
            "brand",
            "base_unit_id",
            "base_unit",
            "cost_price",
            "package_quantity",
            "package_unit_id",
            "package_unit",
            "content_quantity",
            "content_unit_id",
            "content_unit",
            "sale_price",
            "track_inventory",
            "is_active",
            "created_at",
            "updated_at",
            "branch_id",
            "initial_stock",
            "initial_lot_number",
            "initial_expiration_date",
            "image_url",
            "image_public_id",
            "current_stock"
        )

        read_only_fields = (
            "id",
            "company_name",
            "product_type_display",
            "category",
            "brand",
            "base_unit",
            "content_unit",
            "created_at",
            "package_unit",
            "content_unit",
            "updated_at",
        )

    def validate_name(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "El nombre del producto es obligatorio."
            )

        return value

    def validate_sku(self, value):
        value = value.strip().upper()

        if not value:
            raise serializers.ValidationError(
                "El SKU es obligatorio."
            )

        return value

    def validate_barcode(self, value):
        if not value:
            return None

        value = value.strip()

        return value or None

    def validate(self, attrs):
        attrs = super().validate(attrs)

        if self.instance:
            company = self.instance.company
        else:
            company = attrs["company"]

        category = attrs.get(
            "category",
            self.instance.category
            if self.instance
            else None,
        )

        brand = attrs.get(
            "brand",
            self.instance.brand
            if self.instance
            else None,
        )

        base_unit = attrs.get(
            "base_unit",
            self.instance.base_unit
            if self.instance
            else None,
        )

        package_quantity = attrs.get(
            "package_quantity",
            self.instance.package_quantity
            if self.instance
            else None,
        )

        package_unit = attrs.get(
            "package_unit",
            self.instance.package_unit
            if self.instance
            else None,
        )

        content_quantity = attrs.get(
            "content_quantity",
            self.instance.content_quantity
            if self.instance
            else None,
        )

        content_unit = attrs.get(
            "content_unit",
            self.instance.content_unit
            if self.instance
            else None,
        )

        product_type = attrs.get(
            "product_type",
            self.instance.product_type
            if self.instance
            else Product.ProductType.PRODUCT,
        )

        sku = attrs.get(
            "sku",
            self.instance.sku
            if self.instance
            else None,
        )

        barcode = attrs.get(
            "barcode",
            self.instance.barcode
            if self.instance
            else None,
        )

        errors = {}

        if category and category.company_id != company.id:
            errors["category_id"] = (
                "La categoría no pertenece a "
                "la empresa seleccionada."
            )

        if category and not category.is_active:
            errors["category_id"] = (
                "La categoría seleccionada no está activa."
            )

        if brand and not brand.is_active:
            errors["brand_id"] = (
                "La marca seleccionada no está activa."
            )

        if brand and brand.company_id != company.id:
            errors["brand_id"] = (
                "La marca no pertenece a "
                "la empresa seleccionada."
            )

        if base_unit and not base_unit.is_active:
            errors["base_unit_id"] = (
                "La unidad de inventario seleccionada no está activa."
            )

        if base_unit and base_unit.company_id != company.id:
            errors["base_unit_id"] = (
                "La unidad de medida no pertenece a "
                "la empresa seleccionada."
            )

        if package_unit and package_unit.company_id != company.id:
            errors["package_unit_id"] = (
                "La unidad interna no pertenece a "
                "la empresa seleccionada."
            )

        if package_quantity is not None  and package_quantity <= 0:
            errors["package_quantity"] = (
                "La cantidad por empaque debe ser mayor que cero."
            )

        if package_quantity is None  and package_unit is not None:
            errors["package_quantity"] = (
                "Debes indicar cuántas unidades contiene el empaque."
            )

        if package_quantity is not None and package_unit is None:
            errors["package_unit_id"] = (
                "Debes seleccionar la unidad interna."
            )

        if content_unit and not content_unit.is_active:
            errors["content_unit_id"] = (
                "La unidad de la presentación seleccionada no está activa."
            )

        if content_unit and content_unit.company_id != company.id:
            errors["content_unit_id"] = (
                "La unidad de contenido no pertenece a "
                "la empresa seleccionada."
            )

        if content_quantity is not None and content_quantity <= 0:
            errors["content_quantity"] = (
                "El contenido debe ser mayor que cero."
            )

        if content_quantity is None  and content_unit is not None:
            errors["content_quantity"] = (
                "Debes indicar la presentación."
            )

        if content_quantity is not None and content_unit is None:
            errors["content_unit_id"] = (
                "Debes seleccionar la unidad de contenido."
            )

        if product_type == Product.ProductType.PRODUCT and base_unit is None:
            errors["base_unit_id"] = (
                "Los productos físicos deben tener "
                "una unidad de medida base."
            )

        if product_type == Product.ProductType.SERVICE:
            if attrs.get("track_inventory") is True:
                errors["track_inventory"] = (
                    "Un servicio no puede controlar inventario."
                )

            attrs["track_inventory"] = False

        sku_queryset = Product.objects.filter(
            company=company,
            sku__iexact=sku,
        )

        if self.instance:
            sku_queryset = sku_queryset.exclude(
                id=self.instance.id,
            )

        if sku_queryset.exists():
            errors["sku"] = (
                "Ya existe un producto con este SKU "
                "en la empresa."
            )

        if barcode:
            barcode_queryset = Product.objects.filter(
                company=company,
                barcode=barcode,
            )

            if self.instance:
                barcode_queryset = (
                    barcode_queryset.exclude(
                        id=self.instance.id,
                    )
                )

            if barcode_queryset.exists():
                errors["barcode"] = (
                    "Ya existe un producto con este "
                    "código de barras en la empresa."
                )

        # Stock inicial solamente aplica al crear
        if self.instance is None:
            branch_id = attrs.get("branch_id")
            initial_stock = attrs.get(
                "initial_stock",
                Decimal("0.000"),
            )

            initial_lot_number = (
                attrs.get("initial_lot_number") or ""
            ).strip()
            initial_expiration_date = attrs.get(
                "initial_expiration_date",
            )

            attrs["initial_lot_number"] = initial_lot_number

            track_inventory = attrs.get(
                "track_inventory",
                True,
            )

            if (
                product_type == Product.ProductType.SERVICE
                and (
                    initial_lot_number
                    or initial_expiration_date
                )
            ):
                errors["initial_lot_number"] = (
                    "Los servicios no pueden tener lotes "
                    "ni fechas de vencimiento."
                )

            if product_type == Product.ProductType.PRODUCT and track_inventory:
                if not branch_id:
                    errors["branch_id"] = (
                        "Debes seleccionar una sucursal "
                        "para registrar el stock inicial."
                    )

                if initial_stock < 0:
                    errors["initial_stock"] = (
                        "El stock inicial no puede ser negativo."
                    )

                if (
                    (
                        initial_lot_number
                        or initial_expiration_date
                    )
                    and initial_stock <= 0
                ):
                    errors["initial_stock"] = (
                        "Para registrar un lote o vencimiento "
                        "debes indicar un stock inicial mayor que cero."
                    )

                if (
                        base_unit
                        and not base_unit.allows_decimal
                        and initial_stock != initial_stock.to_integral_value()
                ):
                    errors["initial_stock"] = (
                        f"La unidad {base_unit.name} no permite "
                        "cantidades decimales."
                    )

                if branch_id:
                    try:
                        branch = Branch.objects.get(
                            id=branch_id,
                            company=company,
                            is_active=True,
                        )
                    except Branch.DoesNotExist:
                        errors["branch_id"] = (
                            "La sucursal no pertenece a la "
                            "empresa o está inactiva."
                        )

        if errors:
            raise serializers.ValidationError(errors)


        return attrs

    @transaction.atomic
    def update(self, instance, validated_data):
        stock_was_sent = "initial_stock" in validated_data
    
        branch_id = validated_data.pop(
            "branch_id",
            None,
        )
    
        stock_value = validated_data.pop(
            "initial_stock",
            None,
        )
    
        validated_data.pop(
            "initial_lot_number",
            None,
        )
    
        validated_data.pop(
            "initial_expiration_date",
            None,
        )
    
        product = super().update(
            instance,
            validated_data,
        )
    
        if (
            not stock_was_sent
            or product.product_type != Product.ProductType.PRODUCT
            or not product.track_inventory
        ):
            return product
    
        target_stock = (
            stock_value
            or Decimal("0.000")
        )
    
        branch = Branch.objects.get(
            id=branch_id,
            company=product.company,
            is_active=True,
        )
    
        ProductStock.objects.update_or_create(
            company=product.company,
            branch=branch,
            product=product,
            defaults={
                "quantity": target_stock,
            },
        )
    
        lots = list(
            InventoryLot.objects
            .select_for_update()
            .filter(
                company=product.company,
                branch=branch,
                product=product,
            )
            .order_by(
                F("expiration_date").asc(
                    nulls_last=True,
                ),
                "received_at",
                "lot_number",
                "id",
            )
        )
    
        current_lot_stock = sum(
            (
                lot.quantity_available
                or Decimal("0.000")
                for lot in lots
            ),
            Decimal("0.000"),
        )
    
        if target_stock < current_lot_stock:
            quantity_to_remove = (
                current_lot_stock - target_stock
            )
    
            for lot in reversed(lots):
                if quantity_to_remove <= Decimal("0.000"):
                    break
    
                available = (
                    lot.quantity_available
                    or Decimal("0.000")
                )
    
                quantity_removed = min(
                    available,
                    quantity_to_remove,
                )
    
                if quantity_removed <= Decimal("0.000"):
                    continue
    
                lot.quantity_available = (
                    available - quantity_removed
                )
    
                lot.save(
                    update_fields=[
                        "quantity_available",
                        "updated_at",
                    ]
                )
    
                quantity_to_remove -= quantity_removed
    
        elif target_stock > current_lot_stock:
            quantity_to_add = (
                target_stock - current_lot_stock
            )
    
            initial_lot = next(
                (
                    lot
                    for lot in lots
                    if lot.purchase_item_id is None
                ),
                None,
            )
    
            if initial_lot:
                current_available = (
                    initial_lot.quantity_available
                    or Decimal("0.000")
                )
    
                new_available = (
                    current_available
                    + quantity_to_add
                )
    
                initial_lot.quantity_available = (
                    new_available
                )
    
                initial_quantity = (
                    initial_lot.quantity_initial
                    or Decimal("0.000")
                )
    
                initial_lot.quantity_initial = max(
                    initial_quantity,
                    new_available,
                )
    
                initial_lot.save(
                    update_fields=[
                        "quantity_available",
                        "quantity_initial",
                        "updated_at",
                    ]
                )
    
            else:
                InventoryLot.objects.create(
                    company=product.company,
                    branch=branch,
                    product=product,
                    purchase_item=None,
                    lot_number=(
                        f"INI-{timezone.localdate().year}-"
                        f"{product.sku.strip().upper()}"
                    ),
                    quantity_initial=quantity_to_add,
                    quantity_available=quantity_to_add,
                    received_at=timezone.localdate(),
                    expiration_date=None,
                )
    
        return product


    @transaction.atomic
    def create(self, validated_data):
        request = self.context["request"]

        branch_id = validated_data.pop(
            "branch_id",
            None,
        )

        initial_stock = validated_data.pop(
            "initial_stock",
            Decimal("0.000"),
        )

        initial_lot_number = (
            validated_data.pop(
                "initial_lot_number",
                "",
            )
            or ""
        ).strip()

        initial_expiration_date = validated_data.pop(
            "initial_expiration_date",
            None,
        )

        product = super().create(
            validated_data
        )

        if (
                product.product_type
                != Product.ProductType.PRODUCT
                or not product.track_inventory
        ):
            return product

        branch = Branch.objects.get(
            id=branch_id,
            company=product.company,
            is_active=True,
        )

        stock = ProductStock.objects.create(
            company=product.company,
            branch=branch,
            product=product,
            quantity=initial_stock,
        )

        if initial_stock > 0:
            if not initial_lot_number:
                initial_lot_number = (
                    f"INI-{timezone.localdate().year}-"
                    f"{product.sku.strip().upper()}"
                )

            InventoryLot.objects.create(
                company=product.company,
                branch=branch,
                product=product,
                purchase_item=None,
                lot_number=initial_lot_number,
                quantity_initial=initial_stock,
                quantity_available=initial_stock,
                received_at=timezone.localdate(),
                expiration_date=initial_expiration_date,
            )

            InventoryMovement.objects.create(
                company=product.company,
                branch=branch,
                product=product,
                movement_type=(
                    InventoryMovementType.INITIAL_STOCK
                ),
                quantity=initial_stock,
                previous_stock=Decimal("0.000"),
                new_stock=stock.quantity,
                reference="PRODUCT-CREATION",
                notes=(
                    "Stock inicial registrado "
                    "al crear el producto."
                ),
                created_by=request.user,
            )

        return product
