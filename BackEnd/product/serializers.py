from rest_framework import serializers
from .models import Category, Product,Inventory,InventoryHistory, ProductAttributeValue, ProductImage

class CategorySerializer(serializers.ModelSerializer):
  product_count = serializers.SerializerMethodField()

  class Meta:
    model = Category
    fields = "__all__"

  def get_product_count(self, obj):
        # Retourne le nombre de produits dans cette catégorie
        return obj.products.count()


class ProductImageSerializer(serializers.ModelSerializer):
  class Meta:
    model = ProductImage
    fields = "__all__"


class ProductAttributeValueSerializer(serializers.ModelSerializer):
  attribute_name = serializers.CharField(source = 'attribute.name', read_only = True)

  class Meta:
    model = ProductAttributeValue
    fields = ['attribute_name', "value"]

class InventorySerializer(serializers.ModelSerializer):

  class Meta:
    model = Inventory
    fields = '__all__'



# serializers.py
class ProductCreateSerializer(serializers.ModelSerializer):
    categories = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=Category.objects.all(),
        required=False
    )

    compare_price = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        required=False,
        allow_null=True
    )

    images = serializers.ListField(
        child=serializers.ImageField(allow_empty_file=False, use_url=False),
        write_only=True,
        required=False
    )

    inventory_quantity = serializers.IntegerField(write_only=True, required=False, default=0)
    low_stock = serializers.IntegerField(write_only=True, required=False, default=5)
    featured = serializers.BooleanField(required=False, default=False)
    in_stock = serializers.BooleanField(required=False, default=True)

    class Meta:
        model = Product
        fields = [
            'name', 'description', 'price', 'compare_price',
            'categories', 'featured', 'in_stock',
            'inventory_quantity', 'low_stock', 'images'
        ]

    def create(self, validated_data):
        images_data = validated_data.pop('images', [])
        # CORRECTION: Gérer compare_price s'il n'est pas fourni
        if 'compare_price' not in validated_data or validated_data['compare_price'] is None:
            validated_data['compare_price'] = validated_data['price']  # Ou une autre valeur par défaut
        # Extraire les données pour l'inventaire
        inventory_quantity = validated_data.pop('inventory_quantity', 0)
        low_stock = validated_data.pop('low_stock', 5)

        # Extraire les catégories
        categories_data = validated_data.pop('categories', [])

        # Créer le produit
        product = Product.objects.create(**validated_data)

        # Ajouter les catégories
        if categories_data:
            product.categories.set(categories_data)

        # Créer l'inventaire
        Inventory.objects.create(
            product=product,
            quantity=inventory_quantity,
            low_stock=low_stock
        )

        for image_data in images_data:
            ProductImage.objects.create(
                product=product,
                image=image_data,
                alt_text=validated_data.get('name', 'Product image')
            )

        return product

    def update(self, instance, validated_data):
        if 'compare_price' in validated_data and validated_data['compare_price'] is None:
            validated_data['compare_price'] = instance.price
        # Extraire les données pour l'inventaire
        inventory_quantity = validated_data.pop('inventory_quantity', None)
        low_stock = validated_data.pop('low_stock', None)

        # Extraire les catégories
        categories_data = validated_data.pop('categories', None)

        # Mettre à jour les champs de base
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        # Mettre à jour les catégories si fournies
        if categories_data is not None:
            instance.categories.set(categories_data)

        # Mettre à jour l'inventaire si fourni
        if hasattr(instance, 'inventory'):
            if inventory_quantity is not None:
                instance.inventory.quantity = inventory_quantity
            if low_stock is not None:
                instance.inventory.low_stock = low_stock
            instance.inventory.save()
        elif inventory_quantity is not None or low_stock is not None:
            # Créer l'inventaire s'il n'existe pas
            Inventory.objects.create(
                product=instance,
                quantity=inventory_quantity or 0,
                low_stock=low_stock or 5
            )

        return instance

class ProductSerializer(serializers.ModelSerializer):
  categories = CategorySerializer(many =True, read_only = True)
  images = ProductImageSerializer(many = True, read_only = True)
  attributes = ProductAttributeValueSerializer(many = True, read_only = True)
  inventory = InventorySerializer(read_only = True)

  has_discount =  serializers.BooleanField(read_only = True)
  discount_percentage = serializers.IntegerField(read_only = True)

  category_ids = serializers.PrimaryKeyRelatedField(
    many =True, write_only = True, queryset= Category.objects.all(), source = 'categories', required = False
  )

  class Meta:
    model = Product
    fields = [
            'id', 'name', 'description', 'price', 'compare_price',
            'featured', 'in_stock', 'created_at', 'updated_at',
            'categories', 'images', 'attributes', 'inventory',
            'has_discount', 'discount_percentage', 'category_ids'
        ]
    read_only_fields = ['created_at', 'updated_at']


class ProductDetailSerializer(ProductSerializer):
    # Serializer détaillé avec plus d'informations
    inventory_history = serializers.SerializerMethodField()

    class Meta(ProductSerializer.Meta):
        fields = ProductSerializer.Meta.fields + ['inventory_history']

    def get_inventory_history(self, obj):
        if hasattr(obj, 'inventory'):
            history = obj.inventory.history.all()[:10]  # 10 derniers historiques
            from .serializers import InventoryHistorySerializer
            return InventoryHistorySerializer(history, many=True).data
        return []


class InventoryHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = InventoryHistory
        fields = ['quantity', 'reason', 'created_at']
