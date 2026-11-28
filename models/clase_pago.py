

from datetime import datetime
from decimal import Decimal, InvalidOperation


class Pago:
    """
    Modelo que representa un pago realizado por un socio.

    Almacena el importe abonado, el medio de pago,
    la membresía asociada y el administrador que registra
    la operación.
    """

    MEDIOS_PAGO_VALIDOS = ("EFECTIVO", "TRANSFERENCIA")

    def __init__(
        self,
        id_membresia,
        dni_administrador,
        importe,
        medio_pago,
        id_pago=None,
        fecha_pago=None,
        referencia=None,
        observaciones=None
    ):
        # Utilizamos los setters para validar los atributos.
        self.id_pago = id_pago
        self.id_membresia = id_membresia
        self.dni_administrador = dni_administrador
        self.fecha_pago = fecha_pago
        self.importe = importe
        self.medio_pago = medio_pago
        self.referencia = referencia
        self.observaciones = observaciones

    # --------------------------------------------------
    # IDENTIFICADORES
    # --------------------------------------------------

    @property
    def id_pago(self):
        return self.__id_pago

    @id_pago.setter
    def id_pago(self, valor):
        if valor is not None and (
            isinstance(valor, bool)
            or not isinstance(valor, int)
            or valor <= 0
        ):
            raise ValueError("El identificador del pago no es válido.")

        self.__id_pago = valor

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

    @property
    def dni_administrador(self):
        return self.__dni_administrador

    @dni_administrador.setter
    def dni_administrador(self, valor):
        if not isinstance(valor, str):
            raise ValueError("El DNI del administrador no es válido.")

        dni = valor.strip()

        if len(dni) != 8 or not dni.isdigit():
            raise ValueError("El DNI del administrador debe tener 8 dígitos.")

        self.__dni_administrador = dni

    # --------------------------------------------------
    # FECHA DEL PAGO
    # --------------------------------------------------

    @property
    def fecha_pago(self):
        return self.__fecha_pago

    @fecha_pago.setter
    def fecha_pago(self, valor):
        # Si no se especifica una fecha, asignamos automáticamente
        # la fecha y hora actuales al momento de crear el pago.
        if valor is None:
            valor = datetime.now()

        # Si se proporciona una fecha, verificamos que sea válida.
        elif not isinstance(valor, datetime):
            raise ValueError("La fecha del pago no es válida.")

        self.__fecha_pago = valor    

    # --------------------------------------------------
    # IMPORTE
    # --------------------------------------------------

    @property
    def importe(self):
        return self.__importe

    @importe.setter
    def importe(self, valor):
        if valor is None or isinstance(valor, bool):
            raise ValueError("El importe del pago no es válido.")

        try:
            importe = Decimal(str(valor))
        except (InvalidOperation, ValueError, TypeError):
            raise ValueError("El importe del pago no es válido.")

        if not importe.is_finite() or importe <= 0:
            raise ValueError("El importe debe ser mayor que cero.")

        self.__importe = importe

    # --------------------------------------------------
    # MEDIO DE PAGO
    # --------------------------------------------------

    @property
    def medio_pago(self):
        return self.__medio_pago

    @medio_pago.setter
    def medio_pago(self, valor):
        if not isinstance(valor, str):
            raise ValueError("El medio de pago no es válido.")

        medio = valor.strip().upper()

        if medio not in self.MEDIOS_PAGO_VALIDOS:
            raise ValueError(
                "El medio de pago debe ser EFECTIVO o TRANSFERENCIA."
            )

        self.__medio_pago = medio

    # --------------------------------------------------
    # DATOS ADICIONALES
    # --------------------------------------------------

    @property
    def referencia(self):
        return self.__referencia

    @referencia.setter
    def referencia(self, valor):
        if valor is not None and not isinstance(valor, str):
            raise ValueError("La referencia del pago no es válida.")

        # Normalizamos la referencia y evitamos almacenar cadenas vacías.
        self.__referencia = valor.strip() if valor and valor.strip() else None

    @property
    def observaciones(self):
        return self.__observaciones

    @observaciones.setter
    def observaciones(self, valor):
        if valor is not None and not isinstance(valor, str):
            raise ValueError("Las observaciones no son válidas.")

        observaciones = valor.strip() if valor else None

        if observaciones == "":
            observaciones = None

        self.__observaciones = observaciones
