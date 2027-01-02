import os

import dotenv
from grobid_client.grobid_client import GrobidClient
from streamlit_pdf_viewer import pdf_viewer

from grobid.grobid_processor import GrobidProcessor

dotenv.load_dotenv(override=True)

import streamlit as st

if 'doc_id' not in st.session_state:
    st.session_state['doc_id'] = None

if 'hash' not in st.session_state:
    st.session_state['hash'] = None

if 'git_rev' not in st.session_state:
    st.session_state['git_rev'] = "unknown"
    if os.path.exists("revision.txt"):
        with open("revision.txt", 'r') as fr:
            from_file = fr.read()
            st.session_state['git_rev'] = from_file if len(from_file) > 0 else "unknown"

if 'uploaded' not in st.session_state:
    st.session_state['uploaded'] = False

if 'binary' not in st.session_state:
    st.session_state['binary'] = None

if 'annotations' not in st.session_state:
    st.session_state['annotations'] = []

if 'pages' not in st.session_state:
    st.session_state['pages'] = None

if 'page_selection' not in st.session_state:
    st.session_state['page_selection'] = []

if 'size_in_pixel' not in st.session_state:
    st.session_state['size_in_pixel'] = None

st.set_page_config(
    page_title="Structure vision",
    page_icon="",
    initial_sidebar_state="expanded",
    menu_items={
        'Get Help': 'https://github.com/lfoppiano/structure-vision',
        'Report a bug': "https://github.com/lfoppiano/structure-vision/issues",
        'About': "View the structures extracted by Grobid."
    }
)

with st.sidebar:
    if st.session_state['binary']:
        st.header("Annotation")
        annotations_component = st.empty()
    st.header("Text")
    enable_text = st.toggle('Render text in PDF', value=False, disabled=not st.session_state['uploaded'],
                            help="Enable the selection and copy-paste on the PDF")

    st.header("Highlights")
    highlights = {
        'title': st.toggle('Title', value=True, disabled=not st.session_state['uploaded']),
        'persName': st.toggle('Person Names', value=True, disabled=not st.session_state['uploaded']),
        'affiliation': st.toggle('Affiliations', value=True, disabled=not st.session_state['uploaded']),
        'head': st.toggle('Head of sections', value=True, disabled=not st.session_state['uploaded']),
        's': st.toggle('Sentences', value=False, disabled=not st.session_state['uploaded']),
        'p': st.toggle('Paragraphs', value=True, disabled=not st.session_state['uploaded']),
        'note': st.toggle('Notes', value=True, disabled=not st.session_state['uploaded']),
        'formula': st.toggle('Formulas', value=True, disabled=not st.session_state['uploaded']),
        'figure': st.toggle('Figures and tables', value=True, disabled=not st.session_state['uploaded']),
        'ref': st.toggle('References citations in text', value=True, disabled=not st.session_state['uploaded']),
        'biblStruct': st.toggle('Citations', value=True, disabled=not st.session_state['uploaded']),
    }

    st.header("Annotations")
    annotation_thickness = st.slider(label="Annotation boxes border thickness", min_value=1, max_value=6, value=1)
    pages_vertical_spacing = st.slider(label="Pages vertical spacing", min_value=0, max_value=10, value=2)

    st.header("Height and width")
    resolution_boost = st.slider(label="Resolution boost", min_value=1, max_value=10, value=1)
    st.session_state['size_in_pixel'] = st.toggle('Size in pixels', value=True,
                                                  disabled=not st.session_state['uploaded'])
    if st.session_state['size_in_pixel']:
        width = st.slider(label="PDF width", min_value=100, max_value=1000, value=700)
        height = st.slider(label="PDF height", min_value=-1, max_value=10000, value=1000)
    else:
        width = st.slider(label="PDF width", min_value=-1, max_value=100, value=100)
        width = str(width) + "%"

    # Since page scrolling and annotation scrolling can’t be used together, I commented it out.
    # st.header("Page Scroll")
    # scroll_to_page = st.slider(label="Scroll to page", min_value=1, max_value=10, value=1)

    st.header("Annotation Scroll")
    scroll_to_annotation = st.slider(label="Scroll to annotation", min_value=1, max_value=1000, value=1)

    st.header("Page Selection")
    placeholder = st.empty()

    if not st.session_state['pages']:
        st.session_state['page_selection'] = placeholder.multiselect(
            "Select pages to display",
            options=[],
            default=[],
            help="The page number considered is the PDF number and not the document page number.",
            disabled=not st.session_state['pages'],
            key=1
        )

    st.header("Documentation")
    st.markdown("https://github.com/lfoppiano/structure-vision")
    st.markdown(
        """Upload a scientific article as PDF document and see the structures that are extracted by Grobid""")

    if st.session_state['git_rev'] != "unknown":
        st.markdown("**Revision number**: [" + st.session_state[
            'git_rev'] + "](https://github.com/lfoppiano/structure-vision/commit/" + st.session_state['git_rev'] + ")")


