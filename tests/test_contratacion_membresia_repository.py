

import unittest
from unittest.mock import MagicMock, patch
from datetime import date, timedelta
from decimal import Decimal

from repositories.contratacion_membresia_repository import (
    ContratacionMembresiaRepository
)
from models.clase_membresia import Membresia


class TestContratacionMembresiaRepository(unittest.TestCase):
    """
    Pruebas unitarias del repositorio encargado de contratar
    una nueva membresía para un socio existente.

    Todas las operaciones con MySQL se simulan mediante mocks.
    No se utiliza la base de datos real.
    """

    def setUp(self):
        """
        Prepara los objetos simulados necesarios para cada test.
        """

        self.repository = ContratacionMembresiaRepository()

        # Simulamos la conexión principal con MySQL.
        self.conexion = MagicMock()

        # Simulamos el cursor utilizado por el repositorio.
        self.cursor = MagicMock()
        self.conexion.cursor.return_value = self.cursor

        # Simulamos el repositorio de membresías.
        self.repository._ContratacionMembresiaRepository__membresia_repository = (
            MagicMock()
        )

        # Simulamos el repositorio de pagos.
        self.repository._ContratacionMembresiaRepository__pago_repository = (
            MagicMock()
        )

        # Simulamos el servicio de notificaciones.
        self.notificacion_service = MagicMock()

        self.notificacion_service.generar_por_membresia.return_value = [
            MagicMock(),
            MagicMock()
        ]

        self.notificacion_service.registrar_notificaciones.return_value = True

        # Fecha de inicio esperada para una contratación sin
        # membresías vigentes anteriores.
        self.fecha_actual = date.today()

        # Creamos una membresía válida para las pruebas.
        self.membresia = Membresia(
            dni_socio="12345678",
            nombre_plan="Plan mensual",
            registrado_por="87654321",
            fecha_inicio=self.fecha_actual,
            fecha_vencimiento=self.fecha_actual + timedelta(days=29),
            importe_contratado=Decimal("60000.00"),
            duracion_contratada=1,
            unidad_duracion="MES",
            estado="VIGENTE"
        )

        # Configuramos los resultados de las consultas SQL:
        # 1. Socio activo.
        # 2. Plan activo.
        # 3. Ninguna membresía vigente anterior.
        self.cursor.fetchone.return_value = {"dni": "12345678"}

        self.cursor.fetchall.return_value = []

        self.cursor.fetchone.side_effect = [
            {"dni": "12345678"},
            {
                "precio": Decimal("60000.00"),
                "duracion_valor": 1,
                "unidad_duracion": "MES"
            }
        ]

        # Simulamos los identificadores generados.
        self.repository._ContratacionMembresiaRepository__membresia_repository.registrar.return_value = 10

        self.repository._ContratacionMembresiaRepository__pago_repository.registrar.return_value = 20

        # Simulamos la conexión obtenida por el repositorio.
        self.patcher_conexion = patch(
            "repositories.contratacion_membresia_repository.obtener_conexion",
            return_value=self.conexion
        )

        self.mock_obtener_conexion = self.patcher_conexion.start()

        self.addCleanup(self.patcher_conexion.stop)

    # --------------------------------------------------
    # MÉTODOS AUXILIARES
    # --------------------------------------------------

    def _contratar(self):
        """
        Ejecuta una contratación válida para reutilizar
        el mismo procedimiento en diferentes tests.
        """

        return self.repository.contratar(
            membresia=self.membresia,
            dni_administrador="87654321",
            medio_pago="EFECTIVO",
            notificacion_service=self.notificacion_service
        )

    # --------------------------------------------------
    # VALIDACIONES PREVIAS
    # --------------------------------------------------

    def test_rechazar_objeto_que_no_es_membresia(self):
        """
        No debe aceptar objetos que no sean Membresia.
        """

        resultado = self.repository.contratar(
            membresia=None,
            dni_administrador="87654321",
            medio_pago="EFECTIVO",
            notificacion_service=self.notificacion_service
        )

        self.assertFalse(resultado)
        self.mock_obtener_conexion.assert_not_called()

    def test_rechazar_membresia_no_vigente(self):
        """
        Una nueva contratación debe generar una membresía VIGENTE.
        """

        self.membresia.estado = "PENDIENTE"

        resultado = self._contratar()

        self.assertFalse(resultado)
        self.mock_obtener_conexion.assert_not_called()

    def test_rechazar_dni_administrador_invalido(self):
        """
        El DNI del administrador debe tener ocho dígitos.
        """

        resultado = self.repository.contratar(
            membresia=self.membresia,
            dni_administrador="123",
            medio_pago="EFECTIVO",
            notificacion_service=self.notificacion_service
        )

        self.assertFalse(resultado)
        self.mock_obtener_conexion.assert_not_called()

    def test_rechazar_administrador_distinto_al_registrado(self):
        """
        El administrador que realiza la operación debe coincidir
        con el que figura en la membresía.
        """

        resultado = self.repository.contratar(
            membresia=self.membresia,
            dni_administrador="11111111",
            medio_pago="EFECTIVO",
            notificacion_service=self.notificacion_service
        )

        self.assertFalse(resultado)
        self.mock_obtener_conexion.assert_not_called()

    def test_rechazar_medio_pago_invalido(self):
        """
        Solamente se permiten EFECTIVO y TRANSFERENCIA.
        """

        resultado = self.repository.contratar(
            membresia=self.membresia,
            dni_administrador="87654321",
            medio_pago="TARJETA",
            notificacion_service=self.notificacion_service
        )

        self.assertFalse(resultado)
        self.mock_obtener_conexion.assert_not_called()

    def test_rechazar_servicio_sin_metodo_generar(self):
        """
        El servicio debe permitir generar notificaciones.
        """

        servicio = MagicMock()
        servicio.generar_por_membresia = None

        resultado = self.repository.contratar(
            membresia=self.membresia,
            dni_administrador="87654321",
            medio_pago="EFECTIVO",
            notificacion_service=servicio
        )

        self.assertFalse(resultado)
        self.mock_obtener_conexion.assert_not_called()

    def test_rechazar_servicio_sin_metodo_registrar(self):
        """
        El servicio debe permitir registrar notificaciones.
        """

        servicio = MagicMock()
        servicio.registrar_notificaciones = None

        resultado = self.repository.contratar(
            membresia=self.membresia,
            dni_administrador="87654321",
            medio_pago="EFECTIVO",
            notificacion_service=servicio
        )

        self.assertFalse(resultado)
        self.mock_obtener_conexion.assert_not_called()

    # --------------------------------------------------
    # CONEXIÓN Y VALIDACIONES DE BASE DE DATOS
    # --------------------------------------------------

    def test_rechazar_conexion_none(self):
        """
        Si no se obtiene una conexión, no debe continuar.
        """

        with patch(
            "repositories.contratacion_membresia_repository.obtener_conexion",
            return_value=None
        ):
            resultado = self._contratar()

        self.assertFalse(resultado)

    def test_iniciar_transaccion(self):
        """
        La operación debe iniciar una transacción.
        """

        resultado = self._contratar()

        self.assertTrue(resultado)
        self.conexion.start_transaction.assert_called_once()

    def test_rechazar_socio_inexistente_o_inactivo(self):
        """
        Si no se encuentra el socio activo, se debe revertir
        la transacción.
        """

        self.cursor.fetchone.side_effect = [
            None
        ]

        resultado = self._contratar()

        self.assertFalse(resultado)
        self.conexion.rollback.assert_called_once()
        self.conexion.commit.assert_not_called()

    def test_rechazar_plan_inexistente_o_inactivo(self):
        """
        Si el plan no existe o está inactivo, no debe contratarse.
        """

        self.cursor.fetchone.side_effect = [
            {"dni": "12345678"},
            None
        ]

        resultado = self._contratar()

        self.assertFalse(resultado)
        self.conexion.rollback.assert_called_once()
        self.conexion.commit.assert_not_called()

    def test_rechazar_precio_modificado(self):
        """
        El importe contratado debe coincidir con el precio actual.
        """

        self.cursor.fetchone.side_effect = [
            {"dni": "12345678"},
            {
                "precio": Decimal("65000.00"),
                "duracion_valor": 1,
                "unidad_duracion": "MES"
            }
        ]

        resultado = self._contratar()

        self.assertFalse(resultado)
        self.conexion.rollback.assert_called_once()

    def test_rechazar_duracion_modificada(self):
        """
        La duración contratada debe coincidir con la del plan.
        """

        self.cursor.fetchone.side_effect = [
            {"dni": "12345678"},
            {
                "precio": Decimal("60000.00"),
                "duracion_valor": 3,
                "unidad_duracion": "MES"
            }
        ]

        resultado = self._contratar()

        self.assertFalse(resultado)
        self.conexion.rollback.assert_called_once()

    def test_rechazar_unidad_duracion_modificada(self):
        """
        La unidad de duración también debe coincidir.
        """

        self.cursor.fetchone.side_effect = [
            {"dni": "12345678"},
            {
                "precio": Decimal("60000.00"),
                "duracion_valor": 1,
                "unidad_duracion": "DIA"
            }
        ]

        resultado = self._contratar()

        self.assertFalse(resultado)
        self.conexion.rollback.assert_called_once()

    def test_rechazar_fecha_inicio_incorrecta(self):
        """
        Sin membresías vigentes anteriores, la nueva contratación
        debe comenzar hoy.
        """

        self.membresia.fecha_inicio = self.fecha_actual + timedelta(days=1)

        resultado = self._contratar()

        self.assertFalse(resultado)
        self.conexion.rollback.assert_called_once()
        self.conexion.commit.assert_not_called()

    def test_fecha_inicio_despues_de_membresia_vigente(self):
        """
        Si existe una membresía vigente futura, la nueva debe
        comenzar al día siguiente de su vencimiento.
        """

        fecha_vencimiento = self.fecha_actual + timedelta(days=15)

        self.cursor.fetchall.return_value = [
            {"fecha_vencimiento": fecha_vencimiento}
        ]

        self.membresia.fecha_inicio = fecha_vencimiento + timedelta(days=1)

        resultado = self._contratar()

        self.assertTrue(resultado)
        self.conexion.commit.assert_called_once()

    # --------------------------------------------------
    # REGISTRO DE MEMBRESÍA Y PAGO
    # --------------------------------------------------

    def test_registrar_membresia_con_conexion_externa(self):
        """
        El repositorio de membresías debe recibir la conexión
        principal de la transacción.
        """

        resultado = self._contratar()

        self.assertTrue(resultado)

        repo_membresia = (
            self.repository._ContratacionMembresiaRepository__membresia_repository
        )

        repo_membresia.registrar.assert_called_once_with(
            self.membresia,
            conexion=self.conexion
        )

    def test_rechazar_si_no_se_registra_membresia(self):
        """
        Si el repositorio de membresías devuelve None,
        toda la operación debe revertirse.
        """

        repo_membresia = (
            self.repository._ContratacionMembresiaRepository__membresia_repository
        )

        repo_membresia.registrar.return_value = None

        resultado = self._contratar()

        self.assertFalse(resultado)
        self.conexion.rollback.assert_called_once()
        self.conexion.commit.assert_not_called()

    def test_asignar_id_membresia(self):
        """
        El identificador generado debe asignarse al objeto Membresia.
        """

        resultado = self._contratar()

        self.assertTrue(resultado)
        self.assertEqual(self.membresia.id_membresia, 10)

    def test_registrar_pago_con_conexion_externa(self):
        """
        El repositorio de pagos debe utilizar la misma conexión.
        """

        resultado = self._contratar()

        self.assertTrue(resultado)

        repo_pago = (
            self.repository._ContratacionMembresiaRepository__pago_repository
        )

        pago = repo_pago.registrar.call_args.args[0]

        self.assertEqual(pago.id_membresia, 10)
        self.assertEqual(pago.dni_administrador, "87654321")
        self.assertEqual(pago.importe, Decimal("60000.00"))
        self.assertEqual(pago.medio_pago, "EFECTIVO")

        repo_pago.registrar.assert_called_once_with(
            pago,
            conexion=self.conexion
        )

    def test_rechazar_si_no_se_registra_pago(self):
        """
        Si el pago no se registra, también debe revertirse
        la membresía insertada previamente.
        """

        repo_pago = (
            self.repository._ContratacionMembresiaRepository__pago_repository
        )

        repo_pago.registrar.return_value = None

        resultado = self._contratar()

        self.assertFalse(resultado)
        self.conexion.rollback.assert_called_once()
        self.conexion.commit.assert_not_called()

    # --------------------------------------------------
    # NOTIFICACIONES
    # --------------------------------------------------

    def test_generar_notificaciones(self):
        """
        Deben generarse notificaciones para la membresía creada.
        """

        resultado = self._contratar()

        self.assertTrue(resultado)

        self.notificacion_service.generar_por_membresia.assert_called_once_with(
            self.membresia
        )

    def test_registrar_notificaciones_con_conexion_externa(self):
        """
        Las notificaciones también deben utilizar
        la conexión de la transacción.
        """

        resultado = self._contratar()

        self.assertTrue(resultado)

        argumentos = (
            self.notificacion_service.registrar_notificaciones.call_args
        )

        self.assertEqual(argumentos.kwargs["conexion"], self.conexion)

    def test_rechazar_si_falla_registro_notificaciones(self):
        """
        Si las notificaciones fallan, deben revertirse
        tanto la membresía como el pago.
        """

        self.notificacion_service.registrar_notificaciones.return_value = False

        resultado = self._contratar()

        self.assertFalse(resultado)
        self.conexion.rollback.assert_called_once()
        self.conexion.commit.assert_not_called()

    def test_rechazar_si_falla_generacion_notificaciones(self):
        """
        Si ocurre una excepción al generar notificaciones,
        se debe revertir toda la operación.
        """

        self.notificacion_service.generar_por_membresia.side_effect = (
            RuntimeError("Error de generación")
        )

        resultado = self._contratar()

        self.assertFalse(resultado)
        self.conexion.rollback.assert_called_once()
        self.conexion.commit.assert_not_called()

    # --------------------------------------------------
    # TRANSACCIONES
    # --------------------------------------------------

    def test_confirmar_transaccion_completa(self):
        """
        Si todas las operaciones funcionan, debe ejecutarse
        un único commit.
        """

        resultado = self._contratar()

        self.assertTrue(resultado)

        self.conexion.commit.assert_called_once()
        self.conexion.rollback.assert_not_called()

    def test_revertir_si_falla_registro_membresia(self):
        """
        Una excepción durante el registro de membresía
        debe provocar rollback.
        """

        repo_membresia = (
            self.repository._ContratacionMembresiaRepository__membresia_repository
        )

        repo_membresia.registrar.side_effect = RuntimeError(
            "Error al registrar membresía"
        )

        resultado = self._contratar()

        self.assertFalse(resultado)
        self.conexion.rollback.assert_called_once()
        self.conexion.commit.assert_not_called()

    def test_revertir_si_falla_registro_pago(self):
        """
        Una excepción durante el registro del pago
        debe provocar rollback.
        """

        repo_pago = (
            self.repository._ContratacionMembresiaRepository__pago_repository
        )

        repo_pago.registrar.side_effect = RuntimeError(
            "Error al registrar pago"
        )

        resultado = self._contratar()

        self.assertFalse(resultado)
        self.conexion.rollback.assert_called_once()
        self.conexion.commit.assert_not_called()

    def test_cerrar_cursor_y_conexion_despues_del_commit(self):
        """
        Los recursos deben cerrarse incluso cuando la operación
        finaliza correctamente.
        """

        resultado = self._contratar()

        self.assertTrue(resultado)

        self.cursor.close.assert_called_once()
        self.conexion.close.assert_called_once()

    def test_cerrar_cursor_y_conexion_despues_del_rollback(self):
        """
        Los recursos también deben cerrarse cuando ocurre un error.
        """

        self.cursor.fetchone.side_effect = [None]

        resultado = self._contratar()

        self.assertFalse(resultado)

        self.cursor.close.assert_called_once()
        self.conexion.close.assert_called_once()

    def test_retorna_false_si_falla_inicio_transaccion(self):
        """
        Si no se puede iniciar la transacción, la operación
        debe finalizar sin confirmar cambios.
        """

        self.conexion.start_transaction.side_effect = RuntimeError(
            "Error al iniciar transacción"
        )

        resultado = self._contratar()

        self.assertFalse(resultado)
        self.conexion.commit.assert_not_called()
        self.cursor.close.assert_not_called()
        self.conexion.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()
