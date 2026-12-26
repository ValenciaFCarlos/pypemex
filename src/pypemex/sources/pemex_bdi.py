"""Pemex BDI adapter (ebdi.pemex.com): export one table as CSV.

The Base de Datos Institucional keeps the table you are looking at in a server
session: open the table (``cvecua``), POST the period options, then ask for the
export of "the current table". No account, no login and no access control are
involved; the session cookie is created by the first request. Same rules as the
other adapters: generic User-Agent ``pypemex/<version>``, at most 1 request per
second, a HEAD before every GET, a cache, and a manifest line with the SHA256 of
every download.

The sequence (verified against the live site, see docs/bdi_discovery.md):

1. ``GET bdiController.do?action=cuadro&cvecua=<code>``  opens the table (and the session)
2. ``POST bdiController.do?action=cuadro&subAction=applyOptions``  sets periodicity and years
3. ``GET bdiController.do?action=cuadro&subAction=exportar&format=csv``  the CSV of the table
"""
from __future__ import annotations

import http.cookiejar
import json
import re
import urllib.error
import urllib.parse
import urllib.request
import warnings
from collections.abc import Callable
from datetime import date, datetime, timezone
from pathlib import Path

from pypemex.sources.edgar import RateLimiter
from pypemex.sources.manifest import ManifestEntry, append_manifest, is_intact, sha256_file
from pypemex.sources.pemex_annexes import (
    MANIFEST_NAME,
    AnnexDownloadError,
    _write,
    resolve_cache,
    user_agent,
)

BASE_URL = "https://ebdi.pemex.com/bdi/"
CONTROLLER = BASE_URL + "bdiController.do"
SOURCE_DIR = "pemex_bdi"
TIMEOUT_SECONDS = 120
MAX_BYTES = 5 * 1024 * 1024
MAX_ATTEMPTS = 3   # export attempts per table, each with a new session
ALLOWED_CONTENT_TYPES = ("text/csv",)

