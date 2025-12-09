# Web application

This web application provides a FastAPI backend and Vue.js frontend for predicting car prices using a pre-trained machine learning model.

## Project Structure

```
webapp/
└── backend/                   # Backend
    ├── main.py                # FastAPI backend application
    ├── requirements.txt       # Python dependencies
    ├── pipeline.py            # Model pipeline definition (reference)
    ├── options_extractor.py   # Script used to extract form options from the data
    ├── data_config.py         # file holding structure that contains information about specific attributes of the data
    ├── .dockerignore          # list of files not included in the Docker container
    └── Dockerfile             # configuration of the backend container
└── frontend/                  # Vue.js frontend
    ├── src/
    │   ├── App.vue            # Main Vue component
    │   ├── main.js            # Vue app entry point
    │   └── style.css          # Styles
    ├── index.html             # HTML template
    ├── package.json           # Node.js dependencies
    ├── package-lock.json      # Node.js dependencies versions used to run application
    ├── vite.config.js         # Vite configuration file
    └── Dockerfile             # configuration of the frontend container
└── docker-compose.yaml        # definition of the container orchestration
```

## Setup Instructions

### Backend Setup

1. Install Python dependencies:

```bash
cd webapp/backend
pip install -r requirements.txt
```

2. **Important**: Ensure the model file exists at `backend/sklearn_gb_model_bundle.joblib`.

   - The backend will automatically look for the model in `backend/sklearn_gb_model_bundle.joblib` from the `webapp/` directory
   - If the model file is missing, the server will fail to start with error message

3. Run the FastAPI server:

```bash
python main.py
```

The API will be available at `http://localhost:8000`

**API Documentation:**

- Interactive API docs (Swagger UI): `http://localhost:8000/docs`

### Frontend Setup

1. Install Node.js dependencies:

```bash
cd webapp/frontend
npm install
```

2. Create a `.env` file (optional) to configure the API URL:

```
BACKEND_URL=http://localhost:8000
```

3. Run the development server:

```bash
npm run dev
```

The frontend will be available at `http://localhost:3000`

### Production build

To build the frontend for production:

```bash
cd webapp/frontend
npm run build
```

The built files will be in the `dist/` directory.
