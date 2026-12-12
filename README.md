# MINI-RAG

A starter Python project.

From the project directory, install it in editable mode and run it:

```powershell
python -m pip install -e .
python -m my_python_project
```

## Open in WSL

The project is stored on the Windows `D:` drive, which Ubuntu WSL can access
at `/mnt/d/Python/MINI-RAG-APP`. Install the recommended VS Code extensions,
then open the project from an Ubuntu WSL terminal:

```bash
cd /mnt/d/Python/MINI-RAG-APP
code .
```

VS Code will open a WSL-connected window. Select the WSL Python interpreter
for this workspace when prompted.

# Requirements

- Python 3.10 or later
- Miniconda (recommended for managing an isolated Python environment)

#### Install Dependencies

````bash
sudo apt update
sudo apt install libpq-dev gcc python3-dev
```

#### Install Python using Miniconda

1. Install [Miniconda](https://docs.conda.io/projects/miniconda/en/latest/) for your platform. If you use WSL, install the Linux version inside WSL; a Windows installation is separate.
2. Open a new terminal where `conda` is available. In WSL, use your WSL terminal.
3. Create and activate an environment with Python 3.10:

   ```sh
   conda create --name mini-rag python=3.10 -y
   conda activate mini-rag
````

4. Confirm the Python version:

   ```sh
   python --version
   ```

   It should report Python 3.10 or later. Once the environment is active, follow the installation instructions above from the project directory.

### (Optional) Setup you command line interface for better readability

```bash
export PS1="\[\033[01;32m\]\u@\h:\w\n\[\033[00m\]\$ "
```

## Installation

### Install the required packages

```bash
$ pip install -r requirements.txt
```

### Setup the environment variables

```bash
$ cp .env.example .env
```

Set Your environment variables in the `.env` file like `OPENAI_API_KEY` value.

## Run Alembic Migration

### Configuration

```bash
cp alembic.ini.example alembic.ini
```

- Update the `alembic.ini` with your database credentials(`sqlalchemy.url`)

### (Optional) Create a new migration

```bash
alembic revision --autogenerate -m "Add...."
```

### Upgrade the database

```bash
alembic upgrade head
```

## Run Docker Compose Services

```bash
$ cd docker
$ cp .env.example .env
```

- update `.env` with your credentials

```bash
$ cd docker
$ sudo docker compose up -d
```

## Access Services

- **FastAPI**: http://localhost:8000
- **Flower Dashboard**: http://localhost:5555 (admin/password from env)
- **Grafana**: http://localhost:3000
- **Prometheus**: http://localhost:9090

## Run the FastAPI Server

```bash
$ uvicorn main:app --reload --host 0.0.0.0 --port 5000
```

# Celery (Development Mode)

For development, you can run Celery services manually instead of using Docker:

To Run the **Celery worker**, you need to run the following command in a separate terminal:

```bash
$ python -m celery -A celery_app worker --queues=default,file_processing,data_indexing --loglevel=info
```

To run the **Beat scheduler**, you can run the following command in a separate terminal:

```bash
$ python -m celery -A celery_app beat --loglevel=info
```

To Run **Flower Dashboard**, you can run the following command in a separate terminal:

```bash
$ python -m celery -A celery_app flower --conf=flowerconfig.py
```

open your browser and go to `http://localhost:5555` to see the dashboard.

## POSTMAN Collection

Download The POSTMAN Collection from [/assets/mini-rag-app.postman_collection.json](/assets/mini-rag-app.postman_collection.json)