# The eight tables the dashboard's operating tooltips read (docs/bdi_discovery.md).
BDI_TABLES = {
    "INDI01": "Producción de hidrocarburos líquidos",
    "INDI04": "Elaboración de productos petrolíferos",
    "INDI05": "Volumen de las ventas internas de productos petrolíferos y gas natural",
    "INDI06": "Valor de las ventas internas de productos petrolíferos y gas natural",
    "INDI07": "Volumen de las exportaciones de petróleo crudo",
    "INDI08": "Valor de las exportaciones de petróleo crudo",
    "INDI09": "Precio promedio de exportación de petróleo crudo",
    "INDI12": "Volumen de las importaciones de productos petrolíferos, gas natural y petroquímicos",
}
# F27: tables the mapped reader also reads (the concept of a row is its printed path and is unique; the unit of each cell
# is the one the raw layer reads, not the table's). Their figures are the same as in the raw layer, cell by cell. The 30
# tables whose row paths repeat (an "Otros" under several headings), that are PARTIAL or that have no annual header stay
# in the raw layer.
BDI_TABLES_F27 = {
    "AEPSPEP13": "Distribución de gas natural",
    "AEPSPEP5": "Produccion de hidrocarburos liquidos por region y activo",
    "AEPSPEP6": "Produccion de hidrocarburos liquidos por region y tipo",
    "AEPSPEP8": "Producción de gas natural por región y activo",
    "AEPSPMX1": "Estadísticas operativas seleccionadas.",
    "DAESOPS": "Estadísticas operativas seleccionadas",
    "DANPZST": "Número de pozos terminados",
    "DAPROC": "Producción de hidrocarburos líquidos",
    "DAPROGN": "Producción de gas natural",
    "DISTGAS18": "Distribución de gas natural (válido a partir de 2018)",
    "EDISGN": "Producción y distribución de gas natural, vigente a partir de 2009",
    "EQPE20": "Equipos de perforación en operación",
    "INDI02": "Producción de gas natural",
    "MESTADOP": "Estadísticas operativas seleccionadas",
    "PERF20": "Número de pozos perforados",
    "PROCRU18": "Producción de hidrocarburos líquidos por region y activo",
    "TERM20": "Número de pozos terminados",
    "AEPSPMX5": "Elaboración de productos petroquímicos por centro de trabajo",
    "AEPSTRI3": "Balance de gas natural seco",
    "AEPSTRI4": "Elaboración de productos en complejos procesadores de gas",
    "AEPSTRI6": "Elaboración de productos en refinerías",
    "AEPSTRI7": "Proceso de crudo y elaboración de productos petrolíferos por refinería",
    "DAELPROPGL": "Elaboración de productos petrolíferos y gas licuado",
    "DAELPROPQS": "Elaboración de productos petroquímicos",
    "DAELPRPPR": "Elaboración de productos petrolíferos en el Sistema Nacional de Refinación",
    "DAELPRPQPQ": "Elaboracion de productos petroquimicos en Complejos Petroquimicos",
    "DAELPRPQPR": "Elaboración de productos petroquímicos en el Sistema Nacional de Refinación",
    "DAPRCCREF": "Proceso de petróleo crudo por refinería",
    "DAVOVIPPGL": "Volumen de las ventas internas de productos petrolíferos y gas licuado",
    "DAVOVIPPQ": "Volumen de las ventas internas de productos petroquímicos",
    "DAVOVIPR": "Volumen de ventas internas de productos petrolíferos elaborados en el Sistema Nacional de Refinación",
    "GASOTERDI": "Gasolinas terminadas disponibles",
    "GBALGLP_G": "Balance de gas licuado",
    "GBALGSE_G": "Balance de gas seco",
    "GPROD_G": "Elaboración de productos en complejos procesadores de gas",
    "GPROGAC_G": "Proceso de gas y condensados",
    "GVOLVIN_G": "Volumen de ventas internas",
    "INDI13": "Elaboración de productos petroquímicos",
    "INDI14": "Volumen de las ventas internas de productos petroquímicos",
    "QEPTROQ": "Elaboración de productos petroquímicos",
    "DAVAVIPGPB": "Valor de ventas internas de productos elaborados en los Complejos Procesadores de Gas",
    "DAVAVIPPGL": "Valor de las ventas internas de productos petrolíferos y gas licuado",
    "DAVAVIPPQ": "Valor de las ventas internas de productos petroquímicos",
    "DAVAVIPR": "Valor de las ventas internas de productos petrolíferos elaborados en el Sistema Nacional de Refinación",
    "GVALVIN_G": "Valor de ventas internas",
    "INDI15": "Valor de las ventas internas de productos petroquímicos",
    "ANE33BZ": "Volumen del comercio exterior de hidrocarburos y sus derivados",
    "ANE37Z": "Precio promedio del petróleo crudo exportado",
    "ANE39BX": "Volumen del comercio exterior de productos petrolíferos y otros",
    "DABADIPGPB": "Balanza de divisas de productos elaborados en los Complejos Procesadores de Gas",
    "DABALDIPPQ": "Balanza de divisas de productos elaborados en Complejos Petroquimicos",
    "DABALDIVPR": "Balanza de divisas de productos petrolíferos",
    "DAPREXPCDG": "Precio de las exportaciones de petróleo crudo por destino geográfico",
    "DAVACEPP": "Valor del comercio exterior de productos petroquímicos",
    "DAVACEPPGN": "Valor del comercio exterior de productos petrolíferos y gas licuado",
    "DAVAEXPCDG": "Valor de las exportaciones de petróleo crudo por destino geográfico",
    "DAVOCEHCD": "Volumen del comercio exterior de hidrocarburos y sus derivados",
    "DAVOCEPP": "Volumen del comercio exterior de productos petroquímicos",
    "DAVOCEPPGN": "Volumen del comercio exterior de productos petrolíferos y gas licuado",
    "DAVOEXPCDG": "Volumen de las exportaciones de petróleo crudo por destino geográfico",
    "INDI11": "Volumen de las exportaciones de productos petrolíferos, gas natural y petroquímicos",
    "IVOLUX": "Volumen del comercio exterior de hidrocarburos y sus derivados",
    "IVOLXPA": "Volumen de las exportaciones de petróleo crudo por país de destino",
    "IVOLXPP": "Volumen del comercio exterior de productos petrolíferos y gas natural",
}
# F27: tables the strict reader refuses (a row path repeats under no heading it prints, or the export has a dimension in the
# columns) whose rows the raw layer tells apart by heading, label and column header. Read from the raw layer, READ status only.
BDI_RAW_PATH_TABLES = {
    "AEPAPEP4": "Perforación de pozos",
    "AEPSPEP10": "Producción de gas natural por tipo en campos seleccionados",
    "AEPSPEP7": "Producción de petróleo crudo en campos seleccionados",
    "AEPSPEP9": "Producción de gas natural en campos seleccionados",
    "ASIGSELC": "Producción de hidrocarburos líquidos en asignaciones seleccionadas",
    "ASIGSELG": "Producción de gas en asignaciones seleccionadas",
    "EGASCAM": "Producción de gas natural en campos seleccionados",
    "EGASRAI": "Producción de gas natural por región y activo",
    "AEPSPMX4": "Elaboración de productos petroquímicos",
    "AEPSTRI5A": "Capacidad de proceso por refinería",
    "IPET22": "Estructura de precios de gasolinas y diesel",
    "IPET31": "Estructura de precios de turbosina y combustóleo",
    "QVOLVIN": "Volumen de las ventas internas",
    "REPETRE": "Elaboración de productos petrolíferos por refinería",
    "RPROREF": "Proceso de petróleo crudo por refinería",
    "RSVREG": "Reservas y producción de hidrocarburos totales",
    "HCSRSV": "Reservas de Hidrocarburos, vigente a partir de 2003",
    "RSVANL": "Reservas de hidrocarburos",
    "AEPSTRI11": "Valor de ventas internas",
    "QVALORI": "Valor de las ventas internas",
    "RVALORI": "Valor de las ventas internas",
    "ANE33AZ": "Valor del comercio exterior de hidrocarburos y sus derivados",
    "ANE35AZ": "Valor de las exportaciones de petróleo crudo por destino geográfico",
    "ANE35BZ": "Volumen de las exportaciones de petróleo crudo por destino geográfico",
    "ANE38Z": "Precio promedio del petróleo crudo exportado por destino geográfico",
    "ANE39AX": "Valor del comercio exterior de productos petrolíferos y otros",
    "ANE41Y": "Valor del comercio exterior de petroquímicos",
    "ANE42Y": "Volumen del comercio exterior de petroquímicos",
    "DAVACEHCD": "Valor del comercio exterior de hidrocarburos y sus derivados",
    "INDI10": "Valor del comercio exterior de hidrocarburos y sus derivados",
    "IPREXCO": "Precio de las exportaciones de petróleo crudo por destino geográfico",
    "IVALORX": "Valor del comercio exterior de hidrocarburos y sus derivados",
    "IVALXCO": "Valor de las exportaciones de petróleo crudo por destino geográfico",
    "IVALXPQ": "Valor del comercio exterior de productos petroquímicos",
    "IVALXPT": "Valor del comercio exterior de productos petrolíferos y gas natural",
    "IVOLXPQ": "Volumen del comercio exterior de productos petroquímicos",
}
# F28: the two reserve tables print each category (Total, Probadas, Probables, Posibles) as a row with figures and the same four
# regions under each one, all at indent 0, so (heading, label, column) repeats 4 times per region. The row that opens a block is
# the one whose printed label starts with one of these words; the concept of the rows under it carries that head
# (``normalize_raw_path(block_heads=...)``). The raw layer and the ``cell_id`` of every cell are unchanged.
BDI_BLOCK_HEADS = {
    "HCSRSV": re.compile(r"^(?:Total|Probadas|Probables|Posibles)"),
    "RSVANL": re.compile(r"^(?:Total|Probadas|Probables|Posibles)"),
}
ALL_MAPPED_BDI_TABLES = {**BDI_TABLES, **BDI_TABLES_F27, **BDI_RAW_PATH_TABLES}
_CODE = re.compile(r"^[A-Z0-9_]{3,12}$")

