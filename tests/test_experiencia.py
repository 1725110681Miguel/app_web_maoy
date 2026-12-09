import io
import json
import tempfile
import time
import unittest
from html.parser import HTMLParser
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import web
from PIL import Image
from mvc.compartido.archivos import guardar_imagen, EvidenciaHogar
from mvc.compartido.ubicacion import ubicacion_confirmada, BuscarDireccion
from mvc.modulo1_autenticacion.controllers.registro import validar
from mvc.modulo2_catalogo.controllers.index import Index
from mvc.modulo2_catalogo.controllers.comun import render as catalogo
from mvc.modulo3_solicitudes.controllers.comun import render as solicitudes

class Sesion(dict):
    __getattr__ = dict.get
    __setattr__ = dict.__setitem__

class Opciones(HTMLParser):
    def __init__(self):
        super().__init__()
        self.seleccionadas = []
    def handle_starttag(self, tag, attrs):
        atributos = dict(attrs)
        if tag == 'option' and 'selected' in atributos:
            self.seleccionadas.append(atributos.get('value'))

class ExperienciaTest(unittest.TestCase):
    def setUp(self):
        web.ctx.session = Sesion(csrf='prueba', direcciones={})
        web.ctx.usuario_actual = {}
        web.ctx.headers = []
        web.ctx.env = {}
        web.ctx.home = ''
        web.ctx.path = '/'
        self.lugar = dict(direccion='Calle Prueba 10', calle='Calle Prueba', numero='10', lat=20, lon=-98, fecha=time.time(), precisa=True, place_id='id-prueba', consulta='Calle Prueba 10', mapa_url='https://www.openstreetmap.org/?mlat=20&mlon=-98')
    def foto(self):
        salida = io.BytesIO()
        Image.new('RGB', (100, 100), 'green').save(salida, format='PNG')
        salida.seek(0)
        return SimpleNamespace(filename='prueba.png', file=salida)
    def test_imagen_recodificada(self):
        with tempfile.TemporaryDirectory() as carpeta:
            nombre = guardar_imagen(self.foto(), Path(carpeta))
            with Image.open(Path(carpeta)/nombre) as imagen:
                self.assertEqual(imagen.format, 'JPEG')
                self.assertFalse(imagen.getexif())
    def test_rechaza_archivo_disfrazado(self):
        with tempfile.TemporaryDirectory() as carpeta:
            with self.assertRaises(ValueError):guardar_imagen(SimpleNamespace(filename='foto.jpg',file=io.BytesIO(b'<script>alert(1)</script>')),Path(carpeta))
            self.assertEqual(list(Path(carpeta).iterdir()), [])
    def test_rechaza_archivo_grande(self):
        with tempfile.TemporaryDirectory() as carpeta:
            with self.assertRaises(ValueError):guardar_imagen(SimpleNamespace(filename='foto.jpg',file=io.BytesIO(b'a'*(5*1024*1024+1))),Path(carpeta))
    def test_direccion_no_acepta_texto_libre(self):
        with self.assertRaises(ValueError):ubicacion_confirmada({'direccion':'cualquier lugar','confirmar_direccion':'si'})
    def test_direccion_confirmada(self):
        web.ctx.session.direcciones = {'token':self.lugar}
        self.assertEqual(ubicacion_confirmada({'direccion_token':'token','confirmar_direccion':'si','direccion':'Calle Prueba 10'})['place_id'],'id-prueba')
    def test_direccion_caduca(self):
        self.lugar['fecha'] -= 3601
        web.ctx.session.direcciones = {'token':self.lugar}
        with self.assertRaises(ValueError):ubicacion_confirmada({'direccion_token':'token','confirmar_direccion':'si','direccion':'Calle Prueba 10'})
    def test_ciudad_no_es_domicilio(self):
        self.lugar['numero']=''
        web.ctx.session.direcciones = {'token':self.lugar}
        with self.assertRaises(ValueError):ubicacion_confirmada({'direccion_token':'token','confirmar_direccion':'si','direccion':'Calle Prueba 10'})
    def test_requiere_confirmacion(self):
        web.ctx.session.direcciones = {'token':self.lugar}
        with self.assertRaises(ValueError):ubicacion_confirmada({'direccion_token':'token'})
    @patch('mvc.compartido.ubicacion.web.input', return_value={'csrf':'incorrecto'})
    def test_mapas_csrf(self, entrada):
        with self.assertRaises(web.HTTPError) as error:BuscarDireccion().POST()
        self.assertEqual(web.ctx.status,'403 Forbidden')
    @patch('mvc.compartido.ubicacion.web.input', return_value={'csrf':'prueba','consentimiento':'si'})
    @patch.dict('os.environ', {'GEOAPIFY_API_KEY':''})
    def test_mapas_sin_clave_no_simula_validacion(self, entrada):
        self.assertIn('no está configurada',json.loads(BuscarDireccion().POST())['error'])
    def test_adoptante_no_requiere_direccion(self):
        datos=dict(nombre_completo='Persona Prueba',correo='prueba@example.com',password='prueba123',telefono='7751234567',direccion='',rol='Adoptante')
        self.assertEqual(validar(datos),[])
    def test_filtros_todas_no_selected_falso(self):
        html=str(catalogo.index({'rol':'Adoptante'},[],dict(especie='',tamano='',ubicacion='',edad_max='')))
        parser=Opciones();parser.feed(html)
        self.assertEqual(parser.seleccionadas,[])
    def test_filtros_conservan_seleccion(self):
        html=str(catalogo.index({'rol':'Adoptante'},[],dict(especie='Gato',tamano='Chico',ubicacion='Tulancingo',edad_max='12')))
        parser=Opciones();parser.feed(html)
        self.assertEqual(parser.seleccionadas,['Gato','Chico'])
        self.assertIn('value="12"',html)
        self.assertNotIn('name="ubicacion"',html)
    @patch('mvc.modulo2_catalogo.controllers.index.consultar_sesion',return_value={'id_usuario':1,'rol':'Publicador'})
    def test_refugio_va_a_sus_mascotas(self, usuario):
        with self.assertRaises(web.HTTPError) as error:Index().GET()
        self.assertIn('/mis_mascotas',str(web.ctx.headers))
    def test_menu_refugio_sin_catalogo(self):
        from mvc.compartido.interfaz import navegacion
        web.ctx.usuario_actual={'rol':'Publicador'}
        menu=navegacion()
        self.assertIn('Mis mascotas',menu)
        self.assertNotIn('Explorar mascotas',menu)
        self.assertIn('Solicitudes recibidas',menu)
    def test_cuestionario_conserva_texto_y_escapa_html(self):
        html=str(solicitudes.cuestionario_aptitud('Luna','token',{'plan_cuidados':'<script>hola</script>'},'Falta información'))
        self.assertIn('&lt;script&gt;',html)
        self.assertNotIn('<script>hola',html)
    @patch('mvc.modulo3_solicitudes.controllers.comun.validar_enlace',side_effect=lambda *a: (_ for _ in ()).throw(web.notfound()))
    @patch('mvc.modulo3_solicitudes.models.solicitudes.detalle')
    def test_evidencia_firma_antes_de_consultar(self, detalle, firma):
        with self.assertRaises(web.HTTPError):EvidenciaHogar().GET('falsa','0')
        detalle.assert_not_called()
    @patch('mvc.modulo3_solicitudes.controllers.comun.validar_enlace',return_value=1)
    @patch('mvc.compartido.sesion.validar_sesion',return_value={'id_usuario':9,'rol':'Adoptante'})
    @patch('mvc.modulo3_solicitudes.models.solicitudes.detalle',side_effect=lambda *a: (_ for _ in ()).throw(web.notfound()))
    def test_evidencia_rechaza_tercero(self, detalle, sesion, firma):
        with self.assertRaises(web.HTTPError):EvidenciaHogar().GET('valida','0')
        detalle.assert_called_once_with({'id_usuario':9,'rol':'Adoptante'},1)
    @patch('mvc.modulo3_solicitudes.controllers.comun.validar_enlace',return_value=1)
    @patch('mvc.compartido.sesion.validar_sesion',return_value={'id_usuario':1,'rol':'Adoptante'})
    @patch('mvc.modulo3_solicitudes.models.solicitudes.detalle',return_value={'evaluacion_hogar':{'fotos':[{'archivo':'../../.env'}]}})
    def test_evidencia_rechaza_ruta_manipulada(self, detalle, sesion, firma):
        with self.assertRaises(web.HTTPError):EvidenciaHogar().GET('valida','0')
    @patch('mvc.modulo3_solicitudes.controllers.comun.validar_enlace',return_value=1)
    @patch('mvc.compartido.sesion.validar_sesion',return_value={'id_usuario':1,'rol':'Adoptante'})
    def test_evidencia_privada_no_cache(self, sesion, firma):
        with tempfile.TemporaryDirectory() as carpeta:
            nombre=guardar_imagen(self.foto(),Path(carpeta))
            with patch('mvc.compartido.archivos.PRIVADAS',Path(carpeta)), patch('mvc.modulo3_solicitudes.models.solicitudes.detalle',return_value={'evaluacion_hogar':{'fotos':[{'archivo':nombre}]}}):
                self.assertTrue(EvidenciaHogar().GET('valida','0').startswith(b'\xff\xd8'))
                self.assertIn(('Cache-Control','private, no-store'),web.ctx.headers)
    @patch('mvc.modulo3_solicitudes.models.solicitudes.ejecutar')
    def test_solicitud_usa_rpc_que_guarda_evidencias(self, ejecutar):
        from mvc.modulo3_solicitudes.models.solicitudes import enviar
        enviar(1,2,{'evaluacion_hogar':{'fotos':[{'archivo':'a.jpg'},{'archivo':'b.jpg'}],'permiso_vivienda':True}})
        self.assertEqual(ejecutar.call_args.args[0],'adopet_enviar_v2')
    def test_direccion_manipulada_se_rechaza(self):
        web.ctx.session.direcciones = {'token':self.lugar}
        with self.assertRaises(ValueError):ubicacion_confirmada({'direccion_token':'token','confirmar_direccion':'si','direccion':'Un domicilio distinto'})
    def test_coincidencia_aproximada_se_rechaza(self):
        self.lugar['precisa']=False
        web.ctx.session.direcciones = {'token':self.lugar}
        with self.assertRaises(ValueError):ubicacion_confirmada({'direccion_token':'token','confirmar_direccion':'si','direccion':'Calle Prueba 10'})
    @patch.dict('os.environ', {'GEOAPIFY_API_KEY':'clave-ficticia'})
    @patch('mvc.compartido.ubicacion.urlopen')
    @patch('mvc.compartido.ubicacion.web.input',return_value=web.storage(csrf='prueba',consentimiento='si',texto='Calle Prueba 10'))
    def test_respuesta_geoapify_y_token(self, entrada, consulta):
        resultado={'results':[{'formatted':'Calle Prueba 10','lat':20,'lon':-98,'place_id':'id-prueba','street':'Prueba','housenumber':'10','city':'Tulancingo','result_type':'building','rank':{'confidence':1}}]}
        consulta.return_value.__enter__.return_value=io.StringIO(json.dumps(resultado))
        respuesta=json.loads(BuscarDireccion().POST())
        fila=respuesta['resultados'][0]
        self.assertTrue(fila['precisa'])
        self.assertIn(fila['token'],web.ctx.session.direcciones)
        self.assertNotIn('clave-ficticia',json.dumps(respuesta))
        self.assertIn('api.geoapify.com',consulta.call_args.args[0].full_url)
    @patch.dict('os.environ', {'GEOAPIFY_API_KEY':'clave-ficticia'})
    @patch('mvc.compartido.ubicacion.urlopen')
    @patch('mvc.compartido.ubicacion.web.input',return_value=web.storage(csrf='prueba',consentimiento='si',texto='Calle Prueba 10'))
    def test_geoapify_denegado_no_verifica(self, entrada, consulta):
        consulta.return_value.__enter__.return_value=io.StringIO('{"error":"Unauthorized"}')
        respuesta=json.loads(BuscarDireccion().POST())
        self.assertIn('error',respuesta)
        self.assertEqual(web.ctx.session.direcciones,{})
    def test_evaluacion_muestra_respuestas_y_fotos_protegidas(self):
        hogar={'ubicacion':{'direccion':'Dirección de prueba','mapa_url':'https://www.openstreetmap.org/?mlat=20&mlon=-98'},'horas_solo':4,'plan_cuidados':'Rutina de prueba','seguridad_hogar':'Puertas protegidas','otros_animales':'Un gato en casa','plan_emergencia':'Veterinario de confianza','fotos':[{'etiqueta':'Exterior','origen':'Archivo adjunto'}]}
        fila={'mascotas':{'nombre':'Luna'},'tipo_vivienda':'Departamento','tiene_patio':False,'familia_de_acuerdo':True,'compromiso_gastos':True,'motivo_adopcion':'Compañía','enlace':'firma','evaluacion_hogar':hogar}
        html=str(solicitudes.evaluar_solicitud(fila,'token'))
        self.assertIn('/evidencia_hogar/firma/0',html)
        self.assertIn('Rutina de prueba',html)
        self.assertNotIn('/static/fotos/hogares',html)
    @patch('mvc.modulo3_solicitudes.controllers.cuestionario_aptitud.validar_enlace',return_value=2)
    @patch('mvc.modulo3_solicitudes.controllers.cuestionario_aptitud.validar_sesion',return_value={'id_usuario':1,'rol':'Adoptante'})
    @patch('mvc.modulo3_solicitudes.controllers.cuestionario_aptitud.mascota_disponible',return_value={'nombre':'Luna'})
    def test_cuestionario_guarda_dos_fotos_en_borrador(self, mascota, usuario, firma):
        from mvc.modulo3_solicitudes.controllers.cuestionario_aptitud import CuestionarioAptitud
        web.ctx.session.direcciones={'token':self.lugar}
        datos={'tipo_vivienda':'Departamento','tiene_patio':'no','familia_de_acuerdo':'si','compromiso_gastos':'si','direccion_token':'token','direccion':'Calle Prueba 10','confirmar_direccion':'si','horas_solo':'4','permiso_vivienda':'si','consentimiento_evidencia':'si','foto_exterior_origen':'camara','foto_espacio_origen':'camara','foto_exterior':self.foto(),'foto_espacio':self.foto()}
        for campo in ['plan_cuidados','seguridad_hogar','otros_animales','plan_emergencia']:datos[campo]='Respuesta suficientemente detallada'
        with patch('mvc.compartido.conexion.obtener_cliente'), tempfile.TemporaryDirectory() as carpeta, patch('mvc.compartido.archivos.PRIVADAS',Path(carpeta)), patch('mvc.modulo3_solicitudes.controllers.cuestionario_aptitud.formulario',return_value=datos):
            with self.assertRaises(web.HTTPError):CuestionarioAptitud().POST('firma')
            borrador=web.ctx.session.borrador
            self.assertEqual(len(borrador['respuestas']['evaluacion_hogar']['fotos']),2)
            self.assertFalse(borrador['respuestas']['tiene_patio'])
            self.assertEqual(len(list(Path(carpeta).iterdir())),2)
    def test_foto_hogar_fallo_remoto_no_deja_archivo_local(self):
        with tempfile.TemporaryDirectory() as carpeta, patch('mvc.compartido.archivos.PRIVADAS',Path(carpeta)), patch('mvc.compartido.conexion.obtener_cliente') as cliente:
            cliente.return_value.storage.from_.return_value.upload.side_effect=RuntimeError('sin conexión')
            with self.assertRaises(ValueError):
                guardar_imagen(self.foto(),Path(carpeta))
            self.assertEqual(list(Path(carpeta).iterdir()),[])

    def test_foto_vacuna_se_comparte(self):
        with tempfile.TemporaryDirectory() as carpeta, patch('mvc.compartido.archivos.VACUNAS',Path(carpeta)), patch('mvc.compartido.conexion.obtener_cliente') as cliente:
            nombre=guardar_imagen(self.foto(),Path(carpeta))
            cliente.return_value.storage.from_.assert_called_with('vacunas-publicas')
            self.assertEqual(cliente.return_value.storage.from_.return_value.upload.call_args.args[0],nombre)

    def test_respuestas_no_se_conservan_y_envian(self):
        from itertools import product
        from mvc.modulo3_solicitudes.controllers.cuestionario_aptitud import CuestionarioAptitud
        from mvc.modulo3_solicitudes.controllers.enviar_solicitud import EnviarSolicitud
        for familia, gastos in product(('si','no'), repeat=2):
            with self.subTest(familia=familia,gastos=gastos):
                web.ctx.session.borrador=None
                datos=dict(tipo_vivienda='Departamento',tiene_patio='no',familia_de_acuerdo=familia,compromiso_gastos=gastos,permiso_vivienda='no',consentimiento_evidencia='si',horas_solo='4',foto_exterior_origen='camara',foto_espacio_origen='camara')
                for campo in ('plan_cuidados','seguridad_hogar','otros_animales','plan_emergencia'):
                    datos[campo]='Respuesta completa para el refugio'
                with patch('mvc.modulo3_solicitudes.controllers.cuestionario_aptitud.validar_enlace',return_value=2), patch('mvc.modulo3_solicitudes.controllers.cuestionario_aptitud.validar_sesion',return_value={'id_usuario':1}), patch('mvc.modulo3_solicitudes.controllers.cuestionario_aptitud.mascota_disponible',return_value={'nombre':'Luna'}), patch('mvc.modulo3_solicitudes.controllers.cuestionario_aptitud.formulario',return_value=datos), patch('mvc.compartido.ubicacion.ubicacion_confirmada',return_value={'direccion':'Calle Prueba','mapa_url':'https://www.openstreetmap.org/'}), patch('mvc.compartido.archivos.guardar_imagen',return_value='foto.jpg'):
                    with self.assertRaises(web.HTTPError):CuestionarioAptitud().POST('firma')
                borrador=web.ctx.session.borrador
                respuestas=borrador['respuestas']
                self.assertEqual(respuestas['familia_de_acuerdo'],familia=='si')
                self.assertEqual(respuestas['compromiso_gastos'],gastos=='si')
                self.assertFalse(respuestas['evaluacion_hogar']['permiso_vivienda'])
                html=str(solicitudes.enviar_solicitud('Luna',respuestas,'token'))
                self.assertNotIn('Confirmados',html)
                with patch('mvc.modulo3_solicitudes.controllers.enviar_solicitud.borrador',return_value=borrador), patch('mvc.modulo3_solicitudes.controllers.enviar_solicitud.formulario'), patch('mvc.modulo3_solicitudes.controllers.enviar_solicitud.enviar') as enviar:
                    with self.assertRaises(web.HTTPError):EnviarSolicitud().POST('firma')
                    enviar.assert_called_once_with(1,2,respuestas)

    def test_validaciones_rechazan_cantidades_y_textos_invalidos(self):
        from mvc.compartido.validaciones import entero_rango, texto_claro
        for valor in ('-1','25','1.5','²','999999999999999'):
            self.assertFalse(entero_rango(valor,0,24))
        for valor in ('0','24'):
            self.assertTrue(entero_rango(valor,0,24))
        for valor in ('1234567890','!!!!!!!!!!','aaaaaaaaaa','texto\x00oculto'):
            with self.assertRaises(ValueError):texto_claro(valor,'Cuidados',10)
        self.assertEqual(texto_claro('No tengo otras mascotas','Convivencia',10),'No tengo otras mascotas')

    def test_busqueda_nombre_raza_sin_acentos(self):
        from mvc.modulo2_catalogo.models.mascotas import coincide_busqueda
        mascota={'nombre':'León','raza':'Labrador'}
        self.assertTrue(coincide_busqueda(mascota,'LEON labrador'))
        self.assertTrue(coincide_busqueda(mascota,''))
        self.assertFalse(coincide_busqueda(mascota,'Pachuca'))
        self.assertFalse(coincide_busqueda(mascota,'%'))
        html=str(catalogo.index({'rol':'Adoptante'},[],dict(buscar='León',especie='',tamano='',edad_max='')))
        self.assertIn('value="León"',html)
        self.assertNotIn('data-localizar',html)

    def test_cercania_ordena_y_deja_desconocidos_al_final(self):
        from mvc.compartido.cercania import ordenar_cercania
        mascotas=[{'nombre':'Sin punto','usuarios':{}},{'nombre':'Lejos','usuarios':{'direccion':'https://www.openstreetmap.org/?mlat=21&mlon=-98'}},{'nombre':'Cerca','usuarios':{'direccion':'https://www.openstreetmap.org/?mlat=20&mlon=-98'}}]
        ordenar_cercania(mascotas,'20','-98')
        self.assertEqual([m['nombre'] for m in mascotas],['Cerca','Lejos','Sin punto'])
        self.assertEqual(mascotas[0]['distancia_km'],0)
        self.assertIsNone(ordenar_cercania(mascotas,'nan','-98'))
    def test_camara_sin_selector_y_konami_preservado(self):
        html=str(solicitudes.cuestionario_aptitud('Luna','token'))
        self.assertIn('hidden data-foto',html)
        self.assertIn('/static/js/easter-egg.js',html)
        html=str(catalogo.index({'rol':'Adoptante'},[],dict(especie='',tamano='',ubicacion='',edad_max='')))
        self.assertNotIn('id="ubicacion"',html)
        self.assertNotIn('data-localizar',html)
    def test_plantillas_compilan(self):
        for ruta in Path('mvc').rglob('*.html'):web.template.Template(ruta.read_text(),filename=str(ruta))

if __name__ == '__main__':unittest.main()
