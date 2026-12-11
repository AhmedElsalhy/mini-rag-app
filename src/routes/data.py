from fastapi import APIRouter, Depends, Request , UploadFile , status
from fastapi.responses import JSONResponse
from helper.config import Settings, get_settings
from controllers import DataController , ProcessController, NLPController
from models.ProjectModel import ProjectModel
from models.ChunkModel import ChunkModel
from models.db_schemes import DataChunk , Asset
from models.Asset_model import AssetModel
from models.enums.AssetTypeEnum import AssetTypeEnum
from .schemes.data_scheme import ProcessRequest
from tasks.file_processing import process_project_files
from tasks.file_process_workflow import process_and_push_workflow

import os
import aiofiles
import logging

logger = logging.getLogger("uvicorn.error")

from models import ResponseSignal

data_router = APIRouter(
    prefix="/api/v1/data",
    tags=["api_v1","data"],
)

@data_router.post("/upload/{project_id}")
async def upload_file(request : Request,project_id: int , file:UploadFile , app_setting:Settings =Depends(get_settings) ,):

    project_model =await ProjectModel.create_instance(
        db_client= request.app.db_client
        )
    project = await project_model.get_project_or_create_one(
        project_id=project_id
        )

    # validate the file properties
    data_controller = DataController()
    is_valid ,signal_response = data_controller.validate_uploaded_file(file= file)

    if not is_valid:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"signal": signal_response}
        )

    file_path , file_id = data_controller.generate_unique_filename(orig_file_name=file.filename , project_id=project_id)


    try:
        async with aiofiles.open(file_path, "wb") as f :
            while chunk := await file.read(app_setting.FILE_DEFAULT_CHUNK_SIZE):
                await f.write(chunk)
    except Exception as e:

         logger.error(f"Error while uploading file {e}")

         return JSONResponse(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    content={"signal": ResponseSignal.FILE_UPLOAD_FAILED}
                )

    # store the assets into the database
    asset_model = await AssetModel.create_instance(
        db_client=request.app.db_client
    )
    asset_resource = Asset(
        asset_project_id = project.project_id,
        asset_type = AssetTypeEnum.FILE.value,
        asset_name =file_id,
        asset_size = os.path.getsize(file_path),
    )
    asset_record = await asset_model.create_asset(asset=asset_resource)

    return JSONResponse(
            content = {
                "signal": ResponseSignal.FILE_UPLOAD_SUCCESS.value,
                "file_id" : str(asset_record.asset_id),
            }
        )

@data_router.post("/process/{project_id}")
async def process_endpoint(request:Request,project_id : int , process_request : ProcessRequest):

    chunk_size = process_request.chunk_size
    overlap_size = process_request.overlap_size
    do_reset = process_request.do_reset

    task = process_project_files.delay(
        project_id=project_id,
        file_id=process_request.file_id,
        chunk_size=chunk_size,
        overlap_size=overlap_size,
        do_reset=do_reset,
    )

    return JSONResponse(
        content={
            "signal": ResponseSignal.PROCESSING_SUCCESS.value,
            "task_id": task.id
        }
    )



@data_router.post("/process-and-push/{project_id}")
async def process_and_push_endpoint(request:Request,project_id : int , process_request : ProcessRequest):

    chunk_size = process_request.chunk_size
    overlap_size = process_request.overlap_size
    do_reset = process_request.do_reset

    workflow_task = process_and_push_workflow.delay(
        project_id=project_id,
        file_id=process_request.file_id,
        chunk_size=chunk_size,
        overlap_size=overlap_size,
        do_reset=do_reset,
    )

    return JSONResponse(
        content={
            "signal": ResponseSignal.PROCESS_AND_PUSH_WORKFLOW_READY.value,
            "workflow_task_id": workflow_task.id
        }
    )
