from django.shortcuts import get_object_or_404
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q, Prefetch
from .models import Category, Product, ProductImage, Inventory, InventoryHistory
from .serializers import (
    CategorySerializer, ProductSerializer, ProductDetailSerializer,
    ProductImageSerializer, InventorySerializer, InventoryHistorySerializer, ProductCreateSerializer
)
from rest_framework.parsers import MultiPartParser, FormParser
from django.http import JsonResponse

class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer

    @action(detail=True, methods=['get'])
    def products(self, request, pk=None):
        category = self.get_object()
        products = category.products.filter(in_stock=True)

        page = self.paginate_queryset(products)
        if page is not None:
            serializer = ProductSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = ProductSerializer(products, many=True)
        return Response(serializer.data)

class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    filterset_fields = ['categories', 'featured', 'in_stock']
    search_fields = ['name', 'description']  # Ajout de description
    ordering_fields = ['price', 'name', 'created_at']  # Correction: 'price' au lieu de 'ptice'
    ordering = ['-created_at']

    def get_queryset(self):
        queryset = Product.objects.prefetch_related(
            'categories',
            'images',
            'attributes',
            'inventory'
        ).select_related('inventory')

        category_id = self.request.query_params.get('category')
        if category_id:
            queryset = queryset.filter(categories__id=category_id)

        min_price = self.request.query_params.get('min_price')
        max_price = self.request.query_params.get('max_price')
        if min_price:
            queryset = queryset.filter(price__gte=min_price)
        if max_price:
            queryset = queryset.filter(price__lte=max_price)

        featured = self.request.query_params.get('featured')
        if featured and featured.lower() == "true":
            queryset = queryset.filter(featured=True)

        return queryset

    # def get_serializer_class(self):
    #     if self.action == 'retrieve':
    #         return ProductDetailSerializer
    #     return ProductSerializer


    def get_serializer_class(self):
      if self.action in ['create', 'update', 'partial_update']:
          return ProductCreateSerializer
      elif self.action == 'retrieve':
          return ProductDetailSerializer
      return ProductSerializer


    @action(detail=True, methods=['post'])
    def add_to_category(self, request, pk=None):
        product = self.get_object()
        category_id = request.data.get('category_id')

        if not category_id:
            return Response(
                {'error': 'Category is required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        category = get_object_or_404(Category, id=category_id)
        product.categories.add(category)

        return Response({'status': 'Category added'})

    @action(detail=True, methods=['post'])
    def remove_from_category(self, request, pk=None):
        product = self.get_object()
        category_id = request.data.get('category_id')

        if not category_id:
            return Response(
                {'error': 'Category is required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        category = get_object_or_404(Category, id=category_id)
        product.categories.remove(category)

        return Response({'status': 'Category removed'})

    @action(detail=False, methods=['get'])
    def featured(self, request):
        featured_products = self.get_queryset().filter(featured=True, in_stock=True)

        page = self.paginate_queryset(featured_products)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(featured_products, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def search(self, request):
        query = request.query_params.get('q', '')

        if not query:
            return Response(
                {'error': 'Query parameter q is required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        products = self.get_queryset().filter(
            Q(name__icontains=query) |
            Q(description__icontains=query)
        )

        page = self.paginate_queryset(products)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(products, many=True)
        return Response(serializer.data)





    # Ajoutez ces parser classes pour gérer les fichiers
    parser_classes = [MultiPartParser, FormParser]

    # Endpoint pour uploader plusieurs images
    @action(detail=True, methods=['POST'], parser_classes=[MultiPartParser, FormParser])
    def upload_images(self, request, pk=None):
        product = self.get_object()
        images = request.FILES.getlist('images')  # 'images' est le nom du champ

        if not images:
            return Response(
                {'error': 'Aucune image fournie'},
                status=status.HTTP_400_BAD_REQUEST
            )

        created_images = []
        for image in images:
            # Vérifier la taille du fichier (max 10MB)
            if image.size > 10 * 1024 * 1024:
                return Response(
                    {'error': f'L\'image {image.name} dépasse la taille maximale de 10MB'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Vérifier le type de fichier
            if not image.content_type.startswith('image/'):
                return Response(
                    {'error': f'Le fichier {image.name} n\'est pas une image valide'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            product_image = ProductImage.objects.create(
                product=product,
                image=image,
                alt_text=request.data.get('alt_text', f'Image de {product.name}')
            )
            created_images.append(product_image)

        serializer = ProductImageSerializer(created_images, many=True)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    # Endpoint pour supprimer une image
    @action(detail=True, methods=['DELETE'])
    def delete_image(self, request, pk=None):
        image_id = request.data.get('image_id')

        if not image_id:
            return Response(
                {'error': 'Le paramètre image_id est requis'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            image = ProductImage.objects.get(id=image_id, product_id=pk)
            image.delete()
            return Response({'status': 'Image supprimée avec succès'})
        except ProductImage.DoesNotExist:
            return Response(
                {'error': 'Image non trouvée'},
                status=status.HTTP_404_NOT_FOUND
            )

    # Endpoint pour définir une image par défaut
    @action(detail=True, methods=['POST'])
    def set_default_image(self, request, pk=None):
        image_id = request.data.get('image_id')

        if not image_id:
            return Response(
                {'error': 'Le paramètre image_id est requis'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            # Réinitialiser toutes les images par défaut
            ProductImage.objects.filter(product_id=pk).update(is_default=False)

            # Définir la nouvelle image par défaut
            image = ProductImage.objects.get(id=image_id, product_id=pk)
            image.is_default = True
            image.save()

            return Response({'status': 'Image par défaut définie avec succès'})
        except ProductImage.DoesNotExist:
            return Response(
                {'error': 'Image non trouvée'},
                status=status.HTTP_404_NOT_FOUND
            )

    # Endpoint pour mettre à jour le texte alternatif d'une image
    @action(detail=True, methods=['PATCH'])
    def update_image_alt_text(self, request, pk=None):
        image_id = request.data.get('image_id')
        alt_text = request.data.get('alt_text', '')

        if not image_id:
            return Response(
                {'error': 'Le paramètre image_id est requis'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            image = ProductImage.objects.get(id=image_id, product_id=pk)
            image.alt_text = alt_text
            image.save()

            serializer = ProductImageSerializer(image)
            return Response(serializer.data)
        except ProductImage.DoesNotExist:
            return Response(
                {'error': 'Image non trouvée'},
                status=status.HTTP_404_NOT_FOUND
            )

    # Surcharge de la méthode update pour gérer les images lors de la mise à jour
    def update(self, request, *args, **kwargs):
        # Gérer les images à supprimer
        images_to_delete = request.data.getlist('images_to_delete[]')
        if images_to_delete:
            ProductImage.objects.filter(
                id__in=images_to_delete,
                product_id=kwargs['pk']
            ).delete()

        # Appeler la méthode update parente
        return super().update(request, *args, **kwargs)


class ProductImageViewSet(viewsets.ModelViewSet):
    serializer_class = ProductImageSerializer

    def get_queryset(self):
        product_pk = self.kwargs.get('product_pk')
        return ProductImage.objects.filter(product_id=product_pk)

    def perform_create(self, serializer):
        product_pk = self.kwargs.get('product_pk')
        product = get_object_or_404(Product, id=product_pk)
        serializer.save(product=product)



class InventoryViewSet(viewsets.ModelViewSet):
    queryset = Inventory.objects.select_related('product').all()
    serializer_class = InventorySerializer

    @action(detail=True, methods=['post'])
    def update_stock(self, request, pk=None):
        inventory = self.get_object()
        quantity = request.data.get('quantity')
        reason = request.data.get('reason', 'Manual update')

        if quantity is None:
            return Response(
                {'error': 'quantity is required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Créer l'entrée d'historique
        InventoryHistory.objects.create(
            inventory=inventory,
            quantity=quantity,
            reason=reason
        )

        # Mettre à jour le stock
        inventory.quantity = quantity
        inventory.save()

        # Mettre à jour le statut in_stock du produit
        inventory.product.in_stock = inventory.quantity > 0
        inventory.product.save()

        return Response(InventorySerializer(inventory).data)

class InventoryHistoryViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = InventoryHistorySerializer

    def get_queryset(self):
        # Récupère le inventory_pk depuis l'URL
        inventory_pk = self.kwargs.get('inventory_pk')
        if inventory_pk:
            return InventoryHistory.objects.filter(inventory_id=inventory_pk).order_by('-created_at')
        return InventoryHistory.objects.all().order_by('-created_at')
