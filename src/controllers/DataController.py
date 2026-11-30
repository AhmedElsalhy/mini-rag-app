import os
import re

from fastapi import UploadFile

from .ProjectController import ProjectController
from models.enums.ResponseEnums import ResponseSignal

from .BaseController import BaseController


class DataController(BaseController):
    def __init__(self):
        super().__init__()

        self.size_scale = 1048576 # convert MB to bytes


    def validate_uploaded_file(self, file:UploadFile):

        # FILE_ALLOWED_TYPES in .env = ["text/plain", "application/pdf"].
        # If the type is not in that list, stop and return (False, error signal).
        if file.content_type not in self.app_settings.FILE_ALLOWED_TYPES:
            return False , ResponseSignal.FILE_TYPE_NOT_SUPPORTED.value

        # file.size is in bytes. 10 MB x 1,048,576 = the maximum bytes allowed.
        if file.size > (self.app_settings.FILE_MAX_SIZE) * self.size_scale:
            return False , ResponseSignal.FILE_SIZE_EXCEEDED.value

        return True , ResponseSignal.FILE_VALIDATED_SUCCESS.value


    def get_clean_file_name(self , orig_file_name: str):
        #remove any special char, except underscore and .
        cleaned_file_name = re.sub(r'[^\w.]','',orig_file_name.strip())

        #replace spaces with underscore
        cleaned_file_name = cleaned_file_name.replace(" " , "_")

        return cleaned_file_name

    def generate_unique_filename(self , orig_file_name: str , project_id: str):
        # A random 12-character prefix, like "oot5qr40e0tq".
        random_filename = self.generate_random_string()

        # Folder of this project (created if missing).
        project_path = ProjectController().get_project_path(project_id=project_id)

        cleaned_file_name = self.get_clean_file_name(orig_file_name=orig_file_name )

        # Full path: <project folder>/<random>_<clean name>
        new_file_path = os.path.join(project_path , random_filename + "_" + cleaned_file_name)

        # If this path already exists (very rare), make a new random prefix and try again.
        while os.path.exists(new_file_path):
            random_filename = self.generate_random_string()
            new_file_path = os.path.join(project_path , random_filename + "_" + cleaned_file_name)


        return new_file_path , random_filename + "_" + cleaned_file_name
