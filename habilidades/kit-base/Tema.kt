package io.github.labandita.glreborn.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

/** Kit de superficies neutras y un acento; no impone degradados ni una paleta violeta. */
object Cristal {
    /*
      ── RELECTURA DEL TEMA, 1.8.1 ────────────────────────────────────────────────
      Lo que había era el ejemplo de manual de «diseño que parece HTML»: fondo con
      degradado violeta, acento violeta, acento cian, acento rosa, y vidrio con borde
      blanco en cada caja. Todo pesaba igual y nada comunicaba.

      Lo que hay ahora, y por qué:

      · UN solo acento funcional: el verde de «esto funciona». El cian deja de ser adorno y
        pasa a ser el color de la marca, usado SÓLO en la cabecera y en lo seleccionado.
        El rosa desaparece del sistema.
      · Fondo casi negro neutro, no violeta. Una herramienta de sistema se lee sobre negro;
        el violeta era un disfraz.
      · Tres superficies con tono creciente en vez de un borde blanco en todo: la altura se
        expresa con TONO, que es la guía de Material 3. El borde se reserva para lo que
        necesita un límite de verdad.
      · El vidrio sobrevive SÓLO en lo que flota (la barra de abajo). Ya no hay vidrio en
        cada tarjeta: eso era lo que aplastaba la jerarquía.
      · Verde, ámbar y rojo se quedan porque comunican (se puede / cuidado / no se puede).
    */

    // Fondo: neutro y profundo. Sin violeta.
    val fondoArriba = Color(0xFF0B0D10)
    val fondoMedio = Color(0xFF0E1116)
    val fondoAbajo = Color(0xFF080A0D)

    // Superficie de contenido: tres pasos de tono. La altura se ve, no se adivina.
    val superficie = Color(0xFF14181E)
    val superficieAlta = Color(0xFF1B2028)
    val superficieMasAlta = Color(0xFF232A34)

    // El único acento de marca (cabecera y selección).
    val marca = Color(0xFF4C9AFF)

    // Estados. Comunican, no decoran.
    val verde = Color(0xFF3DDC84)
    val ambar = Color(0xFFFFB020)
    val rojo = Color(0xFFFF5A6E)


    val texto = Color(0xFFEDF1F7)
    val textoSuave = Color(0xFF98A2B3)
    // Era #667085: 2,91:1 sobre superficieMasAlta, por debajo de AA (4,5:1) en las SEIS
    // superficies. No era una elección de gusto, era un texto ilegible en el nivel más alto de
    // elevación. El más oscuro que pasa AA en las seis es #8B93A3 (4,68:1 en la peor); se usa ese
    // y no uno más claro para no perder el tercer nivel de la escala.
    val textoTenue = Color(0xFF8B93A3)

    // Bordes: discretos. Antes eran blancos al 20-40 % en todas partes.
    val bordeLuz = Color(0x14FFFFFF)
    val bordeLuzAlto = Color(0x24FFFFFF)

    // Vidrio: sólo para lo que flota, y translúcido de verdad: deja ver lo que hay debajo.
    // Eran #14181E y #232A34 con alfa FF, es decir los MISMOS valores que `superficie` y
    // `superficieMasAlta`: un vidrio opaco no es vidrio, es un alias con un nombre que promete
    // algo que no hace (y el auditor lo decía, con razón, además de marcarlo como duplicado).
    // Un 78 % de alfa deja pasar el contenido sin volver ilegible lo que hay encima.
    val vidrio = Color(0xC714181E)
    val vidrioFuerte = Color(0xC7232A34)

}

private val esquema = darkColorScheme(
    primary = Cristal.marca,
    onPrimary = Cristal.fondoAbajo,
    secondary = Cristal.marca,
    background = Cristal.fondoArriba,
    onBackground = Cristal.texto,
    surface = Cristal.fondoMedio,
    onSurface = Cristal.texto,
    error = Cristal.rojo,
)

private val tipografia = Typography(
    headlineMedium = TextStyle(fontSize = 27.sp, fontWeight = FontWeight.Bold, letterSpacing = (-0.6).sp),
    titleMedium = TextStyle(fontSize = 16.sp, fontWeight = FontWeight.SemiBold),
    bodyMedium = TextStyle(fontSize = 14.sp, lineHeight = 21.sp),
    labelSmall = TextStyle(fontSize = 10.sp, fontWeight = FontWeight.Bold, letterSpacing = 1.4.sp),
)

@Composable
fun TemaReborn(contenido: @Composable () -> Unit) {
    MaterialTheme(colorScheme = esquema, typography = tipografia, content = contenido)
}

/** Una superficie de cristal: fondo translúcido + borde de luz + esquinas grandes. */
fun Modifier.vidrio(radio: Int = 22): Modifier = this
    .clip(RoundedCornerShape(radio.dp))
    .background(Cristal.vidrio)
    .border(1.dp, Cristal.bordeLuz, RoundedCornerShape(radio.dp))

/** Cristal elevado, para lo que flota (barra inferior, hojas). */
fun Modifier.vidrioAlto(radio: Int = 26): Modifier = this
    .clip(RoundedCornerShape(radio.dp))
    .background(Cristal.vidrioFuerte)
    .border(1.dp, Cristal.bordeLuzAlto, RoundedCornerShape(radio.dp))
