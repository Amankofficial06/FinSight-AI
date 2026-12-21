
# 📈 FinSight AI

### AI-Powered Financial Analytics and Market Intelligence Platform

![Python](https://img.shields.io/badge/Python-3.12-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688)
![React](https://img.shields.io/badge/React-Frontend-61DAFB)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6)
![Machine Learning](https://img.shields.io/badge/Machine-Learning-orange)
![Render](https://img.shields.io/badge/Deployment-Render-purple)

## 🌐 Live Demo

**[Launch FinSight AI](https://finsight-ai-hwm7.onrender.com)**

**[Backend API Documentation](https://finsight-ai-backend-a8lh.onrender.com/docs)**

## 📖 Project Overview

FinSight AI is a full-stack financial intelligence platform that combines stock market data, technical analysis, machine learning, natural language processing, and portfolio management in a unified research workspace.

The platform helps users explore financial markets, analyze historical stock performance, evaluate predictive models, and simulate investment strategies for educational purposes.

## 🚀 Key Features

- **Market Dashboard:** Track S&P 500, NASDAQ, NIFTY 50, and SENSEX.
- **Stock Analysis:** Search stocks, explore company fundamentals, and analyze historical prices.
- **Interactive Charts:** Candlestick charts, line charts, trading volume, and moving averages.
- **Stock Comparison and Screening:** Compare multiple stocks using financial and technical metrics.
- **AI Assistant:** Explore financial information through a conversational interface.
- **ML Predictions:** Linear Regression and Random Forest models with historical holdout evaluation.
- **Sentiment Analysis:** Analyze financial news sentiment.
- **Portfolio Management:** Track holdings and portfolio performance.
- **Paper Trading:** Simulate transactions using virtual money.
- **Watchlist:** Monitor selected financial instruments.
- **Risk Analysis:** Evaluate volatility, drawdown, and other risk metrics.

## 🛠️ Technology Stack

| Category | Technologies |
|---|---|
| Frontend | React, TypeScript, Vite, Tailwind CSS |
| Backend | Python, FastAPI, Uvicorn |
| Market Data | Yahoo Finance, yfinance |
| Data Analytics | Pandas, NumPy |
| Machine Learning | Scikit-learn, Linear Regression, Random Forest |
| NLP | TF-IDF, sentiment analysis |
| Database | SQLite |
| API Testing | Pytest, FastAPI TestClient |
| Version Control | Git, GitHub |
| Deployment | Render |

## 🏗️ System Architecture

```mermaid
flowchart TD
    A[React Frontend] --> B[FastAPI Backend]
    B --> C[Yahoo Finance]
    B --> D[Analytics Engine]
    B --> E[Machine Learning Models]
    B --> F[NLP and AI Assistant]
    B --> G[SQLite Database]
    G --> H[Portfolio and Watchlist]
```

## 🧠 Machine Learning Workflow

1. Retrieve historical stock market data.
2. Clean and preprocess financial time-series data.
3. Generate predictive features.
4. Split data chronologically into training and testing sets.
5. Train machine learning models.
6. Evaluate performance using MAE and RMSE.
7. Compare model performance with a persistence baseline.
8. Estimate the next trading session's price.

Predictions are experimental and do not guarantee future performance.

## 💻 Local Installation

### Prerequisites

- Python 3.12
- Node.js and npm
- Git

### Clone the Repository

```bash
git clone https://github.com/Amankofficial06/FinSight-AI.git
cd FinSight-AI/FinSight-AI
```

### Backend Setup — Windows CMD

```cmd
cd backend
py -3.12 -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

### Frontend Setup — Separate Terminal

```cmd
cd frontend
npm install
npm run dev
```

### Local URLs

- Frontend: http://localhost:5173
- Backend: http://localhost:8000
- API Documentation: http://localhost:8000/docs

## 🧪 Testing

### Backend

```bash
python -m pytest -v
```

### Frontend

```bash
npm run build
npm run lint
```

## ☁️ Deployment

The frontend and backend are deployed separately on Render.

The free backend instance may require additional startup time after periods of inactivity. Temporary database data may be lost during restarts or redeployments.

## 🔮 Future Enhancements

- User authentication and authorization
- Persistent PostgreSQL database
- Advanced deep learning models
- Enhanced FinBERT sentiment analysis
- Gemini-powered financial research assistant
- Price alerts and automated notifications
- Advanced portfolio optimization

## 👨‍💻 Developer

**Aman Kumar Dubey**

Lovely Professional University, Punjab, India

- [GitHub Profile](https://github.com/Amankofficial06)

## ⚠️ Disclaimer

FinSight AI is developed for educational and research purposes. Market data may be delayed, and machine learning predictions should not be treated as financial or investment advice.
