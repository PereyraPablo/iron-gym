

from datetime import datetime, time, timedelta

from models.clase_notificacion import Notificacion
from repositories.notificacion_repository import NotificacionRepository


class NotificacionService:
    """
    Servicio encargado de gestionar las reglas de negocio
    relacionadas con las notificaciones de las membresías.

    Genera avisos de vencimiento para los canales INTERNO
    y EMAIL. El envío de correos se realizará posteriormente
    mediante otro proceso.
    """

    def __init__(self):
        # Creamos el repositorio encargado de registrar
        # las notificaciones en MySQL.
        self.__repositorio = NotificacionRepository()

    # --------------------------------------------------
    # GENERACIÓN DE NOTIFICACIONES
    # --------------------------------------------------

    def generar_por_membresia(self, membresia):
        """
        Genera las notificaciones correspondientes a una membresía.

        Reglas:
            - Plan diario: aviso el día del vencimiento.
            - Los demás planes: avisos 7, 3 y 1 día antes,
              además del aviso del día del vencimiento.
            - Cada aviso se genera para INTERNO y EMAIL.

        Retorna:
            Una lista de objetos Notificacion.
        """

        # Importamos el modelo para verificar el tipo recibido.
        from models.clase_membresia import Membresia

        if not isinstance(membresia, Membresia):
            raise ValueError(
                "Los datos recibidos no corresponden a una membresía."
            )

        # Solamente se generan notificaciones para membresías vigentes.
        if membresia.estado != "VIGENTE":
            raise ValueError("La membresía debe estar vigente.")

        # Verificamos que la membresía tenga fechas asignadas.
        if (
            membresia.fecha_inicio is None
            or membresia.fecha_vencimiento is None
        ):
            raise ValueError("La membresía no tiene fechas de vigencia.")

        # La fecha de vencimiento no puede ser anterior al inicio.
        if membresia.fecha_vencimiento < membresia.fecha_inicio:
            raise ValueError("Las fechas de la membresía no son válidas.")

        # Verificamos que la membresía ya tenga su identificador.
        # Esto es necesario para asociar las notificaciones en MySQL.
        if membresia.id_membresia is None:
            raise ValueError(
                "La membresía debe estar registrada antes de generar notificaciones."
            )

        # Definimos los días de anticipación según el plan.
        if (
            membresia.unidad_duracion == "DIA"
            and membresia.duracion_contratada == 1
        ):
            dias_anticipacion = (0,)
        else:
            dias_anticipacion = (7, 3, 1, 0)

        # Cada aviso se genera para ambos canales.
        canales = ("INTERNO", "EMAIL")

        notificaciones = []

        # Obtenemos la fecha y hora actual una sola vez.
        ahora = datetime.now()

        for dias in dias_anticipacion:

            # Calculamos el día en que debe programarse el aviso.
            fecha_aviso = (
                membresia.fecha_vencimiento - timedelta(days=dias)
            )

            # El horario habitual de programación es a las 09:00.
            fecha_programada = datetime.combine(
                fecha_aviso,
                time(hour=9, minute=0)
            )

            # Si el horario programado ya pasó, utilizamos
            # la fecha y hora actual para permitir su procesamiento.
            if fecha_programada < ahora:
                fecha_programada = ahora

            # El aviso del día del vencimiento tiene un tipo diferente.
            if dias == 0:
                tipo = "VENCIMIENTO"

                mensaje = (
                    f"Tu membresía vence hoy "
                    f"({fecha_aviso.strftime('%d/%m/%Y')}). "
                    "Acercate a Iron Gym para renovar tu plan."
                )

            else:
                tipo = "PROXIMO_VENCIMIENTO"

                mensaje = (
                    f"Tu membresía vence el "
                    f"{membresia.fecha_vencimiento.strftime('%d/%m/%Y')}. "
                    f"Faltan {dias} días para su vencimiento."
                )

            for canal in canales:

                # Creamos un objeto independiente para cada canal.
                notificacion = Notificacion(
                    id_membresia=membresia.id_membresia,
                    tipo=tipo,
                    canal=canal,
                    dias_anticipacion=dias,
                    mensaje=mensaje,
                    fecha_programada=fecha_programada
                )

                notificaciones.append(notificacion)

        return notificaciones

    # --------------------------------------------------
    # REGISTRO
    # --------------------------------------------------

    def registrar_notificaciones(self, notificaciones, conexion=None):
        """
        Registra una lista de notificaciones en MySQL.

        Parámetros:
            notificaciones: lista de objetos Notificacion.
            conexion: conexión externa opcional para participar
                      en una transacción.

        Retorna:
            True si todas las notificaciones se registraron.
            Lanza una excepción si alguna operación falla.

        Si se utiliza una conexión externa, el repositorio
        no confirma ni revierte la transacción.
        """

        if not isinstance(notificaciones, list):
            raise ValueError(
                "Las notificaciones deben recibirse en una lista."
            )

        if notificaciones and not all(
            isinstance(notificacion, Notificacion)
            for notificacion in notificaciones
        ):
            raise ValueError(
                "La lista contiene notificaciones no válidas."
            )

        # Registramos cada notificación utilizando el repositorio.
        for notificacion in notificaciones:

            resultado = self.__repositorio.registrar(
                notificacion,
                conexion
            )

            # Si falla una inserción, informamos el problema
            # para que la transacción externa pueda revertirse.
            if resultado is None:
                raise RuntimeError(
                    "No se pudo registrar una de las notificaciones."
                )

        return True
