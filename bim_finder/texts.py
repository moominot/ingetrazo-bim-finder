# SPDX-License-Identifier: GPL-3.0-or-later
"""The extension's words: English in the code, Catalan and Spanish here."""
from __future__ import annotations

LANGUAGE = lambda: "en"  # noqa: E731 - setup() points it at IngeTrazo's

#: English -> (Catalan, Spanish)
_TABLE = {
    "BIM Finder": ("Cercador BIM", "Buscador BIM"),
    "BIM Finder…": ("Cercador BIM…", "Buscador BIM…"),
    "Search BIMobject's catalogue and place its objects in the drawing.": (
        "Cerca al catàleg de BIMobject i col·loca els seus objectes al dibuix.",
        "Busca en el catálogo de BIMobject y coloca sus objetos en el dibujo."),
    "What this is, and whose the objects are": ("Què és això i de qui són els objectes",
                                                "Qué es esto y de quién son los objetos"),
    "Object, brand…": ("Objecte, marca…", "Objeto, marca…"),
    "What to look for at BIMobject, for instance «roca washbasin»": (
        "Què cal cercar a BIMobject, per exemple «roca washbasin»",
        "Qué buscar en BIMobject, por ejemplo «roca washbasin»"),
    "Search": ("Cerca", "Buscar"),
    "Account": ("Compte", "Cuenta"),
    "The Client ID of your application at developer.bimobject.com": (
        "El Client ID de la teva aplicació a developer.bimobject.com",
        "El Client ID de tu aplicación en developer.bimobject.com"),
    "Sign in to BIMobject in your browser": ("Entra a BIMobject amb el navegador", "Entra en BIMobject con el navegador"),
    "Sign in": ("Connecta", "Conectar"),
    "Sign out": ("Desconnecta", "Desconectar"),
    "Cancel": ("Cancel·la", "Cancelar"),
    "The key…": ("La clau…", "La clave…"),
    "How to get a Client ID": ("Com s'obté un Client ID", "Cómo se obtiene un Client ID"),
    "Filter": ("Filtra", "Filtrar"),
    "Only the objects of this category": ("Només els objectes d'aquesta categoria", "Solo los objetos de esta categoría"),
    "Only the objects of this brand": ("Només els objectes d'aquesta marca", "Solo los objetos de esta marca"),
    "All categories": ("Totes les categories", "Todas las categorías"),
    "All brands": ("Totes les marques", "Todas las marcas"),
    "The file to insert: those of this object that IngeTrazo can read, the best first": (
        "El fitxer que s'inserirà: els d'aquest objecte que IngeTrazo sap llegir, el millor primer",
        "El archivo que se insertará: los de este objeto que IngeTrazo sabe leer, el mejor primero"),
    "More": ("Més", "Más"),
    "Look for more objects": ("Cerca més objectes", "Busca más objetos"),
    "Web": ("Web", "Web"),
    "Open the object at bimobject.com, or the search if none is chosen": (
        "Obre l'objecte a bimobject.com, o la cerca si no n'hi ha cap de triat",
        "Abre el objeto en bimobject.com, o la búsqueda si no hay ninguno elegido"),
    "File…": ("Fitxer…", "Archivo…"),
    "Insert a file already downloaded from bimobject.com (no key needed)": (
        "Insereix un fitxer ja baixat de bimobject.com (no cal cap clau)",
        "Inserta un archivo ya descargado de bimobject.com (sin clave)"),
    "Insert": ("Insereix", "Insertar"),
    "Download the file and place it with a click (or double-click the object)": (
        "Descarrega el fitxer i col·loca'l amb un clic (o fes doble clic a l'objecte)",
        "Descarga el archivo y colócalo con un clic (o haz doble clic en el objeto)"),
    "Unofficial extension. The objects belong to their makers.": (
        "Extensió no oficial. Els objectes són dels seus fabricants.",
        "Extensión no oficial. Los objetos son de sus fabricantes."),
    "Signed out of this extension. Your browser may still be signed in to BIMobject.": (
        "Extensió desconnectada. El navegador pot continuar connectat a BIMobject.",
        "Extensión desconectada. El navegador puede seguir conectado a BIMobject."),
    "Signed in. You can search now.": ("Connectat. Ja pots cercar.", "Conectado. Ya puedes buscar."),
    "Done: you can close this page and go back to IngeTrazo.": (
        "Fet: pots tancar aquesta pàgina i tornar a IngeTrazo.", "Hecho: puedes cerrar esta página y volver a IngeTrazo."),
    "Sign in to BIMobject in the browser window that has opened…": (
        "Entra a BIMobject a la finestra del navegador que s'ha obert…",
        "Entra en BIMobject en la ventana del navegador que se ha abierto…"),
    "Searching here needs a BIMobject key (see «The key…»). Without one: Web, download the file there, and File…": (
        "Per cercar aquí cal una clau de BIMobject (mira «La clau…»). Sense clau: Web, baixa-hi el fitxer, i Fitxer…",
        "Para buscar aquí hace falta una clave de BIMobject (mira «La clave…»). Sin clave: Web, descarga allí el archivo, y "
        "Archivo…"),
    "Searching…": ("Cercant…", "Buscando…"),
    "{n} of {m} objects that can be inserted.": ("{n} de {m} objectes que es poden inserir.",
                                                 "{n} de {m} objetos que se pueden insertar."),
    "Nothing found in a format IngeTrazo can read.": ("No s'ha trobat res en un format que IngeTrazo sàpiga llegir.",
                                                      "No se ha encontrado nada en un formato que IngeTrazo sepa leer."),
    "IngeTrazo cannot read the files of this object ({formats}).": (
        "IngeTrazo no sap llegir els fitxers d'aquest objecte ({formats}).",
        "IngeTrazo no sabe leer los archivos de este objeto ({formats})."),
    "Downloading «{name}»…": ("Descarregant «{name}»…", "Descargando «{name}»…"),
    "Opening «{name}»…": ("Obrint «{name}»…", "Abriendo «{name}»…"),
    "Insert a downloaded file": ("Insereix un fitxer baixat", "Inserta un archivo descargado"),
    "3D objects": ("Objectes 3D", "Objetos 3D"),
    "Click where «{name}» goes; Esc to cancel.": ("Clica on va «{name}»; Esc per cancel·lar.",
                                                  "Haz clic donde va «{name}»; Esc para cancelar."),
    "It is {size} m across.": ("Fa {size} m de llarg.", "Mide {size} m de largo."),
    "Layer: {layer}.": ("Capa: {layer}.", "Capa: {layer}."),
    "The file only has lines: try another one.": ("El fitxer només té línies: prova'n un altre.",
                                                  "El archivo solo tiene líneas: prueba otro."),
    "BIMobject's service has changed or refused the request ({why}).": (
        "El servei de BIMobject ha canviat o ha rebutjat la petició ({why}).",
        "El servicio de BIMobject ha cambiado o ha rechazado la petición ({why})."),
    "The file could not be opened: {why}": ("No s'ha pogut obrir el fitxer: {why}", "No se ha podido abrir el archivo: {why}"),
    "See it at bimobject.com": ("Mira'l a bimobject.com", "Verlo en bimobject.com"),
    "BIM objects": ("Objectes BIM", "Objetos BIM"),
    "Brand": ("Marca", "Marca"),
    "Category": ("Categoria", "Categoría"),
    "File": ("Fitxer", "Archivo"),
    "Click the title to fold or unfold this group": ("Clica el títol per plegar o desplegar aquest grup",
                                                     "Haz clic en el título para plegar o desplegar este grupo"),
    "BIMobject does not answer. Is there a connection?": ("BIMobject no respon. Hi ha connexió?",
                                                          "BIMobject no responde. ¿Hay conexión?"),
    "The session has ended: sign in again.": ("La sessió ha caducat: torna a connectar-te.",
                                              "La sesión ha caducado: vuelve a conectarte."),
    "Your key has no access to this object's brand. BIMobject decides it.": (
        "La teva clau no té accés a la marca d'aquest objecte. Ho decideix BIMobject.",
        "Tu clave no tiene acceso a la marca de este objeto. Lo decide BIMobject."),
    "BIMobject no longer has this object or file.": ("BIMobject ja no té aquest objecte o fitxer.",
                                                     "BIMobject ya no tiene este objeto o archivo."),
    "BIMobject asks to wait a little before asking for more.": ("BIMobject demana esperar una mica abans de continuar.",
                                                                "BIMobject pide esperar un poco antes de continuar."),
    "Sign-in cancelled.": ("Connexió cancel·lada.", "Conexión cancelada."),
    "Nobody signed in within five minutes.": ("Ningú no s'ha connectat en cinc minuts.",
                                              "Nadie se ha conectado en cinco minutos."),
    "BIMobject refused the sign-in ({why}). Check the Client ID, its type and its permissions in «The key…».": (
        "BIMobject ha rebutjat la connexió ({why}). Revisa el Client ID, el tipus i els permisos a «La clau…».",
        "BIMobject ha rechazado la conexión ({why}). Revisa el Client ID, el tipo y los permisos en «La clave…»."),
    "Another program is using port {port}, needed to sign in.": (
        "Un altre programa fa servir el port {port}, que cal per connectar-se.",
        "Otro programa usa el puerto {port}, necesario para conectarse."),
    "There is nothing IngeTrazo can read in this file.": ("En aquest fitxer no hi ha res que IngeTrazo sàpiga llegir.",
                                                          "En este archivo no hay nada que IngeTrazo sepa leer."),
    "The file has no geometry IngeTrazo can read. Try another one.": (
        "El fitxer no té geometria que IngeTrazo sàpiga llegir. Prova'n un altre.",
        "El archivo no tiene geometría que IngeTrazo sepa leer. Prueba otro."),
    "The file is too big or is not safe to unpack.": ("El fitxer és massa gros o no és segur descomprimir-lo.",
                                                      "El archivo es demasiado grande o no es seguro descomprimirlo."),
    "The DWG could not be converted ({why}).": ("No s'ha pogut convertir el DWG ({why}).",
                                                "No se ha podido convertir el DWG ({why})."),
    "BIMobject gives each person their own key, free to ask for, and approves them one by one.<ol>"
    "<li>Register at <a href=\"{site}\">developer.bimobject.com</a> and wait for their approval.</li>"
    "<li>Create an application of type <b>AuthorizationCodeWithProofKey</b> with this redirect address:<br>"
    "<code>{redirect}</code></li>"
    "<li>Ask them for the permissions <b>search_api</b> and <b>search_api_downloadbinary</b>.</li>"
    "<li>Paste its <b>Client ID</b> here. No secret is needed: do not give it to anybody.</li></ol>"
    "Meanwhile, <b>Web</b> opens the search at bimobject.com; what you download there goes in with <b>File…</b>": (
        "BIMobject dona a cadascú la seva clau i les aprova d'una en una.<ol>"
        "<li>Registra't a <a href=\"{site}\">developer.bimobject.com</a> i espera que t'aprovin.</li>"
        "<li>Crea una aplicació de tipus <b>AuthorizationCodeWithProofKey</b> amb aquesta adreça de retorn:<br>"
        "<code>{redirect}</code></li>"
        "<li>Demana'ls els permisos <b>search_api</b> i <b>search_api_downloadbinary</b>.</li>"
        "<li>Enganxa aquí el <b>Client ID</b>. No cal cap secret: no el donis a ningú.</li></ol>"
        "Mentrestant, <b>Web</b> obre la cerca a bimobject.com, i el que hi baixis s'insereix amb <b>Fitxer…</b>",
        "BIMobject da a cada uno su clave y las aprueba una a una.<ol>"
        "<li>Regístrate en <a href=\"{site}\">developer.bimobject.com</a> y espera a que te aprueben.</li>"
        "<li>Crea una aplicación de tipo <b>AuthorizationCodeWithProofKey</b> con esta dirección de retorno:<br>"
        "<code>{redirect}</code></li>"
        "<li>Pídeles los permisos <b>search_api</b> y <b>search_api_downloadbinary</b>.</li>"
        "<li>Pega aquí el <b>Client ID</b>. No hace falta ningún secreto: no se lo des a nadie.</li></ol>"
        "Mientras tanto, <b>Web</b> abre la búsqueda en bimobject.com, y lo que descargues se inserta con <b>Archivo…</b>"),
    "<b>BIM Finder</b> searches BIMobject's catalogue and places its objects in the drawing as components. It reads "
    "SketchUp, GLB, COLLADA, OBJ, STL, DXF and DWG files; IngeTrazo cannot open Revit or IFC ones, so objects that only "
    "have those are left out. Each object goes on the layer of its category, in the folder <b>BIM objects</b>, with its "
    "IFC class.<br><br>"
    "It is <b>not an official BIMobject extension</b>. The objects belong to their makers and may not be handed on: the "
    "download is deleted as soon as it is placed, and only the copy in your drawing stays. Check BIMobject's terms before "
    "sharing a drawing that has one.": (
        "El <b>Cercador BIM</b> cerca al catàleg de BIMobject i col·loca els objectes al dibuix com a components. Llegeix "
        "fitxers SketchUp, GLB, COLLADA, OBJ, STL, DXF i DWG; IngeTrazo no sap obrir els de Revit ni els IFC, i els objectes "
        "que només tenen aquests no surten. Cada objecte va a la capa de la seva categoria, dins la carpeta <b>Objectes "
        "BIM</b>, amb la seva classe IFC.<br><br>"
        "<b>No és una extensió oficial de BIMobject</b>. Els objectes són dels seus fabricants i no es poden redistribuir: la "
        "descàrrega s'esborra així que es col·loca i només queda la còpia del dibuix. Consulta les condicions de BIMobject "
        "abans de compartir un dibuix que en tingui.",
        "El <b>Buscador BIM</b> busca en el catálogo de BIMobject y coloca los objetos en el dibujo como componentes. Lee "
        "archivos SketchUp, GLB, COLLADA, OBJ, STL, DXF y DWG; IngeTrazo no sabe abrir los de Revit ni los IFC, y los objetos "
        "que solo tienen esos no salen. Cada objeto va a la capa de su categoría, en la carpeta <b>Objetos BIM</b>, con su "
        "clase IFC.<br><br>"
        "<b>No es una extensión oficial de BIMobject</b>. Los objetos son de sus fabricantes y no se pueden redistribuir: la "
        "descarga se borra en cuanto se coloca y solo queda la copia del dibujo. Consulta las condiciones de BIMobject antes "
        "de compartir un dibujo que tenga alguno."),
    "Before you start": ("Abans de començar", "Antes de empezar"),
    "I understand and want to go on": ("Ho entenc i vull continuar", "Lo entiendo y quiero continuar"),
    "Accept": ("Accepta", "Aceptar"),
    "Terms of use of {owner}": ("Condicions d'ús de {owner}", "Condiciones de uso de {owner}"),
    "This module is not official and has no relation with {owner}. It includes no model: each user downloads them "
    "directly from {owner}, under its terms of use. The models and the trade marks belong to their owners.<br><br>"
    "You are responsible for complying with those terms, also if you share a drawing that has one of the models."
    "<br><br>The module is offered without any warranty and may stop working.": (
        "Aquest mòdul no és oficial ni té cap relació amb {owner}. No inclou cap model: cada usuari els baixa directament "
        "de {owner}, sota les seves condicions d'ús. Els models i les marques són dels seus propietaris.<br><br>"
        "Ets responsable de complir aquestes condicions, també si comparteixes un dibuix que en contingui.<br><br>"
        "El mòdul s'ofereix sense cap garantia i pot deixar de funcionar.",
        "Este módulo no es oficial ni tiene ninguna relación con {owner}. No incluye ningún modelo: cada usuario los "
        "descarga directamente de {owner}, bajo sus condiciones de uso. Los modelos y las marcas son de sus "
        "propietarios.<br><br>Eres responsable de cumplir esas condiciones, también si compartes un dibujo que "
        "contenga alguno.<br><br>El módulo se ofrece sin ninguna garantía y puede dejar de funcionar."),
}


def tr(text: str) -> str:
    entry = _TABLE.get(text)
    lang = str(LANGUAGE() or "en").lower()
    if entry is None or lang[:2] not in ("ca", "es"):
        return text
    return entry[0] if lang.startswith("ca") else entry[1]
