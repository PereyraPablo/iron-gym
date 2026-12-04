

# Importamos las herramientas necesarias de Flask.
from flask import (
    Blueprint,
    render_template,
    abort,
    request,
    redirect,
    url_for,
    flash
)

# Importamos current_user para obtener los datos
# del usuario que inició sesión.
from flask_login import current_user

# Importamos los servicios que contienen las reglas de negocio.
from services.socio_service import SocioService
from services.usuario_service import UsuarioService
from services.membresia_service import MembresiaService
from services.pago_service import PagoService
from services.plan_service import PlanService
from services.contratacion_membresia_service import (
    ContratacionMembresiaService
)

# Importamos el decorador que controla los permisos.
from utils.decoradores import requiere_rol


# Creamos un Blueprint para organizar las rutas del módulo de socios.
socios_bp = Blueprint("socios", __name__)

# Creamos las instancias de los servicios que utilizará el controlador.
servicio_socios = SocioService()
servicio_usuarios = UsuarioService()
servicio_membresias = MembresiaService()
servicio_pagos = PagoService()
servicio_planes = PlanService()
servicio_contratacion = ContratacionMembresiaService()


# ---------------------------------------------------------
# AUTOGESTIÓN DEL SOCIO
# ---------------------------------------------------------

@socios_bp.route("/mi-perfil", methods=["GET", "POST"])
@requiere_rol("SOCIO")
def mi_perfil():
    """
    Permite que un socio consulte y modifique sus propios
    datos personales.

    GET:
        Muestra los datos personales actuales.

    POST:
        Recibe los datos modificados y solicita su actualización
        al servicio de usuarios.

    El DNI se obtiene de la sesión autenticada.
    El socio no puede modificar su DNI, contraseña,
    rol ni estado de la cuenta.
    """

    # Obtenemos el DNI del socio autenticado.
    # No utilizamos ningún DNI enviado desde el formulario.
    dni_socio = current_user.get_id()

    # Consultamos los datos actuales del usuario.
    usuario = servicio_usuarios.obtener_por_dni(dni_socio)

    # Si no encontramos el usuario, respondemos HTTP 404.
    if usuario is None:
        abort(404)

    # Preparamos los datos que se mostrarán en el formulario.
    datos_formulario = {
        "nombre": usuario.nombre,
        "apellido": usuario.apellido,
        "telefono": usuario.telefono,
        "email": usuario.email
    }

    # Procesamos los datos cuando el socio envía el formulario.
    if request.method == "POST":

        # Recuperamos los valores enviados.
        datos_formulario = {
            "nombre": request.form.get("nombre", ""),
            "apellido": request.form.get("apellido", ""),
            "telefono": request.form.get("telefono", ""),
            "email": request.form.get("email", "")
        }

        try:
            # Solicitamos al servicio que valide y actualice
            # los datos personales del socio autenticado.
            servicio_usuarios.actualizar_datos_personales(
                dni=dni_socio,
                nombre=datos_formulario["nombre"],
                apellido=datos_formulario["apellido"],
                telefono=datos_formulario["telefono"],
                email=datos_formulario["email"]
            )

            # Informamos que la actualización fue exitosa.
            flash(
                "Tus datos personales se actualizaron correctamente.",
                "success"
            )

            # Redirigimos nuevamente a la sección Mi perfil.
            return redirect(url_for("socios.mi_perfil"))

        except ValueError as error:
            # Mostramos los errores de validación
            # sin perder los datos ingresados.
            flash(str(error), "error")

        except RuntimeError as error:
            # Informamos si no se pudo completar la actualización.
            flash(str(error), "error")

    # Mostramos el formulario con los datos actuales
    # o con los valores que el socio intentó modificar.
    return render_template(
        "socios/mi_perfil.html",
        usuario=usuario,
        datos_formulario=datos_formulario
    )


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

    También obtiene su historial de membresías y pagos,
    además de los planes disponibles para una nueva contratación.
    """

    try:
        # Buscamos los datos completos del socio.
        socio = servicio_socios.obtener_detalle_con_datos_personales(dni)

        # Si el socio existe, obtenemos todas sus membresías.
        membresias = servicio_membresias.listar_por_dni_socio(dni)

        # Obtenemos todos los pagos asociados al socio.
        pagos = servicio_pagos.listar_por_dni_socio(dni)

        # Consultamos los planes que se encuentran activos.
        # Se utilizarán para ofrecer nuevas contrataciones.
        planes = servicio_planes.listar_activos()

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
        pagos=pagos,
        planes=planes
    )


# ---------------------------------------------------------
# EDICIÓN DE DATOS PERSONALES DE UN SOCIO POR ADMINISTRACIÓN
# ---------------------------------------------------------

@socios_bp.route(
    "/admin/socios/<dni>/editar",
    methods=["GET", "POST"]
)
@requiere_rol("ADMIN")
def editar_socio(dni):
    """
    Permite al administrador modificar los datos personales
    de un socio.

    GET:
        Muestra el formulario con los datos actuales.

    POST:
        Recibe los datos modificados y solicita su actualización
        al servicio de usuarios.
    """

    try:
        # Consultamos los datos actuales del socio.
        socio = servicio_socios.obtener_detalle_con_datos_personales(dni)

    except ValueError:
        # Si el DNI no cumple las validaciones, respondemos HTTP 400.
        abort(400)

    # Si el socio no existe, respondemos HTTP 404.
    if socio is None:
        abort(404)

    # Guardamos los datos actuales para mostrarlos en el formulario.
    datos_formulario = {
        "nombre": socio["nombre"],
        "apellido": socio["apellido"],
        "telefono": socio["telefono"],
        "email": socio["email"]
    }

    # Procesamos el formulario cuando el administrador lo envía.
    if request.method == "POST":

        # Recuperamos los valores enviados por el formulario.
        datos_formulario = {
            "nombre": request.form.get("nombre", ""),
            "apellido": request.form.get("apellido", ""),
            "telefono": request.form.get("telefono", ""),
            "email": request.form.get("email", "")
        }

        try:
            # Solicitamos al servicio que valide y actualice los datos.
            servicio_usuarios.actualizar_datos_personales(
                dni=dni,
                nombre=datos_formulario["nombre"],
                apellido=datos_formulario["apellido"],
                telefono=datos_formulario["telefono"],
                email=datos_formulario["email"]
            )

            # Informamos que la actualización se realizó correctamente.
            flash(
                "Los datos personales del socio se actualizaron correctamente.",
                "success"
            )

            # Volvemos al detalle del socio actualizado.
            return redirect(
                url_for("socios.consultar_socio", dni=dni)
            )

        except ValueError as error:
            # Mostramos el error de validación sin perder los datos ingresados.
            flash(str(error), "error")

    # Mostramos el formulario de edición.
    return render_template(
        "socios/editar.html",
        socio=socio,
        datos_formulario=datos_formulario
    )


# ---------------------------------------------------------
# ACTIVACIÓN Y DESACTIVACIÓN DE UN SOCIO
# ---------------------------------------------------------

@socios_bp.route(
    "/admin/socios/<dni>/estado",
    methods=["POST"]
)
@requiere_rol("ADMIN")
def actualizar_estado_socio(dni):
    """
    Permite al administrador activar o desactivar un socio.

    Recibe el nuevo estado mediante un formulario POST
    y delega la operación al servicio de socios.
    """

    # Recuperamos el estado solicitado desde el formulario.
    nuevo_estado = request.form.get("activo")

    # Convertimos el valor recibido en un booleano.
    # Los formularios HTML envían sus valores como texto.
    if nuevo_estado == "true":
        activo = True
    elif nuevo_estado == "false":
        activo = False
    else:
        # Rechazamos cualquier valor diferente de los permitidos.
        flash("El estado solicitado no es válido.", "error")

        return redirect(
            url_for("socios.consultar_socio", dni=dni)
        )

    try:
        # Solicitamos al servicio que actualice el estado del socio.
        servicio_socios.actualizar_estado(dni, activo)

        # Informamos el resultado de la operación.
        if activo:
            flash(
                "El socio fue reactivado correctamente.",
                "success"
            )
        else:
            flash(
                "El socio fue desactivado correctamente.",
                "success"
            )

    except ValueError as error:
        # Informamos los errores de validación o inexistencia.
        flash(str(error), "error")

    except RuntimeError as error:
        # Informamos si no se pudo completar la operación.
        flash(str(error), "error")

    # Volvemos a la ficha administrativa del socio.
    return redirect(
        url_for("socios.consultar_socio", dni=dni)
    )


# ---------------------------------------------------------
# CONTRATACIÓN DE UNA NUEVA MEMBRESÍA
# ---------------------------------------------------------

@socios_bp.route(
    "/admin/socios/<dni>/membresias/contratar",
    methods=["POST"]
)
@requiere_rol("ADMIN")
def contratar_membresia(dni):
    """
    Permite al administrador registrar una nueva membresía
    para un socio existente.

    Recibe los datos del formulario y delega las validaciones
    y el registro al servicio de contratación.

    La operación registra la membresía, el pago y las
    notificaciones correspondientes.
    """

    # Recuperamos los datos enviados desde el formulario.
    nombre_plan = request.form.get("nombre_plan", "").strip()
    medio_pago = request.form.get("medio_pago", "").strip()
    referencia = request.form.get("referencia", "").strip()
    observaciones = request.form.get("observaciones", "").strip()

    # Obtenemos el DNI del administrador que inició sesión.
    # Flask-Login utiliza get_id() para recuperar su identificador.
    dni_administrador = current_user.get_id()

    # Solicitamos al servicio que gestione la contratación.
    resultado = servicio_contratacion.contratar(
        dni_socio=dni,
        nombre_plan=nombre_plan,
        dni_administrador=dni_administrador,
        medio_pago=medio_pago,
        referencia=referencia or None,
        observaciones=observaciones or None
    )

    # Informamos el resultado de la operación.
    if resultado:

        flash(
            "La nueva membresía se contrató y registró correctamente.",
            "success"
        )

    else:

        flash(
            "No se pudo registrar la nueva membresía. "
            "Verificá los datos e intentá nuevamente.",
            "error"
        )

    # Volvemos al detalle del socio para visualizar
    # la nueva membresía y su pago si la operación fue exitosa.
    return redirect(
        url_for("socios.consultar_socio", dni=dni)
    )
