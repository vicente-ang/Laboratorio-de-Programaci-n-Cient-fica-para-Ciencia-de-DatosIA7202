"""Herramienta que consulta las políticas internas (la escribe el equipo)."""

from typing import Annotated

from pydantic import Field

from src.reposicion.config import get_settings
from src.reposicion.contratos import (
    ErrorHerramienta,
    RespuestaPoliticas,
    ResultadoConsulta,
)
from src.reposicion.herramientas import herramienta_tipada
from src.reposicion.rag import consultar_politicas, contar_fragmentos
from src.reposicion.servicios import obtener_coleccion

Consulta = Annotated[
    str,
    Field(min_length=3, max_length=200, description="Texto de la consulta."),
]


@herramienta_tipada  # Ya viene decorada: no la quiten.
def buscar_politicas(
    consultas: Annotated[list[Consulta], Field(min_length=1, max_length=5)],
) -> RespuestaPoliticas | ErrorHerramienta:
    """Busca reglas internas de Mar y Huerta, por ejemplo para decidir una reposición.

    Envía de una a cinco consultas breves en una llamada, una por regla o tema.
    Por ejemplo: ["cobertura mínima de la merluza", "cantidad a reponer de merluza"].
    Para cada consulta devuelve fragmentos con su archivo y sección. Devuelve
    una lista vacía para cada consulta sin coincidencias relevantes y avisa
    si la base aún no tiene documentos.
    """
    coleccion = obtener_coleccion()
    if contar_fragmentos(coleccion) == 0:
        return ErrorHerramienta(
            tipo="sin_resultados",
            mensaje="La base de políticas está vacía: hay que ingerir los documentos.",
        )

    distancia_maxima = get_settings().distancia_maxima
    resultados = [
        ResultadoConsulta(
            consulta=consulta,
            fragmentos=consultar_politicas(
                coleccion, consulta, distancia_maxima=distancia_maxima
            ),
        )
        for consulta in consultas
    ]
    sin_politica = [r.consulta for r in resultados if not r.fragmentos]
    mensaje = "Todas las consultas encontraron políticas."
    if sin_politica:
        mensaje = (
            f"Sin política relevante para: {'; '.join(sin_politica)}. "
            "No inventen una regla."
        )
    return RespuestaPoliticas(resultados=resultados, mensaje=mensaje)
