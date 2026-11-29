"""Banco de pruebas del auditor genérico: comprueba que MUERDE, no que corre.

`procedimientos/auditar_diseno_generico.py` son 678 líneas, 15 reglas y 37 umbrales, y hasta hoy
no tenía ni una prueba. Un auditor sin banco es un auditor del que solo se sabe que no revienta.

Cada prueba de aquí construye un repositorio de mentira mínimo, con un solo defecto, y exige que
el auditor lo vea. Y al final hay las tres pruebas que importan más que las demás: que un
repositorio limpio NO dé incumplimientos (si todo sale rojo, el auditor no informa, solo asusta),
que lo que no se puede medir se declare en vez de callarse, y que los códigos de salida sean
distinguibles (0 limpio · 1 incumple · 2 no se pudo auditar).
"""

import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

RAIZ = pathlib.Path(__file__).resolve().parents[1]
AUDITOR = RAIZ / "procedimientos/auditar_diseno_generico.py"

# Paleta que cumple lo que el auditor sabe medir: un acento cian fuera del rango prohibido,
# tres grises de fondo con los canales casi iguales, texto claro para que el contraste pase.
PALETA_LIMPIA = """
object Paleta {
    val acento = Color(0xFF2AA198)
    val fondo = Color(0xFF121212)
    val superficie = Color(0xFF1C1C1C)
    val superficie_alta = Color(0xFF262626)
    val texto = Color(0xFFF2F2F2)
    val texto_suave = Color(0xFFB0B0B0)
}
"""

# Lo mínimo para que R8 (tipografía) y R12 (movimiento) puedan medir algo en vez de declararse
# no medibles: cuatro pasos de escala y una API de animación.
ESCALA_Y_MOVIMIENTO = """
@Composable
fun Pantalla(visible: Boolean) {
    val alfa by animateFloatAsState(if (visible) 1f else 0f)
    Text(tam = 32.sp, alfa = alfa)
    Text(tam = 20.sp)
    Text(tam = 16.sp)
    Text(tam = 12.sp)
}

private fun Text(tam: androidx.compose.ui.unit.TextUnit, alfa: Float = 1f) = Unit

private fun Text(tam: androidx.compose.ui.unit.TextUnit) = Unit
"""

# Sin `animate` en los imports: si la cabecera trae `animateFloatAsState`, R12 (cero movimiento)
# no puede dispararse nunca y su prueba pasaría sin probar nada. Me pasó al escribir el banco.
CABECERA = """package prueba

import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.sp
"""

CABECERA_CON_MOVIMIENTO = CABECERA.replace(
    "import androidx.compose.runtime.Composable",
    "import androidx.compose.animation.core.animateFloatAsState\nimport androidx.compose.runtime.Composable",
)


