"""Pruebas del chat con fotos al momento, la página de error y el cierre de adopción."""
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import web

from mvc.compartido.seguridad import firmar
from mvc.modulo3_solicitudes.controllers import mensajeria_solicitud as chat
from mvc.modulo3_solicitudes.models import mensajes, solicitudes


class Sesion(dict):
    __getattr__ = dict.get
    __setattr__ = dict.__setitem__


class ChatTest(unittest.TestCase):
    def setUp(self):
        web.ctx.session = Sesion(csrf="ok")
        web.ctx.headers = []
        web.ctx.env = {}
        web.ctx.status = "200 OK"
        web.ctx.path = "/mensajeria_solicitud/x"
        web.ctx.home = ""
        web.ctx.homedomain = ""
        web.ctx.homepath = ""

    def _post(self, rol, datos):
        datos = {"csrf": "ok", **datos}
        with (
            patch.object(chat, "validar_sesion", return_value={"id_usuario": 3, "rol": rol}),
            patch("web.input", side_effect=lambda *a, **k: Sesion({**k, **datos}) if not k.get("_method") else Sesion(formato="")),
            patch.object(chat, "pedir_foto") as pedir,
            patch.object(chat, "enviar_foto") as foto,
            patch.object(chat, "enviar") as texto,
            patch.object(chat, "guardar_imagen", return_value="a" * 48 + ".jpg") as guardar,
        ):
            try:
                chat.MensajeriaSolicitud().POST(firmar(10))
            except web.HTTPError as error:
                error.estado = web.ctx.status
                return error, pedir, foto, texto, guardar
        return None, pedir, foto, texto, guardar

    def test_rechaza_foto_que_no_viene_de_la_camara(self):
        error, _, foto, _, guardar = self._post("Adoptante", {"accion": "foto", "foto_origen": "archivo", "foto": SimpleNamespace(filename="x.jpg")})
        self.assertTrue(error.estado.startswith("400"))
        guardar.assert_not_called()
        foto.assert_not_called()

    def test_acepta_foto_tomada_con_la_camara(self):
        error, _, foto, _, guardar = self._post("Adoptante", {"accion": "foto", "foto_origen": "camara", "contenido": "Hoy comió bien", "foto": SimpleNamespace(filename="x.jpg")})
        self.assertIsInstance(error, web.SeeOther)
        guardar.assert_called_once()
        foto.assert_called_once_with(3, 10, "a" * 48 + ".jpg", "Hoy comió bien")

    def test_solo_el_refugio_puede_pedir_foto(self):
        error, pedir, *_ = self._post("Adoptante", {"accion": "pide_foto"})
        self.assertTrue(error.estado.startswith("404"))
        pedir.assert_not_called()
        error, pedir, *_ = self._post("Publicador", {"accion": "pide_foto"})
        self.assertIsInstance(error, web.SeeOther)
        pedir.assert_called_once_with(3, 10)

    def test_foto_pendiente_hasta_que_el_adoptante_la_envia(self):
        pedido = {"tipo": "pide_foto", "propio_refugio": True}
        respuesta = {"tipo": "foto", "propio_refugio": False}
        self.assertTrue(chat._foto_pendiente([pedido]))
        self.assertFalse(chat._foto_pendiente([pedido, respuesta]))
        self.assertTrue(chat._foto_pendiente([respuesta, pedido]))

    def test_sin_sql_nuevo_las_fotos_piden_actualizar(self):
        with patch.object(mensajes, "_detectar", return_value="adopet_chat_salud"), patch.object(mensajes, "ejecutar") as ejecutar:
            with self.assertRaises(web.HTTPError):
                mensajes.pedir_foto(1, 2)
            ejecutar.assert_not_called()
            mensajes.enviar(1, 2, "hola")
            ejecutar.assert_called_once_with("adopet_chat_salud", {"actor": 1, "solicitud": 2, "texto": "hola"})

    def test_fecha_legible(self):
        self.assertEqual(mensajes.fecha_legible("2026-12-09T16:35:40.12+00:00"), "9 dic 2026, 10:35")


