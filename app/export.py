import json
from xml.etree import ElementTree as ET

from .schemas import CompareResult


def to_json(result: CompareResult):
    return json.dumps(result.model_dump(), indent=2, ensure_ascii=False)


def to_xml(result: CompareResult):
    root = ET.Element("comparison")
    root.set("asset", result.asset)
    root.set("symbol", result.symbol)
    root.set("interval", result.interval)

    meta = ET.SubElement(root, "meta")
    ET.SubElement(meta, "start_date").text = result.start_date
    ET.SubElement(meta, "end_date").text = result.end_date
    if result.event_id:
        ET.SubElement(meta, "event_id").text = result.event_id
    if result.event_label:
        ET.SubElement(meta, "event_label").text = result.event_label

    stats_el = ET.SubElement(root, "stats")
    for key, val in result.stats.model_dump().items():
        ET.SubElement(stats_el, key).text = str(val) if val is not None else ""

    series_el = ET.SubElement(root, "series")
    for point in result.series:
        p = ET.SubElement(series_el, "point")
        for key, val in point.model_dump().items():
            ET.SubElement(p, key).text = str(val) if val is not None else ""

    return ET.tostring(root, encoding="unicode")
