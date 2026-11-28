

# Importamos las herramientas necesarias de Flask.
from flask import Blueprint, render_template, abort

# Importamos los servicios que contienen las reglas de negocio.
from services.socio_service import SocioService
from services.membresia_service import MembresiaService
from services.pago_service import PagoService

# Importamos el decorador que controla los permisos.
from utils.decoradores import requiere_rol


# Creamos un Blueprint para organizar las rutas del módulo de socios.
socios_bp = Blueprint("socios", __name__)

# Creamos las instancias de los servicios que utilizará el controlador.
servicio_socios = SocioService()
servicio_membresias = MembresiaService()
servicio_pagos = PagoService()


# ---------------------------------------------------------
# LISTADO DE SOCIOS
# ---------------------------------------------------------

@socios_bp.route("/admin/socios")
@requiere_rol("ADMIN")
def listar_socios():
    """
    Muestra el listado de todos los socios.

    Solamente pueden acceder los usuarios con rol ADMIN.
    """

    # Solicitamos al servicio los socios junto con sus datos personales.
    # El resultado incluye DNI, nombre, apellido, fecha de alta y estado.
    socios = servicio_socios.listar_con_datos_personales()

    # Enviamos los socios a la plantilla correspondiente.
    return render_template(
        "socios/listado.html",
        socios=socios
    )


# ---------------------------------------------------------
# CONSULTA DE UN SOCIO
# ---------------------------------------------------------

@socios_bp.route("/admin/socios/<dni>")
@requiere_rol("ADMIN")
def consultar_socio(dni):
    """
    Muestra los datos personales y administrativos
    de un socio identificado por su DNI.

    También obtiene su historial de membresías y pagos.
    """

    try:
        # Buscamos los datos completos del socio.
        socio = servicio_socios.obtener_detalle_con_datos_personales(dni)

        # Si el socio existe, obtenemos todas sus membresías.
        membresias = servicio_membresias.listar_por_dni_socio(dni)

        # Obtenemos todos los pagos asociados al socio.
        pagos = servicio_pagos.listar_por_dni_socio(dni)

    except ValueError:
        # Si el DNI no cumple las validaciones, respondemos HTTP 400.
        abort(400)

    # Si el socio no existe, respondemos HTTP 404.
    if socio is None:
        abort(404)

    # Enviamos toda la información a la plantilla correspondiente.
    return render_template(
        "socios/detalle.html",
        socio=socio,
        membresias=membresias,
        pagos=pagos
    )
