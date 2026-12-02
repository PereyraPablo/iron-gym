

import unittest
from uuid import uuid4

from connection import obtener_conexion
from repositories.usuario_repository import UsuarioRepository
from models.clase_usuario import Usuario


class TestUsuarioRepository(unittest.TestCase):
    """
    Comprueba las operaciones del repositorio de usuarios
    utilizando la base de datos MySQL.
    """

    @classmethod
    def setUpClass(cls):
        # Verificamos que MySQL esté disponible antes de probar.
        conexion = obtener_conexion()

        if conexion is None:
            raise RuntimeError(
                "No se pudo conectar con la base de datos Iron Gym."
            )

        conexion.close()

        # Creamos el repositorio que vamos a probar.
        cls.repositorio = UsuarioRepository()

    def generar_dni(self):
        """
        Genera un DNI temporal de ocho dígitos.

        Utilizamos valores aleatorios para evitar conflictos
        con otros registros de la base de datos.
        """

        return str(uuid4().int % 100_000_000).zfill(8)

    def setUp(self):
        """
        Prepara dos usuarios temporales para las pruebas.

        También generamos un DNI y un email que no estarán
        registrados, para probar las búsquedas inexistentes.
        """

        conexion = obtener_conexion()

        if conexion is None:
            self.fail("No se pudo conectar con la base de datos de prueba.")

        cursor = None

        try:
            cursor = conexion.cursor()

            # Generamos dos DNI diferentes para los usuarios.
            self.dnis = []

            while len(self.dnis) < 2:
                dni = self.generar_dni()

                if dni not in self.dnis:
                    self.dnis.append(dni)

            # Guardamos los DNI que utilizaremos en las pruebas.
            self.dni_usuario_1 = self.dnis[0]
            self.dni_usuario_2 = self.dnis[1]

            # Generamos un DNI que no será registrado.
            self.dni_inexistente = self.generar_dni()

            while self.dni_inexistente in self.dnis:
                self.dni_inexistente = self.generar_dni()

            # Generamos emails únicos para evitar conflictos.
            identificador = uuid4().hex

            self.email_usuario_1 = (
                f"usuario1_{identificador}@test.com"
            )

            self.email_usuario_2 = (
                f"usuario2_{identificador}@test.com"
            )

            self.email_inexistente = (
                f"inexistente_{identificador}@test.com"
            )

            # Preparamos la consulta para insertar los usuarios.
            consulta = """
                INSERT INTO usuarios (
                    dni,
                    nombre,
                    apellido,
                    telefono,
                    email,
                    password_hash,
                    rol,
                    activo
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """

            usuarios_prueba = [
                (
                    self.dni_usuario_1,
                    "UsuarioUno",
                    "Prueba",
                    "1100000000",
                    self.email_usuario_1,
                    "hash_temporal_pruebas",
                    "SOCIO",
                    True
                ),
                (
                    self.dni_usuario_2,
                    "UsuarioDos",
                    "Prueba",
                    "1100000001",
                    self.email_usuario_2,
                    "hash_temporal_pruebas",
                    "SOCIO",
                    False
                )
            ]

            # Insertamos los dos usuarios temporales.
            for usuario in usuarios_prueba:
                cursor.execute(consulta, usuario)

            # Confirmamos los registros temporales.
            conexion.commit()

        except Exception:
            # Si falla la preparación, deshacemos los cambios.
            conexion.rollback()
            raise

        finally:
            if cursor is not None:
                cursor.close()

            conexion.close()

    def tearDown(self):
        """
        Elimina los usuarios temporales creados por cada prueba.
        """

        conexion = obtener_conexion()

        if conexion is None:
            self.fail("No se pudo conectar para limpiar los datos de prueba.")

        cursor = None

        try:
            cursor = conexion.cursor()

            # Eliminamos los usuarios temporales.
            for dni in self.dnis:
                cursor.execute(
                    """
                    DELETE FROM usuarios
                    WHERE dni = %s
                    """,
                    (dni,)
                )

            conexion.commit()

        except Exception:
            conexion.rollback()
            raise

        finally:
            if cursor is not None:
                cursor.close()

            conexion.close()

    def test_obtener_por_dni(self):
        # Buscamos uno de los usuarios creados para la prueba.
        usuario = self.repositorio.obtener_por_dni(
            self.dni_usuario_1
        )

        self.assertIsInstance(usuario, Usuario)
        self.assertEqual(usuario.dni, self.dni_usuario_1)
        self.assertEqual(usuario.nombre, "UsuarioUno")
        self.assertEqual(usuario.apellido, "Prueba")
        self.assertEqual(usuario.email, self.email_usuario_1)
        self.assertEqual(usuario.rol, "SOCIO")
        self.assertTrue(usuario.activo)

    def test_obtener_por_dni_inexistente(self):
        # Buscamos un DNI que no corresponde a ningún usuario.
        usuario = self.repositorio.obtener_por_dni(
            self.dni_inexistente
        )

        self.assertIsNone(usuario)

    def test_obtener_por_email(self):
        # Buscamos un usuario utilizando su email.
        usuario = self.repositorio.obtener_por_email(
            self.email_usuario_1
        )

        self.assertIsInstance(usuario, Usuario)
        self.assertEqual(usuario.dni, self.dni_usuario_1)
        self.assertEqual(usuario.nombre, "UsuarioUno")
        self.assertEqual(usuario.email, self.email_usuario_1)
        self.assertTrue(usuario.activo)

    def test_obtener_por_email_inexistente(self):
        # Buscamos un email que no está registrado.
        usuario = self.repositorio.obtener_por_email(
            self.email_inexistente
        )

        self.assertIsNone(usuario)

    def test_actualizar_datos_personales(self):
        # Preparamos los nuevos datos personales.
        resultado = self.repositorio.actualizar_datos_personales(
            self.dni_usuario_1,
            "NombreModificado",
            "ApellidoModificado",
            "1199999999",
            f"modificado_{uuid4().hex}@test.com"
        )

        self.assertTrue(resultado)

        # Recuperamos el usuario para verificar los cambios.
        usuario = self.repositorio.obtener_por_dni(
            self.dni_usuario_1
        )

        self.assertIsInstance(usuario, Usuario)
        self.assertEqual(usuario.dni, self.dni_usuario_1)
        self.assertEqual(usuario.nombre, "NombreModificado")
        self.assertEqual(usuario.apellido, "ApellidoModificado")
        self.assertEqual(usuario.telefono, "1199999999")
        self.assertNotEqual(usuario.email, self.email_usuario_1)

    def test_actualizar_datos_personales_usuario_inexistente(self):
        # Intentamos actualizar un usuario que no está registrado.
        resultado = self.repositorio.actualizar_datos_personales(
            self.dni_inexistente,
            "Nombre",
            "Apellido",
            "1100000000",
            self.email_inexistente
        )

        self.assertFalse(resultado)

    def test_actualizar_datos_personales_sin_cambios(self):
        # Enviamos nuevamente los datos que ya tiene el usuario.
        resultado = self.repositorio.actualizar_datos_personales(
            self.dni_usuario_1,
            "UsuarioUno",
            "Prueba",
            "1100000000",
            self.email_usuario_1
        )

        # La operación debe considerarse exitosa.
        self.assertTrue(resultado)


if __name__ == "__main__":
    unittest.main(verbosity=2)