_LIMITER = RateLimiter()


class BdiDownloadError(AnnexDownloadError):
    """The BDI did not return the table as expected."""


class BdiIncompleteWarning(UserWarning):
    """The BDI answered with something other than the table (retried), or a table could not be downloaded at all."""


class BdiAccessBlocked(BdiDownloadError):
    """The BDI asks for a login or refuses access (HTTP 401/403): BLOCKED, not retried and not insisted on."""


class BdiExportMismatch(BdiDownloadError):
    """The BDI answered with something else than the table asked for (the request is retried once)."""


def _call(opener, url: str, method: str, limiter, what: str, data: dict | None = None):
    limiter.wait()
    body = urllib.parse.urlencode(data).encode("ascii") if data is not None else None
    request = urllib.request.Request(url, data=body, method=method, headers={"User-Agent": user_agent()})
    try:
        return opener(request, timeout=TIMEOUT_SECONDS)
    except urllib.error.HTTPError as error:
        if 300 <= error.code < 400:
            # Seen once on the live site (F15): HTTP 302 on a page that answered a minute later; retried like a mismatch.
            raise BdiExportMismatch(f"the BDI answered with a redirect (HTTP {error.code}) for {what} {url}") from error
        if error.code in (401, 403):
            raise BdiAccessBlocked(f"BLOCKED: the BDI answered HTTP {error.code} (access control) for {what} {url}") from error
        raise BdiDownloadError(f"the BDI returned HTTP {error.code} for {what} {url}") from error
    except urllib.error.URLError as error:
        raise BdiDownloadError(f"could not reach the BDI for {what} {url}: {error.reason}") from error


