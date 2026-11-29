import pathlib, re, unittest

class KitDisenoTest(unittest.TestCase):
    def test_paleta_sin_alias_ni_degradados(self):
        root = pathlib.Path(__file__).resolve().parents[1]
        text = (root / "habilidades/kit-base/Tema.kt").read_text()
        self.assertNotRegex(text, r"val\s+(violeta|cian|rosa|degradado\w*)\s*=")
        self.assertNotIn("Brush.linearGradient", text)
        self.assertNotIn("Brush.verticalGradient", text)


class PaletaAccesibleTest(unittest.TestCase):
    """La ley de este repositorio dice que la accesibilidad va primero. Aquí se comprueba en el kit.

    Nació de un fallo real y medido el 2026-11-29: `textoTenue` era #667085 y se quedaba en 2,91:1
    sobre `superficieMasAlta`, por debajo de AA (4,5:1) en las seis superficies. El auditor no podía
    verlo porque su clasificador borraba los textos oscuros. Sin esta prueba, volver a bajar el tono
    de un texto no rompe nada hasta que alguien lo mira en un móvil al sol.
    """

    SUPERFICIES = (
        "fondoArriba", "fondoMedio", "fondoAbajo",
        "superficie", "superficieAlta", "superficieMasAlta",
    )
    # WCAG 2.1 AA para texto normal. No es un umbral de este repositorio: es el estándar.
    AA = 4.5

    def setUp(self):
        import sys
        raiz = pathlib.Path(__file__).resolve().parents[1]
        sys.path.insert(0, str(raiz / "procedimientos"))
        import auditar_diseno_generico as auditor

        self.a = auditor
        self.paleta = auditor.Repo(raiz).paleta

    def contraste(self, uno: str, otro: str) -> float:
        return self.a.contraste(self.paleta[uno]["rgb"], self.paleta[otro]["rgb"])

    def test_ningun_texto_baja_de_aa_en_ninguna_superficie(self):
        textos = [n for n in self.paleta if n.startswith("texto")]
        self.assertGreaterEqual(len(textos), 3, f"se esperaban los tres niveles de texto, hay {textos}")
        for t in textos:
            for s in self.SUPERFICIES:
                ratio = self.contraste(t, s)
                self.assertGreaterEqual(
                    ratio, self.AA, f"{t} sobre {s} da {ratio:.2f}:1, por debajo de AA ({self.AA}:1)"
                )

    def test_los_tres_niveles_de_texto_siguen_distinguiendose(self):
        """Que todos pasen AA no puede convertir los tres niveles en el mismo color."""
        claro = self.a.luminosidad(self.paleta["texto"]["rgb"])
        suave = self.a.luminosidad(self.paleta["textoSuave"]["rgb"])
        tenue = self.a.luminosidad(self.paleta["textoTenue"]["rgb"])
        self.assertGreater(claro, suave, "texto tiene que ser el más claro")
        self.assertGreater(suave, tenue, "textoSuave tiene que quedar entre texto y textoTenue")
        self.assertGreater(suave - tenue, 0.005, "dos niveles con el mismo tono no son dos niveles")

    def test_el_vidrio_es_translucido_y_no_un_alias(self):
        """Un vidrio opaco idéntico a una superficie es un alias con nombre bonito."""
        for vidrio in ("vidrio", "vidrioFuerte"):
            alfa = self.paleta[vidrio]["alfa"]
            self.assertLess(alfa, 255, f"{vidrio} es opaco: no es vidrio")
            self.assertGreaterEqual(alfa / 255, 0.5, f"{vidrio} deja pasar demasiado: el texto encima no se leería")

    def test_el_vidrio_no_duplica_ninguna_superficie(self):
        for vidrio in ("vidrio", "vidrioFuerte"):
            for s in self.SUPERFICIES:
                self.assertNotEqual(
                    self.paleta[vidrio]["argb"], self.paleta[s]["argb"],
                    f"{vidrio} tiene el mismo valor que {s}",
                )


class AuditorSinIncumplimientosTest(unittest.TestCase):
    """El repositorio que predica la ley tiene que cumplirla. Si no, predica."""

    def test_el_propio_repositorio_no_tiene_incumplimientos(self):
        import subprocess
        import sys
        raiz = pathlib.Path(__file__).resolve().parents[1]
        res = subprocess.run(
            [sys.executable, str(raiz / "procedimientos/auditar_diseno_generico.py"), str(raiz)],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
