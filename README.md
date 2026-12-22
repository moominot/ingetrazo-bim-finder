# Cercador BIM (BIM Finder) per a IngeTrazo

**Web de les extensions:** <https://moominot.github.io/extensions-ingetrazo/>

Extensió **no oficial** que cerca al catàleg de BIMobject i col·loca els objectes al dibuix com a components.

> **Descàrrec de responsabilitat.** Aquest mòdul no és oficial ni té cap relació amb BIMobject. No inclou cap model: cada usuari els baixa directament de BIMobject, sota les seves condicions d'ús. Els models i les marques són dels seus propietaris. Ets responsable de complir aquestes condicions, també si comparteixes un dibuix que en contingui. El mòdul s'ofereix sense cap garantia i pot deixar de funcionar.

El primer cop surt aquest avís, i el mòdul no funciona fins que s'accepta.

**Estat:** provada només amb un BIMobject simulat. Amb una clau real encara no s'ha provat; sense clau, **Web** i **Fitxer…** no en depenen.

## Com va

**Amb clau** (cerca dins el tauler):

1. Registra't a [developer.bimobject.com](https://developer.bimobject.com) i espera que t'aprovin. BIMobject ho decideix cas per cas.
2. Crea una aplicació de tipus `AuthorizationCodeWithProofKey` amb l'adreça de retorn `http://localhost:47821/callback`, i demana'ls els permisos `search_api` i `search_api_downloadbinary`.
3. Enganxa el **Client ID** a la targeta **Compte** i prem **Connecta**. La contrasenya s'escriu només a la web de BIMobject.
4. Cerca, tria l'objecte i el fitxer, i **Insereix**.

**Sense clau:** **Web** obre la cerca a bimobject.com; baixa-hi el fitxer amb el teu compte gratuït i insereix-lo amb **Fitxer…**.

**Amb la Biblioteca de Render Studio** (0.10.0 o posterior), el cercador surt a la seva pestanya **Models**, a «On cercar ▸ En línia: BIMobject», en lloc de tenir pestanya pròpia. Sense la Biblioteca, o amb una d'anterior, tot va a la pestanya de l'extensió.

Cada objecte va a la capa de la seva categoria, dins la carpeta **Objectes BIM**, amb la seva classe IFC.

## Formats

SketchUp, GLB, COLLADA, OBJ, STL, DXF i DWG, sols o dins d'un .zip. IngeTrazo no obre fitxers de Revit ni IFC (l'IFC només l'exporta), i els objectes que només tenen aquests no surten a la cerca. Un DWG amb sòlids d'AutoCAD pot arribar buit.

## Drets

Els objectes són dels seus fabricants i les condicions de BIMobject no permeten redistribuir-los. El repositori no en conté cap; cada fitxer es baixa quan es demana i s'esborra així que es col·loca. Cada usuari fa servir la seva clau, que no s'ha de compartir.

## Proves

```bash
# fora del programa, sense xarxa
INGETRAZO_SRC=<codi d'IngeTrazo> python -m pytest tests -q
# dins d'un IngeTrazo aïllat, amb un BIMobject simulat i una CÒPIA del model de mostra
INGETRAZO_SRC=<codi> FINDER_SAMPLE=<còpia.igz> FINDER_SKP=<un .skp> FINDER_TESTS=<carpeta tests> FINDER_PLATFORM=windows \
  python tests/isolated/launch.py tests/isolated/run_place.py <carpeta temporal>
```

Per a l'avís inicial: `NOTICE_ACCEPTED=0` i `tests/isolated/run_notice.py`.

Llicència: GPL-3.0-or-later.