def session_opener() -> Callable:
    """An opener that keeps the BDI session cookie (a server-side session, not a login)."""
    return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())).open


def options_form(first_year: int, last_year: int) -> dict[str, str]:
    """The fields the BDI page itself sends for 'ANUAL, Jan/first_year - Dec/last_year, OBSERVADO'."""
    span = f"01/{first_year}-12/{last_year}"
    return {
        "datosde": "REALES", "periodicidad": "12", "diaini": "", "mesini": "01", "anoini": str(first_year),
        "diafin": "", "mesfin": "12", "anofin": str(last_year),
        "lineaParametros": f"ANUAL,{span},REALES", "lineaParametrosLabel": f"ANUAL,{span},OBSERVADO",
        "lineaUnidades": "", "nParam": "0", "comparaFlag": "null", "variaFlag": "null",
        "columnaComparaFlag": "null", "variaRespectoFlag": "null", "combinaFlag": "null",
        "tipoVariaFlag": "null", "despTotFlag": "null", "despAcumFlag": "null", "avanzadas": "null",
        "tipoVariacionRadio": "RELATIVA",
    }


def table_url(cvecua: str, first_year: int, last_year: int) -> str:
    """The address recorded in the manifest: the table plus the period asked for."""
    return f"{CONTROLLER}?action=cuadro&cvecua={cvecua}&periodicidad=12&from={first_year}&to={last_year}"


def table_path(cache_dir: str | Path, cvecua: str, first_year: int, last_year: int) -> Path:
    return Path(cache_dir) / SOURCE_DIR / f"{cvecua}_annual_{first_year}_{last_year}.csv"


