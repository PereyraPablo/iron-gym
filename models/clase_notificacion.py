

from datetime import date, datetime


class Notificacion:
    """
    Modelo que representa una notificación relacionada
    con el vencimiento de una membresía.

    Permite registrar avisos internos y correos electrónicos
    que serán procesados por la aplicación.
    """

    TIPOS_VALIDOS = ("PROXIMO_VENCIMIENTO", "VENCIMIENTO")
    CANALES_VALIDOS = ("INTERNO", "EMAIL")
    ESTADOS_VALIDOS = ("PENDIENTE", "ENVIADA", "ERROR")
    DIAS_ANTICIPACION_VALIDOS = (0, 1, 3, 7)

    def __init__(
        self,
        id_membresia,
        tipo,
        canal,
        dias_anticipacion,
        mensaje,
        fecha_programada,
        id_notificacion=None,
        fecha_envio=None,
        estado="PENDIENTE",
        leida=False,
        detalle_error=None
    ):
        # Utilizamos los setters para validar los atributos.
        self.id_notificacion = id_notificacion
        self.id_membresia = id_membresia
        self.tipo = tipo
        self.canal = canal
        self.dias_anticipacion = dias_anticipacion
        self.mensaje = mensaje
        self.fecha_programada = fecha_programada
        self.fecha_envio = fecha_envio
        self.estado = estado
        self.leida = leida
        self.detalle_error = detalle_error

    # --------------------------------------------------
    # IDENTIFICADORES
    # --------------------------------------------------

    @property
    def id_notificacion(self):
        return self.__id_notificacion

    @id_notificacion.setter
    def id_notificacion(self, valor):
        if valor is not None and (
            isinstance(valor, bool)
            or not isinstance(valor, int)
            or valor <= 0
        ):
            raise ValueError("El identificador de la notificación no es válido.")

        self.__id_notificacion = valor

    @property
    def id_membresia(self):
        return self.__id_membresia

    @id_membresia.setter
    def id_membresia(self, valor):
        if (
            isinstance(valor, bool)
            or not isinstance(valor, int)
            or valor <= 0
        ):
            raise ValueError("El identificador de la membresía no es válido.")

        self.__id_membresia = valor

    # --------------------------------------------------
    # TIPO Y CANAL
    # --------------------------------------------------

    @property
    def tipo(self):
        return self.__tipo

    @tipo.setter
    def tipo(self, valor):
        if not isinstance(valor, str):
            raise ValueError("El tipo de notificación no es válido.")

        tipo = valor.strip().upper()

        if tipo not in self.TIPOS_VALIDOS:
            raise ValueError("El tipo de notificación no es válido.")

        self.__tipo = tipo

    @property
    def canal(self):
        return self.__canal

    @canal.setter
    def canal(self, valor):
        if not isinstance(valor, str):
            raise ValueError("El canal de notificación no es válido.")

        canal = valor.strip().upper()

        if canal not in self.CANALES_VALIDOS:
            raise ValueError("El canal debe ser INTERNO o EMAIL.")

        self.__canal = canal

    # --------------------------------------------------
    # ANTICIPACIÓN Y MENSAJE
    # --------------------------------------------------

    @property
    def dias_anticipacion(self):
        return self.__dias_anticipacion

    @dias_anticipacion.setter
    def dias_anticipacion(self, valor):
        if (
            isinstance(valor, bool)
            or not isinstance(valor, int)
            or valor not in self.DIAS_ANTICIPACION_VALIDOS
        ):
            raise ValueError("Los días de anticipación no son válidos.")

        self.__dias_anticipacion = valor

    @property
    def mensaje(self):
        return self.__mensaje

    @mensaje.setter
    def mensaje(self, valor):
        if not isinstance(valor, str) or not valor.strip():
            raise ValueError("El mensaje de la notificación es obligatorio.")

        self.__mensaje = valor.strip()

    # --------------------------------------------------
    # FECHAS
    # --------------------------------------------------

    @property
    def fecha_programada(self):
        return self.__fecha_programada

    @fecha_programada.setter
    def fecha_programada(self, valor):
        if not isinstance(valor, datetime):
            raise ValueError("La fecha programada no es válida.")

        self.__fecha_programada = valor

    @property
    def fecha_envio(self):
        return self.__fecha_envio

    @fecha_envio.setter
    def fecha_envio(self, valor):
        if valor is not None and not isinstance(valor, datetime):
            raise ValueError("La fecha de envío no es válida.")

        self.__fecha_envio = valor

    # --------------------------------------------------
    # ESTADO
    # --------------------------------------------------

    @property
    def estado(self):
        return self.__estado

    @estado.setter
    def estado(self, valor):
        if not isinstance(valor, str):
            raise ValueError("El estado de la notificación no es válido.")

        estado = valor.strip().upper()

        if estado not in self.ESTADOS_VALIDOS:
            raise ValueError("El estado de la notificación no es válido.")

        self.__estado = estado

    @property
    def leida(self):
        return self.__leida

    @leida.setter
    def leida(self, valor):
        if not isinstance(valor, bool):
            raise ValueError("El estado de lectura debe ser booleano.")

        self.__leida = valor

    @property
    def detalle_error(self):
        return self.__detalle_error

    @detalle_error.setter
    def detalle_error(self, valor):
        if valor is not None and not isinstance(valor, str):
            raise ValueError("El detalle del error no es válido.")

        self.__detalle_error = (
            valor.strip() if valor and valor.strip() else None
        )
