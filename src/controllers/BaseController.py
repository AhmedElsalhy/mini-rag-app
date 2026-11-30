import os
import random
import string
from helper.config import get_settings


class BaseController:
    def __init__(self):
        self.app_settings = get_settings()

        # So base_dir = the "src" folder.
        self.base_dir = os.path.dirname(os.path.dirname(__file__))

        # files_dir = src/assets/files      (uploaded files live here)
        self.files_dir = os.path.join(self.base_dir,"assets/files")

        # database_dir = src/assets/database  (Qdrant saves its data here)
        self.database_dir = os.path.join(self.base_dir,"assets/database")



    def generate_random_string(self , length: int =12):
        return ''.join(random.choices(string.ascii_lowercase + string.digits, k=length))


    def get_database_path(self, db_name:str):
        database_path = os.path.join(
            self.database_dir,db_name
        )
        if not os.path.exists(database_path):
            os.makedirs(database_path)

        return database_path
