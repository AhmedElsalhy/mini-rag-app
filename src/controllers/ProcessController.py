from dataclasses import dataclass
import os

from models import ProcessingEnum
from .ProjectController import ProjectController
from .BaseController import BaseController
from langchain_community.document_loaders import TextLoader , PyMuPDFLoader
# from langchain_text_splitters import RecursiveCharacterTextSplitter


@dataclass
class Document:
    page_content: str
    metadata: str


class ProcessController(BaseController):
    def __init__(self , project_id: str):
        super().__init__()

        self.project_id = project_id

        # Where this project's files are saved (src/assets/files/<project_id>).
        self.project_path = ProjectController().get_project_path(project_id = project_id)


    def get_file_extension(self , file_id:str):
        return os.path.splitext(file_id)[-1]


    def get_file_loader(self , file_id:str):
        file_ext = self.get_file_extension(file_id= file_id)

        # Full path of the file.
        file_path = os.path.join(self.project_path,file_id)

        if not os.path.exists(file_path):
            return None

        if file_ext == ProcessingEnum.TXT.value:
            return TextLoader(file_path = file_path , encoding="utf-8")

        if file_ext == ProcessingEnum.PDF.value:
            return PyMuPDFLoader(file_path=file_path)

        return None

    def get_file_content( self, file_id : str):
        loader = self.get_file_loader(file_id= file_id)
        if loader:
            # load() reads the file and returns a LIST of Document objects.
            return loader.load()

        return None


    def process_file_content(self , file_content:list , file_id:str , chunk_size:int=100 , overlap_size:int=20):
        # text_splitter = RecursiveCharacterTextSplitter(
        #      chunk_size = chunk_size,               # maximum characters in one chunk
        #      chunk_overlap = overlap_size,          # characters repeated between two chunks
        #      length_function =len,                  # how to measure length: len = count characters
        # )

        # From the list of pages, take only the texts...
        file_content_texts = [
            rec.page_content
            for rec in file_content
        ]

        # ...and only the metadata (page number, file path, and so on).
        file_content_metadata=[
            rec.metadata
            for rec in file_content
        ]

        # chunks = text_splitter.create_documents(
        #     texts=file_content_texts,
        #     metadatas=file_content_metadata,
        # )
        chunks = self.process_simpler_splitter(
            texts=file_content_texts,
            metadatas=file_content_metadata,
            chunk_size=chunk_size,
        )
        return chunks

    def process_simpler_splitter(self, texts:list[str], metadatas: list[dict], chunk_size: int, splitter_tag: str = "\n"):
        full_text =" ".join(texts)

        # split by \n
        lines = [ doc.strip() for doc in full_text.split(splitter_tag) if len(doc.strip()) > 1 ]

        chunks =[]
        current_chunk=""

        for line in lines:
            current_chunk += line + splitter_tag
            if len(current_chunk) >= chunk_size:
                chunks.append(Document(
                    page_content=current_chunk.strip(),
                    metadata={}
                ))
                current_chunk =""

        if len(current_chunk) >=0:
            chunks.append(Document(
                page_content=current_chunk.strip(),
                metadata={}
            ))

        return chunks