def _export_once(cvecua, first_year, last_year, opener, limiter) -> bytes:
    """One pass of the three requests; raises BdiDownloadError if the export is not the annual table asked for."""
    open_url = f"{CONTROLLER}?action=cuadro&cvecua={cvecua}"
    with _call(opener, open_url, "HEAD", limiter, "HEAD of"):
        pass
    with _call(opener, open_url, "GET", limiter, "GET of") as response:
        page = response.read().decode("iso-8859-1", errors="replace")
    if "cuadroTable" not in page and re.search(r"type=[\"']?password", page, re.I):
        raise BdiAccessBlocked(f"BLOCKED: {open_url} asks for a login")
    if "cuadroTable" not in page:
        raise BdiExportMismatch(f"{open_url} did not return a table (is {cvecua!r} a table code?)")
    with _call(opener, f"{CONTROLLER}?action=cuadro&subAction=applyOptions", "POST", limiter,
               "POST of", data=options_form(first_year, last_year)) as response:
        response.read()
    export_url = f"{CONTROLLER}?action=cuadro&subAction=exportar&format=csv"
    with _call(opener, export_url, "HEAD", limiter, "HEAD of") as head:
        kind = (head.headers.get("Content-Type", "") or "").split(";")[0].strip().lower()
        declared = head.headers.get("Content-Length")
    if kind == "text/html":   # F33: the site answers a web page instead of the CSV now and then; a new session usually gets the CSV
        raise BdiExportMismatch(f"the BDI answered a web page (Content-Type {kind!r}) instead of the CSV for the export of {cvecua}")
    if kind not in ALLOWED_CONTENT_TYPES:
        raise BdiDownloadError(f"unexpected Content-Type {kind!r} for the export of {cvecua}")
    if declared is not None and not 0 < int(declared) <= MAX_BYTES:
        raise BdiDownloadError(f"unexpected size {declared} bytes for the export of {cvecua}")
    with _call(opener, export_url, "GET", limiter, "GET of") as response:
        body = response.read()
    if declared is not None and len(body) != int(declared):
        raise BdiExportMismatch(f"the export of {cvecua}: received {len(body)} bytes, HEAD said {declared}")
    if not body.lstrip().startswith(b'"'):
        raise BdiDownloadError(f"the export of {cvecua} does not look like the BDI CSV")
    if not re.search(rb'"OBSERVADO(-ANUAL)?( (I/)?\d{4})?"', body):  # annual columns, or one period; not the monthly view
        raise BdiExportMismatch(f"the export of {cvecua} is not the annual table that was asked for")
    return body


def fetch_bdi_table(
    cvecua: str,
    first_year: int = 1960,
    last_year: int | None = None,
    cache_dir: str | Path | None = None,
    refresh: bool = False,
    opener: Callable | None = None,
    limiter: RateLimiter | None = None,
) -> Path:
    """Return the path of the cached annual CSV of a BDI table, downloading it only if needed.

    Three requests per table (open, options, export); each GET is preceded by a HEAD,
    the export is checked against its declared type and size, and a line is added
    to ``<cache_dir>/manifest.jsonl`` (url, date, SHA256, version). The cached file is
    a snapshot: the BDI keeps updating its current year, so use ``refresh=True`` for new data.
    """
    if not _CODE.match(cvecua or ""):
        raise ValueError(f"{cvecua!r} is not a BDI table code such as 'INDI07'")
    last_year = date.today().year if last_year is None else last_year
    if not 1960 <= first_year <= last_year <= 2028:
        raise ValueError(f"years must satisfy 1960 <= first_year <= last_year <= 2028, got {first_year}, {last_year}")
    cache = resolve_cache(cache_dir)
    target = table_path(cache, cvecua, first_year, last_year)
    if not refresh and is_intact(cache / MANIFEST_NAME, table_url(cvecua, first_year, last_year), target):
        return target
    limiter = limiter or _LIMITER
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            body = _export_once(cvecua, first_year, last_year, opener or session_opener(), limiter)
            break
        except BdiExportMismatch as error:
            # Seen on the live site: a redirect, a web page or a body that does not match its HEAD instead of the CSV
            # (F33: this is what made a fresh download read fewer tables). Validate, then repeat with a new session.
            if attempt == MAX_ATTEMPTS:
                raise BdiExportMismatch(f"{error} (after {MAX_ATTEMPTS} attempts, each with a new session)") from error
            warnings.warn(f"BDI {cvecua} {first_year}-{last_year}: {error}; trying again with a new session "
                          f"(attempt {attempt + 1} of {MAX_ATTEMPTS})", BdiIncompleteWarning, stacklevel=2)
    _write(target, body)
    today = datetime.now(timezone.utc).date().isoformat()
    append_manifest(
        cache / MANIFEST_NAME,
        ManifestEntry(url=table_url(cvecua, first_year, last_year), download_date=today,
                      sha256=sha256_file(target), version=f"bdi-{cvecua}-{today}"),
    )
    return target


