

import unittest

from datetime import date, timedelta
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock, patch, call

from services.contratacion_membresia_service import (
    ContratacionMembresiaService
)


class TestContratacionMembresiaService(unittest.TestCase):

    def setUp(self):

        # Creamos el servicio que vamos a probar.
        self.servicio = ContratacionMembresiaService()

        # Reemplazamos sus dependencias por objetos simulados.
        # Así evitamos conectarnos a MySQL durante los tests.
        self.servicio._ContratacionMembresiaService__repositorio = (
            MagicMock()
        )

        self.servicio._ContratacionMembresiaService__plan_service = (
            MagicMock()
        )

        self.servicio._ContratacionMembresiaService__membresia_service = (
            MagicMock()
        )

        self.servicio._ContratacionMembresiaService__notificacion_service = (
            MagicMock()
        )

        # Definimos datos de prueba.
        self.dni_socio = "12345678"
        self.dni_administrador = "87654321"

        self.plan = SimpleNamespace(
            nombre="Plan mensual",
            precio=Decimal("60000.00"),
            duracion_valor=1,
            unidad_duracion="MES",
            activo=True
        )

        # Configuramos el servicio de planes.
        self.servicio._ContratacionMembresiaService__plan_service.listar_activos.return_value = [
            self.plan
        ]

        # Por defecto, el socio no tiene membresías anteriores.
        self.servicio._ContratacionMembresiaService__membresia_service.listar_por_dni_socio.return_value = []

        # Por defecto, el repositorio confirma la contratación.
        self.servicio._ContratacionMembresiaService__repositorio.contratar.return_value = True

    # --------------------------------------------------
    # VALIDACIÓN DE DNI
    # --------------------------------------------------

    def test_rechazar_dni_socio_invalido(self):

        resultado = self.servicio.contratar(
            "1234",
            "Plan mensual",
            self.dni_administrador,
            "EFECTIVO"
        )

        self.assertFalse(resultado)

    def test_rechazar_dni_administrador_invalido(self):

        resultado = self.servicio.contratar(
            self.dni_socio,
            "Plan mensual",
            "123",
            "EFECTIVO"
        )

        self.assertFalse(resultado)

    # --------------------------------------------------
    # VALIDACIÓN DE DATOS
    # --------------------------------------------------

    def test_rechazar_nombre_plan_vacio(self):

        resultado = self.servicio.contratar(
            self.dni_socio,
            "   ",
            self.dni_administrador,
            "EFECTIVO"
        )

        self.assertFalse(resultado)

    def test_rechazar_nombre_plan_que_no_es_texto(self):

        resultado = self.servicio.contratar(
            self.dni_socio,
            None,
            self.dni_administrador,
            "EFECTIVO"
        )

        self.assertFalse(resultado)

    def test_rechazar_medio_pago_invalido(self):

        resultado = self.servicio.contratar(
            self.dni_socio,
            "Plan mensual",
            self.dni_administrador,
            "TARJETA"
        )

        self.assertFalse(resultado)

    # --------------------------------------------------
    # VALIDACIÓN DEL PLAN
    # --------------------------------------------------

    def test_rechazar_plan_inexistente(self):

        self.servicio._ContratacionMembresiaService__plan_service.listar_activos.return_value = []

        resultado = self.servicio.contratar(
            self.dni_socio,
            "Plan inexistente",
            self.dni_administrador,
            "EFECTIVO"
        )

        self.assertFalse(resultado)

    def test_rechazar_lista_de_planes_none(self):

        self.servicio._ContratacionMembresiaService__plan_service.listar_activos.return_value = None

        resultado = self.servicio.contratar(
            self.dni_socio,
            "Plan mensual",
            self.dni_administrador,
            "EFECTIVO"
        )

        self.assertFalse(resultado)

    def test_rechazar_plan_inactivo(self):

        self.plan.activo = False

        resultado = self.servicio.contratar(
            self.dni_socio,
            "Plan mensual",
            self.dni_administrador,
            "EFECTIVO"
        )

        self.assertFalse(resultado)

    # --------------------------------------------------
    # DETERMINACIÓN DE FECHA DE INICIO
    # --------------------------------------------------

    def test_asignar_fecha_actual_si_no_hay_membresias(self):

        fecha_actual = date.today()

        resultado = self.servicio.contratar(
            self.dni_socio,
            "Plan mensual",
            self.dni_administrador,
            "EFECTIVO"
        )

        self.assertTrue(resultado)

        membresia = (
            self.servicio._ContratacionMembresiaService__repositorio
            .contratar.call_args.kwargs["membresia"]
        )

        self.assertEqual(membresia.fecha_inicio, fecha_actual)

    def test_asignar_fecha_siguiente_al_vencimiento(self):

        fecha_vencimiento = date.today() + timedelta(days=10)

        membresia_anterior = SimpleNamespace(
            estado="VIGENTE",
            fecha_vencimiento=fecha_vencimiento
        )

        self.servicio._ContratacionMembresiaService__membresia_service.listar_por_dni_socio.return_value = [
            membresia_anterior
        ]

        resultado = self.servicio.contratar(
            self.dni_socio,
            "Plan mensual",
            self.dni_administrador,
            "EFECTIVO"
        )

        self.assertTrue(resultado)

        nueva_membresia = (
            self.servicio._ContratacionMembresiaService__repositorio
            .contratar.call_args.kwargs["membresia"]
        )

        self.assertEqual(
            nueva_membresia.fecha_inicio,
            fecha_vencimiento + timedelta(days=1)
        )

    def test_ignorar_membresia_vencida(self):

        membresia_anterior = SimpleNamespace(
            estado="VIGENTE",
            fecha_vencimiento=date.today() - timedelta(days=1)
        )

        self.servicio._ContratacionMembresiaService__membresia_service.listar_por_dni_socio.return_value = [
            membresia_anterior
        ]

        resultado = self.servicio.contratar(
            self.dni_socio,
            "Plan mensual",
            self.dni_administrador,
            "EFECTIVO"
        )

        self.assertTrue(resultado)

        nueva_membresia = (
            self.servicio._ContratacionMembresiaService__repositorio
            .contratar.call_args.kwargs["membresia"]
        )

        self.assertEqual(nueva_membresia.fecha_inicio, date.today())

    def test_ignorar_membresia_cancelada(self):

        membresia_anterior = SimpleNamespace(
            estado="CANCELADA",
            fecha_vencimiento=date.today() + timedelta(days=10)
        )

        self.servicio._ContratacionMembresiaService__membresia_service.listar_por_dni_socio.return_value = [
            membresia_anterior
        ]

        resultado = self.servicio.contratar(
            self.dni_socio,
            "Plan mensual",
            self.dni_administrador,
            "EFECTIVO"
        )

        self.assertTrue(resultado)

        nueva_membresia = (
            self.servicio._ContratacionMembresiaService__repositorio
            .contratar.call_args.kwargs["membresia"]
        )

        self.assertEqual(nueva_membresia.fecha_inicio, date.today())

    def test_utilizar_vencimiento_mas_lejano(self):

        primera_fecha = date.today() + timedelta(days=10)
        segunda_fecha = date.today() + timedelta(days=20)

        membresias = [
            SimpleNamespace(
                estado="VIGENTE",
                fecha_vencimiento=primera_fecha
            ),
            SimpleNamespace(
                estado="VIGENTE",
                fecha_vencimiento=segunda_fecha
            )
        ]

        self.servicio._ContratacionMembresiaService__membresia_service.listar_por_dni_socio.return_value = membresias

        resultado = self.servicio.contratar(
            self.dni_socio,
            "Plan mensual",
            self.dni_administrador,
            "EFECTIVO"
        )

        self.assertTrue(resultado)

        nueva_membresia = (
            self.servicio._ContratacionMembresiaService__repositorio
            .contratar.call_args.kwargs["membresia"]
        )

        self.assertEqual(
            nueva_membresia.fecha_inicio,
            segunda_fecha + timedelta(days=1)
        )

    def test_rechazar_historial_none(self):

        self.servicio._ContratacionMembresiaService__membresia_service.listar_por_dni_socio.return_value = None

        resultado = self.servicio.contratar(
            self.dni_socio,
            "Plan mensual",
            self.dni_administrador,
            "EFECTIVO"
        )

        self.assertFalse(resultado)

    # --------------------------------------------------
    # CÁLCULO DE VENCIMIENTOS
    # --------------------------------------------------

    def test_calcular_vencimiento_plan_diario(self):

        fecha_inicio = date(2026, 12, 2)

        resultado = (
            self.servicio
            ._ContratacionMembresiaService__calcular_fecha_vencimiento(
                fecha_inicio,
                1,
                "DIA"
            )
        )

        self.assertEqual(resultado, fecha_inicio)

    def test_calcular_vencimiento_plan_quincenal(self):

        fecha_inicio = date(2026, 12, 2)

        resultado = (
            self.servicio
            ._ContratacionMembresiaService__calcular_fecha_vencimiento(
                fecha_inicio,
                15,
                "DIA"
            )
        )

        self.assertEqual(resultado, date(2026, 12, 16))

    def test_calcular_vencimiento_plan_mensual(self):

        fecha_inicio = date(2026, 12, 2)

        resultado = (
            self.servicio
            ._ContratacionMembresiaService__calcular_fecha_vencimiento(
                fecha_inicio,
                1,
                "MES"
            )
        )

        self.assertEqual(resultado, date(2027, 1, 1))

    def test_calcular_vencimiento_plan_trimestral(self):

        fecha_inicio = date(2026, 12, 2)

        resultado = (
            self.servicio
            ._ContratacionMembresiaService__calcular_fecha_vencimiento(
                fecha_inicio,
                3,
                "MES"
            )
        )

        self.assertEqual(resultado, date(2027, 3, 1))

    def test_calcular_vencimiento_fin_de_mes(self):

        fecha_inicio = date(2026, 1, 31)

        resultado = (
            self.servicio
            ._ContratacionMembresiaService__calcular_fecha_vencimiento(
                fecha_inicio,
                1,
                "MES"
            )
        )

        self.assertEqual(resultado, date(2026, 2, 27))

    def test_rechazar_unidad_duracion_invalida(self):

        with self.assertRaises(ValueError):

            self.servicio._ContratacionMembresiaService__calcular_fecha_vencimiento(
                date(2026, 12, 2),
                1,
                "SEMANA"
            )

    # --------------------------------------------------
    # CONSTRUCCIÓN Y REGISTRO DE MEMBRESÍA
    # --------------------------------------------------

    def test_construir_membresia_con_datos_del_plan(self):

        resultado = self.servicio.contratar(
            self.dni_socio,
            "Plan mensual",
            self.dni_administrador,
            "EFECTIVO"
        )

        self.assertTrue(resultado)

        nueva_membresia = (
            self.servicio._ContratacionMembresiaService__repositorio
            .contratar.call_args.kwargs["membresia"]
        )

        self.assertEqual(nueva_membresia.dni_socio, self.dni_socio)
        self.assertEqual(nueva_membresia.nombre_plan, self.plan.nombre)
        self.assertEqual(
            nueva_membresia.registrado_por,
            self.dni_administrador
        )
        self.assertEqual(
            nueva_membresia.importe_contratado,
            Decimal("60000.00")
        )
        self.assertEqual(nueva_membresia.duracion_contratada, 1)
        self.assertEqual(nueva_membresia.unidad_duracion, "MES")
        self.assertEqual(nueva_membresia.estado, "VIGENTE")

    def test_delegar_registro_al_repositorio(self):

        resultado = self.servicio.contratar(
            self.dni_socio,
            "Plan mensual",
            self.dni_administrador,
            "TRANSFERENCIA"
        )

        self.assertTrue(resultado)

        repositorio = (
            self.servicio._ContratacionMembresiaService__repositorio
        )

        repositorio.contratar.assert_called_once()

        argumentos = repositorio.contratar.call_args.kwargs

        self.assertEqual(
            argumentos["dni_administrador"],
            self.dni_administrador
        )

        self.assertEqual(argumentos["medio_pago"], "TRANSFERENCIA")

        self.assertIsNotNone(argumentos["notificacion_service"])

    def test_devolver_false_si_falla_el_repositorio(self):

        self.servicio._ContratacionMembresiaService__repositorio.contratar.return_value = False

        resultado = self.servicio.contratar(
            self.dni_socio,
            "Plan mensual",
            self.dni_administrador,
            "EFECTIVO"
        )

        self.assertFalse(resultado)


if __name__ == "__main__":
    unittest.main()
