

import unittest
from datetime import date
from unittest.mock import patch, MagicMock

import mysql.connector

from repositories.registro_socio_repository import RegistroSocioRepository
from models.clase_usuario import Usuario
from models.clase_socio import Socio


class TestRegistroSocioRepository(unittest.TestCase):
    """
    Comprueba el registro conjunto de usuarios y socios.

    Simulamos la conexión y el cursor de MySQL para verificar
    que ambas inserciones se realicen dentro de una transacción.

    No necesitamos modificar la base de datos real.
    """

    def setUp(self):
        # Creamos una conexión y un cursor simulados.
        self.conexion = MagicMock()
        self.cursor = MagicMock()

        self.conexion.cursor.return_value = self.cursor

        # Simulamos la función que obtiene la conexión.
        self.patcher = patch(
            "repositories.registro_socio_repository.obtener_conexion",
            return_value=self.conexion
        )

        self.mock_obtener_conexion = self.patcher.start()

        # Creamos el repositorio que vamos a probar.
        self.repositorio = RegistroSocioRepository()

        # Preparamos un usuario y un socio válidos.
        self.usuario = Usuario(
            dni="12345678",
            nombre="Juan",
            apellido="Perez",
            telefono="1123456789",
            email="juan@test.com",
            password_hash="hash_temporal",
            rol="SOCIO",
            activo=False
        )

        self.socio = Socio(
            dni="12345678",
            fecha_alta=date.today(),
            activo=False
        )

    def tearDown(self):
        # Restauramos la función original después de cada prueba.
        self.patcher.stop()

    def test_registrar_correctamente(self):
        # Ambas inserciones deben completarse correctamente.
        resultado = self.repositorio.registrar(
            self.usuario,
            self.socio
        )

        self.assertTrue(resultado)

        # Debe utilizar una única conexión y un único cursor.
        self.mock_obtener_conexion.assert_called_once_with()
        self.conexion.cursor.assert_called_once_with()

        # Deben ejecutarse las dos inserciones.
        self.assertEqual(self.cursor.execute.call_count, 2)

        # La transacción debe confirmarse.
        self.conexion.commit.assert_called_once_with()

        # No debe ejecutarse rollback.
        self.conexion.rollback.assert_not_called()

        # Deben cerrarse los recursos.
        self.cursor.close.assert_called_once_with()
        self.conexion.close.assert_called_once_with()

    def test_error_al_registrar_usuario(self):
        # Simulamos un error durante la primera inserción.
        self.cursor.execute.side_effect = mysql.connector.Error(
            "Error al registrar el usuario"
        )

        resultado = self.repositorio.registrar(
            self.usuario,
            self.socio
        )

        self.assertFalse(resultado)

        # Solo debe haberse intentado la primera inserción.
        self.cursor.execute.assert_called_once()

        # La operación debe revertirse.
        self.conexion.rollback.assert_called_once_with()

        # No debe confirmarse la transacción.
        self.conexion.commit.assert_not_called()

        # Los recursos deben cerrarse igualmente.
        self.cursor.close.assert_called_once_with()
        self.conexion.close.assert_called_once_with()

    def test_error_al_registrar_socio(self):
        # La primera inserción funciona, pero la segunda falla.
        self.cursor.execute.side_effect = [
            None,
            mysql.connector.Error("Error al registrar el socio")
        ]

        resultado = self.repositorio.registrar(
            self.usuario,
            self.socio
        )

        self.assertFalse(resultado)

        # Deben haberse intentado ambas inserciones.
        self.assertEqual(self.cursor.execute.call_count, 2)

        # El error de la segunda inserción debe revertir también
        # la primera inserción del usuario.
        self.conexion.rollback.assert_called_once_with()

        # No debe confirmarse la transacción.
        self.conexion.commit.assert_not_called()

        # Los recursos deben cerrarse igualmente.
        self.cursor.close.assert_called_once_with()
        self.conexion.close.assert_called_once_with()

    def test_conexion_no_disponible(self):
        # Simulamos que no se pudo obtener una conexión.
        self.mock_obtener_conexion.return_value = None

        resultado = self.repositorio.registrar(
            self.usuario,
            self.socio
        )

        self.assertFalse(resultado)

        # Sin conexión no deben crearse cursores ni ejecutarse SQL.
        self.conexion.cursor.assert_not_called()
        self.conexion.commit.assert_not_called()
        self.conexion.rollback.assert_not_called()

    def test_registrar_utiliza_el_dni_correcto(self):
        # Comprobamos los datos enviados a ambas inserciones.
        self.repositorio.registrar(
            self.usuario,
            self.socio
        )

        llamadas = self.cursor.execute.call_args_list

        # La primera llamada corresponde a usuarios.
        valores_usuario = llamadas[0].args[1]

        # La segunda llamada corresponde a socios.
        valores_socio = llamadas[1].args[1]

        self.assertEqual(valores_usuario[0], "12345678")
        self.assertEqual(valores_socio[0], "12345678")

        # Ambos registros deben comenzar inactivos.
        self.assertFalse(valores_usuario[7])
        self.assertFalse(valores_socio[2])


if __name__ == "__main__":
    unittest.main(verbosity=2)
