from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.utils import timezone
from django.db.models import Q
from .models import Servicio, Cita
from .serializers import ServicioSerializer, CitaSerializer


class ServicioViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestionar servicios.
    
    Permite:
    - Listar todos los servicios (GET /api/servicios/)
    - Ver un servicio específico (GET /api/servicios/{id}/)
    - Crear un servicio (POST /api/servicios/) - Requiere autenticación
    - Actualizar un servicio (PUT/PATCH /api/servicios/{id}/) - Requiere autenticación
    - Eliminar un servicio (DELETE /api/servicios/{id}/) - Requiere autenticación
    """
    queryset = Servicio.objects.all()
    serializer_class = ServicioSerializer
    
    def get_permissions(self):
        """
        Los servicios pueden ser listados por cualquiera,
        pero solo usuarios autenticados pueden crearlos/modificarlos.
        """
        if self.action in ['list', 'retrieve']:
            permission_classes = [AllowAny]
        else:
            permission_classes = [IsAuthenticated]
        return [permission() for permission in permission_classes]


class CitaViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestionar citas.
    
    Permite:
    - Listar citas del usuario autenticado (GET /api/citas/)
    - Ver una cita específica (GET /api/citas/{id}/)
    - Crear una nueva cita (POST /api/citas/)
    - Actualizar una cita (PUT/PATCH /api/citas/{id}/)
    - Cancelar una cita (POST /api/citas/{id}/cancelar/)
    - Ver mis citas pendientes (GET /api/citas/mis_citas_pendientes/)
    """
    serializer_class = CitaSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """
        Los usuarios solo pueden ver sus propias citas,
        a menos que sean superusuarios (pueden ver todas).
        """
        user = self.request.user
        if user.is_superuser:
            return Cita.objects.all()
        return Cita.objects.filter(cliente=user)

    def perform_create(self, serializer):
        """
        Al crear una cita, automáticamente se asigna al usuario autenticado.
        """
        serializer.save(cliente=self.request.user)

    @action(detail=True, methods=['post'])
    def cancelar(self, request, pk=None):
        """
        Acción personalizada para cancelar una cita.
        Endpoint: POST /api/citas/{id}/cancelar/
        """
        cita = self.get_object()
        
        # Verificar que el usuario es el dueño de la cita o es superusuario
        if cita.cliente != request.user and not request.user.is_superuser:
            return Response(
                {'error': 'No tienes permiso para cancelar esta cita.'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        if cita.estado == 'CANCELADA':
            return Response(
                {'error': 'Esta cita ya está cancelada.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        cita.estado = 'CANCELADA'
        cita.save()
        
        serializer = self.get_serializer(cita)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def confirmar(self, request, pk=None):
        """
        Acción personalizada para confirmar una cita.
        Endpoint: POST /api/citas/{id}/confirmar/
        """
        cita = self.get_object()
        
        if cita.estado == 'CONFIRMADA':
            return Response(
                {'error': 'Esta cita ya está confirmada.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if cita.estado == 'CANCELADA':
            return Response(
                {'error': 'No se puede confirmar una cita cancelada.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        cita.estado = 'CONFIRMADA'
        cita.save()
        
        serializer = self.get_serializer(cita)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def mis_citas_pendientes(self, request):
        """
        Acción personalizada para obtener las citas pendientes del usuario.
        Endpoint: GET /api/citas/mis_citas_pendientes/
        """
        citas = self.get_queryset().filter(
            estado='PENDIENTE',
            fecha__gte=timezone.now().date()
        ).order_by('fecha', 'hora_inicio')
        
        serializer = self.get_serializer(citas, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def disponibles(self, request):
        """
        Acción personalizada para ver horarios disponibles en una fecha.
        Endpoint: GET /api/citas/disponibles/?fecha=2024-01-15&servicio_id=1
        """
        fecha = request.query_params.get('fecha')
        servicio_id = request.query_params.get('servicio_id')
        
        if not fecha or not servicio_id:
            return Response(
                {'error': 'Se requieren los parámetros fecha y servicio_id.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            servicio = Servicio.objects.get(pk=servicio_id)
        except Servicio.DoesNotExist:
            return Response(
                {'error': 'Servicio no encontrado.'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Obtener citas ocupadas en esa fecha
        citas_ocupadas = Cita.objects.filter(
            fecha=fecha,
            estado__in=['PENDIENTE', 'CONFIRMADA']
        ).values_list('hora_inicio', 'hora_fin')
        
        # Generar horarios disponibles (ejemplo: cada 30 minutos de 9:00 a 18:00)
        from datetime import datetime, time, timedelta
        horarios_disponibles = []
        hora_actual = time(9, 0)  # 9:00 AM
        hora_fin_dia = time(18, 0)  # 6:00 PM
        
        while hora_actual < hora_fin_dia:
            hora_fin_cita = (datetime.combine(datetime.today(), hora_actual) + 
                           timedelta(minutes=servicio.duracion_minutos)).time()
            
            if hora_fin_cita > hora_fin_dia:
                break
            
            # Verificar si el horario está disponible
            disponible = True
            for inicio_ocupado, fin_ocupado in citas_ocupadas:
                if hora_actual < fin_ocupado and hora_fin_cita > inicio_ocupado:
                    disponible = False
                    break
            
            if disponible:
                horarios_disponibles.append({
                    'hora_inicio': hora_actual.strftime('%H:%M'),
                    'hora_fin': hora_fin_cita.strftime('%H:%M')
                })
            
            # Siguiente horario (cada 30 minutos)
            hora_actual = (datetime.combine(datetime.today(), hora_actual) + 
                          timedelta(minutes=30)).time()
        
        return Response({
            'fecha': fecha,
            'servicio': servicio.nombre,
            'horarios_disponibles': horarios_disponibles
        })