# ---- the tree of tables (catalog) --------------------------------------------------------------------

TREE_ROOTS = {"EXTWEB": "Información estadística por proceso", "DATABR": "Datos Abiertos"}
TREE_FILE = "tree_es.json"
# The third branch of the menu holds documents, not tables (F20: listed, never downloaded).
DOC_ROOTS = {"DOCINST": "Documentos e Información Institucional"}
DOC_TREE_FILE = "tree_docinst_es.json"
MAX_TREE_NODES = 2000


def tree_url(node: str) -> str:
    return f"{BASE_URL}herramientas.do?action=getChildren&lang=es&operation=get_children&node={urllib.parse.quote(node)}"


def _children(opener, node: str, limiter) -> list[dict]:
    url = tree_url(node)
    with _call(opener, url, "HEAD", limiter, "HEAD of"):
        pass
    with _call(opener, url, "GET", limiter, "GET of") as response:
        raw = response.read()
        found = re.search(r"charset=([\w-]+)", response.headers.get("Content-Type", "") or "", re.I)
        charset = found.group(1) if found else "utf-8"
    try:
        children = json.loads(raw.decode(charset))
    except (ValueError, LookupError) as error:
        raise BdiDownloadError(f"the tree of the BDI did not return JSON for node {node!r}") from error
    if not isinstance(children, list) or not all(isinstance(c, dict) and "attr" in c and "data" in c for c in children):
        raise BdiDownloadError(f"the tree of the BDI has an unexpected shape for node {node!r}")
    return children


def fetch_bdi_tree(
    cache_dir: str | Path | None = None,
    refresh: bool = False,
    opener: Callable | None = None,
    limiter: RateLimiter | None = None,
    roots: dict[str, str] | None = None,
    filename: str = TREE_FILE,
) -> Path:
    """Return the path of the cached JSON of the BDI tree of tables, walking the folders only if needed.

    The tree is read folder by folder from the public menu of the site (two requests per folder: a HEAD,
    then the GET), starting at the roots ``EXTWEB`` (statistics by process) and ``DATABR`` (open data).
    No table is downloaded. The file is ``{node id: [children as the site sends them]}``; a manifest line
    (url, date, SHA256, version) records it.
    """
    cache = resolve_cache(cache_dir)
    roots = TREE_ROOTS if roots is None else roots
    target = Path(cache) / SOURCE_DIR / filename
    tree_key = (tree_url("EXTWEB").rsplit("&node=", 1)[0] + "&node=<tree>"
                + ("" if roots is TREE_ROOTS else "&roots=" + ",".join(roots)))
    if not refresh and is_intact(cache / MANIFEST_NAME, tree_key, target):
        return target
    limiter = limiter or _LIMITER
    opener = opener or session_opener()
    with _call(opener, f"{CONTROLLER}?action=temas", "HEAD", limiter, "HEAD of"):
        pass
    with _call(opener, f"{CONTROLLER}?action=temas", "GET", limiter, "GET of") as response:
        response.read()  # opens the session
    tree: dict[str, list[dict]] = {}
    pending = list(roots)
    while pending:
        node = pending.pop(0)
        if node in tree:
            continue
        if len(tree) >= MAX_TREE_NODES:
            raise BdiDownloadError(f"the BDI tree has more than {MAX_TREE_NODES} folders; stopped")
        tree[node] = _children(opener, node, limiter)
        pending += [c["attr"]["id"] for c in tree[node] if c["attr"].get("rel") == "folder"]
    _write(target, json.dumps(tree, ensure_ascii=False, indent=1).encode("utf-8"))
    today = datetime.now(timezone.utc).date().isoformat()
    append_manifest(
        cache / MANIFEST_NAME,
        ManifestEntry(url=tree_key, download_date=today, sha256=sha256_file(target),
                      version=f"bdi-{'tree' if roots is TREE_ROOTS else 'doctree'}-{today}"),
    )
    return target
