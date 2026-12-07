"""Alle Artikel der Bestandsplattform in Produktpässe wandeln und prüfen."""
from __future__ import annotations

import time
from dataclasses import asdict, dataclass

from . import aas, pruefen, rdf
from .quelle import Artikel, Hersteller


@dataclass
class Pass:
    artikel: Artikel
    hersteller: Hersteller
    umgebung: dict
    turtle: str
    befunde: list[pruefen.Befund]
    millisekunden: float

    @property
    def id(self) -> str:
        return self.artikel.id

    @property
    def freigegeben(self) -> bool:
        return all(b.bestanden for b in self.befunde)

    def kurz(self) -> dict:
        return {"id": self.id, "artikelnummer": self.artikel.artikelnummer, "gtin": self.artikel.gtin,
                "bezeichnung": self.artikel.bezeichnung, "brandverhalten": self.artikel.brandverhalten,
                "freigegeben": self.freigegeben, "millisekunden": round(self.millisekunden, 1),
                "pruefungen": [asdict(b) for b in self.befunde]}


def wandeln(a: Artikel, h: Hersteller, ontologien: str) -> Pass:
    t0 = time.perf_counter()
    umgebung, luecken = aas.umgebung(a, h)
    g = rdf.graph(a, h)
    befunde = [pruefen.gtin(a), pruefen.pflichtangaben(luecken), pruefen.aas_metamodell(umgebung),
               pruefen.shacl(g, ontologien)]
    return Pass(a, h, umgebung, g.serialize(format="turtle"), befunde, (time.perf_counter() - t0) * 1000)


def alle(hersteller: dict[int, Hersteller], artikel: list[Artikel], ontologien: str) -> list[Pass]:
    return [wandeln(a, hersteller[a.hersteller_id], ontologien) for a in artikel]
