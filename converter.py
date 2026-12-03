import json
import os
import shutil
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape, quoteattr


class Converter:
    """In this class is whole logic of the TransMAiTE"""

    def __init__(self):
        # Here are namespaces of tags in XML file
        self.NAMESPACES = {
            "sdl": "http://sdl.com/FileTypes/SdlXliff/1.0",
            "xliff": "urn:oasis:names:tc:xliff:document:1.2"
        }
        self.XLIFF = "{urn:oasis:names:tc:xliff:document:1.2}"
        self.SDL = "{http://sdl.com/FileTypes/SdlXliff/1.0}"
        self.XML_NS = "{http://www.w3.org/XML/1998/namespace}"
        # Ignored translation statuses
        self.IGNORED_STATUSES = ["Translated", "ApprovedTranslation", "ApprovedSignOff", "RejectedTranslation",
                                 "RejectedSignOff"]
        # COUNTERS (only changed_by_user will be visible for user in GUI)
        self.changed_by_user = 0
        self.unchanged_segments = 0
        self.empty_segments = 0

    def _log(self, log):
        """
        Function for logs for dev
        """
        formatted_log = "\n#---LOG---#\n" + log
        print(formatted_log)

    def read_json(self, json_file):
        """
        Reads a JSON file and converts its contents into Python objects.

            Args: json_file (str) -> Path to the JSON file.

            Returns: Any -> Python object created from the JSON data.
        """
        with open(json_file, encoding="utf-8") as j_file:
            return json.load(j_file)

    def write_json(self, json_file, data):
        """
        Writes passed Python data to JSON file.

            Args:
                json_file (str) -> Path to the JSON file.
                data (Any) -> Python object to serialize into JSON.

            Returns:
                None
        """
        with open(json_file, "w", encoding="utf-8") as j_file:
            json.dump(data, j_file, ensure_ascii=False, indent=2)

    def find_markers(self, parent):
        """
        Finds XLIFF segment markers (<mrk>) inside XML element.

            Args: parent (Element) -> XML element to search in

            Returns: dict -> Dictionary mapping segment IDs (mid) to their XML elements.
        """
        if parent is None:
            return {}

        # Dict comprehension: filters markers and takes only those which are segments and which marker id is not None
        return {str(m.get("mid")): m for m in parent.findall(".//xliff:mrk", self.NAMESPACES) if
                m.get("mtype") == "seg" and m.get("mid") is not None}

    def clean(self, name):
        """
        Converts XML names with namespaces into simplified, readable names.
            e.g. {http://www.w3.org/XML/1998/namespace}lang -(1st if statement in method)-> xml:lang

            Args: name (str) -> XML tag or attribute name.

            Returns: str -> Cleaned name with SDL and XML prefixes kept.
        """
        if name.startswith(self.XML_NS):
            # Splits passed namespace after 1st appearance of "}" and takes the first object from the back of list
            return "xml:" + name.split("}", 1)[-1]
        if name.startswith(self.SDL):
            return "sdl:" + name.split("}", 1)[-1]
        if name.startswith("{"):
            return name.split("}", 1)[-1]

        return name

    def text_from_element(self, element):
        """
        Converts an XML element and its contents into an XML-like string.
            Args: element (Element) -> XML element to convert.

            Returns: str -> Text content with nested tags and attributes. If element is None returns an empty string.
        """
        if element is None:
            return ""

        txt_pieces = []

        if element.text:
            txt_pieces.append(escape(element.text))

        for child in element:
            attributes = "".join(
                " " + self.clean(name) + "=" + quoteattr(value)
                for name, value in child.attrib.items())

            inner_text = self.text_from_element(child)
            name = self.clean(child.tag)

            if inner_text:
                txt_pieces.append("<" + name + attributes + ">" + inner_text + "</" + name + ">")
            else:
                txt_pieces.append("<" + name + attributes + "/>")

            if child.tail:
                txt_pieces.append(escape(child.tail))

        return "".join(txt_pieces)

    def add_namespace(self, element):
        """
        Adds the XLIFF namespace to XML elements that do not have one.

        Args: element (Element) -> Parent XML whose children will be processed.

        Returns: None
        """
        for child in element:
            if not child.tag.startswith("{"):
                child.tag = self.XLIFF + child.tag

            self.add_namespace(child)

    def export(self, sdlxliff_files, output_folder):
        """
        Exports unique source segments from one or multiple SDLXLIFF files.

        Args:
            sdlxliff_files (str | PathLike | list) -> Path to one SDLXLIFF file
            or a list of file paths.
            output_folder (str | PathLike) -> Directory where output files
            will be saved.

        Returns: int -> Number of unique exported segments.
        """
        if isinstance(sdlxliff_files, (str, os.PathLike)):
            sdlxliff_files = [sdlxliff_files]

        segments = []
        repetitions = {}

        for sdlxliff_file in sdlxliff_files:
            for _, trans_unit in ET.iterparse(sdlxliff_file, events=("end",)):
                if not trans_unit.tag.endswith("}trans-unit"):
                    continue

                source_element = trans_unit.find("xliff:seg-source", self.NAMESPACES)
                seg_defs = trans_unit.find("sdl:seg-defs", self.NAMESPACES)

                if source_element is None or seg_defs is None:
                    trans_unit.clear()
                    continue

                # Dict comprehension: saves ID of the segment as dict key and list of conf and locked values as a key value if ID is not none
                statuses = {str(s.get("id")): [s.get("conf"), s.get("locked")] for s in
                            seg_defs.findall("sdl:seg", self.NAMESPACES) if s.get("id") is not None}
                # Dict comprehension: saves mid (mid is an id that is the same in source and target) as key to the target text
                old_translations = {mid: self.text_from_element(m) for mid, m in
                                    self.find_markers(trans_unit.find("xliff:target", self.NAMESPACES)).items()}

                for seg_id, marker in self.find_markers(source_element).items():
                    if seg_id not in statuses:
                        continue

                    status, locked = statuses[seg_id]
                    if locked == "true" or status in self.IGNORED_STATUSES:
                        continue

                    source_text = self.text_from_element(marker)
                    if source_text not in repetitions:
                        repetitions[source_text] = []
                        segments.append({"file": sdlxliff_file,
                                         "trans-unit_id": str(trans_unit.get("id")),
                                         "seg_id": seg_id,
                                         "status": status or "Not Translated",
                                         "source": source_text,
                                         "target": old_translations.get(seg_id, "")
                                         })

                    repetitions[source_text].append((sdlxliff_file, trans_unit.get("id"), seg_id))
                trans_unit.clear()

        repetitions = {text: ids for text, ids in repetitions.items() if len(ids) > 1}
        self._log(f"Repetitions: {len(repetitions)}")

        # Saving to JSON file
        os.makedirs(output_folder, exist_ok=True)
        self.write_json(os.path.join(output_folder, "export.json"), {"segments": segments, "repetitions": repetitions})
        self._log(f"Done! Exported {len(segments)} segments.")

        with open(os.path.join(output_folder, "source.txt"), "w", encoding="utf-8") as source_file:
            with open(os.path.join(output_folder, "target.txt"), "w", encoding="utf-8") as target_file:
                for segment in segments:
                    source_file.write(segment["source"].replace("\n", "\\n") + "\n")

        self._log("TXT done.")
        return len(segments)

    def import_to_sdlxliff(self, sdlxliff_file, json_file, output_file):
        """
        Inserts translated segments from a JSON file back into an SDLXLIFF file.

        Args:
            sdlxliff_file (str | PathLike) -> Path to the original SDLXLIFF file.
            json_file (str | PathLike) -> Path to the JSON file containing translations.
            output_file (str | PathLike) -> Path where the updated SDLXLIFF file will be saved.

        Returns: int -> Number of inserted segments.
        """
        backup_folder = os.path.dirname(json_file)
        backup_file = os.path.join(backup_folder, os.path.basename(sdlxliff_file) + ".bak")

        # Checking if backup file already exists
        if not os.path.exists(backup_file):
            shutil.copy(sdlxliff_file, backup_file)

        data = self.read_json(json_file)
        repetitions = data.get("repetitions", {})
        translations = {}
        propagated_ids = set()

        for s in data["segments"]:
            target_text = s.get("target", "").strip()

            if not target_text:
                continue

            if s.get("file", sdlxliff_file) == sdlxliff_file:
                translations[(str(s["trans-unit_id"]), str(s["seg_id"]))] = target_text

            source_text = s.get("source", "")

            if source_text in repetitions:
                for rep in repetitions[source_text][1:]:

                    if len(rep) == 3:
                        rep_file, tu_id, seg_id = rep

                        if rep_file != sdlxliff_file:
                            continue

                    else:
                        tu_id, seg_id = rep

                    key = (str(tu_id), str(seg_id))
                    translations[key] = target_text
                    propagated_ids.add(key)

        tree = ET.parse(sdlxliff_file)
        root = tree.getroot()

        inserted, skipped, changed_by_user = 0, 0, 0

        for trans_unit in root.findall(".//xliff:trans-unit", self.NAMESPACES):
            trans_unit_id = str(trans_unit.get("id"))
            target_element = trans_unit.find("xliff:target", self.NAMESPACES)
            seg_defs = trans_unit.find("sdl:seg-defs", self.NAMESPACES)

            if target_element is None or seg_defs is None:
                skipped += 1
                continue

            markers = self.find_markers(target_element)

            for seg_def in seg_defs.findall("sdl:seg", self.NAMESPACES):
                seg_id = seg_def.get("id")

                if seg_id is None:
                    continue

                if (trans_unit_id, seg_id) not in translations:
                    continue

                if seg_id not in markers:
                    markers[seg_id] = ET.SubElement(target_element, self.XLIFF + "mrk")
                    markers[seg_id].set("mtype", "seg")
                    markers[seg_id].set("mid", seg_id)

                marker = markers[seg_id]
                new_text = translations[(trans_unit_id, seg_id)]

                if self.text_from_element(marker) != new_text:
                    changed_by_user += 1

                old_attribs, old_tail = dict(marker.attrib), marker.tail
                marker.clear()

                for name, value in old_attribs.items():
                    marker.set(name, value)

                marker.set("mtype", "seg")
                marker.set("mid", seg_id)
                marker.tail = old_tail

                try:
                    fragment = ET.fromstring(
                        '<wrap xmlns="urn:oasis:names:tc:xliff:document:1.2" xmlns:sdl="http://sdl.com/FileTypes/SdlXliff/1.0">' + new_text + "</wrap>")
                    self.add_namespace(fragment)
                    marker.text = fragment.text

                    for child in fragment:
                        marker.append(child)

                except ET.ParseError:
                    marker.text = new_text

                seg_def.set("conf", "Draft")

                if (trans_unit_id, seg_id) in propagated_ids:
                    seg_def.set("origin", "auto-propagated")

                inserted += 1

        ET.register_namespace("sdl", "http://sdl.com/FileTypes/SdlXliff/1.0")
        ET.register_namespace("", "urn:oasis:names:tc:xliff:document:1.2")
        tree.write(output_file, encoding="utf-8", xml_declaration=True)

        self._log(f"{inserted=}")
        self._log(f"{skipped=}")
        self._log(f"{changed_by_user=}")

        return inserted

    def import_txt_to_json(self, txt_file, json_file):
        """
        Reads translated lines from a TXT file and updates target segments in a JSON file.

        Args:
            txt_file (str | PathLike) -> Path to the translated TXT file.
            json_file (str | PathLike) -> Path to the JSON file to update.

        Returns: int -> Number of segments changed by the user, or -1 on line count mismatch.
        """
        data = self.read_json(json_file)

        with open(txt_file, encoding="utf-8") as file:
            lines = [line.rstrip("\n").replace("\\n", "\n") for line in file]

            if not lines:
                lines = [""] * len(data["segments"])

        while len(lines) > len(data["segments"]) and lines[-1] == "":
            lines.pop()

        if len(lines) != len(data["segments"]):
            self._log("ERROR: the number of lines in the TXT does not match the number of segments!\n"
                      f"TXT lines: {len(lines)}\n"
                      f"JSON segments: {len(data['segments'])}")
            return -1

        changed_by_user, unchanged_segments, empty_segments = 0, 0, 0

        for segment, text in zip(data["segments"], lines):
            old_text = segment.get("target") or ""

            if not text.strip():
                empty_segments += 1
                segment["target"] = ""

            elif old_text != text:
                segment["target"] = text
                changed_by_user += 1

            else:
                unchanged_segments += 1

        self.changed_by_user = changed_by_user
        self.unchanged_segments = unchanged_segments
        self.empty_segments = empty_segments

        self.write_json(json_file, data)
        self._log(
            f"TXT -> JSON: segments changed by user: {changed_by_user}, unchanged segments {unchanged_segments}, empty segments {empty_segments} / total {len(data['segments'])}")

        return changed_by_user

    def import_many(self, txt_file, json_file):
        """
        Imports translations from a TXT file into JSON and updates all referenced SDLXLIFF files.

        Args:
            txt_file (str | PathLike) -> Path to the translated TXT file.
            json_file (str | PathLike) -> Path to the JSON file.

        Returns: int -> Total number of inserted segments across all updated files.
        """
        changed = self.import_txt_to_json(txt_file, json_file)

        if changed == -1:
            return 0

        data = self.read_json(json_file)
        files = {s["file"] for s in data["segments"] if s.get("file")}

        for rep_list in data.get("repetitions", {}).values():
            for rep in rep_list:
                if len(rep) == 3:
                    files.add(rep[0])

        total = 0

        for f in files:
            total += self.import_to_sdlxliff(f, json_file, f)

        return total

    def import_txt_to_sdlxliff(self, txt_file, json_file, sdlxliff_file):
        """
        Imports translations from a TXT file into JSON and updates a single SDLXLIFF file.

        Args:
            txt_file (str | PathLike) -> Path to the translated TXT file.
            json_file (str | PathLike) -> Path to the JSON file.
            sdlxliff_file (str | PathLike) -> Path to the SDLXLIFF file to update.

        Returns: int -> Number of inserted segments.
        """
        self.import_txt_to_json(txt_file, json_file)
        return self.import_to_sdlxliff(sdlxliff_file, json_file, sdlxliff_file)
