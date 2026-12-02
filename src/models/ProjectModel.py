from sqlalchemy import func, select
from .db_schemes import Project
from .BaseDataModel import BaseDataModel


class ProjectModel(BaseDataModel):
    def __init__(self, db_client:object):
        super().__init__(db_client = db_client)
        self.db_client = db_client

    @classmethod
    async def create_instance(cls, db_client:object):
        instance = cls(db_client)
        return instance


    async def  create_project(self, project:Project):
        async with self.db_client() as session:
            async with session.begin():
                session.add(project)
            # await session.commit()            #This commit is not needed. The begin() block already committed
            await session.refresh(project)

        return project

    async def get_project_or_create_one(self , project_id:int):
        async with self.db_client() as session:
            async with session.begin():
                query = await session.execute(
                    select(Project).where(Project.project_id == project_id)
                    )
                project = query.scalar_one_or_none()

                if project is None:
                    project_rec = Project(project_id = project_id)
                    project = await self.create_project(project=project_rec)
                    return project

                return project


    async def get_all_projects(self , page:int =1 , page_size:int = 10):

        async with self.db_client() as session:
            async with session.begin():

                total_documents = await session.execute(
                    select(func.count(Project.project_id))
                )
                total_documents = total_documents.scalar_one()

                total_pages = (total_documents + page_size - 1) // page_size

                query = select(Project).order_by(Project.project_id).offset((page - 1) * page_size).limit(page_size)
                result = await session.execute(query)
                projects = result.scalar().all()

                return projects , total_pages
