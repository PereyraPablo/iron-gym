

from datetime import date, datetime
from decimal import Decimal, InvalidOperation


class Membresia:
    """
    Modelo que representa una membresía contratada por un socio.

    Almacena los datos del plan contratado, su importe,
    duración, período de vigencia y estado.
    """

    ESTADOS_VALIDOS = ("PENDIENTE", "VIGENTE", "VENCIDA", "CANCELADA")
    UNIDADES_VALIDAS = ("DIA", "MES")

    def __init__(
        self,
        dni_socio,
        nombre_plan,
        registrado_por,
        importe_contratado,
        duracion_contratada,
        unidad_duracion,
        id_membresia=None,
        fecha_inicio=None,
        fecha_vencimiento=None,
        estado="PENDIENTE",
        fecha_creacion=None
    ):
        # Utilizamos los setters para validar los atributos.
        self.id_membresia = id_membresia
        self.dni_socio = dni_socio
        self.nombre_plan = nombre_plan
        self.registrado_por = registrado_por
        self.fecha_inicio = fecha_inicio
        self.fecha_vencimiento = fecha_vencimiento
        self.importe_contratado = importe_contratado
        self.duracion_contratada = duracion_contratada
        self.unidad_duracion = unidad_duracion
        self.estado = estado
        self.fecha_creacion = fecha_creacion

    # --------------------------------------------------
    # IDENTIFICADOR
    # --------------------------------------------------

    @property
    def id_membresia(self):
        return self.__id_membresia

    @id_membresia.setter
    def id_membresia(self, valor):
        if valor is not None and (
            isinstance(valor, bool)
            or not isinstance(valor, int)
            or valor <= 0
        ):
            raise ValueError("El identificador de la membresía no es válido.")

        self.__id_membresia = valor

    # --------------------------------------------------
    # DATOS DEL SOCIO Y ADMINISTRADOR
    # --------------------------------------------------

    @property
    def dni_socio(self):
        return self.__dni_socio

    @dni_socio.setter
    def dni_socio(self, valor):
        if not isinstance(valor, str) or len(valor.strip()) != 8:
            raise ValueError("El DNI del socio debe contener 8 dígitos.")

        valor = valor.strip()

        if not valor.isdigit():
            raise ValueError("El DNI del socio debe contener 8 dígitos.")

        self.__dni_socio = valor

    @property
    def registrado_por(self):
        return self.__registrado_por

    @registrado_por.setter
    def registrado_por(self, valor):
        if not isinstance(valor, str) or len(valor.strip()) != 8:
            raise ValueError("El DNI del administrador debe contener 8 dígitos.")

        valor = valor.strip()

        if not valor.isdigit():
            raise ValueError("El DNI del administrador debe contener 8 dígitos.")

        self.__registrado_por = valor

    @property
    def nombre_plan(self):
        return self.__nombre_plan

    @nombre_plan.setter
    def nombre_plan(self, valor):
        if not isinstance(valor, str) or not valor.strip():
            raise ValueError("El nombre del plan es obligatorio.")

        self.__nombre_plan = valor.strip()

    # --------------------------------------------------
    # FECHAS
    # --------------------------------------------------

    @property
    def fecha_inicio(self):
        return self.__fecha_inicio

    @fecha_inicio.setter
    def fecha_inicio(self, valor):
        if valor is not None and (
            not isinstance(valor, date) or isinstance(valor, datetime)
        ):
            raise ValueError("La fecha de inicio no es válida.")

        self.__fecha_inicio = valor

    @property
    def fecha_vencimiento(self):
        return self.__fecha_vencimiento

    @fecha_vencimiento.setter
    def fecha_vencimiento(self, valor):
        if valor is not None and (
            not isinstance(valor, date) or isinstance(valor, datetime)
        ):
            raise ValueError("La fecha de vencimiento no es válida.")

        self.__fecha_vencimiento = valor

    @property
    def fecha_creacion(self):
        return self.__fecha_creacion

    @fecha_creacion.setter
    def fecha_creacion(self, valor):
        if valor is not None and not isinstance(valor, datetime):
            raise ValueError("La fecha de creación no es válida.")

        self.__fecha_creacion = valor

    # --------------------------------------------------
    # CONDICIONES COMERCIALES
    # --------------------------------------------------

    @property
    def importe_contratado(self):
        return self.__importe_contratado

    @importe_contratado.setter
    def importe_contratado(self, valor):
        if valor is None or isinstance(valor, bool):
            raise ValueError("El importe contratado no es válido.")

        try:
            importe = Decimal(str(valor))
        except (InvalidOperation, ValueError, TypeError):
            raise ValueError("El importe contratado no es válido.")

        if not importe.is_finite() or importe <= 0:
            raise ValueError("El importe contratado debe ser mayor que cero.")

        self.__importe_contratado = importe

    @property
    def duracion_contratada(self):
        return self.__duracion_contratada

    @duracion_contratada.setter
    def duracion_contratada(self, valor):
        if (
            isinstance(valor, bool)
            or not isinstance(valor, int)
            or valor <= 0
        ):
            raise ValueError("La duración contratada no es válida.")

        self.__duracion_contratada = valor

    @property
    def unidad_duracion(self):
        return self.__unidad_duracion

    @unidad_duracion.setter
    def unidad_duracion(self, valor):
        if not isinstance(valor, str):
            raise ValueError("La unidad de duración no es válida.")

        unidad = valor.strip().upper()

        if unidad not in self.UNIDADES_VALIDAS:
            raise ValueError("La unidad debe ser DIA o MES.")

        self.__unidad_duracion = unidad

    # --------------------------------------------------
    # ESTADO
    # --------------------------------------------------

    @property
    def estado(self):
        return self.__estado

    @estado.setter
    def estado(self, valor):
        if not isinstance(valor, str):
            raise ValueError("El estado de la membresía no es válido.")

        estado = valor.strip().upper()

        if estado not in self.ESTADOS_VALIDOS:
            raise ValueError("El estado de la membresía no es válido.")

        self.__estado = estado
