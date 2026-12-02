

# Importamos unittest para realizar las pruebas.
import unittest

# Importamos patch para simular el repositorio sin acceder a MySQL.
from unittest.mock import patch

# Importamos SimpleNamespace para crear usuarios de prueba.
from types import SimpleNamespace

# Importamos el servicio que vamos a probar.
from services.usuario_service import UsuarioService


class TestUsuarioService(unittest.TestCase):
    """
    Comprueba las validaciones y operaciones del servicio de usuarios.
    """

    def setUp(self):
        # Reemplazamos el repositorio real por uno simulado.
        self.parche_repositorio = patch(
            "services.usuario_service.UsuarioRepository"
        )

        # Iniciamos la simulación.
        repositorio_simulado = self.parche_repositorio.start()

        # Obtenemos la instancia simulada del repositorio.
        self.repositorio = repositorio_simulado.return_value

        # Creamos el servicio utilizando el repositorio simulado.
        self.servicio = UsuarioService()

        # Preparamos un usuario de prueba.
        self.usuario = SimpleNamespace(
            dni="12345678",
            nombre="Juan",
            apellido="Perez",
            telefono="1122334455",
            email="juan@gmail.com"
        )

    def tearDown(self):
        # Restauramos el repositorio original al finalizar cada prueba.
        self.parche_repositorio.stop()

    def test_obtener_por_dni(self):
        # Configuramos el repositorio para devolver un usuario.
        self.repositorio.obtener_por_dni.return_value = self.usuario

        # Consultamos el usuario mediante su DNI.
        resultado = self.servicio.obtener_por_dni("12345678")

        # Comprobamos que se haya devuelto el usuario esperado.
        self.assertEqual(resultado, self.usuario)

        # Verificamos que el repositorio haya recibido el DNI.
        self.repositorio.obtener_por_dni.assert_called_once_with(
            "12345678"
        )

    def test_obtener_por_dni_invalido(self):
        # Un DNI que no tiene ocho dígitos debe generar un error.
        with self.assertRaises(ValueError):
            self.servicio.obtener_por_dni("123")

        # Comprobamos que no se haya consultado el repositorio.
        self.repositorio.obtener_por_dni.assert_not_called()

    def test_obtener_por_email(self):
        # Configuramos el repositorio para devolver un usuario.
        self.repositorio.obtener_por_email.return_value = self.usuario

        # Consultamos al usuario mediante su correo.
        resultado = self.servicio.obtener_por_email("juan@gmail.com")

        # Comprobamos el resultado.
        self.assertEqual(resultado, self.usuario)

        # Verificamos la consulta al repositorio.
        self.repositorio.obtener_por_email.assert_called_once_with(
            "juan@gmail.com"
        )

    def test_obtener_por_email_invalido(self):
        # Un correo con formato incorrecto debe generar un error.
        with self.assertRaises(ValueError):
            self.servicio.obtener_por_email("correo-invalido")

        # Comprobamos que no se haya consultado el repositorio.
        self.repositorio.obtener_por_email.assert_not_called()

    def test_actualizar_datos_personales(self):
        # Indicamos que el usuario existe.
        self.repositorio.obtener_por_dni.return_value = self.usuario

        # Indicamos que el correo no pertenece a otro usuario.
        self.repositorio.obtener_por_email.return_value = None

        # Indicamos que la actualización se realizó correctamente.
        self.repositorio.actualizar_datos_personales.return_value = True

        # Ejecutamos la actualización con nuevos datos.
        resultado = self.servicio.actualizar_datos_personales(
            "12345678",
            "Carlos",
            "Gomez",
            "1199887766",
            "carlos@gmail.com"
        )

        # Comprobamos que el servicio haya informado el éxito.
        self.assertTrue(resultado)

        # Verificamos que se hayan enviado los datos correctos al repositorio.
        self.repositorio.actualizar_datos_personales.assert_called_once_with(
            "12345678",
            "Carlos",
            "Gomez",
            "1199887766",
            "carlos@gmail.com"
        )

    def test_actualizar_usuario_inexistente(self):
        # Indicamos que no existe un usuario con ese DNI.
        self.repositorio.obtener_por_dni.return_value = None

        # Intentar actualizarlo debe generar un error.
        with self.assertRaises(ValueError):
            self.servicio.actualizar_datos_personales(
                "12345678",
                "Carlos",
                "Gomez",
                "1199887766",
                "carlos@gmail.com"
            )

        # No debe intentarse la actualización en el repositorio.
        self.repositorio.actualizar_datos_personales.assert_not_called()

    def test_actualizar_email_ya_utilizado(self):
        # Indicamos que el usuario que queremos modificar existe.
        self.repositorio.obtener_por_dni.return_value = self.usuario

        # Simulamos que el correo ya pertenece a otro usuario.
        otro_usuario = SimpleNamespace(dni="87654321")

        self.repositorio.obtener_por_email.return_value = otro_usuario

        # El servicio debe impedir utilizar un correo duplicado.
        with self.assertRaises(ValueError):
            self.servicio.actualizar_datos_personales(
                "12345678",
                "Carlos",
                "Gomez",
                "1199887766",
                "otro@gmail.com"
            )

        # Comprobamos que no se haya actualizado ningún dato.
        self.repositorio.actualizar_datos_personales.assert_not_called()

    def test_actualizar_datos_invalidos(self):
        # Indicamos que el usuario existe.
        self.repositorio.obtener_por_dni.return_value = self.usuario

        # Un nombre vacío debe generar un error de validación.
        with self.assertRaises(ValueError):
            self.servicio.actualizar_datos_personales(
                "12345678",
                "",
                "Gomez",
                "1199887766",
                "carlos@gmail.com"
            )

        # No debe llegar ninguna actualización al repositorio.
        self.repositorio.actualizar_datos_personales.assert_not_called()


# Ejecutamos las pruebas cuando iniciamos este archivo directamente.
if __name__ == "__main__":
    unittest.main()