class BancoAuditor(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = pathlib.Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def escribir(self, nombre: str, cuerpo: str, *, movimiento: bool = False) -> None:
        f = self.repo / nombre
        f.parent.mkdir(parents=True, exist_ok=True)
        cabecera = CABECERA_CON_MOVIMIENTO if movimiento else CABECERA
        f.write_text(cabecera + cuerpo, encoding="utf-8")

    def auditar(self, *extra: str) -> tuple[int, str, dict]:
        res = subprocess.run(
            [sys.executable, str(AUDITOR), str(self.repo), "--json", *extra],
            capture_output=True,
            text=True,
            check=False,
        )
        datos: dict = {}
        # `--json` imprime un objeto indentado, así que se recorta desde la primera llave.
        inicio = res.stdout.find("{")
        if inicio >= 0:
            datos = json.loads(res.stdout[inicio:])
        return res.returncode, res.stdout + res.stderr, datos

    def codigos(self, datos: dict) -> set[str]:
        return {m["regla"].split()[0] for m in datos.get("incumplimientos", [])}

    # ── Las tres que valen por todas las demás ───────────────────────────────

    def test_un_repositorio_limpio_no_da_incumplimientos(self) -> None:
        """Si todo sale rojo, el auditor no informa: asusta. Esta es la prueba de que no."""
        self.escribir("Pantalla.kt", PALETA_LIMPIA + ESCALA_Y_MOVIMIENTO, movimiento=True)
        codigo, texto, datos = self.auditar()
        self.assertEqual(codigo, 0, f"un repositorio limpio debe salir con 0\n{texto}")
        self.assertEqual(self.codigos(datos), set(), texto)

    def test_lo_que_no_se_puede_medir_se_declara(self) -> None:
        """Un verde falso es peor que un rojo: el auditor tiene que decir qué no midió."""
        self.escribir("Pantalla.kt", PALETA_LIMPIA)  # sin tipografía, sin movimiento, sin iconos

        _, texto, datos = self.auditar()
        no_medibles = datos.get("no_medibles", [])
        self.assertGreaterEqual(len(no_medibles), 3, f"debería declarar varias lagunas\n{texto}")
        self.assertTrue(any("R8" in n for n in no_medibles), no_medibles)
        # `--json` no imprime la cabecera humana, así que la frase se busca en la salida normal.
        res = subprocess.run(
            [sys.executable, str(AUDITOR), str(self.repo)], capture_output=True, text=True, check=False
        )
        self.assertIn("NO SE PUEDE MEDIR", res.stdout, "el informe humano tiene que decirlo")

    def test_los_tres_codigos_de_salida_son_distinguibles(self) -> None:
        self.escribir("Pantalla.kt", PALETA_LIMPIA + ESCALA_Y_MOVIMIENTO, movimiento=True)
        limpio, _, _ = self.auditar()
        self.assertEqual(limpio, 0)

        self.escribir("Malo.kt", "object M { val acento = Color(0xFF7C4DFF) }\n" + ESCALA_Y_MOVIMIENTO)
        sucio, _, _ = self.auditar()
        self.assertEqual(sucio, 1, "con un violeta prohibido tiene que salir 1")

        vacio = pathlib.Path(self._tmp.name) / "sin-kotlin"
        vacio.mkdir()
        res = subprocess.run(
            [sys.executable, str(AUDITOR), str(vacio)], capture_output=True, text=True, check=False
        )
        self.assertEqual(res.returncode, 2, "sin código que auditar tiene que salir 2, no 0")

    # ── Una prueba por regla, con un solo defecto cada una ───────────────────

    def test_r1_violeta_de_plantilla(self) -> None:
        for hex_prohibido in ("7C4DFF", "6C5CE7", "A855F7"):
            with self.subTest(hex=hex_prohibido):
                self.escribir("M.kt", f"object M {{ val acento = Color(0xFF{hex_prohibido}) }}\n" + ESCALA_Y_MOVIMIENTO)
                codigo, texto, datos = self.auditar()
                self.assertEqual(codigo, 1, texto)
                self.assertIn("R1", self.codigos(datos), texto)

    def test_r1_no_castiga_un_cian_ni_un_verde(self) -> None:
        self.escribir("M.kt", "object M { val acento = Color(0xFF2AA198); val ok = Color(0xFF3BA55D) }\n" + ESCALA_Y_MOVIMIENTO)
        _, texto, datos = self.auditar()
        self.assertNotIn("R1", self.codigos(datos), texto)

    def test_r12_cero_movimiento(self) -> None:
        """Sin una sola API de animación en todo el código, la ley se incumple."""
        self.escribir(
            "M.kt",
            PALETA_LIMPIA
            + "\n@Composable\nfun P() { Text(tam = 32.sp); Text(tam = 24.sp); Text(tam = 16.sp); Text(tam = 11.sp) }\n",
        )
        codigo, texto, datos = self.auditar()
        self.assertEqual(codigo, 1, texto)
        self.assertIn("R12", self.codigos(datos), texto)

    def test_r12_no_salta_si_hay_movimiento(self) -> None:
        self.escribir("M.kt", PALETA_LIMPIA + ESCALA_Y_MOVIMIENTO, movimiento=True)
        _, texto, datos = self.auditar()
        self.assertNotIn("R12", self.codigos(datos), texto)

    def test_r9_iconos_de_texto(self) -> None:
        self.escribir(
            "M.kt",
            PALETA_LIMPIA
            + ESCALA_Y_MOVIMIENTO
            + '\n@Composable\nfun Icono() { Text("◇")\n Text("★")\n Text("⚙") }\n',
        )
        _, texto, datos = self.auditar()
        self.assertIn("R9", self.codigos(datos), texto)

    def test_r10_emojis_como_iconos(self) -> None:
        self.escribir(
            "M.kt",
            PALETA_LIMPIA + ESCALA_Y_MOVIMIENTO + '\n@Composable\nfun Icono() { Text("🔥")\n Text("🎬") }\n',
        )
        _, texto, datos = self.auditar()
        self.assertIn("R10", self.codigos(datos), texto)

    def test_r4_degradado(self) -> None:
        self.escribir(
            "M.kt",
            PALETA_LIMPIA
            + "\n@Composable\nfun P() { Text(tam = 32.sp); Text(tam = 24.sp); Text(tam = 16.sp); Text(tam = 11.sp)\n"
            + " animateFloatAsState(1f) }\n"
            + "\nfun fondo() = Brush.linearGradient(listOf(Paleta.fondo, Paleta.superficie))\n",
        )
        _, texto, datos = self.auditar()
        self.assertIn("R4", self.codigos(datos), texto)

    def test_r8_tipografia_sin_escala(self) -> None:
        """Cuatro tamaños casi iguales no son una escala, son un catálogo de un solo paso."""
        self.escribir(
            "M.kt",
            PALETA_LIMPIA
            + "\n@Composable\nfun P() {\n"
            + "  Text(fontSize = 14.sp)\n  Text(fontSize = 15.sp)\n"
            + "  Text(fontSize = 16.sp)\n  Text(fontSize = 17.sp)\n}\n"
            + "\nfun anim() = animateFloatAsState(1f)\n",
            movimiento=True,
        )
        _, texto, datos = self.auditar()
        self.assertIn("R8", self.codigos(datos), texto)

    def test_r8_una_escala_de_verdad_pasa(self) -> None:
        self.escribir(
            "M.kt",
            PALETA_LIMPIA
            + "\n@Composable\nfun P() {\n"
            + "  Text(fontSize = 32.sp)\n  Text(fontSize = 24.sp)\n"
            + "  Text(fontSize = 16.sp)\n  Text(fontSize = 11.sp)\n}\n"
            + "\nfun anim() = animateFloatAsState(1f)\n",
            movimiento=True,
        )
        _, texto, datos = self.auditar()
        self.assertNotIn("R8", self.codigos(datos), texto)

    def test_r13_contraste_insuficiente(self) -> None:
        """Texto casi del color del fondo: por debajo de 4,5:1, la ley no es de gusto.

        Este es el caso que el clasificador antiguo NO medía: un color llamado `texto` con
        luminosidad < 0,30 desaparecía de todos los roles, y la regla decía «no medible» en vez
        de rojo. Aquí se comprueba que ahora mide.
        """
        paleta_gris = """
object Paleta {
    val acento = Color(0xFF2AA198)
    val fondo = Color(0xFF121212)
    val superficie = Color(0xFF1C1C1C)
    val superficie_alta = Color(0xFF262626)
    val texto = Color(0xFF2A2A2A)
    val texto_suave = Color(0xFF303030)
}
"""
        self.escribir("M.kt", paleta_gris + ESCALA_Y_MOVIMIENTO)
        _, texto, datos = self.auditar()
        self.assertIn("R13", self.codigos(datos), texto)

    # ── Lo que el auditor NO debe contar ─────────────────────────────────────

    def test_un_comentario_que_menciona_brush_no_es_un_degradado(self) -> None:
        """Documentar la ley en el propio código no puede hacer saltar la ley."""
        self.escribir(
            "M.kt",
            PALETA_LIMPIA + ESCALA_Y_MOVIMIENTO + "\n// ojo: no uses Brush.linearGradient aquí\nfun nada() = 1\n",
        )
        _, texto, datos = self.auditar()
        self.assertNotIn("R4", self.codigos(datos), texto)

    def test_los_tests_no_diseñan_pantallas(self) -> None:
        self.escribir("Pantalla.kt", PALETA_LIMPIA + ESCALA_Y_MOVIMIENTO, movimiento=True)
        self.escribir("src/test/kotlin/Prueba.kt", "val acento = Color(0xFF7C4DFF)\n")
        codigo, texto, datos = self.auditar()
        self.assertEqual(codigo, 0, f"un violeta dentro de un test no es el diseño de la app\n{texto}")

    def test_el_acento_nombrado_como_parametro_se_lee(self) -> None:
        """`surfaceColor = Color(0xAARRGGBB)` también da nombre al color."""
        self.escribir(
            "M.kt",
            PALETA_LIMPIA + "\nfun boton() { Boton(acentoColor = Color(0xFF7C4DFF)) }\n" + ESCALA_Y_MOVIMIENTO,
        )
        _, texto, datos = self.auditar()
        self.assertIn("R1", self.codigos(datos), texto)


# RK --> regresión del clasificador: un fondo no puede entrar como texto, y un texto oscuro
# no puede desaparecer. Las dos cosas estuvieron mal a la vez el 2026-11-29.
CARPETA_CLASIFICADOR = "procedimientos/auditar_diseno_generico.py"


class TestElClasificadorNoSeTragaNada(unittest.TestCase):
    """Ningún color con rol declarado puede quedarse sin rol, y ningún fondo puede entrar como texto."""

    @classmethod
    def setUpClass(cls) -> None:
        sys.path.insert(0, str(RAIZ / "procedimientos"))
        import auditar_diseno_generico as a  # noqa: E402

        cls.a = a

    def paleta(self, **nombres_hex: str) -> dict:
        return {
            n: {"rgb": self.a.hex_a_rgb(h), "argb": "FF" + h.upper(), "alfa": 255}
            for n, h in nombres_hex.items()
        }

    def test_un_texto_oscuro_sigue_siendo_texto(self) -> None:
        roles = self.a.clasificar(self.paleta(texto="2A2A2A", fondo="121212"))
        self.assertIn("texto", roles["texto"], "un color llamado `texto` no puede desaparecer del clasificador")

    def test_un_fondo_no_entra_como_texto(self) -> None:
        """`on[A-Z]` casaba dentro de «fONdoArriba» y metía tres fondos en el rol de texto."""
        roles = self.a.clasificar(
            self.paleta(fondoArriba="0B0D10", fondoMedio="0E1116", fondoAbajo="080A0D", texto="EDF1F7")
        )
        self.assertEqual(roles["fondo"], ["fondoArriba", "fondoMedio", "fondoAbajo"], roles)
        self.assertEqual(roles["texto"], ["texto"], roles)

    def test_onPrimary_si_es_texto(self) -> None:
        roles = self.a.clasificar(self.paleta(onPrimary="000000", primary="2AA198", surface="1C1C1C"))
        self.assertIn("onPrimary", roles["texto"], roles)

    def test_ningun_color_de_la_paleta_se_queda_sin_rol(self) -> None:
        nombres = ["fondo", "fondoAlto", "superficie", "texto", "textoSuave", "marca", "primary"]
        paleta = self.paleta(**{n: "1C1C1C" for n in nombres})
        roles = self.a.clasificar(paleta)
        clasificados = {n for grupo in roles.values() for n in grupo}
        self.assertEqual(clasificados, set(nombres), f"sin rol: {set(nombres) - clasificados}")


class TestUmbralesDerivados(unittest.TestCase):
    """Los umbrales no son números bonitos: los que dicen venir de una medición, vienen de una."""

    def test_el_rango_prohibido_sale_de_los_tres_violetas_de_la_ley(self) -> None:
        sys.path.insert(0, str(RAIZ / "procedimientos"))
        import auditar_diseno_generico as a  # noqa: E402

        bajo, alto, hexes = a.hue_prohibido()
        self.assertEqual(len(hexes), 3, hexes)
        for hex_prohibido in ("7C4DFF", "6C5CE7", "A855F7"):
            m, _ = a.matiz(a.hex_a_rgb(hex_prohibido))
            self.assertTrue(bajo <= m <= alto, f"{hex_prohibido} ({m}°) fuera de {bajo}-{alto}°")

    def test_el_rango_no_se_come_el_cian_ni_el_verde(self) -> None:
        sys.path.insert(0, str(RAIZ / "procedimientos"))
        import auditar_diseno_generico as a  # noqa: E402

        bajo, alto, _ = a.hue_prohibido()
        for hex_ok in ("2AA198", "3BA55D", "F2A900", "D32F2F"):
            m, _ = a.matiz(a.hex_a_rgb(hex_ok))
            self.assertFalse(bajo <= m <= alto, f"{hex_ok} ({m}°) no debería estar prohibido")

    def test_el_contraste_usa_la_formula_wcag(self) -> None:
        sys.path.insert(0, str(RAIZ / "procedimientos"))
        import auditar_diseno_generico as a  # noqa: E402

        self.assertAlmostEqual(a.contraste((255, 255, 255), (0, 0, 0)), 21.0, places=2)
        self.assertAlmostEqual(a.contraste((0, 0, 0), (0, 0, 0)), 1.0, places=2)


if __name__ == "__main__":
    unittest.main()
