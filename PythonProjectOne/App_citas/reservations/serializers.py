from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Servicio, Cita


class ServicioSerializer(serializers.ModelSerializer):
    """
    Serializer para el modelo Servicio.
    Convierte objetos Servicio a JSON y viceversa.
    """
    class Meta:
        model = Servicio
        fields = ['id', 'nombre', 'duracion_minutos', 'precio']
        read_only_fields = ['id']


class UserSerializer(serializers.ModelSerializer):
    """
    Serializer básico para mostrar información del usuario.
    """
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name']
        read_only_fields = ['id']


class CitaSerializer(serializers.ModelSerializer):
    """
    Serializer para el modelo Cita.
    Incluye información del servicio y del cliente.
    """
    servicio = ServicioSerializer(read_only=True)
    servicio_id = serializers.PrimaryKeyRelatedField(
        queryset=Servicio.objects.all(),
        source='servicio',
        write_only=True
    )
    cliente = UserSerializer(read_only=True)
    cliente_id = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(),
        source='cliente',
        write_only=True
    )
    estado_display = serializers.CharField(
        source='get_estado_display',
        read_only=True
    )

    class Meta:
        model = Cita
        fields = [
            'id', 'cliente', 'cliente_id', 'servicio', 'servicio_id',
            'fecha', 'hora_inicio', 'hora_fin', 'estado', 'estado_display'
        ]
        read_only_fields = ['id', 'cliente']

    def validate(self, data):
        """
        Validación personalizada para asegurar que:
        - La hora_fin sea mayor que hora_inicio
        - No haya conflictos de horarios
        """
        hora_inicio = data.get('hora_inicio')
        hora_fin = data.get('hora_fin')
        fecha = data.get('fecha')
        
        # Obtener cliente: primero de data (si cliente_id fue proporcionado), 
        # luego de self.instance si existe (para updates)
        cliente = data.get('cliente') or (self.instance.cliente if self.instance else None)

        if hora_inicio and hora_fin:
            if hora_fin <= hora_inicio:
                raise serializers.ValidationError({
                    'hora_fin': 'La hora de fin debe ser posterior a la hora de inicio.'
                })

        # Validar que no haya citas solapadas para el mismo cliente
        # Solo validar si tenemos todos los datos necesarios
        if fecha and cliente and hora_inicio and hora_fin:
            citas_existentes = Cita.objects.filter(
                cliente=cliente,
                fecha=fecha,
                estado__in=['PENDIENTE', 'CONFIRMADA']
            )
            
            if self.instance:
                citas_existentes = citas_existentes.exclude(pk=self.instance.pk)
            
            for cita in citas_existentes:
                if (hora_inicio < cita.hora_fin and hora_fin > cita.hora_inicio):
                    raise serializers.ValidationError({
                        'hora_inicio': 'Ya tienes una cita en este horario.'
                    })

        return data



