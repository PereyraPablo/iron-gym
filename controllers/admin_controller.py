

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

# Importamos Flask-Login para identificar al administrador autenticado.
from flask_login import current_user

# Importamos el servicio encargado de aprobar nuevos socios.
from services.aprobacion_socio_service import AprobacionSocioService

# Importamos el servicio encargado de consultar los planes.
from services.plan_service import PlanService

# Importamos el decorador que restringe el acceso según el rol.
from utils.decoradores import requiere_rol


# Creamos el Blueprint de administración.
admin_bp = Blueprint("admin", __name__)

# Creamos las instancias de los servicios.
servicio_aprobacion = AprobacionSocioService()
servicio_planes = PlanService()


# ---------------------------------------------------------
# PANEL PRINCIPAL DE ADMINISTRACIÓN
# ---------------------------------------------------------

@admin_bp.route("/admin")
@requiere_rol("ADMIN")
def panel_administracion():
    """
    Muestra el panel principal de administración.

    Solamente pueden ingresar los usuarios con rol ADMIN.
    """

    return render_template("admin/panel.html")


# ---------------------------------------------------------
# LISTADO DE SOLICITUDES PENDIENTES
# ---------------------------------------------------------

@admin_bp.route("/admin/solicitudes")
@requiere_rol("ADMIN")
def listar_solicitudes():
    """
    Muestra las solicitudes de inscripción pendientes
    de aprobación por parte del administrador.
    """

    try:
        # Consultamos las solicitudes pendientes mediante el servicio.
        solicitudes = servicio_aprobacion.listar_pendientes()

        return render_template(
            "admin/solicitudes.html",
            solicitudes=solicitudes
        )

    except Exception:
        # Registramos el error internamente sin mostrar detalles técnicos.
        current_app.logger.exception(
            "Error al consultar las solicitudes pendientes."
        )

        flash(
            "No fue posible cargar las solicitudes pendientes.",
            "error"
        )

        return redirect(url_for("admin.panel_administracion"))


# ---------------------------------------------------------
# APROBACIÓN DE UNA SOLICITUD
# ---------------------------------------------------------

@admin_bp.route(
    "/admin/solicitudes/<dni_socio>/aprobar",
    methods=["GET", "POST"]
)
@requiere_rol("ADMIN")
def aprobar_solicitud(dni_socio):
    """
    Permite aprobar la inscripción de un nuevo socio.

    GET:
        Muestra los datos de la solicitud y los planes activos.

    POST:
        Procesa la aprobación y registra el primer pago.
    """

    try:
        # Consultamos las solicitudes que todavía están pendientes.
        solicitudes = servicio_aprobacion.listar_pendientes()

        # Buscamos la solicitud correspondiente al DNI recibido.
        solicitud = next(
            (
                item
                for item in solicitudes
                if item["dni"] == dni_socio
            ),
            None
        )

        # Si no está pendiente, no permitimos continuar.
        if solicitud is None:
            flash(
                "La solicitud no existe o ya fue procesada.",
                "error"
            )

            return redirect(url_for("admin.listar_solicitudes"))

        # -------------------------------------------------
        # MOSTRAR FORMULARIO
        # -------------------------------------------------

        if request.method == "GET":

            # Consultamos los planes disponibles desde MySQL.
            planes = servicio_planes.listar_activos()

            return render_template(
                "admin/aprobar_solicitud.html",
                solicitud=solicitud,
                planes=planes
            )

        # -------------------------------------------------
        # PROCESAR APROBACIÓN
        # -------------------------------------------------

        # Obtenemos los datos enviados desde el formulario.
        nombre_plan = request.form.get("nombre_plan", "").strip()
        medio_pago = request.form.get("medio_pago", "").strip()
        referencia = request.form.get("referencia", "").strip()
        observaciones = request.form.get("observaciones", "").strip()

        # El DNI del administrador se obtiene de la sesión.
        # Nunca confiamos en un DNI enviado desde el formulario.
        dni_administrador = current_user.dni

        # Solicitamos al servicio que realice la aprobación.
        resultado = servicio_aprobacion.aprobar(
            dni_socio=dni_socio,
            nombre_plan=nombre_plan,
            dni_administrador=dni_administrador,
            medio_pago=medio_pago,
            referencia=referencia or None,
            observaciones=observaciones or None
        )

        if resultado:
            flash(
                "El socio fue aprobado y el primer pago quedó registrado correctamente.",
                "exito"
            )

            return redirect(url_for("admin.listar_solicitudes"))

        # El servicio puede informar que la operación no se completó.
        flash(
            "No fue posible completar la aprobación del socio.",
            "error"
        )

        return redirect(
            url_for("admin.aprobar_solicitud", dni_socio=dni_socio)
        )

    except ValueError as error:
        # Informamos los errores de validación del servicio.
        flash(str(error), "error")

        return redirect(
            url_for("admin.aprobar_solicitud", dni_socio=dni_socio)
        )

    except Exception:
        # Registramos cualquier error inesperado para su diagnóstico.
        current_app.logger.exception(
            "Error al aprobar la solicitud del socio DNI %s.",
            dni_socio
        )

        flash(
            "Ocurrió un error al procesar la aprobación. No se pudo confirmar la operación.",
            "error"
        )

        return redirect(url_for("admin.listar_solicitudes"))