class AdopcionTest(unittest.TestCase):
    def test_aprobar_marca_la_mascota_como_adoptada(self):
        cliente = MagicMock()
        consulta = cliente.table.return_value.select.return_value.eq.return_value.limit.return_value.execute.return_value
        consulta.data = [{"id_mascota": 8, "estado_solicitud": "Aprobada"}]
        with patch.object(solicitudes, "obtener_cliente", return_value=cliente):
            solicitudes.cerrar_adopcion(5)
        cliente.table.return_value.update.assert_called_once_with({"estado_adopcion": "Adoptada"})


if __name__ == "__main__":
    unittest.main()


class UbicacionTest(unittest.TestCase):
    """Dirección con número, casa sin número (S/N) y ubicación actual (GPS)."""

    def _validar(self, resultado, **datos):
        import time
        from mvc.compartido.ubicacion import ubicacion_confirmada
        base = {"fecha": time.time(), "place_id": "p", "mapa_url": "https://osm/x", "calle": "Hidalgo", "numero": "",
                "precisa": False, "nivel_calle": True, "origen": "busqueda", "consulta": "Calle Hidalgo, Tulancingo"}
        web.ctx.session = Sesion(direcciones={"t": dict(base, **resultado)})
        entrada = {"direccion_token": "t", "confirmar_direccion": "si", "direccion": "Calle Hidalgo, Tulancingo", **datos}
        return ubicacion_confirmada(entrada)

    def test_sin_numero_pide_marcar_sn(self):
        with self.assertRaisesRegex(ValueError, "no tiene número"):
            self._validar({})

    def test_sin_numero_exige_referencias(self):
        with self.assertRaisesRegex(ValueError, "Referencias"):
            self._validar({}, sin_numero="si", referencias="azul")
        lugar = self._validar({}, sin_numero="si", referencias="Casa azul, portón negro")
        self.assertTrue(lugar["direccion"].endswith("(S/N)"))
        self.assertEqual(lugar["referencias"], "Casa azul, portón negro")

    def test_sin_numero_rechaza_solo_colonia(self):
        with self.assertRaisesRegex(ValueError, "solo encontró la zona"):
            self._validar({"nivel_calle": False}, sin_numero="si", referencias="Casa azul, portón negro")

    def test_ubicacion_actual_confirmada(self):
        lugar = self._validar({"origen": "gps", "calle": "", "nivel_calle": False, "precision_m": 12})
        self.assertEqual(lugar["origen"], "Ubicación actual del dispositivo")
        self.assertEqual(lugar["precision_m"], 12)

    def test_ubicacion_actual_sin_confirmar(self):
        with self.assertRaisesRegex(ValueError, "Confirma"):
            self._validar({"origen": "gps"}, confirmar_direccion="")

    def test_con_numero_sigue_igual(self):
        lugar = self._validar({"numero": "12", "precisa": True})
        self.assertEqual(lugar["direccion"], "Calle Hidalgo, Tulancingo")


class EnvioSolicitudTest(unittest.TestCase):
    def test_envia_tipos_json_y_avisa_si_faltan_fotos(self):
        hogar = {"fotos": [{"archivo": "a.jpg"}, {"archivo": "b.jpg"}], "permiso_vivienda": "si", "consentimiento": "si"}
        with patch.object(solicitudes, "ejecutar") as ejecutar:
            solicitudes.enviar(1, 2, {"evaluacion_hogar": hogar})
        enviado = ejecutar.call_args.args[1]["respuestas"]["evaluacion_hogar"]
        self.assertIs(enviado["permiso_vivienda"], True)
        self.assertIs(enviado["consentimiento"], True)
        web.ctx.status = "200 OK"
        with patch.object(solicitudes, "ejecutar") as ejecutar, self.assertRaises(web.HTTPError):
            solicitudes.enviar(1, 2, {"evaluacion_hogar": {"fotos": [{"archivo": "a.jpg"}]}})
        ejecutar.assert_not_called()
