"""Eksport wyniku porownania do formatow JSON i XML."""
import json
from xml.dom import minidom
from xml.etree import ElementTree as ET

from ..schemas import CompareResult


def to_json(result: CompareResult) -> str:
    return json.dumps(result.model_dump(), indent=2, ensure_ascii=False)


def _set(parent: ET.Element, tag: str, value) -> None:
    el = ET.SubElement(parent, tag)
    el.text = "" if value is None else str(value)


def to_xml(result: CompareResult) -> str:
    root = ET.Element("comparison")
    root.set("asset", result.asset)
    root.set("symbol", result.symbol)
    root.set("interval", result.interval)

    meta = ET.SubElement(root, "meta")
    _set(meta, "start_date", result.start_date)
    _set(meta, "end_date", result.end_date)
    _set(meta, "event_label", result.event_label)

    stats = ET.SubElement(root, "stats")
    for key, value in result.stats.model_dump().items():
        _set(stats, key, value)

    series = ET.SubElement(root, "series")
    for point in result.series:
        p = ET.SubElement(series, "point")
        for key, value in point.model_dump().items():
            _set(p, key, value)

    rough = ET.tostring(root, encoding="utf-8")
    return minidom.parseString(rough).toprettyxml(indent="  ", encoding="utf-8").decode("utf-8")