def new_file():
    st.session_state['doc_id'] = None
    st.session_state['uploaded'] = True
    st.session_state['annotations'] = []
    st.session_state['binary'] = None
    st.session_state['pages'] = None
    st.session_state['page_selection'] = []


@st.cache_resource
def init_grobid():
    if not os.environ.get("GROBID_URL"):
        st.error("The GROBID_URL environment variable is not set. Please configure it (e.g. in a `.env` file).")
        st.stop()

    grobid_client = GrobidClient(
        grobid_server=os.environ["GROBID_URL"].rstrip("/"),  # the client appends "/api/..."
        coordinates=["p", "s", "persName", "biblStruct", "figure", "formula", "head", "note", "title", "ref",
                     "affiliation"],
        sleep_time=5,
        timeout=240,
        check_server=True
    )
    grobid_processor = GrobidProcessor(grobid_client)

    return grobid_processor


init_grobid()

annotations_to_element = {
    'p': 'Paragraph',
    's': 'Sentence',
    'persName': 'Person Name',
    'biblStruct': 'Citation',
    'graphic': 'Graphic bitmap',
    'figure': 'Figure',
    'formula': 'Formula',
    'head': 'Head of section',
    'note': 'Note',
    'title': 'Title',
    'ref': 'Reference callout',
    'affiliation': 'Affiliation'
}


def my_custom_annotation_handler(annotation):
    output_json = {
        "Index": annotation['index'],
        "Page": annotation['page'],
        "Structure": annotations_to_element.get(annotation['type'], annotation['type']),
    }

    annotations_component.json(output_json)


st.title("Structure vision")
st.subheader("[Grobid](https://github.com/kermitt2/grobid) structure viewer for PDF documents.")

uploaded_file = st.file_uploader("Upload an article",
                                 type=("pdf"),
                                 on_change=new_file,
                                 help="The full-text is extracted using Grobid. ")

if uploaded_file:
    if not st.session_state['binary']:
        with st.spinner('Reading file, calling Grobid...'):
            binary = uploaded_file.getvalue()
            response = init_grobid().process_structure(binary)

        if response is None:
            st.error("Error processing the document, maybe the Grobid instance is overloaded. Please try again.")
            st.stop()

        st.session_state['annotations'], st.session_state['pages'] = response
        st.session_state['binary'] = binary

    if st.session_state['pages']:
        st.session_state['page_selection'] = placeholder.multiselect(
            "Select pages to display",
            options=list(range(1, st.session_state['pages'] + 1)),
            default=[],
            help="The page number considered is the PDF number and not the document page number.",
            disabled=not st.session_state['pages'],
            key=2
        )

    with st.spinner("Rendering PDF document"):
        annotations = [a for a in st.session_state['annotations'] if highlights.get(a['type'], True)]

        viewer_args = {}
        if st.session_state['size_in_pixel'] and height > -1:
            viewer_args['height'] = height

        pdf_viewer(
            input=st.session_state['binary'],
            width=width,
            annotations=annotations,
            pages_vertical_spacing=pages_vertical_spacing,
            annotation_outline_size=annotation_thickness,
            pages_to_render=st.session_state['page_selection'],
            # scroll_to_page=scroll_to_page,
            scroll_to_annotation=scroll_to_annotation,
            render_text=enable_text,
            resolution_boost=resolution_boost,
            on_annotation_click=my_custom_annotation_handler,
            **viewer_args
        )
