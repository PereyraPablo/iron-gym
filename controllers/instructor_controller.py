

# Importamos las herramientas necesarias para manejar las rutas.
from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    current_app
)

# Importamos el servicio encargado de gestionar instructores.
from services.instructor_service import InstructorService

# Importamos el decorador que restringe el acceso según el rol.
from utils.decoradores import requiere_rol


# Creamos el Blueprint de instructores.
instructores_bp = Blueprint("instructores", __name__)

# Creamos una instancia del servicio de instructores.
servicio_instructores = InstructorService()


# ---------------------------------------------------------
# LISTADO DE INSTRUCTORES
# ---------------------------------------------------------

@instructores_bp.route("/admin/instructores")
@requiere_rol("ADMIN")
def listar_instructores():
    """
    Muestra el listado de instructores registrados.

    Solamente pueden acceder los usuarios con rol ADMIN.
    """

    try:
        # Consultamos los instructores con sus datos personales.
        instructores = servicio_instructores.listar_con_datos_personales()

        return render_template(
            "admin/instructores.html",
            instructores=instructores
        )

    except Exception:
        # Registramos el error internamente.
        current_app.logger.exception(
            "Error al consultar el listado de instructores."
        )

        flash(
            "No fue posible cargar el listado de instructores.",
            "error"
        )

        return redirect(url_for("admin.panel_administracion"))


# ---------------------------------------------------------
# REGISTRO DE UN INSTRUCTOR
# ---------------------------------------------------------

@instructores_bp.route(
    "/admin/instructores/registrar",
    methods=["GET", "POST"]
)
@requiere_rol("ADMIN")
def registrar_instructor():
    """
    Permite registrar un nuevo instructor.

    GET:
        Muestra el formulario de registro.

    POST:
        Recibe los datos, los envía al servicio
        y comunica el resultado de la operación.
    """

    # -----------------------------------------------------
    # MOSTRAR FORMULARIO
    # -----------------------------------------------------

    if request.method == "GET":

        return render_template(
            "admin/registrar_instructor.html"
        )

    # -----------------------------------------------------
    # PROCESAR REGISTRO
    # -----------------------------------------------------

    try:
        # Obtenemos los datos enviados desde el formulario.
        dni = request.form.get("dni", "")
        nombre = request.form.get("nombre", "")
        apellido = request.form.get("apellido", "")
        telefono = request.form.get("telefono", "")
        email = request.form.get("email", "")
        password = request.form.get("password", "")
        confirmar_password = request.form.get(
            "confirmar_password",
            ""
        )
        especialidad = request.form.get("especialidad", "")

        # Delegamos las validaciones y el registro al servicio.
        resultado, mensaje = servicio_instructores.registrar(
            dni=dni,
            nombre=nombre,
            apellido=apellido,
            telefono=telefono,
            email=email,
            password=password,
            confirmar_password=confirmar_password,
            especialidad=especialidad
        )

        # Si el registro fue exitoso, informamos al administrador.
        if resultado:

            flash(mensaje, "exito")

            return redirect(
                url_for("instructores.listar_instructores")
            )

        # Si el servicio rechazó el registro, mostramos el motivo.
        flash(mensaje, "error")

        return redirect(
            url_for("instructores.registrar_instructor")
        )

    except Exception:
        # Registramos cualquier error inesperado.
        current_app.logger.exception(
            "Error al registrar un instructor."
        )

        flash(
            "Ocurrió un error inesperado al registrar el instructor.",
            "error"
        )

        return redirect(
            url_for("instructores.registrar_instructor")
        )


# ---------------------------------------------------------
# DETALLE DE UN INSTRUCTOR
# ---------------------------------------------------------

@instructores_bp.route("/admin/instructores/<dni>")
@requiere_rol("ADMIN")
def detalle_instructor(dni):
    """
    Muestra los datos personales y laborales de un instructor.

    El DNI se utiliza para identificar al instructor.
    """

    try:
        # Consultamos los datos del instructor.
        instructor = (
            servicio_instructores.obtener_detalle_con_datos_personales(
                dni
            )
        )

        # Si no existe, regresamos al listado.
        if instructor is None:

            flash(
                "El instructor solicitado no existe.",
                "error"
            )

            return redirect(
                url_for("instructores.listar_instructores")
            )

        return render_template(
            "admin/detalle_instructor.html",
            instructor=instructor
        )

    except Exception:
        # Registramos el error para poder diagnosticarlo.
        current_app.logger.exception(
            "Error al consultar el detalle del instructor DNI %s.",
            dni
        )

        flash(
            "No fue posible cargar los datos del instructor.",
            "error"
        )

        return redirect(
            url_for("instructores.listar_instructores")
        )


# ---------------------------------------------------------
# ACTIVAR O DESACTIVAR UN INSTRUCTOR
# ---------------------------------------------------------

@instructores_bp.route(
    "/admin/instructores/<dni>/estado",
    methods=["POST"]
)
@requiere_rol("ADMIN")
def actualizar_estado_instructor(dni):
    """
    Permite activar o desactivar un instructor.

    La operación se realiza mediante POST para evitar
    modificaciones de estado mediante una simple visita GET.

    El servicio actualiza tanto usuarios.activo
    como instructores.activo.
    """

    try:
        # Obtenemos el estado enviado desde el formulario.
        estado = request.form.get("activo", "")

        # Convertimos el valor recibido a un booleano.
        if estado == "1":
            activo = True

        elif estado == "0":
            activo = False

        else:
            flash(
                "El estado seleccionado no es válido.",
                "error"
            )

            return redirect(
                url_for(
                    "instructores.detalle_instructor",
                    dni=dni
                )
            )

        # Delegamos la actualización al servicio.
        resultado, mensaje = servicio_instructores.actualizar_estado(
            dni=dni,
            activo=activo
        )

        # Comunicamos el resultado de la operación.
        if resultado:
            flash(mensaje, "exito")

        else:
            flash(mensaje, "error")

        return redirect(
            url_for(
                "instructores.detalle_instructor",
                dni=dni
            )
        )

    except Exception:
        # Registramos cualquier error inesperado.
        current_app.logger.exception(
            "Error al actualizar el estado del instructor DNI %s.",
            dni
        )

        flash(
            "Ocurrió un error al modificar el estado del instructor.",
            "error"
        )

        return redirect(
            url_for(
                "instructores.listar_instructores"
            )
        )
