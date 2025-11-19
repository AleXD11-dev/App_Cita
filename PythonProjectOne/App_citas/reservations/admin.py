from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from .models import Servicio, Cita


@admin.register(Servicio)
class ServicioAdmin(admin.ModelAdmin):
    """
    Configuración del admin para el modelo Servicio.
    """
    list_display = ['id', 'nombre', 'duracion_minutos', 'precio', 'formatear_precio']
    list_display_links = ['id', 'nombre']
    search_fields = ['nombre']
    list_filter = ['precio', 'duracion_minutos']
    ordering = ['nombre']
    
    fieldsets = (
        ('Información del Servicio', {
            'fields': ('nombre', 'duracion_minutos', 'precio')
        }),
    )
    
    def formatear_precio(self, obj):
        """Muestra el precio formateado con símbolo de moneda."""
        return f"${obj.precio:.2f}"
    formatear_precio.short_description = 'Precio'
    formatear_precio.admin_order_field = 'precio'


@admin.register(Cita)
class CitaAdmin(admin.ModelAdmin):
    """
    Configuración del admin para el modelo Cita.
    """
    list_display = [
        'id', 'cliente_link', 'servicio_link', 'fecha', 
        'hora_inicio', 'hora_fin', 'estado_badge', 'acciones'
    ]
    list_display_links = ['id']
    list_filter = ['estado', 'fecha', 'servicio']
    search_fields = ['cliente__username', 'cliente__email', 'servicio__nombre']
    date_hierarchy = 'fecha'
    ordering = ['-fecha', '-hora_inicio']
    
    fieldsets = (
        ('Información de la Cita', {
            'fields': ('cliente', 'servicio', 'fecha', 'hora_inicio', 'hora_fin', 'estado')
        }),
    )
    
    readonly_fields = []  # Puedes agregar campos aquí si quieres que sean solo lectura
    
    def cliente_link(self, obj):
        """Muestra un enlace al usuario/cliente."""
        url = reverse('admin:auth_user_change', args=[obj.cliente.pk])
        return format_html('<a href="{}">{}</a>', url, obj.cliente.username)
    cliente_link.short_description = 'Cliente'
    cliente_link.admin_order_field = 'cliente__username'
    
    def servicio_link(self, obj):
        """Muestra un enlace al servicio."""
        url = reverse('admin:reservations_servicio_change', args=[obj.servicio.pk])
        return format_html('<a href="{}">{}</a>', url, obj.servicio.nombre)
    servicio_link.short_description = 'Servicio'
    servicio_link.admin_order_field = 'servicio__nombre'
    
    def estado_badge(self, obj):
        """Muestra el estado con colores."""
        colores = {
            'PENDIENTE': 'orange',
            'CONFIRMADA': 'green',
            'CANCELADA': 'red',
        }
        color = colores.get(obj.estado, 'gray')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 10px; '
            'border-radius: 3px; font-weight: bold;">{}</span>',
            color,
            obj.get_estado_display()
        )
    estado_badge.short_description = 'Estado'
    estado_badge.admin_order_field = 'estado'
    
    def acciones(self, obj):
        """Botones de acción rápida."""
        if obj.estado != 'CONFIRMADA':
            url_confirmar = reverse('admin:reservations_cita_change', args=[obj.pk])
            return format_html(
                '<a href="{}" style="background-color: green; color: white; '
                'padding: 5px 10px; text-decoration: none; border-radius: 3px;">Confirmar</a>',
                url_confirmar
            )
        return '-'
    acciones.short_description = 'Acciones'
    
    # Acciones personalizadas para el admin
    actions = ['marcar_como_confirmadas', 'marcar_como_canceladas']
    
    def marcar_como_confirmadas(self, request, queryset):
        """Acción para marcar múltiples citas como confirmadas."""
        count = queryset.update(estado='CONFIRMADA')
        self.message_user(request, f'{count} cita(s) marcada(s) como confirmada(s).')
    marcar_como_confirmadas.short_description = 'Marcar como confirmadas'
    
    def marcar_como_canceladas(self, request, queryset):
        """Acción para marcar múltiples citas como canceladas."""
        count = queryset.update(estado='CANCELADA')
        self.message_user(request, f'{count} cita(s) marcada(s) como cancelada(s).')
    marcar_como_canceladas.short_description = 'Marcar como canceladas'
