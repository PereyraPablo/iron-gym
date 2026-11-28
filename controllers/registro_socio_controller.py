

# Importamos las herramientas necesarias para manejar las rutas.
from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash
)

# Importamos current_user para comprobar si ya inició sesión.
from flask_login import current_user

# Importamos el servicio encargado de registrar nuevos socios.
from services.registro_socio_service import RegistroSocioService


# Creamos el Blueprint para el registro de socios.
registro_socio_bp = Blueprint("registro_socio", __name__)

# Creamos una instancia del servicio.
servicio_registro = RegistroSocioService()


# ---------------------------------------------------------
# REGISTRO DE NUEVOS SOCIOS
# ---------------------------------------------------------

@registro_socio_bp.route("/registro", methods=["GET", "POST"])
def registrar_socio():
    """
    Muestra el formulario de registro y procesa los datos
    enviados por una persona que desea convertirse en socio.
    """

    # Si el usuario ya inició sesión, lo enviamos al inicio.
    if current_user.is_authenticated:
        return redirect(url_for("inicio"))

    # Procesamos los datos cuando se envía el formulario.
    if request.method == "POST":

        # Recuperamos los datos enviados desde el formulario.
        dni = request.form.get("dni", "")
        nombre = request.form.get("nombre", "")
        apellido = request.form.get("apellido", "")
        telefono = request.form.get("telefono", "")
        email = request.form.get("email", "")
        password = request.form.get("password", "")
        confirmar_password = request.form.get("confirmar_password", "")

        # Solicitamos al servicio que valide y registre los datos.
        registrado, mensaje = servicio_registro.registrar(
            dni=dni,
            nombre=nombre,
            apellido=apellido,
            telefono=telefono,
            email=email,
            password=password,
            confirmar_password=confirmar_password
        )

        # Si el registro fue correcto, informamos al visitante.
        if registrado:

            flash(
                "Tu solicitud fue recibida correctamente. "
                "El administrador deberá confirmar tu alta.",
                "exito"
            )

            # Redirigimos al inicio de sesión.
            return redirect(url_for("auth.login"))

        # Si ocurrió algún problema, mostramos el mensaje recibido.
        flash(mensaje, "error")

    # Mostramos el formulario de registro.
    return render_template("auth/registro.html")
