from django.db import models

# Create your models here.
# citas/models.py
from django.db import models
from django.contrib.auth.models import User # Usaremos el modelo de usuario de Django

# Modelo del servicio que se puede reservar
class Servicio(models.Model):
    nombre = models.CharField(max_length=100)
    duracion_minutos = models.IntegerField(default=30)
    precio = models.DecimalField(max_digits=6, decimal_places=2)

    def __str__(self):
        return self.nombre

# Modelo de la cita (la reserva)
class Cita(models.Model):
    cliente = models.ForeignKey(User, on_delete=models.CASCADE)
    servicio = models.ForeignKey(Servicio, on_delete=models.CASCADE)
    fecha = models.DateField()
    hora_inicio = models.TimeField()
    hora_fin = models.TimeField()
    
    # Campo opcional para estado (pendiente, confirmada, cancelada)
    ESTADOS = [
        ('PENDIENTE', 'Pendiente'),
        ('CONFIRMADA', 'Confirmada'),
        ('CANCELADA', 'Cancelada'),
    ]
    estado = models.CharField(max_length=10, choices=ESTADOS, default='PENDIENTE')

    class Meta:
        # Esto asegura que no se pueda tener dos citas para el mismo usuario a la misma hora
        unique_together = ('cliente', 'fecha', 'hora_inicio') 

    def __str__(self):
        return f"Cita de {self.cliente.username} para {self.servicio.nombre} el {self.fecha}"

# Importante: No olvides agregar 'citas' a INSTALLED_APPS en settings.py