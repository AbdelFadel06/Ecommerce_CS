from django.shortcuts import render
from rest_framework.response import Response
from rest_framework import status, generics
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken
from .serializers import RegisterSerializer, UserSerializer, LoginSerializer
from django.contrib.auth import get_user_model,authenticate


from rest_framework import viewsets, permissions
from users.models import Favorite
from .serializers import FavoriteSerializer, FavoriteDetailSerializer


User = get_user_model()


class RegisterView(generics.CreateAPIView):
  queryset= User.objects.all()
  serializer_class= RegisterSerializer
  permission_classes = [AllowAny]


class LoginView(generics.GenericAPIView):
  permission_classes = [AllowAny]
  serializer_class= LoginSerializer

  def post(self, request):
    username = request.data.get('username')
    password = request.data.get('password')

    user = authenticate(username=username, password=password)
    if user is not None:
      refresh = RefreshToken.for_user(user)
      return Response(
        {
          'refresh': str(refresh),
          'access' : str(refresh.access_token),
          'user' : UserSerializer(user).data
        }, status=status.HTTP_200_OK
      )
    else :
      return Response({'error': "Nom d'utilisateur ou Mot de Passe incorrect"}, status=status.HTTP_401_UNAUTHORIZED)


class UserInfoView(generics.RetrieveAPIView):
  permission_classes = [IsAuthenticated]
  serializer_class = UserSerializer


  def get_object(self):
    return self.request.user



class FavoriteViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = FavoriteSerializer

    def get_queryset(self):
        # Récupère uniquement les favoris de l'utilisateur connecté
        return Favorite.objects.filter(user=self.request.user)

    def get_serializer_class(self):
        # Pour GET on renvoie les détails du produit
        if self.action == 'list':
            return FavoriteDetailSerializer
        return FavoriteSerializer

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
