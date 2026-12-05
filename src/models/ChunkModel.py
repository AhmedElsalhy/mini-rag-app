from sqlalchemy import delete, func, select
from .db_schemes import DataChunk
from .BaseDataModel import BaseDataModel


class ChunkModel(BaseDataModel):
    def __init__(self, db_client):
        super().__init__(db_client = db_client)
        self.db_client = db_client

    @classmethod
    async def create_instance(cls, db_client:object):
        instance = cls(db_client)
        return instance

    async def create_chunk(self, chunk: DataChunk):
        async with self.db_client() as session:
            async with session.begin():
                session.add(chunk)
            await session.refresh(chunk)

        return chunk

    async def get_chunk(self, chunk_id:int):
        async with self.db_client() as session:
            results = await session.execute(select(DataChunk).where(DataChunk.chunk_id == chunk_id))
            chunk = results.scalar_one_or_none()

        return chunk


    async def insert_many_chunks(self, chunks:list , batch_size: int=100):
        async with self.db_client() as session:
            async with session.begin():
                for i in range(0, len(chunks), batch_size):
                    batch = chunks[i:i+batch_size]
                    session.add_all(batch)

            return len(chunks)


    async def delete_chunk_by_project_id(self, project_id:int):
        async with self.db_client() as session:
            stmt = delete(DataChunk).where(DataChunk.chunk_project_id == project_id)
            results = await session.execute(stmt)
            await session.commit()

        return results.rowcount

    async def get_project_chunks(self, project_id: int, page_no: int = 1, page_size: int =50):
        async with self.db_client() as session:
            stmt =(
            select(DataChunk)
            .where(DataChunk.chunk_project_id == project_id)
            .order_by(DataChunk.chunk_order)
            .offset((page_no - 1) * page_size)
            .limit(page_size)
        )
            results = await session.execute(stmt)
            records = results.scalars().all()
        return records

    async def get_total_chunks_count(self, project_id: int):
        async with self.db_client() as session:
            count_sql = select(func.count(DataChunk.chunk_id)).where(DataChunk.chunk_project_id == project_id)
            records_count = await session.execute(count_sql)
            total_records = records_count.scalar()

        return total_records
