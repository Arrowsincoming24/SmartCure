# SmartCure - Intelligent Curing Solutions

A full-stack application for intelligent concrete curing optimization with ML-based strength prediction.

## Features

- **Mix Design Management** - Create, read, update, delete concrete mix designs
- **Project Management** - Track precast concrete projects with full CRUD operations
- **Optimization Engine** - Find optimal curing strategies based on cost and time constraints
- **Strength Prediction** - Predict concrete compressive strength based on mix design and curing conditions
- **Live Weather Integration** - Fetch real-time weather data for location-based optimization

## API Endpoints

### Mix Designs
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/mix-designs` | List all mix designs |
| POST | `/api/mix-designs` | Create a new mix design |
| GET | `/api/mix-designs/{id}` | Get a specific mix design |
| PUT | `/api/mix-designs/{id}` | Update a mix design |
| DELETE | `/api/mix-designs/{id}` | Delete a mix design |

### Projects
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/projects` | List all projects |
| POST | `/api/projects` | Create a new project |
| GET | `/api/projects/{id}` | Get a specific project |
| PUT | `/api/projects/{id}` | Update a project |
| DELETE | `/api/projects/{id}` | Delete a project |

### Optimization Plans
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/optimization-plans` | List all optimization plans |
| POST | `/api/optimization-plans` | Create a new optimization plan |
| GET | `/api/optimization-plans/{id}` | Get a specific plan |
| PUT | `/api/optimization-plans/{id}` | Update a plan |
| DELETE | `/api/optimization-plans/{id}` | Delete a plan |
| POST | `/api/optimization-plans/{id}/run` | Execute an optimization plan |

### Optimization & Prediction
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/optimize` | Run optimization |
| POST | `/api/predict` | Predict concrete strength |
| POST | `/api/simulate` | Simulate strength curve |
| GET | `/api/live-conditions` | Get live weather conditions |
| POST | `/api/optimize-live` | Optimize with live weather |

### Utility
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/curing-methods` | Get available curing methods |
| GET | `/api/element-types` | Get element types |
| GET | `/api/project-types` | Get project types |
| GET | `/api/regions` | Get regions |

## Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Run the server:
```bash
uvicorn backend.app:app --reload
```

3. Open in browser:
- Landing Page: http://127.0.0.1:8000/
- Dashboard: http://127.0.0.1:8000/dashboard
- API Docs: http://127.0.0.1:8000/docs

## Project Structure

```
PrecastIQ/
├── backend/
│   ├── __init__.py
│   ├── app.py           # FastAPI application with routes
│   ├── schemas.py       # Pydantic models
│   ├── database.py      # In-memory database with persistence
│   ├── optimizer.py     # Optimization engine
│   └── live_weather.py  # Weather API integration
├── frontend/
│   ├── index.html       # Landing page
│   ├── dashboard.html   # Dashboard page
│   ├── css/
│   │   └── styles.css   # Styles
│   └── js/
│       └── app.js       # Frontend JavaScript
├── data/                # JSON data storage
├── requirements.txt
└── README.md
```

## Usage Examples

### Create a Mix Design (POST)
```bash
curl -X POST "http://127.0.0.1:8000/api/mix-designs" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Standard M30",
    "description": "Standard M30 grade mix",
    "mix": {
      "cement": 380,
      "water": 165,
      "coarse_aggregate": 950,
      "fine_aggregate": 780,
      "blast_furnace_slag": 50,
      "fly_ash": 20,
      "superplasticizer": 6.5
    },
    "tags": ["M30", "standard"]
  }'
```

### Run Optimization (POST)
```bash
curl -X POST "http://127.0.0.1:8000/api/optimize" \
  -H "Content-Type: application/json" \
  -d '{
    "mix": {
      "cement": 380,
      "water": 165,
      "coarse_aggregate": 950,
      "fine_aggregate": 780,
      "blast_furnace_slag": 50,
      "fly_ash": 20,
      "superplasticizer": 6.5
    },
    "target_strength_mpa": 15,
    "num_moulds": 50,
    "element_type": "beam",
    "project_type": "infrastructure",
    "region": "coastal"
  }'
```

### Get Live Weather (GET)
```bash
curl "http://127.0.0.1:8000/api/live-conditions?place=Mumbai"
```

## Technologies

- **Backend**: FastAPI, Pydantic, Uvicorn
- **Frontend**: Vanilla HTML/CSS/JavaScript
- **Weather API**: Open-Meteo (free, no API key required)
- **Data Storage**: JSON files (easily replaceable with database)

## License

MIT License
