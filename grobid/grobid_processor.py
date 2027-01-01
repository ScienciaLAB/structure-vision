from bs4 import BeautifulSoup

COLORS = {
    "persName": "rgba(0, 0, 255, 1)",  # Blue
    "s": "rgba(0, 128, 0, 1)",  # Green
    "p": "rgba(0, 100, 0, 1)",  # Dark Green
    "ref": "rgba(255, 255, 0, 1)",  # ??
    "biblStruct": "rgba(139, 0, 0, 1)",  # Dark Red
    "head": "rgba(139, 139, 0, 1)",  # Dark Yellow
    "formula": "rgba(255, 165, 0, 1)",  # Orange
    "figure": "rgba(165, 42, 42, 1)",  # Brown
    "title": "rgba(255, 0, 0, 1)",  # Red
    "affiliation": "rgba(255, 69, 0, 1)",  # Red-Orange
    "note": "rgba(128, 0, 128, 1)"  # Purple
}

DEFAULT_COLOR = "rgba(128, 128, 128, 1)"  # Grey


def get_color(name, transparent):
    color = COLORS.get(name, DEFAULT_COLOR)
    if transparent:
        color = color.replace(", 1)", ", 0.4)")

    return color


class GrobidProcessor:
    def __init__(self, grobid_client):
        self.grobid_client = grobid_client

    def process_structure(self, pdf) -> (dict, int):
        pdf_file, status, text = self.grobid_client.process_pdf("processFulltextDocument",
                                                                pdf,
                                                                consolidate_header=True,
                                                                consolidate_citations=False,
                                                                segment_sentences=True,
                                                                tei_coordinates=True,
                                                                include_raw_citations=False,
                                                                include_raw_affiliations=False,
                                                                generate_ids=True)

        if status != 200:
            return

        soup = BeautifulSoup(text, 'xml')
        coordinates = self.get_coordinates(soup)
        pages = self.get_pages(soup)

        return coordinates, len(pages)

    @staticmethod
    def box_to_dict(box, color=None, type=None):

        item = {"page": box[0], "x": box[1], "y": box[2], "width": box[3], "height": box[4]}
        if color is not None:
            item['color'] = color

        if type:
            item['type'] = type

        return item

    def get_coordinates(self, soup):
        all_blocks_with_coordinates = soup.find_all(coords=True)

        # if use_sentences:
        #     all_blocks_with_coordinates = filter(lambda b: b.name != "p", all_blocks_with_coordinates)

        coordinates = []
        count = 0
        for block_id, block in enumerate(all_blocks_with_coordinates):
            for box in filter(lambda c: len(c) > 0 and c[0] != "", block['coords'].split(";")):
                coordinates.append(
                    self.box_to_dict(
                        box.split(","),
                        get_color(block.name, count % 2 == 0),
                        type=block.name
                    ),
                )
            count += 1
        return coordinates

    def get_pages(self, soup):
        pages_infos = soup.find_all("surface")

        pages = [{'width': float(page['lrx']) - float(page['ulx']), 'height': float(page['lry']) - float(page['uly'])}
                 for page in pages_infos]

        return pages
