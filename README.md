# ChainGuard - DeFi Transaction Risk Scoring

ChainGuard is a full-stack application that analyzes DeFi transactions using machine learning to assign risk scores and detect fraudulent activity.

## Architecture

- **Frontend**: React-based web interface (HTML/CSS/JS)
- **Backend**: FastAPI server with ML model for risk scoring
- **Model**: Trained scikit-learn model (stored as `model.joblib`)

## Setup Instructions

### Backend Setup

1. Navigate to the backend directory:
   ```bash
   cd ChainGuard/backend
   ```

2. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Ensure you have a trained model file:
   - The model should be located at `ChainGuard/backend/model.joblib`
   - If you don't have a model, train one using `train_model.py`

4. Start the FastAPI server:
   ```bash
   python run_server.py
   ```
   
   Or using uvicorn directly:
   ```bash
   uvicorn api:app --reload --host 0.0.0.0 --port 8000
   ```

   The API will be available at `http://localhost:8000`

### Frontend Setup

1. Navigate to the frontend directory:
   ```bash
   cd ChainGuard/frontend
   ```

2. Open `index.html` in a web browser, or serve it using a local server:
   ```bash
   # Using Python
   python -m http.server 3000
   
   # Using Node.js (if you have http-server installed)
   npx http-server -p 3000
   ```

3. Access the application at `http://localhost:3000`

## Usage

1. **Start the backend server** (see Backend Setup above)

2. **Open the frontend** in your browser

3. **Upload a CSV file** with the following requirements:
   - Must contain a `wallet` column
   - Must contain feature columns named `f1`, `f2`, `f3`, etc. (matching the model's expected features)
   - Optional columns: `tx_id`, `sender`, `receiver`, `value`, `gas_used` (for display purposes)

4. **View results** in the dashboard:
   - Risk scores (0-100) for each transaction
   - Fraudulent/Normal predictions
   - Top risky transactions sorted by risk score
   - Alert threshold configuration

## API Endpoints

- `GET /` - API status message
- `GET /health` - Health check endpoint
- `POST /predict` - Upload CSV file and get risk scores
  - Request: FormData with `file` field containing CSV
  - Response: JSON array of transaction objects with `risk_score`, `prediction`, and other fields

## Configuration

### Backend API URL

The frontend is configured to connect to `http://localhost:8000` by default. To change this, edit the `API_BASE_URL` constant in `ChainGuard/frontend/app.js`:

```javascript
const API_BASE_URL = "http://localhost:8000";
```

### Alert Threshold

The alert threshold can be adjusted in the dashboard UI using the slider. High-risk transactions (above the threshold) will trigger alerts.

## File Format

The CSV file should have the following structure:

```csv
wallet,f1,f2,f3,...,fn
0x123...,0.5,0.3,0.8,...,0.2
0x456...,0.2,0.9,0.1,...,0.7
```

Where:
- `wallet`: Ethereum wallet address
- `f1`, `f2`, `f3`, etc.: Feature values (numeric) used by the ML model

## Troubleshooting

1. **CORS errors**: Make sure the backend is running and CORS is enabled (already configured in `api.py`)

2. **Model not found**: Ensure `model.joblib` exists in the `backend` directory

3. **Connection refused**: Verify the backend server is running on port 8000

4. **Invalid CSV format**: Check that your CSV has the required `wallet` column and feature columns (`f1`, `f2`, etc.)

